"""Golden samples from the pre-routing terrain generator (65x33, big-endian u16)."""
import hashlib
import struct

import pytest

from terrain_generator import generate_heightmap, generate_rows


@pytest.mark.parametrize('terrain,seed,digest', [
    ('desert', 19, '69df280dc740e0cf4ca52c2fdfbce0c7559a310b8ca424201d03065435fe0398'),
    ('desert', -7, '7aab8fb9607f312dcae97d33500d653d06afe678eea77f9b7e5b7435ab4e3f63'),
    ('desert', 2**80+7, '475744557fdb9521f5bfeb55bbd0e72d59d9c4b21811a6dd34977e4803ddc0ac'),
    ('cliffs', 19, '457920af2b335a0ad2370c3ff0354bf9fbfd9bf04ac2c68b46de36aa3403aad5'),
    ('cliffs', -7, 'f0d724bc8010f7b84f3babf90a5f7d41a6090822754bb0ed81e4a23188aef29b'),
    ('cliffs', 2**80+7, '200c696f0b4ae2aa310a2cb4f6b738bbec8d608cdfed5504ec3ce2e9c25edb79'),
])
@pytest.mark.parametrize('backend', ['python', 'numpy'])
def test_legacy_samples(terrain, seed, digest, backend):
    if backend == 'numpy':
        pytest.importorskip('numpy')
    grid = generate_heightmap(65, 33, seed, terrain, noise_backend=backend)
    assert hashlib.sha256(b''.join(struct.pack('>H', v) for row in grid for v in row)).hexdigest() == digest


@pytest.mark.parametrize('terrain', ['cliffs', 'desert', 'hills'])
@pytest.mark.parametrize('size', [(2, 2), (33, 65), (65, 65)])
def test_custom_parameters_and_partial_rows(terrain, size):
    pytest.importorskip('numpy')
    w, h = size
    params = {'frequency': 3.7, 'octaves': 3, 'x_stretch': .37,
              'relief_samples': 22000, 'base_sample': 31000}
    expected = generate_heightmap(w, h, -31, terrain, params, noise_backend='python')
    assert generate_heightmap(w, h, -31, terrain, params, noise_backend='numpy') == expected
    for start, stop in [(0, 0), (0, 1), (1, h), (h, h)]:
        assert generate_rows(w, h, -31, terrain, params, start, stop, 'numpy') == expected[start:stop]
