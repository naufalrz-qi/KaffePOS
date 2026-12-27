from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('stock', '0005_hitung_stok'),
    ]

    operations = [
        migrations.AlterField(
            model_name='stockdoc',
            name='kind',
            field=models.CharField(choices=[('PURCHASE', 'Pembelian'), ('COOK', 'Racik'), ('SEND', 'Kirim ke outlet'), ('RETURN', 'Retur ke gudang'), ('COUNT', 'Hitung stok'), ('WASTE', 'Barang rusak')], max_length=10),
        ),
        migrations.AlterField(
            model_name='stockentry',
            name='kind',
            field=models.CharField(choices=[('OPENING', 'Stok awal'), ('PURCHASE', 'Pembelian'), ('USE', 'Dipakai racik'), ('COOK', 'Hasil racik'), ('SEND', 'Kirim ke outlet'), ('RETURN', 'Retur ke gudang'), ('SALE', 'Penjualan'), ('COUNT', 'Hitung stok'), ('WASTE', 'Barang rusak'), ('CANCEL', 'Dibatalkan'), ('COST_FIX', 'Koreksi HPP')], max_length=10),
        ),
    ]
