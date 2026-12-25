from custom_components.zhengte_pergola.light import _build_colour_data, _parse_colour_data

def test_build_max():
    assert _build_colour_data(360, 1000, 1000) == "016803e803e8"

def test_build_clamp():
    assert _build_colour_data(999, -5, 2000) == "0168000003e8"

def test_roundtrip():
    assert _parse_colour_data(_build_colour_data(120, 500, 250)) == (120, 500, 250)

def test_parse_invalides():
    assert _parse_colour_data(None) == (0, 1000, 1000)
    assert _parse_colour_data("abc") == (0, 1000, 1000)
    assert _parse_colour_data("zzzzzzzzzzzz") == (0, 1000, 1000)
