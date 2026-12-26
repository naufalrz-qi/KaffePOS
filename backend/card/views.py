"""Kartu member untuk pelanggan (PRD §8.6, desain §8.2)."""
import io
from datetime import timedelta
from functools import wraps

import segno
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.safestring import mark_safe
from django.views.decorators.cache import cache_control, never_cache
from django.views.decorators.http import require_safe
from PIL import Image, ImageDraw, ImageFont

from core.audit import record
from core.models import AuditLog, Tenant, token_hash
from core.tenancy import activate_tenant
from loyalty import members, terms
from loyalty.models import CardActivation, StampRule, shift_months

COOKIE = "kartu"  # supaya alamat pendek (tanpa kunci) juga membuka kartu di browser yang sama
YEAR = 365 * 24 * 3600


def _page(request, template, tenant=None, status=200, **ctx):
    return render(request, f"card/{template}.html", {"tenant": tenant, "ink": _ink(tenant), **ctx}, status=status)


def _message(request, title, text, tenant=None, status=200, **ctx):
    return _page(request, "pesan", tenant, status, title=title, text=text, **ctx)


def _ink(tenant):
    """Hitam atau putih, mana yang lebih kontras di atas warna usaha. Selalu minimal 4,5:1 (WCAG AA)."""
    if tenant is None:
        return "#fff"
    r, g, b = (c / 3294.6 if c < 11 else ((c / 255 + .055) / 1.055) ** 2.4 for c in bytes.fromhex(tenant.primary_color[1:]))
    return "#000" if .2126 * r + .7152 * g + .0722 * b > .179 else "#fff"


def with_member(view):
    @wraps(view)
    @never_cache
    def inner(request, key):
        member = members.member_for_key(key)
        if member is None:  # 410, bukan 404: service worker ikut membuang salinan kartunya
            return _message(request, "Kartu ini sudah tidak berlaku",
                            "Kartunya sudah dibuka di HP lain, atau datanya sudah dihapus. Stamp kamu aman: "
                            "sebutkan no HP ke kasir untuk minta QR baru.", status=410)
        activate_tenant(member.tenant_id)
        request.card_key = key
        return view(request, member)
    return inner


@never_cache
def home(request):
    key = request.COOKIES.get(COOKIE, "")
    if members.member_for_key(key):
        return redirect("card", key)
    return _message(request, "Belum ada kartu di sini",
                    "Scan QR kartu dari kasir pakai kamera HP kamu. Kalau sudah pernah punya kartu, "
                    "sebutkan no HP ke kasir untuk minta QR baru. Stamp kamu tidak hilang.")


@never_cache
def activate(request, token):
    row = CardActivation.all_tenants.select_related("member", "tenant").filter(token_hash=token_hash(token)).first()
    if row is None:
        return _message(request, "Kartu sedang diproses",
                        "HP kasir belum terhubung ke internet. Halaman ini mencoba lagi sendiri, atau buka lagi QR-nya "
                        "nanti. QR berlaku 7 hari.", status=404, retry=True)
    member, tenant = row.member, row.tenant
    activate_tenant(row.tenant_id)
    if row.used_at or row.revoked_at or row.expires_at < timezone.now():
        opened = members.member_for_key(request.COOKIES.get(COOKIE, ""))
        if opened and opened.pk == member.pk:
            return redirect("card", request.COOKIES[COOKIE])
        return _message(request, "QR ini sudah tidak berlaku",
                        "QR kartu hanya bisa dipakai sekali. Sebutkan no HP ke kasir untuk minta QR baru. "
                        "Stamp kamu tidak hilang.", tenant, status=410)
    if request.method == "POST" and "setuju" in request.POST and members.activate_card(row):
        member.refresh_from_db()
        return redirect("card", members.card_key(member))
    if request.method == "POST" and "tolak" in request.POST and member.self_consent_at is None:
        return _erase(request, member)
    return _page(request, "aktivasi", tenant, member=member, summary=terms.SUMMARY, months=terms.RETENTION_MONTHS)


