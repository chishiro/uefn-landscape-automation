# Thermal erosion

The opt-in `erosion` object applies a deterministic, pure-Python thermal pass before water analysis and object placement. It moves material from cells whose neighbour slope exceeds the talus angle, using a fixed D8 order and fixed iteration count. Parameters are `talus_deg` (5–80), `iterations` (0–200), and `rate` (0–0.5). `transform.unit_cm` supplies the cell spacing. This is thermal erosion, not hydraulic erosion: it models granular material slumping and has no water transport or rainfall simulation.

Measured with Python 3.11.8 using:

```text
python -c "from src.terrain_generator import generate_heightmap; from src.erosion import thermal_erosion; import time, math; s=generate_heightmap(129,129,8,'mountains'); [print(i, (lambda t: (thermal_erosion(s,100,20,i,.2), time.perf_counter()-t))(time.perf_counter())) for i in (0,10,50)]"
```

Results are recorded in [benchmarks/erosion.md](benchmarks/erosion.md). Integer rounding keeps total sample mass within the documented rounding tolerance.
