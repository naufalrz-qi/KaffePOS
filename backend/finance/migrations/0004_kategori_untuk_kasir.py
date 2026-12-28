from django.db import migrations, models
from django.db.models import F


def isi_awal(apps, schema_editor):
    """Kasir hanya mendapat biaya operasional. Versi data menu dinaikkan supaya HP mengunduh daftar barunya."""
    apps.get_model("finance", "ExpenseCategory").objects.filter(name__in=[
        "Bensin dan parkir", "Listrik, air, dan gas", "Perlengkapan", "Perbaikan", "Lain-lain"]).update(for_cashier=True)
    apps.get_model("core", "Tenant").objects.update(master_version=F("master_version") + 1)


class Migration(migrations.Migration):

    dependencies = [("finance", "0003_unduh_ulang_menu")]

    operations = [
        migrations.AddField("expensecategory", "for_cashier", models.BooleanField(
            default=False, help_text="Muncul sebagai jenis kas keluar di HP kasir. Nyalakan hanya untuk keperluan operasional.",
            verbose_name="Bisa dipilih kasir")),
        migrations.RunPython(isi_awal, migrations.RunPython.noop),
    ]
