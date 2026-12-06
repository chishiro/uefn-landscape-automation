import math

import pytest

from constraints import (CONTACT_VERDICTS, Tolerance, build_contact_report, check_collisions, check_object_on_ground,
                         check_object_on_registry, check_protected, validate_terrain_min_z_cm,
                         judge_contact, load_render_measurements, summarize_contact_verdicts,
                         resolve_tolerance, validate_contact_judgement,
                         validate_submersion_exceptions, validate_world)
from constraints import obb_overlap_xy_sat, sat_candidate_surfaces
from surface_registry import RegisteredSurface, SurfaceRegistry
from surface_query import HeightmapGround
from world_model import Bounds, Frame, ObjectRecord, SurfaceKind
from surface_registry import (HeightmapGroundSource, RegisteredSurface, SurfaceRegistry,
                               build_surface_registry)
from surface_query import HeightmapGround, Surface
from world_model import (Bounds, Frame, ObjectRecord, SurfaceKind, WorldRecord,
                         estimate_footprint_half_extent_from_aabb,
                         footprint_world_geometry)


TRANSFORM = {"scale_xyz_cm": [100, 100, 100], "location_z_cm": 0}


def ground(value=32768, size=5):
    return HeightmapGround([[value] * size for _ in range(size)], TRANSFORM, Frame((0, 0)))


def obj(object_id="a", kind="building", z=100, x=200, y=200, **kwargs):
    return ObjectRecord(object_id, kind, (x, y, z), kwargs.pop("rotation_deg", (0, 0, 0)), kwargs.pop("scale", (1, 1, 1)),
                        footprint_half_extent_cm=kwargs.pop("extent", (50, 50)), **kwargs)


def test_flat_ground_zero_penetration_passes():
    assert check_object_on_ground(obj(z=0), ground(), Tolerance(), 0) == []


def test_penetration_limit_can_be_raised():
    violations = check_object_on_ground(obj(z=-50), ground(), Tolerance(), 0)
    assert next(v for v in violations if v.kind == "penetration").measured == pytest.approx(50)
    assert not check_object_on_ground(obj(z=-50), ground(), Tolerance(max_penetration_cm=60), 0)


def test_float_violation():
    assert any(v.kind == "float" for v in check_object_on_ground(obj(z=100), ground(), Tolerance(), 0))


def sand_top(height=-76):
    return type("Sand", (), {"query_at": lambda self, x, y:
        [Surface(SurfaceKind.GROUND, height, (0, 0, 1), None, True)]})()


def test_measured_contact_offset_avoids_false_penetration():
    record = obj(z=-112, contact_bottom_offset_cm=36)
    assert not [v for v in check_object_on_ground(record, sand_top(), Tolerance(), 0)
                 if v.kind in {"penetration", "float"}]


def test_missing_contact_offset_preserves_pivot_behavior():
    record = obj(z=-112, contact_bottom_offset_cm=None)
    # Keep this regression focused on the legacy pivot calculation; 20 cm is
    # explicit because the unclassified default is now 48 cm.
    penetration = next(v for v in check_object_on_ground(
        record, sand_top(), Tolerance(max_penetration_cm=20), 0)
                       if v.kind == "penetration")
    assert penetration.measured == pytest.approx(36)


def test_contact_offset_round_trips_and_none_is_preserved():
    with_offset = WorldRecord(Frame((0, 0)), [record := obj(contact_bottom_offset_cm=36)])
    restored = WorldRecord.from_dict(with_offset.to_dict()).get(record.id)
    assert restored.contact_bottom_offset_cm == pytest.approx(36)
    without_offset = WorldRecord(Frame((0, 0)), [obj("none")])
    assert WorldRecord.from_dict(without_offset.to_dict()).get("none").contact_bottom_offset_cm is None


@pytest.mark.parametrize("value", [float("nan"), float("inf"), float("-inf")])
def test_contact_offset_must_be_finite(value):
    with pytest.raises(ValueError, match="contact_bottom_offset_cm"):
        obj(contact_bottom_offset_cm=value)


