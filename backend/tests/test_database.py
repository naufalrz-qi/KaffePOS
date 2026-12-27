"""Backend core.mssql: UUID dikirim sebagai char(32), teks lain tetap nvarchar (desain §4)."""
import re
import uuid

import pytest
from django.db import connection
from django.db.models import Sum

from stock import ledger
from stock.models import Item


def table_access(run):
    """Cara SQL Server membaca tabel (Seek/Scan) di setiap query yang dibuat ORM di dalam `run`."""
    found = []

    def capture(execute, sql, params, many, context):
        cursor = context["cursor"].cursor
        cursor.execute("SET STATISTICS XML ON")  # rencana yang dipakai datang sebagai hasil terakhir query itu
        execute(sql, params, many, context)
        while True:
            if cursor.description and "Showplan" in cursor.description[0][0]:
                found.extend(re.findall(r'PhysicalOp="([^"]*(?:Seek|Scan))"', cursor.fetchone()[0]))
            if not cursor.nextset():
                break
        cursor.execute("SET STATISTICS XML OFF")
        return execute(sql, params, many, context)

    with connection.execute_wrapper(capture):
        run()
    return found


@pytest.mark.parametrize("run", [
    lambda pk: Item.objects.get(pk=pk),
    lambda pk: list(Item.objects.filter(pk=pk).values("unit").annotate(n=Sum("qty"))),  # GROUP BY lewat jalur lain
    lambda pk: ledger.lock(pk),
], ids=["get", "group_by", "lock"])
def test_lookup_by_pk_seeks_instead_of_scanning(tctx, run):
    """Scan membuat pencarian lewat ID melambat seiring isi tabel, dan mengunci satu barang ikut menunggu barang lain."""
    item = Item.objects.create(name="Susu")
    ledger.lock(item.pk)  # kunci usaha dibuat saat pertama dipakai; yang diukur pemakaian berikutnya
    assert set(table_access(lambda: run(item.pk))) == {"Clustered Index Seek"}


def test_emoji_and_text_shaped_like_a_uuid_survive(tctx):
    for name in ("Susu 🥛 é 日本", uuid.uuid4().hex):
        Item.objects.create(name=name)
        assert Item.objects.get(name=name).name == name
