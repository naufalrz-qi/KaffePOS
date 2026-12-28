import 'package:flutter/services.dart';
import 'package:material_ui/material_ui.dart';

import '../app/app_state.dart';
import '../core/cart.dart';
import '../core/format.dart';
import '../data/snapshot.dart';
import 'modifier_sheet.dart';
import 'payment_page.dart';
import 'shift_pages.dart';
import 'sync_status.dart';
import 'theme.dart';
import 'widgets.dart';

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

  @override
  Widget build(BuildContext context) {
    final snap = state.snapshot!;
    final query = _search.toLowerCase();
    final products = [
      for (final p in snap.products)
        if ((_mencari || _category == null || p.categoryId == _category) && p.name.toLowerCase().contains(query)) p,
    ];
    final layar = Scaffold(
      appBar: _mencari
          ? _headerCari()
          : headerTab(context, state, snap.outlet.name, actions: [
              IconButton(tooltip: 'Cari menu', onPressed: () => _cari(true), icon: const Icon(Icons.search)),
            ]),
      body: Column(children: [
        // Header sedang dipakai kolom cari, jadi status sync turun ke sini (PRD K-27: selalu terlihat).
        _mencari ? Padding(padding: const EdgeInsets.fromLTRB(16, 4, 16, 8), child: BarisSync(state)) : PeringatanSync(state),
        if (!_mencari)
          SizedBox(
            height: 48,
            child: ListView(scrollDirection: Axis.horizontal, padding: const EdgeInsets.symmetric(horizontal: 4), children: [
              for (final (id, name) in [(null, 'Semua'), for (final c in snap.categories) (c.id, c.name)])
                _Kategori(name, aktif: _category == id, onTap: () => setState(() => _category = id)),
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
                    maxCrossAxisExtent: 200, // 2 kolom di semua HP tegak, juga yang lebarnya 412 dp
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
    // Tombol kembali menutup pencarian dulu, bukan keluar dari app. Di tab lain, pencarian yang tertinggal dibiarkan.
    return PopScope(
      canPop: !_mencari,
      onPopInvokedWithResult: (keluar, _) {
        if (!keluar && Visibility.of(context)) _cari(false);
      },
      child: layar,
    );
  }

  /// Kolom cari di tempat header. Mencari di semua kategori, jadi baris kategori disembunyikan.
  AppBar _headerCari() => AppBar(
        toolbarHeight: tinggiHeader,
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
      padding: const EdgeInsets.fromLTRB(12, 4, 12, 8),
      child: Material(
        color: Warna.aksen,
        borderRadius: BorderRadius.circular(16),
        clipBehavior: Clip.antiAlias,
        child: InkWell(
          onTap: () => _open(PaymentPage(state)),
          child: Container(
            constraints: const BoxConstraints(minHeight: 56),
            padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
            child: Row(children: [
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
                    child: Text('Bayar ${rp(total)}', style: huruf.titleLarge?.copyWith(color: on, fontWeight: FontWeight.w700)),
                  ),
                ),
              ),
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

/// Satu kategori: teks dengan garis bawah di yang aktif. Garisnya selalu ada tempatnya, jadi teks tidak bergeser.
class _Kategori extends StatelessWidget {
  const _Kategori(this.nama, {required this.aktif, required this.onTap});

  final String nama;
  final bool aktif;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) => Semantics(
        button: true,
        selected: aktif,
        child: InkWell(
          onTap: onTap,
          child: Container(
            height: 48,
            constraints: const BoxConstraints(minWidth: 48),
            padding: const EdgeInsets.symmetric(horizontal: 12),
            alignment: Alignment.center,
            decoration: BoxDecoration(border: Border(bottom: BorderSide(width: 3, color: aktif ? Warna.aksen : Colors.transparent))),
            child: Text(nama,
                style: Theme.of(context).textTheme.titleMedium?.copyWith(color: aktif ? Warna.aksen : Warna.teksRedup)),
          ),
        ),
      );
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
    final redup = huruf.bodyMedium?.copyWith(color: Warna.teksRedup);
    final teks = Padding(
      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, mainAxisAlignment: MainAxisAlignment.spaceBetween, children: [
        Padding(
          padding: const EdgeInsets.only(right: 26), // tempat lencana, supaya nama tidak turun baris saat diketuk
          // Dibatasi 1,1×: lebih besar dari itu, kata seperti "Cappuccino" terpenggal di ubin selebar setengah layar.
          child: MediaQuery.withClampedTextScaling(
            maxScaleFactor: 1.1,
            child: Text(product.name,
                maxLines: 2, overflow: TextOverflow.ellipsis, style: huruf.titleMedium?.copyWith(height: 1.25)),
          ),
        ),
        Padding(
          padding: EdgeInsets.only(right: opsional ? 28 : 0), // tempat ikon opsi
          child: LayoutBuilder(
            builder: (_, ruang) => FittedBox(
              fit: BoxFit.scaleDown,
              alignment: Alignment.centerLeft,
              child: ConstrainedBox(
                constraints: BoxConstraints(minWidth: ruang.maxWidth), // sisa menempel di kanan ubin
                child: Row(mainAxisAlignment: MainAxisAlignment.spaceBetween, spacing: 8, children: [
                  Text(ribuan(product.price), style: redup),
                  if (tersisa != null)
                    Text(
                      switch (tersisa) { > 0 => 'Sisa $tersisa', 0 => 'Habis', _ => 'Minus ${-tersisa}' },
                      style: redup?.copyWith(fontWeight: FontWeight.w600, color: tersisa > 0 ? null : Warna.diBahaya),
                    ),
                ]),
              ),
            ),
          ),
        ),
      ]),
    );
    return Card(
      shape: RoundedRectangleBorder(
        borderRadius: const BorderRadius.all(Radius.circular(12)),
        side: picked ? const BorderSide(color: Warna.aksen, width: 2) : BorderSide.none,
      ),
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
