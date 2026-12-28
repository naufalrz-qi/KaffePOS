import 'package:flutter/services.dart';
import 'package:material_ui/material_ui.dart';

import '../app/app_state.dart';
import '../core/cart.dart';
import '../core/format.dart';
import '../data/snapshot.dart';
import 'bottles.dart';
import 'cart_page.dart';
import 'history_page.dart';
import 'member_page.dart';
import 'modifier_sheet.dart';
import 'printer_page.dart';
import 'shift_pages.dart';
import 'sync_status.dart';
import 'theme.dart';
import 'widgets.dart';

const _tinggiHeader = 64.0;

/// Layar jualan (PRD K-06): kategori, pencarian, grid menu bertombol besar, dan bar keranjang.
class PosPage extends StatefulWidget {
  const PosPage(this.state, {super.key});

  final AppState state;

  @override
  State<PosPage> createState() => _PosPageState();
}

class _PosPageState extends State<PosPage> {
  String? _category;
  var _search = '';
  var _mencari = false;

  AppState get state => widget.state;

  void _cari(bool buka) => setState(() {
        _mencari = buka;
        _search = '';
      });

  void _open(Widget page) => Navigator.of(context).push(MaterialPageRoute<void>(builder: (_) => page));

  /// Produk tanpa grup wajib masuk keranjang dengan 1 ketukan; tombol opsi atau tekan lama untuk memilih opsi.
  Future<void> _add(Product product, {bool chooseOptions = false}) async {
    if (state.mustCloseShift) return setState(() {}); // batas 24 jam terlewati saat menu masih tampil
    final groups = state.snapshot!.groupsOf(product);
    if (!chooseOptions && !groups.any((g) => g.required)) {
      state.cart.add(product, const []);
      HapticFeedback.selectionClick();
      return;
    }
    final line = await showModalBottomSheet<CartLine>(
      context: context,
      isScrollControlled: true,
      useSafeArea: true, // pilihan yang panjang tidak naik ke balik status bar
      builder: (_) => ModifierSheet(product: product, groups: groups),
    );
    if (line == null) return;
    state.cart.add(line.product, line.options, qty: line.qty, note: line.note);
    HapticFeedback.selectionClick();
  }

  List<(IconData, String, VoidCallback)> _menuItems() => [
        (Icons.receipt_long, 'Riwayat transaksi', () => _open(HistoryPage(state))),
        if (state.stampRule != null) (Icons.loyalty_outlined, 'Member', () => _open(MemberPage(state))),
        (Icons.swap_vert, 'Kas masuk / keluar', () => askCashMove(context, state)),
        if (state.stockedProducts.isNotEmpty) (Icons.delete_outline, 'Barang rusak', () => _open(WastePage(state))),
        (Icons.lock_clock, 'Tutup shift', () => _open(CloseShiftPage(state))),
        (Icons.print_outlined, 'Printer', () => _open(PrinterPage(state))),
        (Icons.sync_problem, 'Masalah sync', () => _open(SyncProblemsPage(state))),
        (Icons.switch_account, 'Ganti staf', state.logout),
      ];

  @override
  Widget build(BuildContext context) {
    final snap = state.snapshot!;
    final query = _search.toLowerCase();
    final products = [
      for (final p in snap.products)
        if ((_mencari || _category == null || p.categoryId == _category) && p.name.toLowerCase().contains(query)) p,
    ];
    final layar = Scaffold(
      appBar: _mencari ? _headerCari() : _header(),
      body: Column(children: [
        // Header sedang dipakai kolom cari, jadi status sync turun ke sini (PRD K-27: selalu terlihat).
        _mencari ? Padding(padding: const EdgeInsets.fromLTRB(16, 4, 16, 8), child: BarisSync(state)) : PeringatanSync(state),
        if (!_mencari)
          SizedBox(
            height: 52,
            child: ListView(scrollDirection: Axis.horizontal, padding: const EdgeInsets.symmetric(horizontal: 8), children: [
              for (final (id, name) in [(null, 'Semua'), for (final c in snap.categories) (c.id, c.name)])
                Padding(
                  padding: const EdgeInsets.all(4),
                  child: ChoiceChip(
                    label: Text(name),
                    selected: _category == id,
                    onSelected: (_) => setState(() => _category = id),
                    showCheckmark: false, // centang mengubah lebar, jadi kategori lain bergeser
                    side: BorderSide.none,
                    shape: const StadiumBorder(),
                  ),
                ),
            ]),
          ),
        Expanded(
          child: ListenableBuilder(
            listenable: state.cart,
            builder: (context, _) {
              if (state.mustCloseShift) return _closeShiftNotice();
              if (products.isEmpty) return const Center(child: Text('Menu tidak ditemukan'));
              final inCart = <String, int>{};
              for (final l in state.cart.lines) {
                inCart[l.product.id] = (inCart[l.product.id] ?? 0) + l.qty;
              }
              final adaFoto = products.any((p) => state.photos[p.photo] != null);
              return GerakMasuk(
                key: ValueKey(_category), // ganti kategori: grid memudar masuk dan mulai dari atas lagi
                durasi: Durations.short3,
                pudar: 0.2,
                child: GridView(
                  padding: const EdgeInsets.fromLTRB(12, 4, 12, 4),
                  gridDelegate: SliverGridDelegateWithMaxCrossAxisExtent(
                    maxCrossAxisExtent: 180,
                    mainAxisSpacing: 8,
                    crossAxisSpacing: 8,
                    mainAxisExtent: _ProductTile.tinggiTeks(context) + (adaFoto ? 72 : 0),
                  ),
                  children: [
                    for (final p in products)
                      _ProductTile(p,
                          photo: state.photos[p.photo],
                          qty: inCart[p.id] ?? 0,
                          sisa: state.stock[p.id],
                          opsional: snap.groupsOf(p).isNotEmpty && !snap.groupsOf(p).any((g) => g.required),
                          onTap: () => _add(p),
                          onOpsi: () => _add(p, chooseOptions: true)),
                  ],
                ),
              );
            },
          ),
        ),
        ListenableBuilder(listenable: state.cart, builder: (context, _) => _cartBar(context)),
      ]),
    );
    // Tombol kembali menutup pencarian dulu, bukan keluar dari app.
    return PopScope(
      canPop: !_mencari,
      onPopInvokedWithResult: (keluar, _) {
        if (!keluar) _cari(false);
      },
      child: layar,
    );
  }

