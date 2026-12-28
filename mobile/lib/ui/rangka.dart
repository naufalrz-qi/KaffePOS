import 'package:material_ui/material_ui.dart';

import '../app/app_state.dart';
import 'history_page.dart';
import 'lainnya_page.dart';
import 'pos_page.dart';

/// Kerangka app sesudah shift dibuka: tab Jualan, Riwayat, dan Lainnya.
class Rangka extends StatefulWidget {
  const Rangka(this.state, {super.key});

  final AppState state;

  @override
  State<Rangka> createState() => _RangkaState();
}

class _RangkaState extends State<Rangka> {
  var _tab = 0;

  void _pindah(int tab) {
    FocusManager.instance.primaryFocus?.unfocus(); // keyboard tidak ikut terbawa ke tab lain
    setState(() => _tab = tab);
  }

  @override
  Widget build(BuildContext context) {
    final state = widget.state;
    return PopScope(
      canPop: _tab == 0,
      onPopInvokedWithResult: (keluar, _) {
        if (!keluar) _pindah(0);
      },
      child: Scaffold(
        // Layar jualan tetap hidup, jadi kategori dan pencariannya tidak hilang. Dua tab lain hanya dibuat saat
        // dibuka, supaya riwayat tidak dibaca ulang dari database selama tidak terlihat.
        body: IndexedStack(index: _tab, sizing: StackFit.expand, children: [
          PosPage(state),
          _tab == 1 ? HistoryPage(state) : const SizedBox.shrink(),
          _tab == 2 ? LainnyaPage(state) : const SizedBox.shrink(),
        ]),
        bottomNavigationBar: NavigationBar(
          selectedIndex: _tab,
          onDestinationSelected: _pindah,
          destinations: [
            const NavigationDestination(icon: Icon(Icons.storefront_outlined), label: 'Jualan'),
            const NavigationDestination(icon: Icon(Icons.receipt_long), label: 'Riwayat'),
            NavigationDestination(
              icon: Badge(
                isLabelVisible: state.rejectedCount > 0,
                label: Text('${state.rejectedCount}'),
                child: const Icon(Icons.more_horiz),
              ),
              label: 'Lainnya',
            ),
          ],
        ),
      ),
    );
  }
}
