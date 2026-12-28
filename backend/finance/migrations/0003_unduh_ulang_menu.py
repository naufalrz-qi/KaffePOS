from django.db import migrations
from django.db.models import F


def naikkan_versi(apps, schema_editor):
    """Kategori pengeluaran baru ikut data menu di HP. Tanpa ini HP menunggu perubahan menu berikutnya untuk mengunduhnya."""
    apps.get_model("core", "Tenant").objects.update(master_version=F("master_version") + 1)


class Migration(migrations.Migration):

    dependencies = [("finance", "0002_pengeluaran"), ("core", "0007_aksi_audit_member")]

    operations = [migrations.RunPython(naikkan_versi, migrations.RunPython.noop)]
