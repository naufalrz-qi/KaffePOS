"""Halaman daftar/tambah/ubah generik untuk data master. Semua query lewat manager ber-tenant,
jadi objek usaha lain otomatis 404 dan tidak muncul di pilihan form."""
from django.db.models import BinaryField, IntegerField
from django.forms import ModelForm, modelform_factory
from django.urls import path, reverse_lazy
from django.views.generic import CreateView, ListView, UpdateView

from core.audit import form_changes, record
from core.models import AuditLog

from .forms import NumberField
from .views import OwnerRequired


def display(obj, field):
    getter = getattr(obj, f"get_{field}_display", None)
    value = getter() if getter else getattr(obj, field)
    if isinstance(value, bool):
        return "Ya" if value else "Tidak"
    return value


def crud(model_cls, form_fields, columns, prefix, title, manager="objects", form_cls=None):
    """form_fields: field dari model. form_cls: form jadi, atau dasar untuk field tambahan jika form_fields diisi."""
    def scoped():
        return getattr(model_cls, manager).all()

    blobs = [f.name for f in model_cls._meta.fields if isinstance(f, BinaryField)]

    numbers = {f.name: NumberField for f in model_cls._meta.fields if isinstance(f, IntegerField)}

    class List(OwnerRequired, ListView):
        template_name = "dashboard/list.html"

        def get_queryset(self):
            return scoped().defer(*blobs)

        def get_context_data(self, **kwargs):
            ctx = super().get_context_data(**kwargs)
            fields = [model_cls._meta.get_field(c) for c in columns]
            numeric = [isinstance(f, IntegerField) for f in fields]  # rata kanan di tabel
            ctx.update(
                title=title, prefix=prefix,
                headers=[(f.verbose_name, n) for f, n in zip(fields, numeric)],
                rows=[(o.pk, [(display(o, c), n) for c, n in zip(columns, numeric)]) for o in ctx["object_list"]],
            )
            return ctx

    class Edit(OwnerRequired):
        model = model_cls
        template_name = "dashboard/form.html"
        success_url = reverse_lazy(f"{prefix}_list")
        extra_context = {"title": title}

        def get_form_class(self):
            # Dirakit per request, karena pilihan field relasi (FK/M2M) mengikuti tenant yang aktif
            if not form_fields:
                return form_cls
            return modelform_factory(model_cls, form_cls or ModelForm, form_fields, field_classes=numbers)

        def get_queryset(self):
            return scoped()

        def form_valid(self, form):
            adding = form.instance._state.adding
            changes = "" if adding else form_changes(form)
            response = super().form_valid(form)
            if adding:
                record(AuditLog.Action.CREATE, self.object, f"{title}: {self.object}", actor=self.request.user)
            elif changes:
                record(AuditLog.Action.UPDATE, self.object, f"{self.object} — {changes}", actor=self.request.user)
            return response

    class Create(Edit, CreateView):
        pass

    class Update(Edit, UpdateView):
        pass

    return [
        path(f"{prefix}/", List.as_view(), name=f"{prefix}_list"),
        path(f"{prefix}/baru/", Create.as_view(), name=f"{prefix}_create"),
        path(f"{prefix}/<uuid:pk>/", Update.as_view(), name=f"{prefix}_update"),
    ]
