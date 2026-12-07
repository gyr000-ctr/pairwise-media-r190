import math

import pytest

import decalsolve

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


def _d():
    return decalsolve.DecalSolve(8)

CASES = [
    ('push_bool', lambda: isinstance(_d().push('a', 0, 0, 1, 1, 0.5), bool)),
    ('owner_assigned', lambda: (_d().push('a', 0, 0, 1, 1, 0.5), _d().owner(0, 0))[1] == 'a'),
    ('owner_empty', lambda: _d().owner(0, 0) is None),
    ('nearer_wins', lambda: (_d().push('far', 0, 0, 1, 1, 0.9), _d().push('near', 0, 0, 1, 1, 0.1), _d().owner(0, 0))[2] == 'near'),
    ('farther_rejected', lambda: (_d().push('near', 0, 0, 1, 1, 0.1), _d().push('far', 0, 0, 1, 1, 0.9), _d().owner(0, 0))[2] == 'near'),
    ('count_grows', lambda: (_d().push('a', 0, 0, 1, 1, 0.5), _d().push('b', 5, 5, 6, 6, 0.5), _d().count())[2] == 2),
    ('rect_covers', lambda: (_d().push('a', 2, 2, 4, 4, 0.5), _d().owner(3, 3))[1] == 'a'),
    ('outside_none', lambda: (_d().push('a', 2, 2, 4, 4, 0.5), _d().owner(9, 9))[1] is None),
    ('evict_counts', lambda: ([_d().push('d%d' % i, i, 0, i + 1, 1, i / 10.0) for i in range(12)], _d().evicted())[1] >= 1),
    ('capacity_holds', lambda: ([_d().push('d%d' % i, i, 0, i + 1, 1, i / 10.0) for i in range(12)], _d().count())[1] <= 8),
    ('empty_decal', lambda: (_d().push('a', 0, 0, 1, 1, 0.5), _raises(lambda: _d().push('', 0, 0, 1, 1, 0.5)))[1]),
    ('dup_push', lambda: (_d().push('a', 0, 0, 1, 1, 0.5), _d().push('a', 0, 0, 1, 1, 0.6))[1] is False),
    ('nan_depth', lambda: (_d().push('a', 0, 0, 1, 1, 0.5), _raises(lambda: _d().push('b', 0, 0, 1, 1, float('nan'))))[1]),
    ('bad_rect', lambda: (_d().push('a', 0, 0, 1, 1, 0.5), _raises(lambda: _d().push('b', 5, 0, 1, 1, 0.5)))[1]),
    ('perf_200k', lambda: _under(lambda: [(_d().push('d%d' % (i % 12), i % 40, 0, i % 40 + 2, 2, (i % 12) / 12.0), _d().owner(i % 40, 0)) for i in range(200000)], 0.3)),
]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
