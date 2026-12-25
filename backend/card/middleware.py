from django.conf import settings


class CardHost:
    """Alamat kartu member hanya melayani halaman kartu; dashboard & API tidak bisa dibuka dari sana, dan sebaliknya."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.get_host().rsplit(":", 1)[0].lower() == settings.CARD_HOST:
            request.urlconf = "card.urls"
        return self.get_response(request)
