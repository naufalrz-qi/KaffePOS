"""Halaman stok di dashboard. Hanya owner, karena menampilkan harga modal. Halaman yang juga dibuka manager memakai ReportAccess
sebelum StockPage: isinya terbatas di outlet manager itu, dan tanpa nilai rupiah."""
from django import forms
from django.contrib import messages
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.db.models import F, Max, Prefetch, Q, Sum
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse, reverse_lazy
from django.utils.functional import cached_property
from django.views.generic import FormView, ListView, TemplateView, View

from catalog.models import Product
from core.audit import form_changes, record
from core.models import AuditLog, User
from dashboard.forms import NumberField
from dashboard.views import OwnerRequired
from reports.filters import DateFilter, allowed_outlets
from reports.views import PeriodExcel, PeriodPage, ReportAccess

from . import excel, ledger, reports, warehouse
from .forms import CookForm, CountForm, MinimumForm, MoveForm, PaidForm, RecipeForm, WasteForm
from .models import Item, Recipe, RecipeLine, StockBook, StockDoc, StockEntry, stocked_menus

Kind = StockEntry.Kind
CANCEL_REFUSED = "Belum bisa dibatalkan, karena sisa stoknya menjadi terlalu besar untuk dihitung. Batalkan dulu catatan lain yang jumlah atau harganya salah."


PLACE_KINDS = [StockDoc.Kind.COUNT, StockDoc.Kind.WASTE]  # catatan di satu lokasi, yang juga dibuat manager


class StockPage(OwnerRequired):
    """Halaman di menu Stok. `tab` adalah tautan yang ditandai di stock/base.html."""
    tab = "bahan_list"
    tabs = [("botol_list", "Stok sekarang"), ("bahan_list", "Bahan"), ("pembelian_list", "Pembelian"), ("resep_list", "Resep"),
            ("racik_list", "Racik"), ("kirim_list", "Kirim"), ("hitung_list", "Hitung dan rusak"), ("stok_nilai", "Laporan")]
    manager_tabs = ["botol_list", "hitung_list"]

    @property
    def is_owner(self):
        return self.request.user.role == User.Role.OWNER

    @property
    def visible_tabs(self):
        return [(name, label) for name, label in self.tabs if self.is_owner or name in self.manager_tabs]


class ItemList(StockPage, ListView):
    template_name = "stock/bahan_list.html"

    def get_queryset(self):
        return Item.ingredients.order_by("-is_active", "name")


def few(names):
    """'A, B, C, dan 4 barang lain'."""
    return ", ".join(names[:3]) + (f", dan {len(names) - 3} barang lain" if len(names) > 3 else "")


def bottle_outlets(user):
    """Outlet aktif yang boleh dilihat `user`. Yang nonaktif tetap tampil selama botolnya masih ada, supaya bisa diretur."""
    return allowed_outlets(user).filter(Q(is_active=True) | Q(pk__in=Item.objects.exclude(qty=0).values("outlet"))).defer("qris_image")


class BottleList(ReportAccess, StockPage, TemplateView):
    template_name = "stock/botol_list.html"
    tab = "botol_list"

    def get_context_data(self, **kwargs):
        outlets, places = bottle_outlets(self.request.user), Q(outlet__in=allowed_outlets(self.request.user))
        if self.is_owner:
            places |= Q(outlet=None)
        items = {(i.product_id, i.outlet_id): i for i in Item.objects.exclude(product=None).filter(places)}
        rows = []
        for menu in stocked_menus(also=[i.product_id for i in items.values() if i.qty]):
            gudang, lokasi = items.get((menu.pk, None)), [items.get((menu.pk, o.pk)) for o in outlets]
            known = [i for i in [gudang, *lokasi] if i]
            rows.append({"menu": menu, "gudang": gudang, "lokasi": lokasi, "minus": any(i.qty < 0 for i in known),
                         "low": any(0 <= i.qty < i.min_qty for i in known)})
        low = Item.ingredients.filter(is_active=True, qty__lt=F("min_qty")).order_by("name")
        return super().get_context_data(outlets=outlets, rows=rows, low=low, minus=any(row["minus"] for row in rows), **kwargs)


class AtPlace:
    """Form untuk satu lokasi. Tanpa ID outlet di alamatnya berarti gudang, yang hanya untuk owner."""

    @cached_property
    def outlet(self):
        if "pk" in self.kwargs:
            return get_object_or_404(bottle_outlets(self.request.user), pk=self.kwargs["pk"])
        if not self.is_owner:
            raise PermissionDenied
        return None

    @property
    def place(self):
        return self.outlet.name if self.outlet else "Gudang"

    def get_form_kwargs(self):
        return super().get_form_kwargs() | {"outlet": self.outlet}


