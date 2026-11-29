from pathlib import Path
import ast


ROOT = Path(__file__).parents[1]


def test_batch_docs_commands_exist_and_error_codes_are_documented():
    docs = (ROOT / "docs" / "BATCH_EDIT.md").read_text(encoding="utf-8")
    source = (ROOT / "src" / "landscape_tool.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    commands = {node.args[0].value for node in ast.walk(tree) if isinstance(node, ast.Call) and getattr(node.func, "attr", "") == "add_parser" and node.args and isinstance(node.args[0], ast.Constant)}
    assert "batch-edit" in commands
    assert '"batch-edit-undo", "batch-edit-redo"' in source
    for code in ("invalid_json", "invalid_argument", "io_error", "revision_conflict", "unknown_operation", "unknown_id", "duplicate_id", "fixed_object", "protected_region", "protected_intrusion", "constraint_violation", "unresolved_constraint", "neighbour_changed"):
        assert code in docs