  /// Dua baris: nama staf dan status sync. Ketuk untuk sync sekarang (PRD K-26).
  AppBar _header() => AppBar(
        toolbarHeight: _tinggiHeader,
        titleSpacing: 0,
        title: InkWell(
          onTap: state.syncNow,
          child: Container(
            height: _tinggiHeader,
            padding: const EdgeInsets.only(left: 16),
            child: Column(mainAxisAlignment: MainAxisAlignment.center, crossAxisAlignment: CrossAxisAlignment.start, children: [
              Text(state.staff!.name, overflow: TextOverflow.ellipsis, style: Theme.of(context).textTheme.titleMedium),
              BarisSync(state),
            ]),
          ),
        ),
        actions: [
          IconButton(tooltip: 'Cari menu', onPressed: () => _cari(true), icon: const Icon(Icons.search)),
          PopupMenuButton<VoidCallback>(
            onSelected: (action) => action(),
            itemBuilder: (_) => [
              for (final (icon, label, action) in _menuItems())
                PopupMenuItem(
                  value: action,
                  child: Row(children: [Icon(icon, color: Warna.teksRedup), const SizedBox(width: 12), Text(label)]),
                ),
            ],
          ),
        ],
      );

  /// Kolom cari di tempat header. Mencari di semua kategori, jadi baris kategori disembunyikan.
  AppBar _headerCari() => AppBar(
        toolbarHeight: _tinggiHeader,
        titleSpacing: 12,
        title: TextField(
          autofocus: true,
          decoration: const InputDecoration(hintText: 'Cari menu', isDense: true),
          onChanged: (v) => setState(() => _search = v),
        ),
        actions: [IconButton(tooltip: 'Tutup pencarian', onPressed: () => _cari(false), icon: const Icon(Icons.close))],
      );

  Widget _closeShiftNotice() => Center(
        child: SingleChildScrollView(
          child: Column(children: [
            const EmptyState(Icons.lock_clock, 'Shift ini sudah terbuka lebih dari 24 jam.\nTutup dulu sebelum transaksi baru.'),
            FilledButton(onPressed: () => _open(CloseShiftPage(state)), child: const Text('Tutup shift')),
          ]),
        ),
      );

