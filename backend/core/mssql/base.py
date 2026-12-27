"""Backend `mssql` dengan satu perbaikan: UUID dikirim sebagai char(32), sama dengan tipe kolomnya (desain §4).

Aslinya semua teks dikirim sebagai nvarchar. Untuk kolom char(32), SQL Server lalu mengonversi kolomnya di setiap
baris, jadi pencarian lewat ID menelusuri seluruh tabel dan ikut menunggu baris lain yang sedang dikunci."""
import re

import pyodbc
from mssql import base

# UUIDField mengirim `value.hex`, jadi dikenali dari bentuknya. Teks biasa yang kebetulan berbentuk sama tetap aman:
# isinya hanya 0-9 dan a-f, yang tidak berubah sebagai char.
is_uuid = re.compile("[0-9a-f]{32}").fullmatch


class CursorWrapper(base.CursorWrapper):
    def _as_sql_type(self, typ, value):  # query GROUP BY menyalin parameternya ke variabel dulu
        return "CHAR(32)" if isinstance(value, str) and is_uuid(value) else super()._as_sql_type(typ, value)

    def format_params(self, params):  # selalu dipanggil tepat sebelum query dijalankan
        params = super().format_params(params)
        self.cursor.setinputsizes([(pyodbc.SQL_CHAR, 32, 0) if isinstance(p, str) and is_uuid(p) else None
                                   for p in params])
        return params

    def executemany(self, sql, params_list=()):
        for params in params_list:  # tipe parameter milik satu baris tidak boleh terpakai untuk baris lain
            self.execute(sql, params)


class DatabaseWrapper(base.DatabaseWrapper):
    def create_cursor(self, name=None):
        return CursorWrapper(self.connection.cursor(), self)
