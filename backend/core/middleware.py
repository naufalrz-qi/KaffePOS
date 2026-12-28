from django.utils.cache import add_never_cache_headers


def selalu_terbaru(get_response):
    """Halaman dashboard tidak disimpan browser: tab yang dibuka ulang atau tombol Back harus menampilkan angka dan
    tampilan terbaru, dan sesudah logout isinya tidak bisa dibuka lagi. CSS dan font punya aturan simpan sendiri."""

    def middleware(request):
        dashboard = request.user.is_authenticated  # dibaca sebelum view: device di API tidak lewat session
        response = get_response(request)
        if dashboard and not response.has_header("Cache-Control"):
            add_never_cache_headers(response)
        return response

    return middleware