  Widget _cartBar(BuildContext context) {
    final cart = state.cart;
    if (cart.isEmpty) return const SizedBox.shrink();
    final huruf = Theme.of(context).textTheme;
    final total = cart.totals(state.snapshot!.outlet).total;
    const on = Warna.permukaan;
    final bar = Padding(
      padding: const EdgeInsets.fromLTRB(12, 8, 12, 12),
      child: Material(
        color: Warna.aksen,
        borderRadius: BorderRadius.circular(16),
        clipBehavior: Clip.antiAlias,
        child: InkWell(
          onTap: () => _open(CartPage(state)),
          child: Container(
            constraints: const BoxConstraints(minHeight: 60),
            padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
            child: Row(children: [
              const Icon(Icons.shopping_bag_outlined, color: on),
              const SizedBox(width: 8),
              Text('${cart.itemCount} item', style: huruf.bodyLarge?.copyWith(color: on)),
              if (cart.member != null) ...[const SizedBox(width: 8), const Icon(Icons.loyalty, color: on, semanticLabel: 'Ada member')],
              const SizedBox(width: 8),
              Expanded(
                child: FittedBox(
                  fit: BoxFit.scaleDown,
                  alignment: Alignment.centerRight,
                  child: GerakMasuk(
                    key: ValueKey(total),
                    durasi: Durations.short3,
                    pudar: 0.2,
                    child: Text(rp(total), style: huruf.titleLarge?.copyWith(color: on, fontWeight: FontWeight.w700)),
                  ),
                ),
              ),
              const Icon(Icons.chevron_right, color: on),
            ]),
          ),
        ),
      ),
    );
    // Naik dari bawah sekali saat keranjang mulai terisi.
    return TweenAnimationBuilder<double>(
      tween: Tween(begin: 0, end: 1),
      duration: durasiGerak(context, Durations.short4),
      curve: Easing.emphasizedDecelerate,
      builder: (_, t, child) => ClipRect(child: Align(alignment: Alignment.topCenter, heightFactor: t, child: child)),
      child: bar,
    );
  }
}

/// Tile menu. Lencana jumlah menandai produk yang sudah di keranjang, jadi kasir langsung tahu ketukannya tercatat.
class _ProductTile extends StatelessWidget {
  const _ProductTile(this.product,
      {this.photo, required this.qty, this.sisa, required this.opsional, required this.onTap, required this.onOpsi});

  final Product product;
  final Uint8List? photo;
  final int qty;
  final int? sisa; // botol di outlet sebelum isi keranjang ini terjual; null = menu ini tidak dihitung stoknya
  final bool opsional; // punya opsi yang tidak wajib: beri tombol, karena ketukan biasa langsung masuk keranjang
  final VoidCallback onTap, onOpsi;

  /// Tinggi bagian teks: dua baris nama dan satu baris harga. Ikut membesar kalau huruf HP diperbesar.
  static double tinggiTeks(BuildContext context) => 28 + 68 * MediaQuery.textScalerOf(context).scale(14) / 14;

  @override
  Widget build(BuildContext context) {
    final picked = qty > 0;
    final huruf = Theme.of(context).textTheme;
    final tersisa = sisa == null ? null : sisa! - qty; // habis atau minus tetap bisa dijual, hanya ditandai merah
    final teks = Padding(
      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, mainAxisAlignment: MainAxisAlignment.spaceBetween, children: [
        Padding(
          padding: const EdgeInsets.only(right: 26), // tempat lencana, supaya nama tidak turun baris saat diketuk
          child: Text(product.name,
              maxLines: 2, overflow: TextOverflow.ellipsis, style: huruf.titleMedium?.copyWith(height: 1.25)),
        ),
        Padding(
          padding: EdgeInsets.only(right: opsional ? 22 : 0), // tempat ikon opsi
          child: FittedBox(
            fit: BoxFit.scaleDown,
            child: Text.rich(
              TextSpan(text: rp(product.price), children: [
                if (tersisa != null)
                  TextSpan(
                    text: '   Sisa $tersisa',
                    style: TextStyle(fontWeight: FontWeight.w600, color: tersisa > 0 ? null : Warna.diBahaya),
                  ),
              ]),
              style: huruf.bodyMedium?.copyWith(color: picked ? Warna.diAksenLembut : Warna.teksRedup),
            ),
          ),
        ),
      ]),
    );
    return Card(
      color: picked ? Warna.aksenLembut : Warna.permukaan,
      clipBehavior: Clip.antiAlias,
      child: InkWell(
        onTap: onTap,
        onLongPress: onOpsi,
        child: Stack(children: [
          Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
            if (photo != null) ...[
              Expanded(child: Image.memory(photo!, fit: BoxFit.cover, cacheWidth: 480, excludeFromSemantics: true)),
              SizedBox(height: tinggiTeks(context), child: teks),
            ] else
              Expanded(child: teks),
          ]),
          if (picked)
            Positioned(
              top: 8,
              right: 8,
              child: GerakMasuk(
                key: ValueKey(qty),
                durasi: Durations.short3,
                skala: 1.3,
                child: Badge(
                  label: Text('$qty'),
                  backgroundColor: Warna.aksen,
                  textColor: Warna.permukaan,
                  largeSize: 24,
                  padding: const EdgeInsets.symmetric(horizontal: 8),
                  textStyle: huruf.titleSmall,
                ),
              ),
            ),
          if (opsional)
            Positioned(
              right: 0,
              bottom: 0,
              child: IconButton(tooltip: 'Pilih opsi ${product.name}', onPressed: onOpsi, icon: const Icon(Icons.tune, size: 20)),
            ),
        ]),
      ),
    );
  }
}
