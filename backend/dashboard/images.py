"""Gambar kecil yang disimpan di database (logo usaha, foto produk), jadi ikut backup dan tidak butuh folder media."""
import base64
import io

from django import forms
from django.core.files.uploadedfile import UploadedFile
from PIL import Image, ImageOps

MAX_UPLOAD = 10 * 1024 * 1024


def shrink(upload, box, fmt) -> bytes:
    """Foto dari kamera HP bisa 3-10 MB; yang disimpan hanya sebesar yang dipakai, tanpa EXIF (termasuk lokasi)."""
    image = Image.open(upload, formats=("JPEG", "PNG", "WEBP"))
    image.draft(None, (box[0] * 2, box[1] * 2))  # JPEG besar langsung dibaca dalam ukuran kecil, hemat memori
    image = ImageOps.exif_transpose(image).convert("RGBA")
    image.thumbnail(box)
    if fmt == "JPEG":  # tanpa transparansi: latar jadi putih, bukan hitam
        image = Image.alpha_composite(Image.new("RGBA", image.size, "white"), image).convert("RGB")
    out = io.BytesIO()
    image.save(out, fmt, optimize=True, quality=80)
    return out.getvalue()


class ImageInput(forms.ClearableFileInput):
    """Input file bawaan Django, tapi nilai awalnya isi kolom biner dan ditampilkan sebagai gambar."""
    template_name = "dashboard/image_input.html"

    def is_initial(self, value):
        return isinstance(value, bytes)

    def format_value(self, value):
        if self.is_initial(value):
            kind = "png" if value.startswith(b"\x89PNG") else "jpeg"
            return f"data:image/{kind};base64,{base64.b64encode(value).decode()}"


class ImageUpload(forms.FileField):
    """Menghasilkan bytes siap simpan (None = tidak ada gambar), jadi ModelForm mengisi kolom binernya sendiri."""
    # Tipe ditulis satu per satu, bukan image/*: dengan begitu iPhone mengubah foto HEIC jadi JPG saat upload.
    widget = ImageInput(attrs={"accept": "image/png,image/jpeg,image/webp"})

    def __init__(self, *, box, fmt, **kwargs):
        self.box, self.fmt = box, fmt
        super().__init__(required=False, **kwargs)

    def clean(self, data, initial=None):
        value = super().clean(data, initial)
        if not isinstance(value, UploadedFile):
            return value or None
        if value.size > MAX_UPLOAD:
            raise forms.ValidationError("Ukuran gambar maksimal 10 MB.")
        try:
            return shrink(value, self.box, self.fmt)
        except Exception as e:  # jenis error Pillow untuk file rusak bermacam-macam
            raise forms.ValidationError("Gambar tidak terbaca. Pakai file PNG, JPG, atau WebP.") from e
