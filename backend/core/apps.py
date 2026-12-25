from django.apps import AppConfig
from django.core.validators import MaxLengthValidator

from .text import units


class CoreConfig(AppConfig):
    name = "core"

    def ready(self):
        from . import master

        master.connect()
        # Batas panjang di semua form dihitung seperti kolomnya; kalau tidak, teks ber-emoji lolos lalu gagal disimpan.
        MaxLengthValidator.clean = lambda self, x: units(x) if isinstance(x, str) else len(x)
