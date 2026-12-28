from django import template

from core.audit import rupiah as fmt

register = template.Library()


@register.filter
def rupiah(value):
    return "-" if value is None else fmt(int(value))


@register.filter
def uang(value):
    """Rp15.000, atau -Rp15.000 kalau minus."""
    return f"{'-' if value < 0 else ''}Rp{fmt(abs(value))}"
