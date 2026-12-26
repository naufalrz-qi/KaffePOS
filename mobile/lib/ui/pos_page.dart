import 'dart:typed_data';

import 'package:material_ui/material_ui.dart';

import '../app/app_state.dart';
import '../core/cart.dart';
import '../core/format.dart';
import '../data/snapshot.dart';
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

  /// Produk tanpa grup wajib masuk keranjang dengan 1 ketukan; tekan lama untuk memilih opsi.
  Future<void> _add(Product product, {bool chooseOptions = false}) async {
    if (state.mustCloseShift) return setState(() {}); // batas 24 jam terlewati saat menu masih tampil
    final groups = state.snapshot!.groupsOf(product);
    if (!chooseOptions && !groups.any((g) => g.required)) {
      state.cart.add(product, const []);
      return;
    }
    final line = await showModalBottomSheet<CartLine>(
      context: context,
      isScrollControlled: true,
      builder: (_) => ModifierSheet(product: product, groups: groups),
    );
    if (line != null) state.cart.add(line.product, line.options, qty: line.qty, note: line.note);
  }

  List<(IconData, String, VoidCallback)> _menuItems() => [
        (Icons.receipt_long, 'Riwayat transaksi', () => _open(HistoryPage(state))),
        if (state.stampRule != null) (Icons.loyalty_outlined, 'Member', () => _open(MemberPage(state))),
        (Icons.swap_vert, 'Kas masuk / keluar', () => askCashMove(context, state)),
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
                  child: ChoiceChip(label: Text(name), selected: _category == id, onSelected: (_) => setState(() => _category = id)),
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
              return GridView.extent(
                maxCrossAxisExtent: 180,
                padding: const EdgeInsets.all(12),
                mainAxisSpacing: 10,
                crossAxisSpacing: 10,
                childAspectRatio: 1.3,
                children: [
                  for (final p in products)
                    _ProductTile(p,
                        photo: state.photos[p.photo],
                        qty: inCart[p.id] ?? 0,
                        onTap: () => _add(p),
                        onLongPress: () => _add(p, chooseOptions: true)),
                ],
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
    final scheme = Theme.of(context).colorScheme;
    final on = scheme.onPrimary;
    return Material(
      color: scheme.primary,
      child: SafeArea(
        top: false,
        child: InkWell(
          onTap: () => _open(CartPage(state)),
          child: Padding(
            padding: const EdgeInsets.all(16),
            child: Row(children: [
              Icon(Icons.shopping_bag_outlined, color: on),
              const SizedBox(width: 8),
              Text('${cart.itemCount} item', style: TextStyle(fontSize: 18, color: on)),
              if (cart.member != null) ...[const SizedBox(width: 8), Icon(Icons.loyalty, color: on, semanticLabel: 'Ada member')],
              const Spacer(),
              Text(rp(cart.totals(state.snapshot!.outlet).total),
                  style: TextStyle(fontSize: 22, fontWeight: FontWeight.bold, color: on)),
              Icon(Icons.chevron_right, color: on),
            ]),
          ),
        ),
      ),
    );
  }
}

/// Tile menu. Lencana jumlah menandai produk yang sudah di keranjang, jadi kasir langsung tahu ketukannya tercatat.
class _ProductTile extends StatelessWidget {
  const _ProductTile(this.product, {this.photo, required this.qty, required this.onTap, required this.onLongPress});

  final Product product;
  final Uint8List? photo;
  final int qty;
  final VoidCallback onTap, onLongPress;

  @override
  Widget build(BuildContext context) {
    final picked = qty > 0;
    return Card(
      color: picked ? Warna.aksenLembut : Warna.permukaan,
      clipBehavior: Clip.antiAlias,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(16),
        side: BorderSide(color: picked ? Warna.aksen : Warna.garis, width: picked ? 2 : 1),
      ),
      child: InkWell(
        onTap: onTap,
        onLongPress: onLongPress,
        child: Stack(children: [
          Column(mainAxisAlignment: MainAxisAlignment.center, crossAxisAlignment: CrossAxisAlignment.stretch, children: [
            if (photo != null)
              Expanded(child: Image.memory(photo!, fit: BoxFit.cover, cacheWidth: 480, excludeFromSemantics: true)),
            Padding(
              padding: EdgeInsets.all(photo == null ? 8 : 4),
              child: Column(children: [
                Text(product.name,
                    textAlign: TextAlign.center,
                    maxLines: 2,
                    overflow: TextOverflow.ellipsis,
                    style: const TextStyle(fontSize: 16, fontWeight: FontWeight.bold)),
                if (photo == null) const SizedBox(height: 4),
                Text(rp(product.price), style: TextStyle(color: picked ? Warna.diAksenLembut : Warna.teksRedup, fontWeight: FontWeight.w600)),
              ]),
            ),
          ]),
          if (picked)
            Positioned(
              top: 6,
              right: 6,
              child: Badge(
                label: Text('$qty'),
                backgroundColor: Warna.aksen,
                textColor: Colors.white,
                largeSize: 22,
                textStyle: const TextStyle(fontSize: 13, fontWeight: FontWeight.bold),
              ),
            ),
        ]),
      ),
    );
  }
}
