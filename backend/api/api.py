"""API mobile /api/v1 (desain teknis §5)."""
import secrets
from uuid import UUID

from django.conf import settings
from django.http import HttpResponse
from django.utils import timezone
from ninja import Field, NinjaAPI, Schema
from ninja.errors import AuthenticationError
from ninja.errors import ValidationError as NinjaValidationError
from ninja.security import HttpBearer

from catalog.models import Product
from core.models import Device, Tenant, token_hash
from core.ratelimit import client_ip, hit
from core.tenancy import activate_tenant
from loyalty import members, stamps
from loyalty.models import StampRule
from stock.models import Item, StockBook

from .push import MOVES_STOCK, process_event
from .snapshot import build_snapshot

api = NinjaAPI(title="KaffePOS API", version="1", urls_namespace="api_v1")


class ApiError(Exception):
    def __init__(self, status: int, code: str, message: str):
        super().__init__(message)
        self.status, self.code, self.message = status, code, message


@api.exception_handler(ApiError)
def on_api_error(request, exc):
    return api.create_response(request, {"error": exc.code, "message": exc.message}, status=exc.status)


@api.exception_handler(NinjaValidationError)
def on_validation_error(request, exc):
    return api.create_response(request, {"error": "invalid_request", "message": str(exc.errors)[:500]}, status=400)


@api.exception_handler(AuthenticationError)
def on_missing_token(request, exc):
    return api.create_response(request, {"error": "invalid_token", "message": "Token device wajib diisi"}, status=401)


class DeviceAuth(HttpBearer):
    def authenticate(self, request, token):
        device = (Device.all_tenants.select_related("outlet", "tenant").defer("outlet__qris_image", "tenant__logo")
                  .filter(token_hash=token_hash(token)).first())
        if device is None:
            raise ApiError(401, "invalid_token", "Token device tidak dikenal")
        if device.revoked_at:
            raise ApiError(401, "device_revoked", "Device sudah dicabut")
        activate_tenant(device.tenant_id)
        return device


device_auth = DeviceAuth()


class ActivateIn(Schema):
    code: str
    app_version: str = ""


@api.post("/device/activate", auth=None)
def activate(request, payload: ActivateIn):
    if hit(f"activate:{client_ip(request)}", 3600) > 10:
        raise ApiError(429, "rate_limited", "Terlalu banyak percobaan aktivasi, coba lagi nanti")
    code = payload.code.strip().upper()
    device = (Device.all_tenants.select_related("outlet")
              .filter(activation_code=code, activated_at__isnull=True, revoked_at__isnull=True,
                      activation_expires_at__gt=timezone.now())
              .first()) if len(code) == 8 else None
    if device is None:
        raise ApiError(400, "invalid_code", "Kode aktivasi salah, kedaluwarsa, atau sudah dipakai")
    token = secrets.token_urlsafe(32)
    device.token_hash, device.activation_code = token_hash(token), ""
    device.activated_at, device.app_version = timezone.now(), payload.app_version[:20]
    device.save()
    return {"token": token,
            "device": {"id": str(device.id), "number": device.number},
            "outlet": {"id": str(device.outlet_id), "code": device.outlet.code, "name": device.outlet.name}}


def master_version(device) -> int:
    return Tenant.objects.values_list("master_version", flat=True).get(pk=device.tenant_id)


def bottles_left(device) -> dict:
    """Sisa botol di outlet HP ini per menu yang pakai stok. Yang belum pernah tercatat masuk tidak ikut, karena angkanya belum berarti.
    Di luar snapshot: kalau ikut, setiap penjualan membuat semua HP mengunduh ulang seluruh menu."""
    left = Item.objects.filter(outlet=device.outlet_id, product__is_active=True, product__track_stock=True, unit_cost__isnull=False)
    return {str(product): qty for product, qty in left.values_list("product_id", "qty")}


@api.get("/sync/master", auth=device_auth)
def sync_master(request, version: int = 0):
    device = request.auth
    current = master_version(device)  # dibaca SEBELUM data, jadi tidak ada perubahan yang terlewat (desain §5)
    Device.all_tenants.filter(pk=device.pk).update(last_sync_at=timezone.now())
    body = {"changed": current != version, "version": current, "server_time": timezone.now(),
            "min_app_version": settings.MIN_APP_VERSION,  # setting server, tidak ikut menaikkan versi master
            "stock": bottles_left(device)}
    if body["changed"]:
        body["snapshot"] = build_snapshot(device)
    return body


@api.get("/products/{product_id}/photo", auth=device_auth)
def product_photo(request, product_id: UUID):
    photo = Product.objects.filter(pk=product_id).values_list("photo", flat=True).first()
    if not photo:
        raise ApiError(404, "not_found", "Foto produk tidak ada")
    return HttpResponse(photo, content_type="image/jpeg")


class LookupIn(Schema):
    code: str = ""
    phone: str = ""


@api.post("/members/lookup", auth=device_auth)
def member_lookup(request, payload: LookupIn):
    """POST, bukan GET: no HP di alamat akan ikut tersimpan di log server."""
    if hit(f"lookup:{request.auth.pk}", 3600) > 60:  # token device curian tidak bisa dipakai menyedot data member
        raise ApiError(429, "rate_limited", "Terlalu banyak pencarian member, coba lagi nanti")
    member, rule = members.find(payload.code, payload.phone), StampRule.at()
    if member is None or rule is None:
        return {"found": False}
    return {"found": True, "member": {
        "code": member.code, "username": member.username, "stamp_balance": member.stamp_balance,
        "rewards_available": max(0, member.stamp_balance) // rule.stamps_per_reward,
        "card_active": member.card_activated_at is not None, "blocked": member.is_blocked}}


class RedeemIn(Schema):
    sale_id: UUID
    member_code: str
    product_id: UUID


@api.post("/loyalty/redeem", auth=device_auth)
def loyalty_redeem(request, payload: RedeemIn):
    member = members.find(code=payload.member_code)
    if member is None:
        raise ApiError(409, "member_unknown", "Member tidak ditemukan")
    try:
        entry = stamps.redeem(member, payload.sale_id, payload.product_id, request.auth.outlet)
    except stamps.RedeemError as e:
        raise ApiError(409, e.code, e.message)
    member.refresh_from_db(fields=["stamp_balance"])
    return {"ok": True, "stamps_used": -entry.qty, "stamp_balance": member.stamp_balance}


class EventIn(Schema):
    id: UUID
    type: str
    data: dict


class PushIn(Schema):
    pending_after: int = Field(0, ge=0)
    events: list[EventIn] = Field(max_length=100)


@api.post("/sync/push", auth=device_auth)
def sync_push(request, payload: PushIn):
    device = request.auth
    if any(e.type in MOVES_STOCK for e in payload.events):
        StockBook.lock()  # paling awal: dua HP yang mengirim bersamaan bergantian, bukan saling menunggu di tengah jalan
    results = [process_event(device, e.id, e.type, e.data) for e in payload.events]
    retries = sum(r["status"] == "retry" for r in results)  # masih antre di HP
    Device.all_tenants.filter(pk=device.pk).update(
        last_sync_at=timezone.now(), pending_count=payload.pending_after + retries,
        app_version=request.headers.get("X-App-Version", "")[:20])
    return {"results": results, "server_time": timezone.now(), "master_version": master_version(device), "stock": bottles_left(device)}
