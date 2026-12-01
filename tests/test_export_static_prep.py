from pathlib import Path
from uefn_static import validate_package_static
def test_static_checker_has_requested_checks(tmp_path: Path):
    (tmp_path / "manifest.json").write_text('{"schema_version":1,"verified_in_uefn":false,"files":{}}')
    result = validate_package_static(tmp_path)
    assert set(result["checks"]) == {"required_files", "dimensions", "coordinate_bounds", "allowed_names", "sidecar_records"}
    assert all(item["status"] == "fail" for item in result["checks"].values())
