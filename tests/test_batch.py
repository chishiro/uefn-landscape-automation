import json

from heightmap_png import read_heightmap, write_heightmap
from landscape_tool import main
from test_landscape_tool import config_for, sample_map


def _job_files(tmp_path, name):
    source = tmp_path / f"{name}.png"
    config = tmp_path / f"{name}.json"
    write_heightmap(source, sample_map())
    config.write_text(json.dumps(config_for()), encoding="utf-8")
    return source, config


def _manifest(tmp_path, jobs):
    path = tmp_path / "manifest.json"
    path.write_text(json.dumps({"schema_version": 1, "jobs": jobs}), encoding="utf-8")
    return path


def test_batch_two_jobs_writes_reports_and_passes(tmp_path):
    first, first_config = _job_files(tmp_path, "first")
    second, second_config = _job_files(tmp_path, "second")
    manifest = _manifest(tmp_path, [
        {"name": "first", "input": first.name, "config": first_config.name},
        {"name": "second", "input": second.name, "config": second_config.name},
    ])
    output_root = tmp_path / "batch"
    assert main(["batch", "--manifest", str(manifest), "--output-root", str(output_root)]) == 0
    report = json.loads((output_root / "batch_report.json").read_text(encoding="utf-8"))
    assert [job["status"] for job in report["jobs"]] == ["PASS", "PASS"]
    assert (output_root / "batch_report.md").exists()


def test_batch_continues_after_missing_input(tmp_path):
    source, config = _job_files(tmp_path, "good")
    manifest = _manifest(tmp_path, [
        {"name": "missing", "input": "no-such.png", "config": config.name},
        {"name": "good", "input": source.name, "config": config.name},
    ])
    output_root = tmp_path / "batch"
    assert main(["batch", "--manifest", str(manifest), "--output-root", str(output_root)]) == 1
    report = json.loads((output_root / "batch_report.json").read_text(encoding="utf-8"))
    assert report["jobs"][0]["status"] == "FAIL"
    assert report["jobs"][1]["status"] == "PASS"
    assert (output_root / "good" / "heightmap.png").exists()


def test_batch_refuses_existing_output_without_changing_heightmap(tmp_path):
    source, config = _job_files(tmp_path, "job")
    manifest = _manifest(tmp_path, [{"name": "job", "input": source.name, "config": config.name}])
    output_root = tmp_path / "batch"
    assert main(["batch", "--manifest", str(manifest), "--output-root", str(output_root)]) == 0
    output = output_root / "job" / "heightmap.png"
    before = output.read_bytes()
    assert main(["batch", "--manifest", str(manifest), "--output-root", str(output_root)]) == 1
    assert output.read_bytes() == before
    assert read_heightmap(output)[0] != read_heightmap(source)[0]
