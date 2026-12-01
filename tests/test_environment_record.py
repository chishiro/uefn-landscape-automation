import json, subprocess, sys
from pathlib import Path
def test_environment_record_keys():
    data = json.loads(subprocess.check_output([sys.executable, "scripts/record_environment.py"], text=True))
    assert {"cpu", "ram_bytes", "os", "python", "numpy_present", "scipy_present"} <= data.keys()
