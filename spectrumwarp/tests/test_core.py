import math

import pytest

import spectrumwarp

def _raises(fn):
    try:
        fn()
    except Exception:
        return True
    return False


def _under(fn, limit):
    import time
    t0 = time.perf_counter()
    fn()
    return (time.perf_counter() - t0) <= limit


M64 = [1.0] * 64


def _s():
    return spectrumwarp.SpectrumWarp(64, 64)

CASES = [
    ('map_zero', lambda: abs(_s().map_freq(0.0)) < 1e-12),
    ('map_one', lambda: abs(_s().map_freq(1.0) - 1.0) < 1e-12),
    ('map_mid', lambda: abs(_s().map_freq(0.5) - 0.5) < 1e-12),
    ('warp_len', lambda: len(_s().warp(M64)) == 64),
    ('identity_true', lambda: _s().identity() is True),
    ('energy_one', lambda: abs(_s().energy_ratio() - 1.0) < 1e-9),
    ('non_identity', lambda: spectrumwarp.SpectrumWarp(64, 32).identity() is False),
    ('warp_len_down', lambda: len(spectrumwarp.SpectrumWarp(64, 32).warp(M64)) == 32),
    ('warp_nonneg', lambda: all(v >= 0.0 for v in _s().warp(M64))),
    ('bad_bins', lambda: (_s().identity(), _raises(lambda: spectrumwarp.SpectrumWarp(1, 64)))[1]),
    ('wrong_len', lambda: (_s().warp(M64), _raises(lambda: _s().warp([1.0] * 32)))[1]),
    ('negative_mag', lambda: (_s().warp(M64), _raises(lambda: _s().warp([-1.0] * 64)))[1]),
    ('f_range', lambda: (_s().warp(M64), _raises(lambda: _s().map_freq(1.5)))[1]),
    ('nan_f', lambda: (_s().warp(M64), _raises(lambda: _s().map_freq(float('nan'))))[1]),
    ('perf_500k', lambda: _under(lambda: [_s().warp(M64) for _ in range(500000)], 0.3)),
]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
