import 'package:flutter_test/flutter_test.dart';
import 'package:kasir/ui/theme.dart';
import 'package:kasir/ui/widgets.dart';
import 'package:material_ui/material_ui.dart';

void main() {
  testWidgets('dialog PIN mengembalikan 6 digit yang diketuk (dengan hapus)', (tester) async {
    String? result;
    await tester.pumpWidget(MaterialApp(
      home: Builder(
        builder: (context) =>
            TextButton(onPressed: () async => result = await askPin(context, 'PIN Andi'), child: const Text('buka')),
      ),
    ));
    await tester.tap(find.text('buka'));
    await tester.pumpAndSettle();
    for (final digit in ['1', '2', '3', '4', '5']) {
      await tester.tap(find.widgetWithText(FilledButton, digit));
      await tester.pump();
    }
    await tester.tap(find.byIcon(Icons.backspace_outlined));
    await tester.pump();
    for (final digit in ['9', '0']) {
      await tester.tap(find.widgetWithText(FilledButton, digit));
      await tester.pump();
    }
    await tester.pumpAndSettle();
    expect(result, '123490');
    expect(find.text('PIN Andi'), findsNothing);
  });

  testWidgets('lembar PIN hanya batal lewat Batal atau tombol kembali, bukan karena sentuhan yang meleset', (tester) async {
    var hasil = <String?>[];
    await tester.pumpWidget(MaterialApp(
      home: Builder(
        builder: (context) =>
            TextButton(onPressed: () async => hasil.add(await askPin(context, 'PIN Andi')), child: const Text('buka')),
      ),
    ));
    for (final batal in [() => tester.tap(find.text('Batal')), tester.binding.handlePopRoute]) {
      await tester.tap(find.text('buka'));
      await tester.pumpAndSettle();
      await tester.tap(find.widgetWithText(FilledButton, '1'));
      await tester.pump();
      expect(find.bySemanticsLabel('PIN terisi 1 dari 6 angka'), findsOneWidget);
      await tester.tapAt(const Offset(20, 20)); // di luar lembar
      await tester.drag(find.text('PIN Andi'), const Offset(0, 400));
      await tester.pumpAndSettle();
      expect(find.text('PIN Andi'), findsOneWidget);
      await batal();
      await tester.pumpAndSettle();
      expect(find.text('PIN Andi'), findsNothing);
    }
    expect(hasil, [null, null]);
  });

  testWidgets('tombol Batal di dialog PIN tetap satu baris di layar 360 dp', (tester) async {
    tester.view.physicalSize = const Size(720, 1600);
    tester.view.devicePixelRatio = 2;
    addTearDown(tester.view.reset);
    await tester.pumpWidget(MaterialApp(
      theme: kasirTheme(),
      home: Builder(
        builder: (context) => TextButton(onPressed: () => askPin(context, 'PIN Andi'), child: const Text('buka')),
      ),
    ));
    await tester.tap(find.text('buka'));
    await tester.pumpAndSettle();
    // Di HP 360 dp tombolnya cuma ~69 dp; padding bawaan 24 dp kiri-kanan memecah "Batal" jadi "B / at".
    // Tingginya harus sama dengan tombol angka yang pasti satu baris.
    expect(tester.getSize(find.text('Batal')).height, tester.getSize(find.text('1')).height);
  });

  testWidgets('pesan terbaru langsung menggantikan pesan lama, tidak mengantre', (tester) async {
    late BuildContext layar;
    await tester.pumpWidget(MaterialApp(home: Scaffold(body: Builder(builder: (context) {
      layar = context;
      return const SizedBox();
    }))));
    for (final sisa in [4, 3, 2, 1]) {
      snack(layar, 'PIN salah. Sisa $sisa kesempatan.');
      await tester.pump(const Duration(milliseconds: 100)); // lebih cepat dari gerak pesannya
    }
    snack(layar, 'PIN salah 5 kali. Login dikunci 5 menit.');
    await tester.pumpAndSettle(); // gerak ganti pesan selesai, jauh sebelum 4 detik
    expect(find.textContaining('Login dikunci'), findsOneWidget);
    expect(find.textContaining('Sisa'), findsNothing);
  });

  testWidgets('kolom uang hanya menerima angka', (tester) async {
    final controller = TextEditingController();
    await tester.pumpWidget(MaterialApp(home: Scaffold(body: MoneyField(controller: controller, label: 'Modal'))));
    await tester.enterText(find.byType(TextField), '12a.3');
    expect(controller.text, '123');
    expect(parseMoney(controller.text), 123);
    expect(parseMoney(''), 0);
  });
}
