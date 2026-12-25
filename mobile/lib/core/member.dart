import 'dart:convert';
import 'dart:math';

/// Format +62… (PRD K-21). null = bukan no HP. Harus sama dengan server (shared/phone_cases.json).
String? normalizePhone(String raw) {
  final digits = raw.replaceAll(RegExp(r'[\s().-]'), '');
  if (digits.startsWith('+') && !digits.startsWith('+62')) {
    return RegExp(r'^\+[1-9][0-9]{8,14}$').hasMatch(digits) ? digits : null;
  }
  final national = digits.replaceFirst(RegExp(r'^(\+?62)?0?'), '');
  return RegExp(r'^8[0-9]{8,11}$').hasMatch(national) ? '+62$national' : null;
}

/// Isi QR kartu member: `KP1:<kode>` (desain §7.4).
String? memberCodeFrom(String? qr) =>
    RegExp(r'^KP1:([0-9A-HJKMNP-TV-Z]{8})$').firstMatch(qr?.trim().toUpperCase() ?? '')?.group(1);

/// Token QR aktivasi kartu, dibuat di HP supaya bisa offline. Server hanya menyimpan hash-nya.
String newActivationToken() {
  final random = Random.secure();
  return base64Url.encode([for (var i = 0; i < 32; i++) random.nextInt(256)]).replaceAll('=', '');
}

/// Member yang ditautkan ke transaksi (PRD K-21). Saat offline hanya ada kode atau no HP; server yang mencocokkannya.
class Member {
  const Member({this.code, this.phone, this.username, this.balance, this.rewards = 0, this.blocked = false, this.cardUrl});

  /// Dari POST /members/lookup.
  Member.found(Map<String, dynamic> j, {this.phone})
      : code = j['code'] as String,
        username = j['username'] as String,
        balance = j['stamp_balance'] as int,
        blocked = j['blocked'] == true,
        rewards = j['blocked'] == true ? 0 : j['rewards_available'] as int,
        cardUrl = null;

  final String? code, phone, username;
  final int? balance; // null = belum dicek ke server
  final int rewards;
  final bool blocked;
  final String? cardUrl; // QR aktivasi yang baru dibuat; ikut dicetak di struk (PRD K-22)

  /// Untuk layar & struk. No HP tidak pernah tampil utuh.
  String get label => username ?? code ?? '***${phone!.substring(phone!.length - 4)}';

  Map<String, String> toRef() => code != null ? {'code': code!} : {'phone': phone!};

  Member withCard(String url) =>
      Member(code: code, phone: phone, username: username, balance: balance, rewards: rewards, blocked: blocked, cardUrl: url);
}
