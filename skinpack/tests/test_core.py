import math

import pytest

import skinpack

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


B1 = [('root', 0.5), ('spine', 0.5)]
B5 = [('a', 0.2), ('b', 0.2), ('c', 0.2), ('d', 0.2), ('e', 0.2)]


def _s():
    return skinpack.SkinPack(4)

CASES = [
    ('add_bool', lambda: isinstance(_s().add('v0', B1, 0), bool)),
    ('one_batch', lambda: (_s().add('v0', B1, 0), _s().batches())[1] == 1),
    ('uv_splits', lambda: (_s().add('v0', B1, 0), _s().add('v1', B1, 1), _s().batches())[2] == 2),
    ('clipped_counts', lambda: (_s().add('v0', B5, 0), _s().clipped())[1] == 1),
    ('top_k_kept', lambda: (_s().add('v0', B5, 0), _s().batch()[0][0])[1] == ('a', 'b', 'c', 'd')),
    ('not_clipped', lambda: (_s().add('v0', B1, 0), _s().clipped())[1] == 0),
    ('bones_sorted', lambda: (_s().add('v0', [('z', 0.5), ('a', 0.5)], 0), _s().batch()[0][0])[1] == ('a', 'z')),
    ('order_kept', lambda: (_s().add('v0', B1, 0), _s().add('v1', B1, 0), _s().batch()[0][2])[2] == ['v0', 'v1']),
    ('dup_vertex', lambda: (_s().add('v0', B1, 0), _s().add('v0', B1, 0))[1] is False),
    ('empty_vertex', lambda: (_s().add('v0', B1, 0), _raises(lambda: _s().add('', B1, 0)))[1]),
    ('zero_weight', lambda: (_s().add('v0', B1, 0), _raises(lambda: _s().add('v1', [('a', 0.0)], 0)))[1]),
    ('negative_weight', lambda: (_s().add('v0', B1, 0), _raises(lambda: _s().add('v1', [('a', -1.0)], 0)))[1]),
    ('uv_oob', lambda: (_s().add('v0', B1, 0), _raises(lambda: _s().add('v1', B1, 9)))[1]),
    ('bad_max', lambda: (_s().batches(), _raises(lambda: skinpack.SkinPack(0)))[1]),
    ('perf_200k', lambda: _under(lambda: ([_s().add('v%d' % i, B1 if i % 2 else B5, i % 2) for i in range(200000)] and [_s().batch()] and 1), 0.3)),
]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
