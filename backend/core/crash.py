"""Laporan error server ke Sentry (PRD K-31 & §12): tanpa nama, no HP, atau isi transaksi."""
import logging
import re

import sentry_sdk
from sentry_sdk.integrations.logging import LoggingIntegration

OFF = {"mode": "off"}


def _without_data(event, hint):
    # Pesan error bisa memuat isi data, mis. SQL Server: "The duplicate key value is (...)". Yang dikirim hanya
    # jenis error & lokasinya di kode; pesan lengkapnya ada di log server.
    for exc in event.get("exception", {}).get("values", []):
        exc["value"] = ""
    if "logentry" in event:
        event["logentry"] = {"message": event["logentry"].get("message", "")}  # pola log, tanpa isinya
    if "url" in event.get("request", {}):  # alamat kartu member berisi kunci pribadinya (card/urls.py)
        event["request"]["url"] = re.sub(r"/(a|k)/[^/?]+", r"/\1/…", event["request"]["url"])
    return event


def start(dsn, **options):
    # Sejak sentry-sdk 3: logger.error()/exception() (mis. event HP gagal disimpan) hanya dikirim kalau diminta,
    # dan semua kategori data di bawah menyala kalau tidak dimatikan satu per satu.
    sentry_sdk.init(dsn=dsn, max_breadcrumbs=0, before_send=_without_data,
                    integrations=[LoggingIntegration(event_level=logging.ERROR)], data_collection={
                        "user_info": False, "cookies": OFF, "http_headers": {"request": OFF}, "http_bodies": [],
                        "url_query_params": OFF, "database_query_data": False, "stack_frame_variables": False,
                    }, **options)
