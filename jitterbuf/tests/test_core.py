import math

import pytest

import jitterbuf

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


def _j():
    return jitterbuf.JitterBuf(40.0, 100.0)

CASES = [
    ('push_float', lambda: isinstance(_j().push(20.0), float)),
    ('level_after_push', lambda: (_j().push(20.0), _j().level())[1] == 20.0),
    ('cap_holds', lambda: ([_j().push(20.0) for _ in range(10)], _j().level())[1] <= 100.0),
    ('dropped_counts', lambda: ([_j().push(20.0) for _ in range(10)], _j().dropped())[1] >= 1),
    ('play_consumes', lambda: (_j().push(20.0), _j().play(0.0))[1] >= 1),
    ('play_empty', lambda: _j().play(0.0) == 0),
    ('underrun_on_empty', lambda: (_j().play(0.0), _j().underruns())[1] == 1),
    ('level_drops', lambda: (_j().push(40.0), _j().play(0.0), _j().level())[2] < 40.0),
    ('bad_ms', lambda: (_j().level(), _raises(lambda: _j().push(0.0)))[1]),
    ('nan_ms', lambda: (_j().level(), _raises(lambda: _j().push(float('nan'))))[1]),
    ('bad_range', lambda: (_j().level(), _raises(lambda: jitterbuf.JitterBuf(120.0, 100.0)))[1]),
    ('time_regress', lambda: (_j().push(20.0), _j().play(5.0), _raises(lambda: _j().play(1.0)))[2]),
    ('deterministic', lambda: (_j().push(20.0) == _j().push(20.0))),
    ('level_nonneg', lambda: ([_j().push(20.0) for _ in range(3)], _j().level())[1] >= 0.0),
    ('perf_200k', lambda: _under(lambda: [(_j().push(20.0), _j().play(float(i))) for i in range(200000)], 0.2)),
]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
