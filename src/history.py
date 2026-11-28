"""Small in-memory undo/redo history for heightmap edits."""

class EditHistory:
    def __init__(self, state=None):
        self._past = []
        self._future = []
        if state is not None:
            self.push(state)

    @staticmethod
    def _copy(state):
        samples, records = state
        return ([list(row) for row in samples], [tuple(record) for record in records])

    def push(self, state):
        self._past.append(self._copy(state)); self._future.clear()

    def undo(self):
        if len(self._past) < 2: raise ValueError("nothing to undo")
        self._future.append(self._past.pop())
        return self.current()

    def redo(self):
        if not self._future: raise ValueError("nothing to redo")
        self._past.append(self._future.pop())
        return self.current()

    def current(self):
        if not self._past: raise ValueError("history is empty")
        return self._copy(self._past[-1])

    @property
    def can_undo(self): return len(self._past) > 1

    @property
    def can_redo(self): return bool(self._future)

    def to_dict(self):
        encode = lambda stack: [[rows, [list(item) for item in records]] for rows, records in stack]
        return {"schema_version": 1, "past": encode(self._past), "future": encode(self._future)}

    @classmethod
    def from_dict(cls, data):
        if data.get("schema_version") != 1: raise ValueError("unsupported history schema")
        result = cls()
        decode = lambda stack: [result._copy((rows, [tuple(item) for item in records])) for rows, records in stack]
        result._past, result._future = decode(data["past"]), decode(data["future"])
        return result
