import re
from hashlib import sha256

from django import forms
from django.contrib.auth.forms import AuthenticationForm, UsernameField
from django.contrib.auth.password_validation import validate_password
from django.core.cache import cache
from django.db.models import Q

from core.audit import rupiah
from core.models import PAYMENT_METHODS, Outlet, Tenant, User
from core.pins import make_pin
from core.ratelimit import client_ip, hit
from core.tenancy import current_tenant_id

from .images import ImageUpload

LOGIN_LIMIT, LOGIN_WINDOW = 5, 15 * 60


class NumberField(forms.IntegerField):
    """Bilangan bulat yang boleh diketik 18000 atau 18.000. IntegerField biasa diam-diam membaca 18.000 sebagai 18."""
    widget = forms.TextInput(attrs={"inputmode": "numeric"})
    default_error_messages = {"invalid": "Isi dengan bilangan bulat, misalnya 18000 atau 18.000."}

    def to_python(self, value):
        if isinstance(value, str) and "." in value:
            if not re.fullmatch(r"-?[1-9]\d{0,2}(\.\d{3})+", value.strip()):
                raise forms.ValidationError(self.error_messages["invalid"], code="invalid")
            value = value.replace(".", "")
        return super().to_python(value)

    def prepare_value(self, value):
        return rupiah(value) if isinstance(value, int) else value


class LoginForm(AuthenticationForm):
    username = UsernameField(label="Username atau email", widget=forms.TextInput(attrs={"autofocus": True}))

    def clean(self):
        # Dihitung per akun, bukan per ejaan: bagi SQL Server "owner", "OWNER", dan "owner" + karakter tak terlihat
        # itu sama. Nama yang tidak ada di-hash, karena teks mentah bisa lebih panjang dari kolom kunci cache.
        username = self.cleaned_data.get("username", "")
        account = User.objects.filter(username=username).first()
        if account is None and "@" in username:
            account = User.objects.filter(email=username.lower()).first()
        if account:
            self.cleaned_data["username"] = account.username
        key = f"login:{account.pk if account else sha256(username.casefold().encode()).hexdigest()}:{client_ip(self.request)}"
        if (cache.get(key) or 0) >= LOGIN_LIMIT:
            raise forms.ValidationError("Terlalu banyak percobaan gagal. Coba lagi 15 menit lagi.")
        try:
            return super().clean()
        except forms.ValidationError:
            hit(key, LOGIN_WINDOW)  # hanya kegagalan yang dihitung
            raise

    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        if user.tenant_id is None or user.role not in (User.Role.OWNER, User.Role.MANAGER):
            raise forms.ValidationError("Akun ini tidak punya akses dashboard.", code="no_access")


