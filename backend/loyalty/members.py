"""Pendaftaran, kartu, dan penghapusan member (desain §7.4)."""
import hashlib
import re
import uuid
from datetime import timedelta

from django.core import signing
from django.db.models import F
from django.utils import timezone

from core.models import CODE_ALPHABET, token_hash
from sales.models import Sale

from . import stamps, terms
from .models import CardActivation, Member

ACTIVATION_DAYS = 7
_signer = signing.Signer(salt="kartu-member")


def normalize_phone(raw: str) -> str | None:
    """Format +62… (PRD K-21). None = bukan no HP. Harus sama dengan lib/core/member.dart (shared/phone_cases.json)."""
    digits = re.sub(r"[\s().-]", "", raw)
    if digits.startswith("+") and not digits.startswith("+62"):  # nomor luar negeri
        return digits if re.fullmatch(r"\+[1-9][0-9]{8,14}", digits) else None
    national = re.sub(r"^(\+?62)?0?", "", digits)
    return f"+62{national}" if re.fullmatch(r"8[0-9]{8,11}", national) else None


def mask(phone: str) -> str:
    return f"…{phone[-4:]}"


def find(code=None, phone=None):
    """Member dari QR kartu (kode) atau no HP. Yang sudah dihapus tidak ditemukan lagi."""
    members = Member.objects.filter(anonymized_at=None)
    if code:
        return members.filter(code=code.upper()).first()
    phone = normalize_phone(phone or "")
    return members.filter(phone=phone).first() if phone else None


def _activation(member, token, source, **extra):
    return CardActivation.objects.create(member=member, token_hash=token_hash(token), source=source,
                                         expires_at=timezone.now() + timedelta(days=ACTIVATION_DAYS), **extra)


def register(*, phone, username, at, consent_version, token):
    """`phone` sudah dinormalisasi. No HP yang sudah terdaftar digabung ke member lama (PRD K-22)."""
    member = Member.objects.filter(phone=phone).first()
    if member is None:
        # ID & kode diturunkan dari token, bukan diacak: kalau server dipulihkan dari backup dan HP mengirim ulang
        # pendaftaran ini, membernya kembali dengan kode yang sama, jadi kartu & QR yang beredar tetap berlaku.
        # ponytail: tanpa cek bentrok kode; 32^8 kombinasi
        digest = hashlib.sha256(f"member:{token}".encode()).digest()
        number = int.from_bytes(digest[16:21])
        member = Member.objects.create(
            id=uuid.UUID(bytes=digest[:16]), code="".join(CODE_ALPHABET[number >> 5 * i & 31] for i in range(8)),
            username=username, phone=phone, consent_at=at, consent_version=consent_version,
            last_activity_at=min(at, timezone.now()))
    elif not member.username:
        Member.objects.filter(pk=member.pk).update(username=username)
    # Kartu yang sudah aktif tidak bisa diambil alih hanya dengan menyebut no HP; pemiliknya minta terbit ulang (K-25).
    taken = {"revoked_at": timezone.now(), "revoke_reason": CardActivation.NEEDS_REISSUE} if member.card_activated_at else {}
    return _activation(member, token, CardActivation.Source.POS, **taken)


def _revoke_unused(member):
    member.activations.filter(used_at=None, revoked_at=None).update(
        revoked_at=timezone.now(), revoke_reason=CardActivation.REPLACED)


def issue_card(member, token, source):
    """QR kartu baru (PRD K-25): QR lama dan semua kartu yang sedang terbuka tidak berlaku lagi."""
    _revoke_unused(member)
    Member.objects.filter(pk=member.pk).update(card_epoch=F("card_epoch") + 1)
    return _activation(member, token, source)


def activate_card(activation) -> bool:
    """Pelanggan membuka QR-nya dan menyetujui sendiri (PRD C-02 & C-06). False = keburu dipakai / dicabut."""
    now, member = timezone.now(), activation.member
    if not CardActivation.objects.filter(pk=activation.pk, used_at=None, revoked_at=None).update(used_at=now):
        return False
    _revoke_unused(member)  # QR lain dari pendaftaran ganda tidak boleh membuka kartu yang sudah aktif
    Member.objects.filter(pk=member.pk).update(card_activated_at=now, self_consent_at=now,
                                               self_consent_version=terms.VERSION)
    return True


def card_key(member) -> str:
    """Kunci kartu di alamat /k/<kunci>/. Tidak kedaluwarsa, tapi mati begitu card_epoch naik atau akun dihapus."""
    return _signer.sign(f"{member.pk.hex}.{member.card_epoch}")


def member_for_key(key: str):
    try:
        pk, epoch = _signer.unsign(key).split(".")
    except (signing.BadSignature, ValueError):
        return None
    return (Member.all_tenants.select_related("tenant")
            .filter(pk=uuid.UUID(pk), card_epoch=int(epoch), anonymized_at=None).first())


def anonymize(member, reason):
    """Hapus akun = data pribadi hilang, transaksi tetap ada tanpa identitas (PRD C-06)."""
    stamps.expire(member, reason)
    _revoke_unused(member)  # barisnya tetap ada, supaya pendaftaran yang dikirim ulang HP tidak menghidupkannya lagi
    Sale.objects.filter(member=member).update(customer_label="")
    Member.objects.filter(pk=member.pk).update(
        username="", phone=f"deleted:{member.pk.hex}", anonymized_at=timezone.now(), card_epoch=F("card_epoch") + 1)
