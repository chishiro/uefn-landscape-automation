import json
from pathlib import Path

from landscape_tool import dimension_diagnostics, verify_orientation

ROOT = Path(__file__).resolve().parents[1]


def test_orientation_details_include_configured_and_opposite_errors():
    config = json.loads((ROOT / 'examples' / 'demo_config.json').read_text(encoding='utf-8'))
    config['landscape']['transform']['origin_xy_cm'] = [-200, -200]
    config['orientation_checks'] = [{
        'world_xy_cm': [-100, -200],
        'expected_z_cm': 259.375,
        'tolerance_cm': 0.1,
    }]
    source = [[32768 for _ in range(5)] for _ in range(5)]
    source[0][1] = 33100
    details = verify_orientation(source, config)['details']
    assert details == [{
        'world_xy_cm': [-100.0, -200.0],
        'expected_z_cm': 259.375,
        'configured_error_cm': 0.0,
        'opposite_error_cm': 259.375,
        'tolerance_cm': 0.1,
    }]


def test_dimension_diagnostics_recommended_and_warning_sizes():
    assert dimension_diagnostics(505, 505) == {
        'width': 505, 'height': 505, 'recommended': True, 'warnings': []
    }
    result = dimension_diagnostics(100, 64)
    assert result['recommended'] is False
    assert len(result['warnings']) == 2
    assert any('square' in warning for warning in result['warnings'])
    assert any('recommended' in warning for warning in result['warnings'])
