import json
from functools import lru_cache
from pathlib import Path

from django import template
from django.conf import settings
from django.utils.safestring import mark_safe

register = template.Library()


@lru_cache(maxsize=1)
def _load_icon_map():
    icon_file = Path(settings.BASE_DIR) / "fixtures" / "icons.json"
    if not icon_file.exists():
        return {}
    with icon_file.open("r", encoding="utf-8") as handle:
        return json.load(handle)


@register.filter
def icon_svg(value):
    icon_map = _load_icon_map()
    return mark_safe(icon_map.get(str(value), icon_map.get("default", "")))