def test_slope_violation_and_flat_pass():
    ramp = HeightmapGround([[32768 + column * 1000 for column in range(5)] for _ in range(5)], TRANSFORM, Frame((0, 0)))
    assert any(v.kind == "slope" for v in check_object_on_ground(obj(z=0), ramp, Tolerance(), 0))
    assert not any(v.kind == "slope" for v in check_object_on_ground(obj(z=0), ground(), Tolerance(), 0))


def test_collisions():
    first, second = obj(height_cm=100), obj("b", x=250, height_cm=100)
    assert any(v.kind == "collision" and v.measured > 0 for v in check_collisions([first, second]))
    assert check_collisions([obj(height_cm=100), obj("b", x=400, height_cm=100)]) == []


def test_zero_half_extent_footprint_does_not_overlap():
    degenerate = obj("degenerate", extent=(0, 50))
    regular = obj("regular")
    assert obb_overlap_xy_sat(degenerate, regular) is False
    assert check_collisions([degenerate, regular]) == []


def test_collision_bounds_include_rotation_scale_and_pivot():
    first = obj(extent=(40, 100), rotation_deg=(0, 0, 45), scale=(2, 1, 1), height_cm=100)
    second = obj("b", x=150, extent=(20, 20), height_cm=100)
    assert any(v.kind == "collision" for v in check_collisions([first, second]))
    shifted = obj(extent=(20, 20), pivot_offset_cm=(100, 0, 0))
    assert shifted.bounds_xy()[0] == pytest.approx(280)


def test_zero_height_object_touching_sand_top_is_not_a_collision():
    sand = obj("sand", z=-76, height_cm=0, extent=(100, 100))
    bush = obj("bush", kind="tree", z=-76, height_cm=0, extent=(20, 20))
    assert check_collisions([sand, bush]) == []


def test_genuinely_overlapping_boxes_are_collisions():
    first = obj("first", z=0, height_cm=100, extent=(50, 50))
    second = obj("second", x=225, z=50, height_cm=100, extent=(50, 50))
    assert {v.object_id for v in check_collisions([first, second])} == {"first", "second"}


def test_rotated_aabb_overlap_without_footprint_overlap_is_not_collision():
    first = obj("first", extent=(50, 10), rotation_deg=(0, 0, 45), height_cm=100)
    second = obj("second", x=80, extent=(50, 10), rotation_deg=(0, 0, 45), height_cm=100)
    assert first.bounds_xy()[2] > second.bounds_xy()[0]
    assert check_collisions([first, second]) == []


def test_protected_intrusion():
    region = Bounds((150, 150, -1), (250, 250, 1))
    assert check_protected(obj(), [region])[0].kind == "protected_intrusion"
    assert check_protected(obj(protected=True), [region]) == []


def test_submersion_policy():
    underwater = ground(32000)
    assert any(v.kind == "submersion" for v in check_object_on_ground(obj(kind="rock", z=-100), underwater, Tolerance(), 0))
    assert not any(v.kind == "submersion" for v in check_object_on_ground(obj(kind="bridge", z=-100), underwater, Tolerance(allow_submersion=True, allow_float=True), 0))


@pytest.mark.parametrize("role", ["hidden_device", "underwater_visual"])
def test_non_visual_fully_submerged_roles_are_allowed(role):
    record = obj("underwater", kind="rock", z=-100, role=role)
    registry = SurfaceRegistry([_registry_source("heightmap_ground", record)])
    assert not any(v.kind == "submersion" for v in
                   check_object_on_registry(record, registry, Tolerance(), 0, 100))


def test_visual_fully_submerged_role_reports():
    record = obj("underwater", kind="rock", z=-100, role="visual")
    registry = SurfaceRegistry([_registry_source("heightmap_ground", record)])
    assert any(v.kind == "submersion" for v in
               check_object_on_registry(record, registry, Tolerance(), 0, 100))


