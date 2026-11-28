import binascii
import re
import struct
import zlib

import pytest

from heightmap_png import (SIGNATURE, _chunk, read_heightmap,
                           read_heightmap_with_depth, write_heightmap)


def _write_8bit_png(path, samples, interlace=0):
    height, width = len(samples), len(samples[0])
    passes = ((0, 0, 8, 8), (4, 0, 8, 8), (0, 4, 4, 8),
              (2, 0, 4, 4), (0, 2, 2, 4), (1, 0, 2, 2), (0, 1, 1, 2))
    active = ((0, 0, 1, 1),) if not interlace else passes
    rows = []
    for x_start, y_start, x_step, y_step in active:
        pass_width = (width - x_start + x_step - 1) // x_step
        pass_height = (height - y_start + y_step - 1) // y_step
        if pass_width <= 0 or pass_height <= 0:
            continue
        for pass_row in range(pass_height):
            y = y_start + pass_row * y_step
            rows.append(b'\x00' + bytes(samples[y][x_start + column * x_step]
                                       for column in range(pass_width)))
    ihdr = struct.pack('>IIBBBBB', width, height, 8, 0, 0, 0, interlace)
    path.write_bytes(SIGNATURE + _chunk(b'IHDR', ihdr)
                     + _chunk(b'IDAT', zlib.compress(b''.join(rows)))
                     + _chunk(b'IEND', b''))


def test_png8_requires_opt_in_and_scales_samples(tmp_path):
    path = tmp_path / 'height8.png'
    source = [[0, 1, 127], [128, 254, 255]]
    _write_8bit_png(path, source)
    message = '8-bit PNG input requires input.allow_8bit_scaling true in the job config (samples are scaled x257). Preferably export 16-bit grayscale PNG.'
    with pytest.raises(ValueError, match='^' + re.escape(message) + '$'):
        read_heightmap_with_depth(path, False)
    decoded, _, depth = read_heightmap_with_depth(path, True)
    assert decoded == [[value * 257 for value in row] for row in source]
    assert depth == 8


def test_adam7_png8_matches_non_interlaced_samples(tmp_path):
    source = [[(y * 31 + x) % 256 for x in range(9)] for y in range(7)]
    interlaced, normal = tmp_path / 'interlaced8.png', tmp_path / 'normal8.png'
    _write_8bit_png(interlaced, source, interlace=1)
    _write_8bit_png(normal, source)
    assert read_heightmap_with_depth(interlaced, True)[0] == read_heightmap_with_depth(normal, True)[0]


def _write_adam7_png(path, samples):
    height = len(samples)
    width = len(samples[0])
    passes = ((0, 0, 8, 8), (4, 0, 8, 8), (0, 4, 4, 8),
              (2, 0, 4, 4), (0, 2, 2, 4), (1, 0, 2, 2), (0, 1, 1, 2))
    scanlines = []
    for x_start, y_start, x_step, y_step in passes:
        pass_width = (width - x_start + x_step - 1) // x_step
        pass_height = (height - y_start + y_step - 1) // y_step
        if pass_width <= 0 or pass_height <= 0:
            continue
        for pass_row in range(pass_height):
            y = y_start + pass_row * y_step
            row = [samples[y][x_start + column * x_step]
                   for column in range(pass_width)]
            scanlines.append(b'\x00' + struct.pack(f'>{pass_width}H', *row))
    ihdr = struct.pack('>IIBBBBB', width, height, 16, 0, 0, 0, 1)
    path.write_bytes(SIGNATURE + _chunk(b'IHDR', ihdr)
                     + _chunk(b'IDAT', zlib.compress(b''.join(scanlines)))
                     + _chunk(b'IEND', b''))


def test_png16_round_trip_and_sha(tmp_path):
    source = [[0, 1, 32768, 65535], [10, 11, 12, 13], [64500, 32000, 120, 400]]
    path = tmp_path / 'height.png'
    write_heightmap(path, source)
    decoded, digest = read_heightmap(path)
    assert decoded == source
    assert len(digest) == 64
    assert path.read_bytes()[:8] == b'\x89PNG\r\n\x1a\n'


def test_adam7_png_matches_non_interlaced_samples_and_sha(tmp_path):
    source = [[y * 1000 + x for x in range(9)] for y in range(7)]
    interlaced = tmp_path / 'interlaced.png'
    normal = tmp_path / 'normal.png'
    _write_adam7_png(interlaced, source)
    write_heightmap(normal, source)
    decoded, digest = read_heightmap(interlaced)
    assert decoded == read_heightmap(normal)[0]
    assert digest == __import__('hashlib').sha256(interlaced.read_bytes()).hexdigest()


def test_adam7_truncated_idat_is_rejected(tmp_path):
    path = tmp_path / 'truncated.png'
    _write_adam7_png(path, [[x + y for x in range(9)] for y in range(7)])
    data = bytearray(path.read_bytes())
    idat = data.index(b'IDAT')
    length = struct.unpack('>I', data[idat - 4:idat])[0]
    payload = data[idat + 4:idat + 4 + length - 1]
    replacement = (struct.pack('>I', len(payload)) + b'IDAT' + payload
                   + struct.pack('>I', binascii.crc32(b'IDAT' + payload) & 0xffffffff))
    data[idat - 4:idat + 12 + length] = replacement
    path.write_bytes(data)
    with pytest.raises(ValueError, match='Truncated PNG|decompress|scanline'):
        read_heightmap(path)


def test_png_crc_failure(tmp_path):
    path = tmp_path / 'height.png'
    write_heightmap(path, [[1, 2], [3, 4]])
    payload = bytearray(path.read_bytes())
    payload[20] ^= 0x01
    path.write_bytes(payload)
    with pytest.raises(ValueError, match='CRC'):
        read_heightmap(path)


def test_reject_wrong_png_bit_depth(tmp_path):
    path = tmp_path / 'height.png'
    write_heightmap(path, [[1, 2], [3, 4]])
    data = bytearray(path.read_bytes())
    # Intentionally modify the bit-depth field and fix the IHDR CRC to verify format validation.
    data[24] = 8
    import binascii
    crc = binascii.crc32(data[12:29]) & 0xFFFFFFFF
    data[29:33] = struct.pack('>I', crc)
    path.write_bytes(data)
    with pytest.raises(ValueError, match='16-bit'):
        read_heightmap(path)


def test_reject_out_of_range_heightmap(tmp_path):
    with pytest.raises(ValueError, match='unsigned 16-bit'):
        write_heightmap(tmp_path / 'x.png', [[-1, 2], [4, 65536]])