class StaffForm(forms.ModelForm):
    # Dideklarasikan manual: field otomatis dari model membangun queryset Outlet ber-tenant saat modul
    # di-import, sehingga terkunci ke tenant yang kebetulan aktif. Queryset asli diisi per request di __init__.
    outlets = forms.ModelMultipleChoiceField(queryset=Outlet.all_tenants.none(), required=False, label="Outlet")
    pin = forms.CharField(label="PIN app kasir (6 digit)", required=False, min_length=6, max_length=6,
                          help_text="Wajib untuk staf baru. Kosongkan jika tidak diubah.")
    new_password = forms.CharField(label="Password dashboard", required=False, widget=forms.PasswordInput,
                                   help_text="Hanya untuk owner/manager. Kosongkan jika tidak diubah.")

    class Meta:
        model = User
        fields = ["display_name", "username", "email", "role", "outlets", "can_discount", "is_active"]
        labels = {"email": "Email"}
        help_texts = {"email": "Opsional. Bisa dipakai untuk masuk dashboard, selain username."}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["outlets"].queryset = Outlet.objects.all()  # tenant aktif saat request ini

    def _unclaimed(self, value):
        """Username dan email sama-sama dipakai untuk masuk, jadi satu nilai tidak boleh menunjuk ke dua akun."""
        if value and User.objects.exclude(pk=self.instance.pk).filter(Q(username=value) | Q(email=value)).exists():
            raise forms.ValidationError("Sudah dipakai akun lain.")
        return value

    def clean_username(self):
        return self._unclaimed(self.cleaned_data["username"])

    def clean_email(self):
        return self._unclaimed(self.cleaned_data["email"].lower())

    def clean_pin(self):
        pin = self.cleaned_data["pin"]
        if pin and not pin.isdigit():
            raise forms.ValidationError("PIN harus 6 digit angka.")
        if not pin and not self.instance.pin_hash:
            raise forms.ValidationError("PIN wajib untuk staf baru.")
        return pin

    def clean(self):
        cleaned = super().clean()
        password = cleaned.get("new_password")
        has_password = not self.instance._state.adding and self.instance.has_usable_password()
        if cleaned.get("role") in (User.Role.OWNER, User.Role.MANAGER) and not (password or has_password):
            self.add_error("new_password", "Owner/manager butuh password untuk login dashboard.")
        if password:
            try:
                validate_password(password)
            except forms.ValidationError as e:
                self.add_error("new_password", e)
        return cleaned

    def save(self, commit=True):
        user = super().save(commit=False)
        user.tenant_id = current_tenant_id()
        if self.cleaned_data["pin"]:
            user.pin_hash = make_pin(self.cleaned_data["pin"])
        if self.cleaned_data["new_password"]:
            user.set_password(self.cleaned_data["new_password"])
        elif self.instance._state.adding:
            user.set_unusable_password()
        if commit:
            user.save()
            self.save_m2m()
        return user


QRIS_MAX_BYTES = 300 * 1024


class OutletForm(forms.ModelForm):
    qris = forms.FileField(label="Gambar QRIS statis", required=False,
                           help_text="PNG/JPG maks 300 KB. Kosongkan jika tidak diganti.")

    class Meta:
        model = Outlet
        fields = ["code", "name", "type", "timezone", "tax_enabled", "tax_rate_bp", "tax_inclusive",
                  "rounding_unit", "void_needs_manager", "receipt_header", "receipt_footer", "is_active"]
        field_classes = {"tax_rate_bp": NumberField}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance._state.adding:  # default PIN void ikut tipe (PRD K-14); outlet yang sudah ada tidak diubah
            self.fields["type"].widget.attrs["onchange"] = \
                "this.form.void_needs_manager.checked = this.value === 'OUTLET'"

    def clean_qris(self):
        upload = self.cleaned_data["qris"]
        if not upload:
            return None
        data = upload.read()
        if len(data) > QRIS_MAX_BYTES:
            raise forms.ValidationError("Ukuran gambar maksimal 300 KB.")
        if not data.startswith((b"\x89PNG", b"\xff\xd8")):
            raise forms.ValidationError("Gambar harus PNG atau JPG.")
        return data

    def save(self, commit=True):
        if self.cleaned_data.get("qris"):
            self.instance.qris_image = self.cleaned_data["qris"]
        return super().save(commit)


class ProductForm(forms.ModelForm):
    """Dasar form produk; field lainnya ditambahkan crud() per request."""
    photo = ImageUpload(label="Foto", box=(480, 480), fmt="JPEG", help_text="Opsional, tampil di menu app kasir.")


class BusinessForm(forms.ModelForm):
    logo = ImageUpload(label="Logo", box=(384, 200), fmt="PNG",  # 384 titik = lebar cetak printer 58 mm
                       help_text="Tampil di struk. Dicetak hitam-putih, jadi pilih logo yang kontras.")
    payment_methods = forms.MultipleChoiceField(label="Metode pembayaran aktif", choices=PAYMENT_METHODS,
                                                widget=forms.CheckboxSelectMultiple)

    class Meta:
        model = Tenant
        fields = ["name", "logo", "primary_color", "contact", "receipt_footer"]
        widgets = {"primary_color": forms.ColorInput}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.initial["payment_methods"] = self.instance.payment_methods.split(",")

    def save(self, commit=True):
        chosen = self.cleaned_data["payment_methods"]
        self.instance.payment_methods = ",".join(code for code, _ in PAYMENT_METHODS if code in chosen)
        return super().save(commit)
