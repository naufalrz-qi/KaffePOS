"""Data transaksi dari HP (desain §4). ID dibuat di HP; detail transaksi adalah snapshot master."""
import uuid

from django.conf import settings
from django.db import models

from core.tenancy import TenantScoped

USER = settings.AUTH_USER_MODEL


class Shift(TenantScoped):
    id = models.UUIDField(primary_key=True)
    outlet = models.ForeignKey("core.Outlet", on_delete=models.PROTECT, related_name="+")
    device = models.ForeignKey("core.Device", on_delete=models.PROTECT, related_name="+")
    staff = models.ForeignKey(USER, on_delete=models.PROTECT, related_name="+")
    opened_at = models.DateTimeField()
    opening_cash = models.BigIntegerField()
    business_date = models.DateField()
    closed_at = models.DateTimeField(null=True)
    counted_cash = models.BigIntegerField(null=True)
    expected_cash = models.BigIntegerField(null=True)
    closed_by = models.ForeignKey(USER, on_delete=models.PROTECT, null=True, related_name="+")
    reported_count = models.PositiveIntegerField(null=True)  # jumlah & total penjualan versi HP saat ditutup (PRD K-30)
    reported_total = models.BigIntegerField(null=True)
    received_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [models.Index(fields=["tenant", "business_date"])]


class CashMovement(TenantScoped):
    class Direction(models.TextChoices):
        IN = "IN", "Kas masuk"
        OUT = "OUT", "Kas keluar"

    class Purpose(models.TextChoices):
        EXPENSE = "EXPENSE", "Pengeluaran"
        DEPOSIT = "DEPOSIT", "Setoran ke owner"
        PURCHASE = "PURCHASE", "Beli bahan"

    id = models.UUIDField(primary_key=True)
    shift = models.ForeignKey(Shift, on_delete=models.PROTECT, related_name="cash_movements")
    staff = models.ForeignKey(USER, on_delete=models.PROTECT, related_name="+")
    at = models.DateTimeField()
    direction = models.CharField(max_length=3, choices=Direction.choices)
    amount = models.BigIntegerField()
    note = models.CharField(max_length=120, blank=True)
    purpose = models.CharField(max_length=8, choices=Purpose.choices, blank=True)  # jenis kas keluar, dipilih kasir di HP atau owner di dashboard. Kosong = belum dipilih
    category = models.ForeignKey("finance.ExpenseCategory", on_delete=models.PROTECT, null=True, related_name="+")  # hanya untuk EXPENSE

    @property
    def purpose_label(self):
        return self.category.name if self.category else self.get_purpose_display() or "Belum dipilih"


