# Phase 12c repeated terrain timings

Each case was run five times in separate Python processes using
`time.perf_counter` only. Each process had a 600-second timeout; no run timed
out. The origin/main comparison used a detached `git clone --no-local` checked
out at `a745fec3adb54348cf1f24fe61f61567260365ae`.

Machine: Python 3.11.8; Windows-10-10.0.26300-SP0; current commit and origin/main both `a745fec3adb54348cf1f24fe61f61567260365ae`.

Exact command (run from each tree; `ROOT` was the current repository or the
detached clone respectively):

```powershell
$code = 'import sys,time;sys.path.insert(0,"src");from terrain_generator import generate_heightmap; n=int(sys.argv[1]); t=time.perf_counter(); generate_heightmap(n,n,123,"mountains"); print(f"{n}|{time.perf_counter()-t:.9f}",flush=True)'; foreach ($n in 512,1024) { foreach ($i in 1..5) { python -u -c $code $n } }
```

| Case | Tree | Repeat 1 (s) | Repeat 2 (s) | Repeat 3 (s) | Repeat 4 (s) | Repeat 5 (s) | Median (s) | Min (s) | Spread (max-min, s) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `generate_heightmap(512, 512, 123, "mountains")` | current | 19.899488600 | 20.293420000 | 19.189076300 | 22.508007300 | 18.339075600 | 19.899488600 | 18.339075600 | 4.168931700 |
| same | origin/main | 58.195901100 | 64.913342600 | 87.913257800 | 69.241412800 | 23.392656400 | 64.913342600 | 23.392656400 | 64.520601400 |
| `generate_heightmap(1024, 1024, 123, "mountains")` | current | 65.044221400 | 93.599656200 | 218.998141300 | 60.027064700 | 130.959823200 | 93.599656200 | 60.027064700 | 158.971076600 |
| same | origin/main | 39.620095300 | 21.177438400 | 18.974424500 | 18.291992300 | 18.981619300 | 18.981619300 | 18.291992300 | 21.328103000 |

The medians differ by 45.013854 s at 512² and 74.618037 s at 1024². No
speed-up is claimed: in neither case does the median difference exceed the
spread of the repeats.
