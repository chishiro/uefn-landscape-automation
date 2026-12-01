# Python 3.11 wheel check

```powershell
py -3.11 -m venv .venv-wheel
.venv-wheel\Scripts\python -m pip install --upgrade pip build
.venv-wheel\Scripts\python -m build --wheel
.venv-wheel\Scripts\python -m pip install --no-deps dist\*.whl
.venv-wheel\Scripts\uefn-landscape generate --input assets\input\demo_heightmap_505.png --config examples\demo_config.json --output-dir outputs\wheel-check
.venv-wheel\Scripts\uefn-landscape validate --input assets\input\demo_heightmap_505.png --candidate outputs\wheel-check\heightmap.png --config examples\demo_config.json
.venv-wheel\Scripts\uefn-landscape pipeline --help
```

This is preparation only: **not verified in UEFN**.
