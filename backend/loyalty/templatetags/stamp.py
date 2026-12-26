from django import template

from loyalty.models import StampRule

register = template.Library()


@register.simple_tag
def reward_kosong():
    """Program stamp jalan, tetapi tidak ada satu pun pilihan reward yang bisa ditukar."""
    rule = StampRule.at()
    return rule is not None and not rule.choices().exists()
