"""Contrast checks for the generated RGB Phase 22-5 preview PNGs."""
from pathlib import Path
import math
import struct
import zlib

ROOT = Path(__file__).resolve().parents[1]


def _luminances(path):
    blob = path.read_bytes()
    assert blob[:8] == b"\x89PNG\r\n\x1a\n"
    offset = 8
    idat = bytearray()
    width = height = None
    while offset < len(blob):
        size = struct.unpack_from(">I", blob, offset)[0]
        kind = blob[offset + 4:offset + 8]
        payload = blob[offset + 8:offset + 8 + size]
        offset += size + 12
        if kind == b"IHDR":
            width, height, depth, colour, _, _, interlace = struct.unpack(">IIBBBBB", payload)
            assert (depth, colour, interlace) == (8, 2, 0)
        elif kind == b"IDAT":
            idat.extend(payload)
        elif kind == b"IEND":
            break
    raw = zlib.decompress(idat)
    stride = width * 3
    return [0.2126 * raw[row * (stride + 1) + 1 + 3 * col]
            + 0.7152 * raw[row * (stride + 1) + 2 + 3 * col]
            + 0.0722 * raw[row * (stride + 1) + 3 + 3 * col]
            for row in range(height) for col in range(width)]


def test_phase225_preview_contrast():
    for name in ("phase225_before.png", "phase225_after.png", "phase225_difference.png"):
        values = _luminances(ROOT / "docs/images" / name)
        mean = sum(values) / len(values)
        deviation = math.sqrt(sum((value - mean) ** 2 for value in values) / len(values))
        assert deviation >= 25, (name, deviation)
        assert 60 <= mean <= 200, (name, mean)