class Sale(TenantScoped):
    class Status(models.TextChoices):
        COMPLETED = "COMPLETED", "Selesai"
        VOIDED = "VOIDED", "Dibatalkan"

    id = models.UUIDField(primary_key=True)
    outlet = models.ForeignKey("core.Outlet", on_delete=models.PROTECT, related_name="+")
    device = models.ForeignKey("core.Device", on_delete=models.PROTECT, related_name="+")
    shift = models.ForeignKey(Shift, on_delete=models.PROTECT, related_name="sales")
    staff = models.ForeignKey(USER, on_delete=models.PROTECT, related_name="+")
    receipt_no = models.CharField(max_length=40, db_index=True)
    created_at = models.DateTimeField()
    received_at = models.DateTimeField(auto_now_add=True)
    business_date = models.DateField()
    local_hour = models.PositiveSmallIntegerField()
    customer_label = models.CharField(max_length=40, blank=True)
    member = models.ForeignKey("loyalty.Member", on_delete=models.PROTECT, null=True, related_name="+")
    member_ref = models.CharField(max_length=40, blank=True)  # hanya kalau membernya tidak ditemukan; no HP disamarkan
    stamps_earned = models.PositiveIntegerField(default=0)
    subtotal = models.BigIntegerField()
    discount_total = models.BigIntegerField(default=0)
    discount_reason = models.CharField(max_length=120, blank=True)
    discount_approved_by = models.ForeignKey(USER, on_delete=models.PROTECT, null=True, related_name="+")
    tax_total = models.BigIntegerField(default=0)
    rounding = models.BigIntegerField(default=0)
    total = models.BigIntegerField()
    tax_enabled = models.BooleanField()
    tax_rate_bp = models.PositiveIntegerField()
    tax_inclusive = models.BooleanField()
    rounding_unit = models.PositiveIntegerField()
    status = models.CharField(max_length=9, choices=Status.choices, default=Status.COMPLETED)
    voided_at = models.DateTimeField(null=True)
    voided_by = models.ForeignKey(USER, on_delete=models.PROTECT, null=True, related_name="+")
    void_approved_by = models.ForeignKey(USER, on_delete=models.PROTECT, null=True, related_name="+")
    void_reason = models.CharField(max_length=120, blank=True)
    voided_on_dashboard = models.BooleanField(default=False)  # tidak diketahui HP, jadi tetap dihitung di versi HP
    flags = models.CharField(max_length=120, blank=True)
    duration_s = models.PositiveIntegerField(null=True)  # item pertama masuk keranjang → tersimpan (PRD K-30)
    online = models.BooleanField(null=True)  # status koneksi HP saat transaksi dibuat (PRD K-30)

    FLAGS = {"total_mismatch": "Total tidak cocok", "duplicate_receipt_no": "No struk ganda",
             "clock_ahead": "Jam HP di depan server", "unknown_approver": "Penyetuju tidak dikenal",
             "member_unknown": "Member tidak ditemukan", "reward_unverified": "Reward tanpa potong stamp",
             "stock_failed": "Stok tidak ikut berubah"}

    class Meta:
        indexes = [models.Index(fields=["tenant", "business_date", "outlet"])]

    @property
    def flag_labels(self):
        return [self.FLAGS.get(f, f) for f in dict.fromkeys(self.flags.split(",")) if f]

    def add_flags(self, *flags):
        self.flags = ",".join(dict.fromkeys(filter(None, [*self.flags.split(","), *flags])))
        self.save(update_fields=["flags"])

    @property
    def voidable(self):
        """Void dari dashboard (PRD W-07). Selama shift masih berjalan di HP yang aktif, void dilakukan di HP."""
        return self.status == self.Status.COMPLETED and bool(self.shift.closed_at or self.device.revoked_at)


class SaleItem(TenantScoped):
    id = models.UUIDField(primary_key=True)
    sale = models.ForeignKey(Sale, on_delete=models.CASCADE, related_name="items")
    product_id = models.UUIDField()  # snapshot: sengaja tanpa FK
    name = models.CharField(max_length=80)
    category_name = models.CharField(max_length=60, blank=True)
    qty = models.PositiveIntegerField()
    unit_price = models.BigIntegerField()
    modifiers_total = models.BigIntegerField(default=0)
    discount = models.BigIntegerField(default=0)
    line_total = models.BigIntegerField()
    # HPP seluruh `qty`, disalin saat transaksi diterima dan tidak berubah lagi. NULL = belum diketahui. Hanya untuk owner
    cost = models.BigIntegerField(null=True)
    is_reward = models.BooleanField(default=False)
    earns_stamp = models.BooleanField(default=False)
    note = models.CharField(max_length=120, blank=True)


class SaleItemModifier(TenantScoped):
    id = models.UUIDField(primary_key=True, default=uuid.uuid7, editable=False)
    sale_item = models.ForeignKey(SaleItem, on_delete=models.CASCADE, related_name="modifiers")
    option_id = models.UUIDField()  # snapshot: sengaja tanpa FK
    group_name = models.CharField(max_length=40)
    name = models.CharField(max_length=40)
    price_delta = models.BigIntegerField()


class Payment(TenantScoped):
    class Method(models.TextChoices):
        CASH = "CASH", "Tunai"
        QRIS = "QRIS", "QRIS"
        TRANSFER = "TRANSFER", "Transfer"
        EWALLET = "EWALLET", "E-wallet"

    id = models.UUIDField(primary_key=True)
    sale = models.ForeignKey(Sale, on_delete=models.CASCADE, related_name="payments")
    method = models.CharField(max_length=8, choices=Method.choices)
    amount = models.BigIntegerField()
    tendered = models.BigIntegerField(null=True)
    change_amount = models.BigIntegerField(null=True)
    reference = models.CharField(max_length=60, blank=True)
