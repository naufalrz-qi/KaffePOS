import base64

from django import template

register = template.Library()


@register.filter
def png(data):
    """Logo ditanam di halamannya, supaya ikut tampil saat offline."""
    return f"data:image/png;base64,{base64.b64encode(data).decode()}"
