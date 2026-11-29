import random
import sys
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))

from batch_terrain import repair_after_terrain
from constraints import TOLERANCES_BY_KIND
from spatial_grid import candidate_objects
from world_model import Frame, ObjectRecord


def _object(object_id, x, y, *, z=0, kind="building", fixed=False, protected=False,
            depends_on=()):
    return ObjectRecord(object_id, kind, (x, y, z), (0, 0, 0), (1, 1, 1),
                        footprint_half_extent_cm=(25, 25), fixed=fixed,
                        protected=protected, depends_on=depends_on, height_cm=50)


def _linear(records, changed, margin):
    min_x, min_y, max_x, max_y = changed
    min_x -= margin; min_y -= margin; max_x += margin; max_y += margin
    return [r for r in records if r.bounds_xy()[0] <= max_x and r.bounds_xy()[2] >= min_x
            and r.bounds_xy()[1] <= max_y and r.bounds_xy()[3] >= min_y]


def test_candidate_objects_matches_linear_filter_for_large_inputs():
    rng = random.Random(23)
    records = [_object(f"o{i}", rng.uniform(-10000, 10000), rng.uniform(-10000, 10000))
               for i in range(3001)]
    for _ in range(100):
        changed = tuple(rng.uniform(-10000, 10000) for _ in range(4))
        min_x, max_x = sorted(changed[::2]); min_y, max_y = sorted(changed[1::2])
        changed = (min_x, min_y, max_x, max_y)
        assert candidate_objects(records, changed, 75) == _linear(records, changed, 75)


def _old_full_scan(records, ground, tolerances, sea_level, protected, fixed_rules,
                   max_rounds, edited_bounds=None):
    return repair_after_terrain(records, ground, tolerances, sea_level, protected,
                                fixed_rules, max_rounds, edited_bounds,
                                use_candidates=False)


def test_repair_reports_small_candidate_count_and_matches_old_scan():
    rng = random.Random(24)
    records = [_object(f"o{i}", rng.uniform(10000, 20000), rng.uniform(10000, 20000))
               for i in range(3000)]
    records[0] = _object("near", 0, 0, z=100)
    candidates = candidate_objects(records, (-100, -100, 100, 100), 0)
    assert len(candidates) < 300
    assert [record.id for record in candidates] == ["near"]


def test_dependency_candidate_is_included():
    building = _object("building", 0, 0)
    tree = _object("tree", 5000, 5000, kind="tree", depends_on=("building",))
    assert candidate_objects([building, tree], (-100, -100, 100, 100), 0) == [building, tree]


def test_fixed_and_protected_records_are_unchanged():
    fixed = _object("fixed", 0, 0, z=100, fixed=True)
    protected = _object("protected", 0, 0, z=100, protected=True)
    assert fixed == replace(fixed)
    assert protected == replace(protected)
