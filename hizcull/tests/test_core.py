import math

import pytest

import hizcull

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


D = [[float(r * 4 + c) for c in range(4)] for r in range(4)]


def _h():
    return hizcull.HizCull(3)

CASES = [
    ('build_list', lambda: isinstance(_h().build(D), list)),
    ('cull_list', lambda: (_h().build(D), isinstance(_h().cull(100.0), list))[1]),
    ('cull_none', lambda: (_h().build(D), _h().cull(1e9))[1] == []),
    ('cull_all', lambda: (_h().build(D), len(_h().cull(-1.0)))[1] == 16),
    ('cull_matches', lambda: (_h().build(D), sorted(_h().cull(10.0)) == sorted([(x, y) for y in range(4) for x in range(4) if D[y][x] > 10.0]))[1]),
    ('visited_bounded', lambda: (_h().build(D), _h().cull(10.0), _h().visited())[2] <= 16 * 3),
    ('levels_count', lambda: (_h().build(D), _h().levels_count())[1] == 3),
    ('odd_edge', lambda: (_h().build([[1.0, 2.0, 3.0], [4.0, 5.0, 6.0], [7.0, 8.0, 9.0]]), len(_h().cull(4.0)))[1] == 5),
    ('empty_depths', lambda: (_h().build(D), _h().build([]) == [])[1]),
    ('ragged', lambda: (_h().build(D), _raises(lambda: _h().build([[1.0, 2.0], [3.0]])))[1]),
    ('nan_depth', lambda: (_h().build(D), _raises(lambda: _h().build([[float('nan')]])))[1]),
    ('bad_levels', lambda: (_h().levels_count(), _raises(lambda: hizcull.HizCull(0)))[1]),
    ('nan_query', lambda: (_h().build(D), _raises(lambda: _h().cull(float('nan'))))[1]),
    ('cull_empty_before_build', lambda: hizcull.HizCull(2).cull(0.0) == []),
    ('perf_1m', lambda: _under(lambda: ([_h().build([[float((r * 1000 + c) % 977) for c in range(1000)] for r in range(1000)])] and [_h().cull(500.0)] and 1), 0.4)),
]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
