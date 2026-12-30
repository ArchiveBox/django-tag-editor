import re

from django_tag_editor.tag_colors import tag_color_style


def _hue(name):
    match = re.search(r"hsl\((\d+)", tag_color_style(name))
    assert match
    return int(match.group(1))


def _current_hash(name):
    hue = 0
    for char in name.strip().lower():
        hue = (hue * 31 + ord(char)) % 360
    return hue


def test_related_tag_colors_and_unknown_fallback():
    for a, b in (("pastry", "dessert"), ("guitarist", "violin"), ("mortgage", "loan"), ("ocean", "sailing")):
        assert min((_hue(a) - _hue(b)) % 360, (_hue(b) - _hue(a)) % 360) <= 16
    assert _hue("  VIOLIN ") == _hue("violin")
    assert min((_hue("guitarist violin") - _hue("violin")) % 360, (_hue("violin") - _hue("guitarist violin")) % 360) <= 16
    for name in ("physics", "gamma-rays", "quantum physics"):
        assert 212 <= _hue(name) <= 228
    for family, child in (("django", "django-wiki"), ("foobarbaz", "FOOBARBAZ_WIKIWIKI"), ("spurklet", "spurklet:flibbles")):
        assert min((_hue(family) - _hue(child)) % 360, (_hue(child) - _hue(family)) % 360) <= 8
    for name in ("⭐", "2026", "xyz:7bca-🧪"):
        assert _hue(name) == _current_hash(name)
