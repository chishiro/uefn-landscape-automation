import sys
sys.path.insert(0, "src")
import pytest
from history import EditHistory

def test_history_undo_redo_and_copy_round_trip():
    h = EditHistory(([[1]], [("a",)])); state = ([[2]], [("b",)])
    h.push(state); state[0][0][0] = 9
    assert h.undo() == ([[1]], [("a",)]); assert h.redo() == ([[2]], [("b",)])
    h.push(([[3]], [("c",)])); assert not h.can_redo
    assert EditHistory.from_dict(h.to_dict()).current() == ([[3]], [("c",)])
    with pytest.raises(ValueError): EditHistory().undo()