class MinimumEdit(AtPlace, StockPage, FormView):
    template_name = "stock/kirim_form.html"
    form_class = MinimumForm
    tab = "botol_list"
    success_url = reverse_lazy("botol_list")

    def get_context_data(self, **kwargs):
        return super().get_context_data(
            title=f"Stok minimum {self.place}", judul="Minimum (botol)", kosong="Belum ada menu yang pakai stok.",
            hint="Menu yang stoknya di bawah angka ini ditandai menipis. Kosongkan kalau tidak perlu ditandai.", **kwargs)

    def form_valid(self, form):
        changes = form.save()
        if changes:
            record(AuditLog.Action.UPDATE, self.outlet, f"Stok minimum {self.place}: {'; '.join(changes)}", actor=self.request.user)
        return super().form_valid(form)


class BottleOpen(StockPage, View):
    """Menuju stok satu menu di gudang. Barisnya dibuat kalau belum ada, supaya stok awalnya bisa diisi."""

    def get(self, request, pk):
        return redirect("bahan_stok", pk=Item.bottle(get_object_or_404(Product, pk=pk)).pk)


class OpeningForm(forms.Form):
    qty = NumberField(min_value=1, max_value=10**9)
    value = NumberField(label="Total harga (Rp)", min_value=1, max_value=10**11,
                        help_text="Harga untuk seluruh jumlah di atas, bukan per satuan.")

    def __init__(self, *args, item, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["qty"].label = f"Jumlah ({item.unit})"


def history(item):
    """Riwayat terbaru dulu. Penjualan diringkas per hari, supaya kiriman dan catatan lain tidak tenggelam."""
    # ponytail: 100 baris terakhir saja, tambah halaman kalau ada yang butuh lebih
    rows = [(e.pk, e) for e in item.entries.filter(sale=None).select_related("actor").order_by("-pk")[:100]]
    days = item.entries.exclude(sale=None).values("business_date").annotate(qty=Sum("qty"), value=Sum("value"), last=Max("pk"))
    rows += [(day["last"], day) for day in days.order_by("-last")[:100]]
    return [row for _, row in sorted(rows, key=lambda r: r[0], reverse=True)[:100]]


class ItemStock(StockPage, TemplateView):
    template_name = "stock/bahan_stok.html"

    def get_context_data(self, pk, **kwargs):
        item = get_object_or_404(Item.objects.select_related("product", "outlet").defer("product__photo", "outlet__qris_image"), pk=pk)
        self.tab = "botol_list" if item.product else "bahan_list"
        return super().get_context_data(**{"item": item, "entries": history(item), "can_open": ledger.can_open(item),
                                           "opening": ledger.live_opening(item), "form": OpeningForm(item=item)} | kwargs)

    def post(self, request, pk):
        item = ledger.lock(get_object_or_404(Item, pk=pk).pk)
        if "opening" in request.POST:
            form = OpeningForm(request.POST, item=item)
            if not ledger.can_open(item):
                messages.error(request, "Stok awal sudah diisi. Batalkan dulu kalau angkanya salah." if ledger.live_opening(item) else
                               "Stok awal tidak bisa diisi, karena barang ini sudah punya riwayat stok.")
            elif not form.is_valid():
                return self.render_to_response(self.get_context_data(pk=pk, form=form))
            else:
                try:
                    ledger.receive(item.pk, Kind.OPENING, form.cleaned_data["qty"], form.cleaned_data["value"], actor=request.user)
                except ValidationError as error:
                    form.add_error(None, error)
                    return self.render_to_response(self.get_context_data(pk=pk, form=form))
        elif "cancel" in request.POST:
            opening = ledger.live_opening(item)
            if opening and not opening.doc_id:  # yang dari hitung stok dibatalkan di catatannya
                try:
                    ledger.cancel(opening, actor=request.user)
                except ValidationError:
                    messages.error(request, CANCEL_REFUSED)
        return redirect("bahan_stok", pk=pk)


class RecipeList(StockPage, ListView):
    template_name = "stock/resep_list.html"
    tab = "resep_list"

    def get_queryset(self):
        return stocked_menus().select_related("recipe").prefetch_related(Prefetch("recipe__lines", RecipeLine.objects.select_related("item")))

    @staticmethod
    def figures(menu):
        """(resep, HPP, selisih, persen selisih). None kalau belum bisa dihitung."""
        recipe = getattr(menu, "recipe", None)
        if recipe is None or recipe.unit_cost is None:
            return recipe, None, None, None
        margin = menu.price - round(recipe.unit_cost)
        return recipe, round(recipe.unit_cost), margin, round(100 * margin / menu.price) if menu.price else 0

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["rows"] = [(menu, *self.figures(menu)) for menu in context["object_list"]]
        return context


class RecipeEdit(StockPage, FormView):
    template_name = "stock/resep_form.html"
    form_class = RecipeForm
    tab = "resep_list"
    success_url = reverse_lazy("resep_list")

    @cached_property
    def product(self):
        return get_object_or_404(Product.objects.defer("photo"), pk=self.kwargs["pk"])

    @cached_property
    def recipe(self):
        return Recipe.objects.filter(product=self.product).first()

    def get_form_kwargs(self):
        return super().get_form_kwargs() | {"recipe": self.recipe}

    def get_context_data(self, **kwargs):
        return super().get_context_data(product=self.product, recipe=self.recipe, **kwargs)

    def post(self, request, *args, **kwargs):
        StockBook.lock()  # dua penyimpanan resep yang sama bergantian, bukan saling menimpa separuh
        if "delete" not in request.POST:
            return super().post(request, *args, **kwargs)
        if self.recipe:
            record(AuditLog.Action.UPDATE, self.product, f"Resep {self.product}: dihapus", actor=request.user)
            self.recipe.delete()
        return redirect(self.success_url)

    def form_valid(self, form):
        if form.is_stale:  # menyimpannya akan membuang perubahan itu tanpa pesan
            messages.error(self.request, "Resep ini sudah berubah sejak halamannya dibuka, jadi isian tadi belum disimpan. "
                                         "Yang tampil sekarang isi terbarunya. Ubah lagi, lalu simpan.")
            return redirect("resep", pk=self.product.pk)
        recipe = self.recipe or Recipe(product=self.product)
        recipe.yield_qty = form.cleaned_data["yield_qty"]
        recipe.save()
        recipe.lines.all().delete()
        for item, values in form.filled:
            RecipeLine.objects.create(recipe=recipe, item=item, qty=values["qty"])
        record(AuditLog.Action.UPDATE, self.product, f"Resep {self.product}: {form.summary()}", actor=self.request.user)
        return super().form_valid(form)


def docs(user):
    """Catatan gudang yang boleh dilihat `user`. Manager hanya melihat hitung stok dan barang rusak di outletnya, karena catatan lain berisi harga modal.
    `masuk` dan `nilai` = jumlah dan nilai barang yang masuk di catatan itu, `moves` = entrinya tanpa yang ditulis hitungan sendiri."""
    incoming = Q(entries__kind=F("kind"), entries__qty__gt=0)
    moves = StockEntry.objects.exclude(kind__in=ledger.DERIVED).select_related("item__product", "item__outlet").defer(
        "item__product__photo", "item__outlet__qris_image").order_by("pk")
    found = StockDoc.objects.select_related("actor", "product", "outlet").defer("product__photo", "outlet__qris_image").annotate(
        masuk=Sum("entries__qty", filter=incoming), nilai=Sum("entries__value", filter=incoming)).prefetch_related(
        Prefetch("entries", moves, to_attr="moves"))
    if user.role != User.Role.OWNER:
        found = found.filter(kind__in=PLACE_KINDS, outlet__in=allowed_outlets(user))
    return found


class DocList(StockPage, ListView):
    kinds = ()

    def get_queryset(self):
        # ponytail: 100 catatan terakhir saja, tambah halaman kalau ada yang butuh lebih
        return docs(self.request.user).filter(kind__in=self.kinds).order_by("-business_date", "-at")[:100]


def warn_recounted(request, names):
    if names:
        messages.warning(request, f"{few(names)} sudah dihitung sesudah tanggal catatan ini, jadi stoknya sekarang bisa salah. Hitung ulang supaya benar.")


class DocCreate(StockPage, FormView):
    def post(self, request, *args, **kwargs):
        StockBook.lock()  # sebelum isian diperiksa, supaya yang diperiksa masih benar saat ditulis
        try:
            saved = StockDoc.objects.filter(pk=request.POST.get("id")).first()
        except ValidationError:  # bukan UUID, ditolak form
            saved = None
        if saved is None:
            return super().post(request, *args, **kwargs)
        # Sebelum isian diperiksa: retur yang menghabiskan stok membuat isian yang sama tidak sah lagi
        messages.info(request, "Catatan ini sudah tersimpan sebelumnya. Kalau isinya salah, batalkan lalu catat ulang.")
        return redirect("catatan", pk=saved.pk)

    def form_valid(self, form):
        try:
            with transaction.atomic():
                form.save(self.request.user)
        except ValidationError as error:
            form.add_error(None, error)
        else:
            warn_recounted(self.request, warehouse.recounted(StockDoc.objects.get(pk=form.cleaned_data["id"])))
            return redirect("catatan", pk=form.cleaned_data["id"])
        return self.form_invalid(form)


class DocDetail(ReportAccess, StockPage, TemplateView):
    template_name = "stock/catatan.html"
    TABS = {StockDoc.Kind.PURCHASE: "pembelian_list", StockDoc.Kind.COOK: "racik_list",
            StockDoc.Kind.SEND: "kirim_list", StockDoc.Kind.RETURN: "kirim_list", StockDoc.Kind.COUNT: "hitung_list",
            StockDoc.Kind.WASTE: "hitung_list"}

    def get_context_data(self, pk, **kwargs):
        doc = get_object_or_404(docs(self.request.user), pk=pk)
        self.tab = self.TABS[doc.kind]
        lines = warehouse.item_lines(doc) if doc.kind in PLACE_KINDS else None
        return super().get_context_data(**{"doc": doc, "entries": doc.moves, "lines": lines, "form": PaidForm(doc=doc)} | kwargs)

    def post(self, request, pk):
        StockBook.lock()  # sebelum catatannya dibaca, supaya yang baru saja dibatalkan orang lain tidak ikut terbayar
        doc = get_object_or_404(docs(request.user), pk=pk)
        if "cancel" in request.POST:
            names = [] if doc.cancelled_at else warehouse.recounted(doc)
            if names and doc.kind == StockDoc.Kind.COUNT:  # hitungan yang lebih baru sudah menggantikannya
                messages.error(request, f"{few(names)} sudah dihitung lagi sesudahnya, jadi hitungan ini tidak bisa dibatalkan. "
                                        "Kalau stoknya sekarang salah, hitung ulang.")
                return redirect("catatan", pk=pk)
            try:
                warehouse.cancel(doc, request.user)
            except ValidationError:
                messages.error(request, CANCEL_REFUSED)
            else:
                warn_recounted(request, names)
        elif "pay" in request.POST and doc.kind == StockDoc.Kind.PURCHASE and not doc.cancelled_at:
            form = PaidForm(request.POST, doc=doc)
            if not form.is_valid():
                return self.render_to_response(self.get_context_data(pk=pk, form=form))
            if form.has_changed():
                StockDoc.objects.filter(pk=pk).update(paid_on=form.cleaned_data["paid_on"])
                record(AuditLog.Action.UPDATE, doc, f"Pembelian {doc.business_date:%d/%m/%Y} {doc.supplier}".strip() + f" — {form_changes(form)}",
                       actor=request.user)
        return redirect("catatan", pk=pk)


def recipes():
    """Resep menu yang bisa diracik, bahannya urut nama."""
    lines = Prefetch("lines", RecipeLine.objects.select_related("item").order_by("item__name"))
    return Recipe.objects.filter(product__in=stocked_menus()).select_related("product").defer("product__photo").order_by(
        "product__name").prefetch_related(lines)


class CookList(DocList):
    template_name = "stock/racik_list.html"
    kinds = [StockDoc.Kind.COOK]
    tab = "racik_list"

    def get_context_data(self, **kwargs):
        return super().get_context_data(recipes=recipes(), **kwargs)


class CookCreate(DocCreate):
    template_name = "stock/racik_form.html"
    form_class = CookForm
    tab = "racik_list"

    @cached_property
    def recipe(self):
        return get_object_or_404(recipes(), product=self.kwargs["pk"])

    def get_form_kwargs(self):
        return super().get_form_kwargs() | {"recipe": self.recipe}

    def get_context_data(self, **kwargs):
        return super().get_context_data(recipe=self.recipe, **kwargs)


class MoveList(DocList):
    template_name = "stock/kirim_list.html"
    kinds = [StockDoc.Kind.SEND, StockDoc.Kind.RETURN]
    tab = "kirim_list"

    def get_context_data(self, **kwargs):
        return super().get_context_data(outlets=bottle_outlets(self.request.user), **kwargs)


class MoveCreate(DocCreate):
    template_name = "stock/kirim_form.html"
    form_class = MoveForm
    tab = "kirim_list"
    kind = StockDoc.Kind.SEND

    @cached_property
    def outlet(self):
        outlets = bottle_outlets(self.request.user)
        return get_object_or_404(outlets.filter(is_active=True) if self.kind == StockDoc.Kind.SEND else outlets, pk=self.kwargs["pk"])

    def get_form_kwargs(self):
        return super().get_form_kwargs() | {"kind": self.kind, "outlet": self.outlet}

    def get_context_data(self, **kwargs):
        title = f"Kirim ke {self.outlet.name}" if self.kind == StockDoc.Kind.SEND else f"Retur dari {self.outlet.name}"
        return super().get_context_data(title=title, **kwargs)


class CountList(ReportAccess, DocList):
    template_name = "stock/hitung_list.html"
    kinds = PLACE_KINDS
    tab = "hitung_list"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(outlets=bottle_outlets(self.request.user), **kwargs)
        context["rows"] = [(doc, warehouse.item_lines(doc)) for doc in context["object_list"]]
        return context


class CountCreate(ReportAccess, AtPlace, DocCreate):
    template_name = "stock/kirim_form.html"
    form_class = CountForm
    tab = "hitung_list"

    def get_context_data(self, **kwargs):
        return super().get_context_data(
            title=f"Hitung stok {self.place}", judul="Hasil hitung", kosong="Belum ada barang yang bisa dihitung.",
            hint="Hitung saat tidak ada yang jualan. Isi 0 kalau habis, dan kosongkan yang tidak dihitung.", **kwargs)


class WasteCreate(ReportAccess, AtPlace, DocCreate):
    template_name = "stock/kirim_form.html"
    form_class = WasteForm
    tab = "hitung_list"

    def get_context_data(self, **kwargs):
        return super().get_context_data(title=f"Barang rusak {self.place}", kosong="Belum ada barang di sini.", **kwargs)


class StockReport(StockPage, PeriodPage):
    """Halaman di tab Laporan. `page` adalah tautan yang ditandai di stock/_laporan.html."""
    tab, excel = "stok_nilai", reverse_lazy("stok_excel")
    pages = [("stok_nilai", "Nilai stok"), ("stok_beli", "Pembelian"), ("stok_racik", "Racik"), ("stok_rusak", "Rusak dan selisih")]


class ValueReport(StockReport):
    template_name = "stock/laporan_nilai.html"
    page = "stok_nilai"

    def figures(self, form, dari, sampai, outlet):
        return {"n": reports.worth(form.chosen, dari, sampai, general=not outlet), "sampai": sampai}


class ItemByID:
    @cached_property
    def item(self):
        return get_object_or_404(Item.objects.select_related("product", "outlet").defer("product__photo", "outlet__qris_image"), pk=self.kwargs["pk"])


class ItemCard(ItemByID, StockPage, PeriodPage):
    template_name = "stock/kartu.html"
    filter_class = DateFilter

    @property
    def excel(self):
        return reverse("kartu_excel", args=[self.item.pk])

    @property
    def tab(self):
        return "botol_list" if self.item.product else "bahan_list"

    def figures(self, form, dari, sampai):
        return {"card": reports.card(self.item, dari, sampai)}


class ItemCardExcel(ItemByID, OwnerRequired, PeriodExcel):
    filter_class = DateFilter
    file_name = "kartu-stok"

    def content(self, form, dari, sampai):
        return excel.card(self.item, dari, sampai)


class StockExcel(OwnerRequired, PeriodExcel):
    file_name = "stok"

    def content(self, form, **choices):
        return excel.content(form, **choices)


class PurchaseReport(StockReport):
    template_name = "stock/laporan_beli.html"
    page = "stok_beli"
    filter_class = DateFilter

    def figures(self, form, dari, sampai):
        return {"b": reports.purchases(dari, sampai)}


class CookReport(StockReport):
    template_name = "stock/laporan_racik.html"
    page = "stok_racik"
    filter_class = DateFilter

    def figures(self, form, dari, sampai):
        return {"menus": reports.cooking(dari, sampai)}


class DamageReport(StockReport):
    template_name = "stock/laporan_rusak.html"
    page = "stok_rusak"

    def figures(self, form, dari, sampai, outlet):
        return {"d": reports.damage(form.chosen, dari, sampai, general=not outlet)}
