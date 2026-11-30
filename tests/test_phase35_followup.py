import hashlib
import json
import subprocess
import sys

from world_build import build_world


ROOT = __import__('pathlib').Path(__file__).parents[1]
CLI = ROOT / 'src' / 'landscape_tool.py'


def request():
    return {
        'changed_region': {'min_x_cm': 0, 'min_y_cm': 0, 'max_x_cm': 10, 'max_y_cm': 10},
        'dependency_regions': [],
        'placements': [
            {'stable_id': 'updated', 'x_cm': 5, 'y_cm': 6, 'managed_by': 'pcg'},
            {'stable_id': 'kept', 'x_cm': 100, 'y_cm': 100, 'managed_by': 'pcg'},
        ],
        'revision': 1, 'expected_revision': 1,
    }


def run(tmp_path, *extra):
    path = tmp_path / 'request.json'
    path.write_text(json.dumps(request()), encoding='utf-8')
    return subprocess.run([sys.executable, str(CLI), 'incremental-pcg', '--request', str(path), *extra],
                          cwd=ROOT, capture_output=True, text=True)


def test_incremental_default_is_compact_and_flag_adds_coordinates(tmp_path):
    default = run(tmp_path)
    assert default.returncode == 0
    entry = json.loads(default.stdout)['regenerate'][0]
    assert 'x_cm' not in entry and 'y_cm' not in entry
    flagged = run(tmp_path, '--include-coordinates')
    assert flagged.returncode == 0
    entry = json.loads(flagged.stdout)['regenerate'][0]
    assert entry['x_cm'] == 5.0 and entry['y_cm'] == 6.0


def test_flagged_plan_is_accepted_by_preview_3d(tmp_path):
    build = tmp_path / 'build'
    build_world({'schema_version': 1, 'seed': 3, 'width': 33, 'height': 33,
                 'terrain': {'type': 'mountains'}, 'transform': {'origin_xy_cm': [-1600, -1600], 'unit_cm': 100,
                 'location_z_cm': 0, 'scale_xyz_cm': [100, 100, 100]}, 'sea_level_sample': -100000,
                 'tolerance_overrides': {'tree': {'max_slope_deg': 90, 'max_float_cm': 50}},
                 'placements': [{'kind': 'tree', 'count': 1, 'footprint_half_extent_cm': [20, 20],
                 'min_spacing_cm': 200, 'min_water_margin_cm': 0,
                 'tolerance': {'max_slope_deg': 90, 'max_float_cm': 50}}]}, build)
    plan = json.loads(run(tmp_path, '--include-coordinates').stdout)
    diff = tmp_path / 'diff.json'; diff.write_text(json.dumps(plan), encoding='utf-8')
    output = tmp_path / 'preview.html'
    result = subprocess.run([sys.executable, str(CLI), 'preview-3d', '--build-dir', str(build),
                             '--output', str(output), '--max-grid', '16', '--diff-plan', str(diff)],
                            cwd=ROOT, capture_output=True, text=True)
    assert result.returncode == 0 and output.exists()
    assert 'updated' in output.read_text(encoding='utf-8')


def test_default_preview_hash_uses_existing_invariance_fixture(tmp_path):
    from test_phase34_usability import _build
    build = _build(tmp_path)
    output = tmp_path / 'default.html'
    result = subprocess.run([sys.executable, str(CLI), 'preview-3d', '--build-dir', str(build),
                             '--output', str(output), '--max-grid', '16'], cwd=ROOT,
                            capture_output=True, text=True)
    assert result.returncode == 0
    expected = '2c4b0b276e4154702bb8c065bf095b21417270ee8ddc79954e9e8d0acbab23e7'
    assert hashlib.sha256(output.read_bytes()).hexdigest() == expected
