import pytest
from django.db import DatabaseError, connection, transaction

from catalog.models import Category
from core.models import Tenant, User


def test_tenant_and_user_use_uuid7(db):
    tenant = Tenant.objects.create(name="Kopi Uji")
    user = User.objects.create_user(username="budi", password="rahasia-123", tenant=tenant, display_name="Budi")
    assert tenant.id.version == 7 and user.id.version == 7
    assert User.objects.get(username="budi").tenant == tenant


def test_text_overflow_raises_instead_of_killing_the_process(tctx):
    """Pesan error SQL Server memotong emoji di tengah; tanpa decoder toleran, pyodbc mematikan proses di sini."""
    with pytest.raises(DatabaseError), transaction.atomic():
        Category.objects.create(name="x" * 59 + "\U0001F600")


def test_column_names_survive_the_tolerant_decoder(db):
    """Nama decoder yang tidak dikenal pyodbc membuatnya membaca separuh nama kolom ("persen" jadi "per")."""
    with connection.cursor() as cursor:
        cursor.execute("SELECT 1 AS persen")
        assert cursor.description[0][0] == "persen"