def test_all_roles_report_partial_submersion():
    for role in ("visual", "hidden_device", "underwater_visual"):
        record = obj("underwater", kind="rock", z=-100, x=0, extent=(100, 100), role=role)
        registry = SurfaceRegistry([_registry_source("Game_Ocean", record, side="left", height=-100),
                                    _registry_source("heightmap_ground", record, side="right", height=100)])
        assert any(v.kind == "submersion" for v in
                   check_object_on_registry(record, registry, Tolerance(), 0, 100))


def test_role_defaults_to_visual_and_round_trips():
    record = obj("role-default")
    assert record.role == "visual"
    restored = WorldRecord.from_dict(WorldRecord(Frame((0, 0)), [record]).to_dict()).get(record.id)
    assert restored.role == "visual"
    underwater = obj("role-underwater", role="underwater_visual")
    restored = WorldRecord.from_dict(WorldRecord(Frame((0, 0)), [underwater]).to_dict()).get(underwater.id)
    assert restored.role == "underwater_visual"


def test_invalid_role_raises_value_error():
    with pytest.raises(ValueError, match="role"):
        obj(role="not-a-role")


def _registry_source(name, record, side=None, height=-100):
    class Source:
        def surfaces_at(self, x, y):
            if side == "left" and x >= 0:
                return []
            if side == "right" and x < 0:
                return []
            return [RegisteredSurface(SurfaceKind.GROUND, height, (0, 0, 1), None, True, name)]
    source = Source()
    source.name = name
    return source


def test_submersion_exception_empty_list_keeps_violation():
    record = obj("underwater", kind="rock", z=-100)
    registry = SurfaceRegistry([_registry_source("Game_Ocean", record)])
    assert any(v.kind == "submersion" for v in
               check_object_on_registry(record, registry, Tolerance(), 0, 100, []))


def test_submersion_exception_by_object_id_exempts_fully_submerged_object():
    record = obj("underwater", kind="rock", z=-100)
    registry = SurfaceRegistry([_registry_source("Game_Ocean", record)])
    assert not any(v.kind == "submersion" for v in check_object_on_registry(
        record, registry, Tolerance(), 0, 100, [{"object_id": record.id}]))


def test_unlisted_fully_submerged_object_keeps_violation():
    record = obj("underwater", kind="rock", z=-100)
    registry = SurfaceRegistry([_registry_source("heightmap_ground", record)])
    assert any(v.kind == "submersion" for v in check_object_on_registry(
        record, registry, Tolerance(), 0, 100, [{"object_id": "other"}]))


def test_listed_partially_submerged_object_keeps_violation():
    record = obj("underwater", kind="rock", z=-100, x=0, extent=(100, 100))
    registry = SurfaceRegistry([_registry_source("Game_Ocean", record, side="left", height=-100),
                                _registry_source("heightmap_ground", record, side="right", height=100)])
    assert any(v.kind == "submersion" for v in check_object_on_registry(
        record, registry, Tolerance(), 0, 100, [{"object_id": record.id}]))


def test_disabled_submersion_exception_keeps_violation():
    record = obj("underwater", kind="rock", z=-100)
    registry = SurfaceRegistry([_registry_source("Game_Ocean", record)])
    assert any(v.kind == "submersion" for v in check_object_on_registry(
        record, registry, Tolerance(), 0, 100, [{"object_id": record.id, "enabled": False}]))


@pytest.mark.parametrize("value", [
    [{}], [{"object_id": ""}], [{"object_id": "a"}, {"object_id": "a"}],
    [{"object_id": "a", "reason": 1}], [{"object_id": "a", "enabled": "yes"}],
])
def test_invalid_submersion_exception_entries_raise_value_error(value):
    with pytest.raises(ValueError, match="submersion|object_id|reason|enabled"):
        validate_submersion_exceptions(value)


def test_validate_world_summary():
    report = validate_world([obj(z=200)], ground(), 0, [])
    assert report["total_objects_checked"] == 1 and report["passed"] is False
    clean = validate_world([obj(z=0)], ground(), -1000, [])
    assert clean["passed"] is True


