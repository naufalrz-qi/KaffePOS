import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('sales', '0005_hpp_item'),
        ('stock', '0003_resep'),
    ]

    operations = [
        migrations.AddField(
            model_name='stockentry',
            name='sale',
            field=models.ForeignKey(null=True, on_delete=django.db.models.deletion.PROTECT, related_name='+', to='sales.sale'),
        ),
        migrations.AlterField(
            model_name='stockentry',
            name='kind',
            field=models.CharField(choices=[('OPENING', 'Stok awal'), ('PURCHASE', 'Pembelian'), ('USE', 'Dipakai racik'), ('COOK', 'Hasil racik'), ('SEND', 'Kirim ke outlet'), ('RETURN', 'Retur ke gudang'), ('SALE', 'Penjualan'), ('CANCEL', 'Dibatalkan'), ('COST_FIX', 'Koreksi HPP')], max_length=10),
        ),
    ]
