"""Teks menurut SQL Server: nvarchar(n) menghitung unit UTF-16, jadi satu emoji = 2 walau len() Python = 1."""
import codecs


def units(text: str) -> int:
    return len(text.encode("utf-16-le", "surrogatepass")) // 2


def clip(text: str, limit: int) -> str:
    """Potong supaya muat di nvarchar(limit). Emoji di tepi dibuang utuh, tidak dibelah."""
    return text.encode("utf-16-le", "surrogatepass")[:limit * 2].decode("utf-16-le", "ignore")


# Pesan error SQL Server ("Truncated value: …") bisa memotong emoji di tengah. pyodbc membacanya secara strict,
# lalu seluruh proses mati (access violation). Decoder ini mengganti potongannya dengan U+FFFD; dipasang di
# settings lewat opsi `setdecoding`. Namanya harus "utf16le": pyodbc mengenalnya sebagai UTF-16 (nama lain membuat
# nama kolom terbaca separuh), sedangkan Python tidak, jadi decoder inilah yang terpakai.
ODBC_DECODER = "utf16le"
codecs.register(lambda name: codecs.CodecInfo(
    name=name, encode=codecs.utf_16_le_encode,
    decode=lambda data, errors="strict": codecs.utf_16_le_decode(data, "replace", True),
) if name == ODBC_DECODER else None)
