import importlib.util
import math
from pathlib import Path

import pytest
from world_model import ObjectRecord

spec = importlib.util.spec_from_file_location("sat_contact_accuracy", Path(__file__).parents[1] / "benchmarks" / "sat_contact_accuracy.py")
benchmark = importlib.util.module_from_spec(spec)
spec.loader.exec_module(benchmark)


def rectangle(ident, x, y, angle=0, half=(1, 1)):
    return ObjectRecord(ident, "building", (x, y, 0), (0, 0, angle), (1, 1, 1),
                        footprint_half_extent_cm=half, height_cm=100)


def test_exact_reference_separated_rectangles_have_zero_area():
    assert benchmark.intersection_area_cm2(rectangle("a", 0, 0), rectangle("b", 3, 0)) == 0


def test_exact_reference_45_degree_square_known_area():
    area = benchmark.intersection_area_cm2(rectangle("a", 0, 0), rectangle("b", 0, 0, angle=45))
    assert area == pytest.approx(8 * math.sqrt(2) - 8, abs=1e-12)


def test_exact_reference_touching_edges_have_zero_area():
    assert benchmark.intersection_area_cm2(rectangle("a", 0, 0), rectangle("b", 2, 0)) == 0


def test_exact_reference_contained_square_has_smaller_area():
    assert benchmark.intersection_area_cm2(rectangle("a", 0, 0, half=(2, 2)),
                                           rectangle("b", 0, 0, half=(1, 1))) == pytest.approx(4)
