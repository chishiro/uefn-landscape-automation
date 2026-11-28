import copy

from constraints import Tolerance, check_collisions
from fit import best_fit_base_height, resolve_collisions_xy
from world_model import Bounds, ObjectRecord


def obj(object_id, x=0, y=0, extent=(50, 50), fixed=False, protected=False):
    return ObjectRecord(object_id, "building", (x, y, 0), (0, 0, 0), (1, 1, 1),
                        footprint_half_extent_cm=extent, height_cm=100,
                        fixed=fixed, protected=protected)


def test_best_fit_flat_ground():
    result = best_fit_base_height(obj("a"), lambda x, y: 25, Tolerance(), 25)
    assert result["base_height_cm"] == 25 and result["feasible"]


def test_best_fit_ramp_reports_infeasible_contact():
    result = best_fit_base_height(obj("a", extent=(100, 0)), lambda x, y: x,
                                  Tolerance(max_penetration_cm=0, max_float_cm=0, min_contact_ratio=1), 50)
    assert not result["feasible"] and result["contact_ratio"] == 1 / 5


def test_resolver_separates_and_reports_iterations():
    result = resolve_collisions_xy([obj("a"), obj("b", x=50)], {}, step_cm=1)
    assert result["resolved"] and result["iterations"] > 0
    assert not check_collisions(result["records"])


def test_fixed_and_protected_objects_are_never_moved():
    fixed = obj("fixed", fixed=True)
    protected = obj("protected", x=50, protected=True)
    result = resolve_collisions_xy([fixed, protected], {}, max_iterations=2)
    assert result["records"] == [fixed, protected]


def test_unresolved_at_iteration_cap():
    result = resolve_collisions_xy([obj("a", fixed=True), obj("b", x=50, fixed=True),
                                    obj("c", x=100, fixed=True)], {}, max_iterations=5)
    assert result["iterations"] == 5 and result["unresolved_ids"] and not result["resolved"]


def test_resolver_does_not_mutate_inputs():
    records = [obj("a"), obj("b", x=50)]
    before = copy.deepcopy(records)
    resolve_collisions_xy(records, {}, step_cm=1)
    assert records == before
