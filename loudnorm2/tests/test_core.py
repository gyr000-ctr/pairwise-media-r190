import math

import pytest

import loudnorm2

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


def _l():
    return loudnorm2.LoudNorm2(-16.0, -40.0, 12.0)

CASES = [
    ('push_bool', lambda: isinstance(_l().push([0.5] * 100), bool)),
    ('loud_counts', lambda: (_l().push([0.5] * 100), _l().blocks())[1] == 1),
    ('silent_gated', lambda: (_l().push([0.0] * 100), _l().blocks())[1] == 0),
    ('gain_bounded', lambda: (_l().push([0.5] * 100), _l().gain() <= _l().ceiling())[1]),
    ('ceiling_value', lambda: abs(_l().ceiling() - 12.0) < 1e-9),
    ('gain_monotone', lambda: (lambda x: (x.push([0.1] * 100), x.gain(), x.push([0.9] * 100), x.gain())[3] <= (x.push([0.1] * 100), x.gain())[1])(loudnorm2.LoudNorm2(-16.0, -40.0, 12.0))),
    ('gain_negative', lambda: (_l().push([0.01] * 100), _l().gain())[1] <= 0.0),
    ('blocks_accumulate', lambda: (_l().push([0.5] * 100), _l().push([0.6] * 100), _l().blocks())[2] == 2),
    ('bad_target', lambda: (_l().blocks(), _raises(lambda: loudnorm2.LoudNorm2(0.0, -40.0, 12.0)))[1]),
    ('bad_gate', lambda: (_l().blocks(), _raises(lambda: loudnorm2.LoudNorm2(-16.0, 0.0, 12.0)))[1]),
    ('bad_ceiling', lambda: (_l().blocks(), _raises(lambda: loudnorm2.LoudNorm2(-16.0, -40.0, -20.0)))[1]),
    ('empty_block', lambda: (_l().push([]), _raises(lambda: _l().push([])))[1]),
    ('nan_sample', lambda: (_l().push([0.5]), _raises(lambda: _l().push([float('nan')])))[1]),
    ('deterministic', lambda: (_l().push([0.5] * 10) == _l().push([0.5] * 10))),
    ('perf_1m', lambda: _under(lambda: _l().push([0.5] * 1000000), 0.3)),
]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