@with_member
def card(request, member):
    rule, balance = StampRule.at(), max(0, member.stamp_balance)
    per = rule.stamps_per_reward if rule else 0
    filled = balance % per if per else 0
    page = _page(request, "kartu", member.tenant, member=member, key=request.card_key, now=timezone.now(),
                 baru=timezone.now() - member.card_activated_at < timedelta(minutes=15),  # petunjuk pasang terbuka (PRD C-07)
                 qr=mark_safe(segno.make(f"KP1:{member.code}", micro=False).svg_inline(border=2, light="#fff", omitsize=True)),
                 per=per, filled=filled, left=per - filled, slots=[n < filled for n in range(per)],
                 rewards=balance // per if per else 0,
                 choices=rule.reward_products.filter(is_active=True).order_by("name") if rule else [],
                 expires=(shift_months(member.last_activity_at, rule.expiry_months)
                          if rule and rule.expiry_months and balance else None))
    page.set_cookie(COOKIE, request.card_key, max_age=YEAR, httponly=True, samesite="Lax", secure=request.is_secure())
    return page


@with_member
def history(request, member):
    entries = member.ledger.select_related("outlet").defer("outlet__qris_image").order_by("-at", "-pk")[:100]
    return _page(request, "riwayat", member.tenant, key=request.card_key, entries=entries)


@with_member
def delete(request, member):
    if request.method != "POST":
        return _page(request, "hapus", member.tenant, key=request.card_key, member=member)
    return _erase(request, member)


def _erase(request, member):
    members.anonymize(member, "Diminta pelanggan")
    record(AuditLog.Action.MEMBER_DELETE, member, f"{member.code}: dihapus pelanggan lewat kartunya")
    response = _message(request, "Data kamu sudah dihapus", "Username, no HP, dan sisa stamp kamu sudah tidak ada. "
                        "Kalau kartunya ada di layar utama HP, ikonnya boleh kamu hapus.", member.tenant)
    response.delete_cookie(COOKIE)
    response["Clear-Site-Data"] = '"storage"'
    return response


@with_member
def manifest(request, member):
    tenant, url = member.tenant, reverse("card", args=[request.card_key])
    return JsonResponse({
        "name": f"Kartu {tenant.name}", "short_name": tenant.name[:12], "lang": "id", "start_url": url, "scope": "/",
        "display": "standalone", "background_color": "#f1f5f9", "theme_color": tenant.primary_color,
        "icons": [{"src": reverse("card_icon", args=[tenant.pk, n]), "sizes": f"{n}x{n}", "type": "image/png"}
                  for n in (192, 512)],
    }, content_type="application/manifest+json")


@require_safe
def privacy(request):
    # ponytail: satu usaha per server; kalau jadi SaaS, tentukan usahanya dari alamat
    member = members.member_for_key(request.COOKIES.get(COOKIE, ""))
    tenant = member.tenant if member else Tenant.objects.order_by("pk").first()
    return _page(request, "privasi", tenant, months=terms.RETENTION_MONTHS)


@require_safe
@cache_control(public=True, max_age=24 * 3600)
def icon(request, tenant_id, size):
    if size not in (180, 192, 512):
        raise Http404
    tenant = get_object_or_404(Tenant, pk=tenant_id)
    if tenant.logo:
        image = Image.new("RGB", (size, size), "#fff")
        logo = Image.open(io.BytesIO(tenant.logo)).convert("RGBA")
        scale = size * 0.8 / max(logo.size)
        logo = logo.resize((max(1, round(logo.width * scale)), max(1, round(logo.height * scale))))
        image.paste(logo, ((size - logo.width) // 2, (size - logo.height) // 2), logo)
    else:
        image = Image.new("RGB", (size, size), tenant.primary_color)
        ImageDraw.Draw(image).text((size / 2, size / 2), tenant.name[:1].upper(), fill=_ink(tenant), anchor="mm",
                                   font=ImageFont.load_default(size * 0.6))
    out = io.BytesIO()
    image.save(out, "PNG", optimize=True)
    return HttpResponse(out.getvalue(), content_type="image/png")


@require_safe
def service_worker(request):
    return render(request, "card/sw.js", content_type="text/javascript")


@require_safe
def robots(request):
    return HttpResponse("User-agent: *\nDisallow: /\n", content_type="text/plain")