@pytest.mark.parametrize("config, expected", [
    ({"methods": {"aabb": {"enabled": True}, "render": {"enabled": False}}}, "CONTACT"),
    ({"methods": {"aabb": {"enabled": False}, "render": {"enabled": True}}}, "PENETRATION"),
])
def test_contact_judgement_single_method(config, expected):
    result = judge_contact({"label": "crate", "aabb_base_z_cm": 0, "render_base_z_cm": -100}, 0, config)
    assert result["combined"]["verdict"] == expected


def test_summarize_contact_verdicts_empty():
    summary = summarize_contact_verdicts([])
    assert summary["total_judged_items"] == 0
    assert all(summary[verdict] == 0 for verdict in CONTACT_VERDICTS)


def test_summarize_contact_verdicts_mix_of_all_verdicts():
    results = [{"combined": {"verdict": verdict}} for verdict in CONTACT_VERDICTS]
    summary = summarize_contact_verdicts(results)
    assert all(summary[verdict] == 1 for verdict in CONTACT_VERDICTS)
    assert summary["total_judged_items"] == len(CONTACT_VERDICTS)


def test_summarize_contact_verdicts_keeps_exception_and_excluded_out_of_main_totals():
    results = ([{"combined": {"verdict": verdict}} for verdict in ("CONTACT", "PENETRATION", "FLOAT", "NO_GROUND")]
               + [{"combined": {"verdict": "EXCEPTION"}}, {"combined": {"verdict": "EXCLUDED"}}])
    summary = summarize_contact_verdicts(results)
    assert sum(summary[verdict] for verdict in ("CONTACT", "PENETRATION", "FLOAT", "NO_GROUND")) == 4
    assert summary["EXCEPTION"] == 1 and summary["EXCLUDED"] == 1
    assert summary["total_judged_items"] == 6


def test_build_contact_report_empty():
    report = build_contact_report([])
    assert report["schema_version"] == 1
    assert report["per_label"] == []
    assert report["total_judged_items"] == 0


def test_build_contact_report_mixed_sorted_per_label():
    results = [{"label": "zeta", "combined": {"verdict": "CONTACT"}},
               {"label": "alpha", "combined": {"verdict": "FLOAT"}}]
    report = build_contact_report(results)
    assert report["per_label"] == [{"label": "alpha", "verdict": "FLOAT"},
                                    {"label": "zeta", "verdict": "CONTACT"}]


def test_build_contact_report_exception_and_excluded_are_listed_but_not_main_totals():
    results = [{"label": verdict.lower(), "combined": {"verdict": verdict}}
               for verdict in ("CONTACT", "PENETRATION", "FLOAT", "NO_GROUND", "EXCEPTION", "EXCLUDED")]
    report = build_contact_report(results)
    assert sum(report[verdict] for verdict in ("CONTACT", "PENETRATION", "FLOAT", "NO_GROUND")) == 4
    assert {entry["verdict"] for entry in report["per_label"]} == {"CONTACT", "PENETRATION", "FLOAT", "NO_GROUND", "EXCEPTION", "EXCLUDED"}


def test_contact_judgement_both_agree_and_disagree():
    actor = {"label": "crate", "aabb_base_z_cm": 0, "render_base_z_cm": 0}
    assert judge_contact(actor, 0)["combined"]["verdict"] == "CONTACT"
    actor["render_base_z_cm"] = -51
    result = judge_contact(actor, 0)
    assert result["combined"]["verdict"] == "DISAGREE"
    assert result["aabb"]["verdict"] == "CONTACT" and result["render"]["verdict"] == "PENETRATION"


def test_contact_judgement_render_missing_is_not_measured():
    result = judge_contact({"label": "missing", "aabb_base_z_cm": 0}, 0)
    assert result["render"]["verdict"] == "NOT_MEASURED"
    assert result["combined"]["verdict"] == "CONTACT"


def test_contact_judgement_crowd_volume_override_switch():
    actor = {"label": "Game_CrowdVolume_South", "aabb_base_z_cm": -100, "origin_z_cm": 0}
    assert judge_contact(actor, 0)["aabb"]["verdict"] == "CONTACT"
    config = {"methods": {"aabb": {"crowd_volume_override": {"enabled": False}}, "render": {"enabled": False}}}
    assert judge_contact(actor, 0, config)["aabb"]["verdict"] == "PENETRATION"

