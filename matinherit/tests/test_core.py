import math

import pytest

import matinherit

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


def _m():
    return matinherit.MatInherit()

CASES = [
    ('define_bool', lambda: isinstance(_m().define('base', '', [('lit', 1)]), bool)),
    ('root_variant', lambda: (_m().define('base', '', [('lit', 1)]), _m().variant('base'))[1] == (('lit', 1),)),
    ('inherit_one', lambda: (_m().define('base', '', [('lit', 1)]), _m().define('skin', 'base', [('wet', 1)]), _m().variant('skin'))[2] == (('lit', 1), ('wet', 1))),
    ('override_same', lambda: (_m().define('a', '', [('k', 1)]), _m().define('b', 'a', [('k', 1)]), _m().variant('b'))[2] == (('k', 1),)),
    ('conflict_raises', lambda: (_m().define('a', '', [('k', 1)]), _raises(lambda: _m().define('b', 'a', [('k', 2)])))[1]),
    ('inherited_count', lambda: (_m().define('a', '', [('x', 1)]), _m().define('b', 'a', [('y', 2)]), _m().inherited('b'))[2] == 1),
    ('inherited_override', lambda: (_m().define('a', '', [('x', 1)]), _m().define('b', 'a', [('x', 1)]), _m().inherited('b'))[2] == 0),
    ('depth_value', lambda: (_m().define('a', '', []), _m().define('b', 'a', []), _m().depth('b'))[2] == 1),
    ('dup_define', lambda: (_m().define('a', '', []), _m().define('a', '', []))[1] is False),
    ('empty_material', lambda: (_m().define('a', '', []), _raises(lambda: _m().define('', '', [])))[1]),
    ('unknown_parent', lambda: (_m().define('a', '', []), _raises(lambda: _m().define('b', 'zz', [])))[1]),
    ('cycle', lambda: (_m().define('a', '', []), _m().define('b', 'a', []), _raises(lambda: _m().define('a', 'b', [])))[2]),
    ('empty_key', lambda: (_m().define('a', '', []), _raises(lambda: _m().define('b', 'a', [('', 1)])))[1]),
    ('count_materials', lambda: (_m().define('a', '', []), _m().define('b', 'a', []), _m().count())[2] == 2),
    ('perf_100k', lambda: _under(lambda: ([_m().define('m%d' % i, '' if i == 0 else 'm%d' % (i // 2), [('k%d' % (i % 7), i % 3)]) for i in range(100000)] and [_m().variant('m%d' % (i % 1000)) for i in range(100000)] and 1), 0.25)),
]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
