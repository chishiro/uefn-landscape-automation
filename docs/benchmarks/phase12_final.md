# Phase 12 final measurements

The previous Phase 12 measurements timed terrain generation while `tracemalloc`
was active. `tracemalloc` slows pure Python heavily, so those timings are not
comparable with the earlier `docs/benchmarks/terrain_generation.md` numbers,
which were taken without it.

Each case below was run once in a separate Python process, with a 600-second
timeout, using `time.perf_counter` only. The land mask is a disc in water with
`radius = size * 0.3`, centred at `(size - 1) / 2`.

Machine: Python 3.11.8; Windows-10-10.0.26300-SP0.

Exact commands (the current-tree command was run from the repository root;
the origin/main command was run from `main-worktree2`):

```text
python -u -c "import sys,time,platform;sys.path.insert(0,'src');from terrain_generator import generate_heightmap;print('python='+sys.version.split()[0]+' platform='+platform.platform(),flush=True);t=time.perf_counter();generate_heightmap(512,512,123,'mountains');print(f'terrain_512|{time.perf_counter()-t:.6f}',flush=True)"
python -u -c "import sys,time,platform;sys.path.insert(0,'src');from terrain_generator import generate_heightmap;print('python='+sys.version.split()[0]+' platform='+platform.platform(),flush=True);t=time.perf_counter();generate_heightmap(1024,1024,123,'mountains');print(f'terrain_1024|{time.perf_counter()-t:.6f}',flush=True)"
python -u -c "import sys,time,platform;sys.path.insert(0,'src');from shore_distance import euclidean_distance_to_land;n=512;land=[];radius=n*.3;center=(n-1)/2;[land.append([((x-center)**2+(y-center)**2<=radius**2) for x in range(n)]) for y in range(n)];print('python='+sys.version.split()[0]+' platform='+platform.platform(),flush=True);t=time.perf_counter();euclidean_distance_to_land(land,1.,1.);print(f'shore_{n}|{time.perf_counter()-t:.6f}',flush=True)"
python -u -c "import sys,time,platform;sys.path.insert(0,'src');from shore_distance import euclidean_distance_to_land;n=1024;land=[];radius=n*.3;center=(n-1)/2;[land.append([((x-center)**2+(y-center)**2<=radius**2) for x in range(n)]) for y in range(n)];print('python='+sys.version.split()[0]+' platform='+platform.platform(),flush=True);t=time.perf_counter();euclidean_distance_to_land(land,1.,1.);print(f'shore_{n}|{time.perf_counter()-t:.6f}',flush=True)"
```

| Case | Current tree (s) | origin/main (s) |
| --- | ---: | ---: |
| `generate_heightmap(512, 512, 123, "mountains")` | 19.702668 | 9.489030 |
| `generate_heightmap(1024, 1024, 123, "mountains")` | 61.633170 | 90.694225 |
| `euclidean_distance_to_land` disc 512 x 512 | 0.659925 | 1.143600 |
| `euclidean_distance_to_land` disc 1024 x 1024 | 3.861097 | 4.863139 |

Terrain generation is faster at 1024 x 1024 in the current tree, but slower at
512 x 512; no general speed-up claim is made. The distance transform is faster
in the current tree at both sizes.

## Hash check

`compare_build.py` was run with the fixed 65 x 65 mountains configuration,
seed 8, and no new keys. Every file was identical:

| File | Current tree SHA-256 | origin/main SHA-256 | Identical |
| --- | --- | --- | --- |
| `heightmap.png` | `295583632ffb55c474ff45ec3ce2426f04cca9b307074a6e8b110bf9533ee0a1` | `295583632ffb55c474ff45ec3ce2426f04cca9b307074a6e8b110bf9533ee0a1` | yes |
| `objects.json` | `75c1890fa1bc2ce1c2003321062d3c5f3c8d6ddabc10c8d2a0fab8dd3b5a8f7a` | `75c1890fa1bc2ce1c2003321062d3c5f3c8d6ddabc10c8d2a0fab8dd3b5a8f7a` | yes |
| `report.json` | `02c8c9cd09882b45276d4fd3f2ad8041bfd24ec849bc374d7483e5287dbb043a` | `02c8c9cd09882b45276d4fd3f2ad8041bfd24ec849bc374d7483e5287dbb043a` | yes |
| `report.md` | `3ed8f9900122da1ab8dda7edebfafac573ff65086d4c37ead63aa790af05fc19` | `3ed8f9900122da1ab8dda7edebfafac573ff65086d4c37ead63aa790af05fc19` | yes |

