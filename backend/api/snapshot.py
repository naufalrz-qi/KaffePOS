"""Snapshot master data untuk satu device (desain §5). HP mengganti snapshot lamanya secara utuh."""
import base64

from django.conf import settings
from django.db.models import Q

from catalog.models import Category, ModifierGroup, Product
from core.models import User
from finance.models import ExpenseCategory
from loyalty import terms
from loyalty.models import StampRule


def _b64(image):
    return base64.b64encode(image).decode() if image else None


def build_snapshot(device):
    outlet, tenant = device.outlet, device.tenant
    staff = (User.in_tenant.filter(is_active=True)
             .filter(Q(role=User.Role.OWNER) | Q(outlets=outlet)).distinct())
    products = (Product.objects.filter(is_active=True, category__is_active=True)
                .filter(Q(available_outlets=None) | Q(available_outlets=outlet)).distinct()
                .defer("photo").prefetch_related("modifier_groups"))
    return {
        # Baru berubah = server baru dipulihkan dari backup: HP mengirim ulang semua event yang masih disimpannya.
        "resend_requested_at": tenant.resend_requested_at and tenant.resend_requested_at.isoformat(),
        "business": {"name": tenant.name, "receipt_footer": tenant.receipt_footer, "contact": tenant.contact,
                     "color": tenant.primary_color, "logo": _b64(tenant.logo)},
        "outlet": {
            "id": str(outlet.id), "code": outlet.code, "name": outlet.name, "type": outlet.type,
            "timezone": outlet.timezone, "tax_enabled": outlet.tax_enabled,
            "tax_rate_bp": outlet.tax_rate_bp, "tax_inclusive": outlet.tax_inclusive,
            "rounding_unit": outlet.rounding_unit, "void_needs_manager": outlet.void_needs_manager,
            "receipt_header": outlet.receipt_header, "receipt_footer": outlet.receipt_footer,
            # ponytail: gambar QRIS (≤ 300 KB) dan logo ikut snapshot sebagai base64; pindah ke URL + cache di HP
            # (seperti foto produk) jika snapshot membesar
            "qris_image": _b64(outlet.qris_image),
        },
        "device": {"id": str(device.id), "number": device.number},
        "staff": [{"id": str(u.id), "name": u.display_name, "role": u.role,
                   "pin_hash": u.pin_hash, "can_discount": u.can_discount} for u in staff],
        "categories": [{"id": str(c.id), "name": c.name, "sort": c.sort}
                       for c in Category.objects.filter(is_active=True)],
        "products": [{"id": str(p.id), "category_id": str(p.category_id), "name": p.name,
                      "price": p.price, "earns_stamp": p.earns_stamp, "sort": p.sort,
                      "photo": p.photo_hash or None,  # isinya diunduh terpisah, hanya kalau hash-nya berubah
                      "modifier_group_ids": [str(g.id) for g in p.modifier_groups.all()]}
                     for p in products],
        "modifier_groups": [{"id": str(g.id), "name": g.name, "required": g.required,
                             "multi": g.multi, "sort": g.sort,
                             "options": [{"id": str(o.id), "name": o.name, "price_delta": o.price_delta}
                                         for o in g.options.all() if o.is_active]}
                            for g in ModifierGroup.objects.prefetch_related("options")],
        # Jenis kas keluar yang bisa dipilih kasir. Yang bukan biaya usaha, mis. ambil pribadi, tetap dipilih owner di dashboard.
        "expense_categories": [{"id": str(c.id), "name": c.name} for c in ExpenseCategory.ready().filter(is_active=True, in_profit=True)],
        "payment_methods": [m for m in tenant.payment_methods.split(",") if m],
        "card_base_url": settings.CARD_BASE_URL,
        "stamp_rule": _stamp_rule(),
    }


def _stamp_rule():
    """None = program stamp belum dimulai; app tidak menampilkan apa pun soal member."""
    rule = StampRule.at()
    return rule and {
        "version": rule.version, "stamps_per_reward": rule.stamps_per_reward, "daily_cap": rule.daily_cap,
        "reward_product_ids": [str(pk) for pk in rule.reward_products.values_list("pk", flat=True)],
        "terms_version": terms.VERSION, "terms_summary": terms.SUMMARY,
    }