def test_contact_policy_lists_end_to_end():
    config = {"exceptions": [{"label": "rock", "reason": "visual"}],
              "special_measurements": [{"label": "bush", "base_z_cm": -40, "method": "trace"}],
              "excluded_labels": [{"label": "system", "reason": "engine"}]}
    assert judge_contact({"label": "rock", "aabb_base_z_cm": -100}, 0, config)["combined"]["verdict"] == "EXCEPTION"
    special = judge_contact({"label": "bush", "aabb_base_z_cm": -100}, 0, config)
    assert special["aabb"]["base_z_cm"] == -40 and special["combined"]["verdict"] == "CONTACT"
    assert judge_contact({"label": "system", "aabb_base_z_cm": 0}, 0, config)["combined"]["verdict"] == "EXCLUDED"

@pytest.mark.parametrize("fragment", [
    {"exceptions": [{"label": "x", "reason": "r", "extra": 1}]},
    {"excluded_labels": [{"label": "x"}]},
    {"special_measurements": [{"label": "x", "base_z_cm": float("nan"), "method": "m"}]},
    {"exceptions": [{"label": "x", "reason": "r"}, {"label": "x", "reason": "r2"}]},
])
def test_contact_policy_lists_reject_invalid(fragment):
    with pytest.raises(ValueError, match=r"contact_judgement\.(exceptions|excluded_labels|special_measurements)\["):
        validate_contact_judgement(fragment)

def test_contact_policy_missing_special_base_is_structured_error():
    with pytest.raises(ValueError, match=r"contact_judgement\.special_measurements\[0\]\.base_z_cm"):
        validate_contact_judgement({"special_measurements": [{"label": "x", "method": "trace"}]})

@pytest.mark.parametrize("override", [{"max_float_cm": True}, {"max_float_cm": float("nan")}])
def test_tolerance_override_rejects_bool_and_nonfinite(override):
    with pytest.raises(ValueError, match="tolerance override"):
        resolve_tolerance("building", override)

def test_tolerance_override_accepts_finite_number():
    assert resolve_tolerance("building", {"max_float_cm": 12.5}).max_float_cm == 12.5


def test_load_render_measurements_json_and_missing(tmp_path):
    path = tmp_path / "measurements.json"
    path.write_text('{"crate": {"visible_bottom_z_cm": -12, "notes": "estimated"}}', encoding="utf-8")
    assert load_render_measurements(path)["crate"]["visible_bottom_z_cm"] == -12
    assert load_render_measurements(tmp_path / "missing.json") == {}


def test_registry_check_uses_ground_kind_nearest_to_base_not_surface_zero():
    def surfaces(kind, height, name):
        return type("Source", (), {"name": name, "surfaces_at":
            lambda self, x, y: [RegisteredSurface(kind, height, (0, 0, 1), None, True, name)]})()

    registry = SurfaceRegistry([
        surfaces(SurfaceKind.BRIDGE_DECK, 200, "bridges"),
        surfaces(SurfaceKind.GROUND, 0, "heightmap_ground"),
    ])
    ground_object = obj("grounded", z=0)
    deck_object = obj("decked", z=200)
    assert check_object_on_registry(ground_object, registry, Tolerance(), 0, 100) == []
    assert check_object_on_registry(deck_object, registry, Tolerance(), 0, 100) == []


def test_registry_check_does_not_use_building_roof_as_ground():
    def surfaces(kind, height, name):
        return type("Source", (), {"name": name, "surfaces_at":
            lambda self, x, y: [RegisteredSurface(kind, height, (0, 0, 1), None, True, name)]})()

    registry = SurfaceRegistry([
        surfaces(SurfaceKind.BUILDING_ROOF, 300, "objects"),
        surfaces(SurfaceKind.GROUND, 0, "heightmap_ground"),
    ])
    assert check_object_on_registry(obj("below-roof", z=0), registry, Tolerance(), 0, 100) == []


