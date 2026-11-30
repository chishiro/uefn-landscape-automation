"""Measured local Phase 35 A-G timings; not a UEFN measurement or gate."""
import json
import platform
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from asset_replacement import plan_replacement
from incremental_pcg import plan_incremental_regeneration
from pcg_bridge import BridgeRegion
from terrain_generator import generate_heightmap
from terrain_suitability import rank_regions
from world_audit import audit_diff
from world_health import world_health_check
from seam_check import check_seams


def inputs():
    terrain = generate_heightmap(128, 128, 3501, 'plains')
    placements = [{'stable_id': f'p{i:04d}', 'x_cm': (i % 50) * 100, 'y_cm': (i // 50) * 100,
                   'managed_by': 'pcg', 'asset_id': 'old'} for i in range(2000)]
    return terrain, placements


def stages(terrain, placements):
    flat = [[0] * 128 for _ in range(128)]
    region = {'min_x_cm': 0, 'min_y_cm': 0, 'max_x_cm': 1000, 'max_y_cm': 1000}
    return {
        'A': lambda: audit_diff({'add': {'x': {'owner': 'GENERATED'}}}, None, [], None),
        'B': lambda: rank_regions(height_cm=terrain, slope_deg=flat, water_mask=[[False] * 128 for _ in range(128)],
                                   road_mask_or_none=None, cell_x_cm=100, cell_y_cm=100, window_cells=2,
                                   max_slope_deg=90, max_relief_cm=65535, top_n=5),
        'C': lambda: check_seams([1, 2, 3], [1, 2, 3], [0, 0], 0),
        'D': lambda: generate_heightmap(128, 128, 3502, 'plains'),
        'E': lambda: world_health_check({'terrain': True}, {'assets': {}}, placements, {}),
        'F': lambda: plan_replacement(placements, 'old', 'new', {'new': {'pivot_cm': [0, 0, 0], 'dimensions_cm': [100, 100, 100], 'collision': 'box'}}, lambda x, y: 0, 1, 1),
        'G': lambda: plan_incremental_regeneration(BridgeRegion(0, 0, 1000, 1000), placements, [], 1, 1),
    }


def main():
    terrain, placements = inputs(); results = {}
    for name, action in stages(terrain, placements).items():
        samples = []
        for _ in range(3):
            start = time.perf_counter(); action(); samples.append(time.perf_counter() - start)
        results[name] = {'median_seconds': statistics.median(samples), 'min_seconds': min(samples), 'max_seconds': max(samples)}
    data = {'label': 'measured, local, single machine; not a UEFN measurement; not a gate',
            'terrain_size': [128, 128], 'placement_count': 2000, 'repeats': 3,
            'python': platform.python_version(), 'platform': platform.platform(), 'stages': results}
    out = ROOT / 'docs' / 'benchmarks' / 'phase35.json'; out.write_text(json.dumps(data, indent=2) + '\n', encoding='utf-8')
    lines = ['# Phase 35 measured timings', '', 'Measured locally on a single machine; not a UEFN measurement and not a gate.', '',
             f"Python {data['python']}; platform `{data['platform']}`; fixed synthetic inputs: 128 × 128 terrain, 2000 placements; 3 repeats.", '',
             '| Stage | Median (s) | Min (s) | Max (s) |', '|---|---:|---:|---:|']
    lines += [f"| {k} | {v['median_seconds']:.9f} | {v['min_seconds']:.9f} | {v['max_seconds']:.9f} |" for k, v in results.items()]
    (ROOT / 'docs' / 'benchmarks' / 'phase35.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print(json.dumps(data, indent=2))


if __name__ == '__main__': main()
