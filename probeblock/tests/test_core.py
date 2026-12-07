import math

import pytest

import probeblock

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


def _p():
    return probeblock.ProbeBlock(50.0)

CASES = [
    ('add_bool', lambda: isinstance(_p().add('a', 0.0, 0.0, 0.0, 0.5), bool)),
    ('link_bool', lambda: (_p().add('a', 0.0, 0.0, 0.0, 0.5), _p().add('b', 10.0, 0.0, 0.0, 0.5), _p().link('a', 'b'))[2] is True),
    ('not_blocked', lambda: (_p().add('a', 0.0, 0.0, 0.0, 0.5), _p().add('b', 10.0, 0.0, 0.0, 0.5), _p().link('a', 'b'), _p().blocked('a', 'b'))[3] is False),
    ('blocked_by_ball', lambda: (_p().add('a', 0.0, 0.0, 0.0, 0.5), _p().add('b', 10.0, 0.0, 0.0, 0.5), _p().add('c', 5.0, 0.0, 0.0, 1.0), _p().link('a', 'b'), _p().blocked('a', 'b'))[4] is True),
    ('weight_value', lambda: (_p().add('a', 0.0, 0.0, 0.0, 0.5), _p().add('b', 4.0, 0.0, 0.0, 0.5), _p().link('a', 'b'), abs(_p().weight('a', 'b') - 0.25) < 1e-9)[3]),
    ('weight_blocked', lambda: (_p().add('a', 0.0, 0.0, 0.0, 0.5), _p().add('b', 10.0, 0.0, 0.0, 0.5), _p().add('c', 5.0, 0.0, 0.0, 1.0), _p().link('a', 'b'), _p().weight('a', 'b'))[4] == 0.0),
    ('normalize_one', lambda: (_p().add('a', 0.0, 0.0, 0.0, 0.5), _p().add('b', 4.0, 0.0, 0.0, 0.5), _p().link('a', 'b'), abs(_p().normalize('a') - 1.0) < 1e-9)[3]),
    ('normalize_zero', lambda: (_p().add('a', 0.0, 0.0, 0.0, 0.5), _p().normalize('a'))[1] == 0.0),
    ('dup_add', lambda: (_p().add('a', 0.0, 0.0, 0.0, 0.5), _p().add('a', 1.0, 0.0, 0.0, 0.5))[1] is False),
    ('empty_site', lambda: (_p().add('a', 0.0, 0.0, 0.0, 0.5), _raises(lambda: _p().add('', 0.0, 0.0, 0.0, 0.5)))[1]),
    ('bad_radius', lambda: (_p().add('a', 0.0, 0.0, 0.0, 0.5), _raises(lambda: _p().add('b', 1.0, 0.0, 0.0, 0.0)))[1]),
    ('unknown_site', lambda: (_p().add('a', 0.0, 0.0, 0.0, 0.5), _raises(lambda: _p().link('a', 'zz')))[1]),
    ('self_block', lambda: (_p().add('a', 0.0, 0.0, 0.0, 0.5), _raises(lambda: _p().blocked('a', 'a')))[1]),
    ('bad_threshold', lambda: (_p().normalize('a'), _raises(lambda: probeblock.ProbeBlock(0.0)))[1]),
    ('perf_100k', lambda: _under(lambda: ([_p().add('p%d' % i, float(i), 0.0, 0.0, 0.2) for i in range(100)] and [_p().link('p0', 'p%d' % i) for i in range(1, 100)] and [_p().normalize('p0') for _ in range(100000)] and 1), 0.3)),
]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