def _single_surface_registry(kind, height):
    source = type("Source", (), {"name": "test", "surfaces_at":
        lambda self, x, y: [RegisteredSurface(kind, height, (0, 0, 1), None, True, "test")]})()
    return SurfaceRegistry([source])


def test_terrain_min_z_unset_keeps_existing_registry_result():
    registry = _single_surface_registry(SurfaceKind.GROUND, -100)
    assert check_object_on_registry(obj("grounded", z=-100), registry, Tolerance(), -1000, 100) == []


def test_ground_surface_below_terrain_min_z_is_ignored():
    registry = _single_surface_registry(SurfaceKind.GROUND, -100)
    assert any(v.kind == "float" for v in check_object_on_registry(
        obj("grounded", z=-100), registry, Tolerance(), -1000, 100, terrain_min_z_cm=0))


def test_ground_surface_at_or_above_terrain_min_z_is_used():
    registry = _single_surface_registry(SurfaceKind.GROUND, 0)
    assert check_object_on_registry(obj("grounded", z=0), registry, Tolerance(), 0, 100,
                                    terrain_min_z_cm=0) == []


@pytest.mark.parametrize("value", ["0", float("nan"), float("inf"), float("-inf"), True])
def test_invalid_terrain_min_z_raises_value_error(value):
    with pytest.raises(ValueError, match="terrain_min_z_cm.*finite number"):
        validate_terrain_min_z_cm(value)
def test_stacked_box_uses_other_object_top_face():
    base = obj("base", z=0, height_cm=100)
    top = obj("top", z=100, height_cm=50)
    registry = build_surface_registry(ground(), Frame((0, 0)), objects=[base, top])
    violations = check_object_on_registry(top, registry, Tolerance(), 0, 100)
    assert not [v for v in violations if v.kind in {"float", "penetration"}]


def test_box_above_other_object_still_floats():
    base = obj("base", z=0, height_cm=100)
    top = obj("top", z=200, height_cm=50)
    registry = build_surface_registry(ground(), Frame((0, 0)), objects=[base, top])
    violations = check_object_on_registry(top, registry, Tolerance(), 0, 100)
    assert any(v.kind == "float" for v in violations)


def test_rotated_object_top_face_uses_exact_footprint():
    base = obj("base", z=0, height_cm=100, extent=(100, 100), rotation_deg=(0, 0, 45))
    top = obj("top", z=100, height_cm=50, extent=(20, 20))
    registry = build_surface_registry(ground(), Frame((0, 0)), objects=[base, top])
    assert not [v for v in check_object_on_registry(top, registry, Tolerance(), 0, 100)
                 if v.kind in {"float", "penetration"}]


def test_estimate_drawn_half_extents_from_rotated_aabb():
    geometry = footprint_world_geometry((0, 0, 0), (0, 0, 19), (1, 1, 1),
                                        (0, 0, 0), (586, 591))
    recovered = estimate_footprint_half_extent_from_aabb(
        *geometry["half_extents_cm"], 19)
    assert recovered == pytest.approx((586, 591), abs=1)


def test_rotated_stacked_building_uses_drawn_footprint_for_contact():
    base = obj("base", z=0, height_cm=100, extent=(100, 50), rotation_deg=(0, 0, 19))
    top = obj("top", z=100, height_cm=50, extent=(10, 10), rotation_deg=(0, 0, 19))
    registry = build_surface_registry(ground(), Frame((0, 0)), objects=[base, top])
    assert not [v for v in check_object_on_registry(top, registry, Tolerance(), 0, 100)
                 if v.kind in {"float", "penetration"}]


def test_aabb_only_overlap_is_not_contact_with_rotated_drawn_footprint():
    base = obj("base", z=0, height_cm=100, extent=(100, 50), rotation_deg=(0, 0, 19))
    # This location is inside the base AABB but outside its rotated rectangle.
    top = obj("top", z=100, height_cm=50, x=200, y=275, extent=(5, 5))
    registry = build_surface_registry(ground(), Frame((0, 0)), objects=[base, top])
    assert any(v.kind == "float" for v in check_object_on_registry(top, registry, Tolerance(), 0, 100))


