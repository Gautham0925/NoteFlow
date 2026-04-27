from django import template

from .icons import icon_svg

register = template.Library()

@register.filter
def badge_icon(value):
    return icon_svg(value)
