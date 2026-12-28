import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('finance', '0002_pengeluaran'),
        ('sales', '0005_hpp_item'),
    ]

    operations = [
        migrations.AddField(
            model_name='cashmovement',
            name='category',
            field=models.ForeignKey(null=True, on_delete=django.db.models.deletion.PROTECT, related_name='+', to='finance.expensecategory'),
        ),
        migrations.AddField(
            model_name='cashmovement',
            name='purpose',
            field=models.CharField(blank=True, choices=[('EXPENSE', 'Pengeluaran'), ('DEPOSIT', 'Setoran ke owner'), ('PURCHASE', 'Beli bahan')], max_length=8),
        ),
    ]