def test_sat_touching_edges_do_not_overlap():
    assert not obb_overlap_xy_sat(obj("a", x=0, y=0, extent=(10, 10)),
                                  obj("b", x=20, y=0, extent=(10, 10)))


def test_sat_rejects_corner_only_aabb_and_accepts_true_overlap():
    footprint = obj("foot", x=0, y=0, extent=(10, 10), rotation_deg=(0, 0, 45))
    corner_only = obj("corner", x=14, y=14, extent=(5, 5), rotation_deg=(0, 0, -45))
    true_overlap = obj("overlap", x=8, y=8, extent=(5, 5), rotation_deg=(0, 0, -45))
    assert footprint.bounds_xy()[0] < corner_only.bounds_xy()[2]
    assert not obb_overlap_xy_sat(footprint, corner_only)
    assert obb_overlap_xy_sat(footprint, true_overlap)


def _rectangle_from_diagnostic(identifier, points):
    center = tuple(sum(point[index] for point in points) / 4 for index in (0, 1))
    edge_x = points[1][0] - points[0][0], points[1][1] - points[0][1]
    edge_y = points[2][0] - points[1][0], points[2][1] - points[1][1]
    half_extent = (math.hypot(*edge_x) / 2, math.hypot(*edge_y) / 2)
    angle = math.degrees(math.atan2(edge_x[1], edge_x[0]))
    return ObjectRecord(identifier, "building", (*center, 0), (0, 0, angle), (1, 1, 1),
                        footprint_half_extent_cm=half_extent, height_cm=100)


def test_sat_pair_72_from_false_positive_diagnostic_is_not_overlapping():
    # Exact reference corners for pair 72 from the diagnostic generated before the fix.
    first = _rectangle_from_diagnostic("a72", [
        (-30.79094877859954, -1.5693151935287064),
        (-18.216016418204863, -11.816433118272055),
        (-5.0330888241925855, 4.361230106076651),
        (-17.608021184587262, 14.60834803082),
    ])
    second = _rectangle_from_diagnostic("b72", [
        (-5.250460817773838, 15.39796232437424),
        (-2.413762944142082, 12.322815594758081),
        (10.646332002349109, 24.370222376145954),
        (7.809634128717352, 27.44536910576211),
    ])
    assert not obb_overlap_xy_sat(first, second)


def test_sat_true_overlap_rotated_pair_is_overlapping():
    first = obj("first", extent=(10, 4), rotation_deg=(0, 0, 27))
    second = obj("second", x=208, y=201, extent=(7, 3), rotation_deg=(0, 0, -19))
    assert obb_overlap_xy_sat(first, second)


def test_sat_accepts_fully_contained_rectangle():
    outer = obj("outer", extent=(100, 60), rotation_deg=(0, 0, 25))
    inner = obj("inner", x=203, y=196, extent=(10, 8), rotation_deg=(0, 0, 25))
    assert sat_candidate_surfaces(inner, [outer]) == [outer]


def test_zero_size_query_at_candidate_centre_is_kept():
    query = obj("query", extent=(0, 0))
    candidate = obj("candidate", extent=(10, 10))
    assert sat_candidate_surfaces(query, [candidate]) == [candidate]


def test_zero_size_query_outside_candidate_is_dropped():
    query = obj("query", x=211, extent=(0, 0))
    candidate = obj("candidate", extent=(10, 10))
    assert sat_candidate_surfaces(query, [candidate]) == []


def test_positive_area_query_keeps_true_overlap_and_drops_separated_candidate():
    query = obj("query", extent=(10, 10))
    overlap = obj("overlap", x=208, y=201, extent=(7, 3), rotation_deg=(0, 0, -19))
    separated = obj("separated", x=400, extent=(5, 5))
    assert sat_candidate_surfaces(query, [overlap, separated]) == [overlap]


def test_tree_continues_to_use_ground_surface():
    tree = obj("tree", kind="tree", z=0, height_cm=300)
    registry = build_surface_registry(ground(), Frame((0, 0)), objects=[tree])
    assert check_object_on_registry(tree, registry, Tolerance(), 0, 100) == []
