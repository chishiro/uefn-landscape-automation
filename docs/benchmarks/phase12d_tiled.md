# Phase 12d tiled generation

Command:

```text
python -c "import sys,time;sys.path.insert(0,'src');from terrain_generator import tile_rows;from heightmap_png import write_heightmap_streamed;t=time.perf_counter();write_heightmap_streamed('phase12d-2048.png',2048,2048,tile_rows(2048,2048,8,'mountains',None,64));print('seconds',time.perf_counter()-t)"
```

Result: completed in `108.9682021999979` seconds.

Separate memory command (512 x 512, as required for the slow tracemalloc run):

```text
python -c "import sys,tracemalloc,time;sys.path.insert(0,'src');from terrain_generator import tile_rows;from heightmap_png import write_heightmap_streamed;tracemalloc.start();t=time.perf_counter();write_heightmap_streamed('phase12d-512-memory.png',512,512,tile_rows(512,512,8,'mountains',None,64));print('seconds',time.perf_counter()-t,'peak_bytes',tracemalloc.get_traced_memory()[1])"
```

Result: `seconds 172.15443809999852 peak_bytes 3368578`.

The 4096 case was not attempted.
