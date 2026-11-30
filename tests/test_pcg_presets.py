import pytest

from pcg_presets import BUILTIN_PRESETS, Preset, SeedPolicy, PresetLibrary, builtin_library, validate_preset


def make_preset(**changes):
    values = dict(
        preset_id="test",
        name="Test",
        description="Example",
        biomes=frozenset({"forest"}),
        slope_range_deg=(0, 30),
        min_water_distance_cm=100,
        density_per_km2=10.0,
        asset_categories=("vegetation",),
        spacing_cm=100.0,
        seed_policy=SeedPolicy.FIXED,
        revision=0,
    )
    values.update(changes)
    return Preset(**values)


@pytest.mark.parametrize("changes", [
    {"biomes": frozenset()},
    {"slope_range_deg": (40, 30)},
    {"slope_range_deg": (0, 91)},
    {"spacing_cm": -1},
    {"density_per_km2": 0},
    {"asset_categories": ()},
])
def test_invalid_fields_raise_value_error(changes):
    with pytest.raises(ValueError):
        make_preset(**changes)


def test_duplicate_add_raises():
    library = PresetLibrary()
    library.add(make_preset())
    with pytest.raises(ValueError):
        library.add(make_preset())


def test_matching_filters_biome_slope_and_water_distance():
    library = PresetLibrary()
    library.add(make_preset(preset_id="forest-a", slope_range_deg=(0, 20), min_water_distance_cm=100))
    library.add(make_preset(preset_id="forest-b", slope_range_deg=(20, 40), min_water_distance_cm=500))
    library.add(make_preset(preset_id="grass", biomes=frozenset({"grassland"})))
    assert library.matching("forest", 20, 500) == ["forest-a", "forest-b"]
    assert library.matching("forest", 10, 50) == []
    assert library.matching("grassland", 10, 100) == ["grass"]


def test_builtin_library_contains_exactly_seven_presets():
    library = builtin_library()
    assert set(preset.preset_id for preset in BUILTIN_PRESETS) == {
        "forest", "grassland", "rocky", "snowfield", "city", "village", "road-side"
    }
    assert set(library._presets) == set(preset.preset_id for preset in BUILTIN_PRESETS)


def test_every_builtin_preset_validates():
    for preset in BUILTIN_PRESETS:
        validate_preset(preset)
