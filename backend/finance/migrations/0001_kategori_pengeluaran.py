import django.db.models.deletion
import uuid
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ('core', '0007_aksi_audit_member'),
    ]

    operations = [
        migrations.CreateModel(
            name='ExpenseCategory',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid7, editable=False, primary_key=True, serialize=False)),
                ('name', models.CharField(max_length=40, verbose_name='Nama')),
                ('in_profit', models.BooleanField(default=True, help_text='Matikan untuk uang keluar yang bukan biaya usaha, misalnya ambil pribadi atau cicilan pokok.', verbose_name='Masuk laba rugi')),
                ('is_active', models.BooleanField(default=True, help_text='Yang nonaktif tidak bisa dipilih lagi. Catatan lamanya tetap dihitung.', verbose_name='Aktif')),
                ('tenant', models.ForeignKey(editable=False, on_delete=django.db.models.deletion.PROTECT, related_name='+', to='core.tenant')),
            ],
            options={
                'ordering': ['name'],
            },
        ),
    ]
