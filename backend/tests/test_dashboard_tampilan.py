"""Tampilan dashboard: gaya, menu, dan tabel (docs/RENCANA-UI.md, Paket 4)."""


def test_pico_dikunci_dan_selalu_terang(client, db):
    html = client.get("/login/").content.decode()
    assert '<html lang="id" data-theme="light">' in html
    assert ('/pico@2.1.1/css/pico.blue.min.css" integrity="sha384-pY1aH5nN4z9hXcKYWYs2q6ehemCEbSaOocJJYvhCOLn9dDxuToTCHVNPGS4baLpI"'
            ' crossorigin="anonymous">') in html
    assert "--pico-primary: #0369a1" in html and "{#" not in html
