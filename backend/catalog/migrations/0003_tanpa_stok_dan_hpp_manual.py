from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('catalog', '0002_foto_produk'),
    ]

    operations = [
        migrations.AddField(
            model_name='modifieroption',
            name='cost',
            field=models.PositiveIntegerField(blank=True, help_text='Modal tambahan tiap pilihan ini, misalnya 1 shot kopi. Boleh dikosongkan.', null=True, verbose_name='Tambahan HPP'),
        ),
        migrations.AddField(
            model_name='product',
            name='cost',
            field=models.PositiveIntegerField(blank=True, help_text='Hanya untuk menu yang tidak pakai stok. HPP menu lain dihitung dari racik atau pembelian.', null=True, verbose_name='HPP manual'),
        ),
        migrations.AddField(
            model_name='product',
            name='track_stock',
            field=models.BooleanField(default=True, help_text='Matikan untuk menu yang tidak dihitung botolnya.', verbose_name='Pakai stok'),
        ),
    ]
