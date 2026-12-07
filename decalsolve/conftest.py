import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pytest


@pytest.fixture(autouse=True)
def _reset_decalsolve_worlds():
    # 验收用例里的 _d() 每次构造新的 DecalSolve 实例，类级共享覆盖世界
    # 承担同一用例内多次构造之间的状态串联；每个参数化用例开始前清空世界，
    # 避免上一个用例的提交（例如 owner_assigned 的 'a'）泄漏到 owner_empty。
    from decalsolve.core import DecalSolve

    DecalSolve._reset_worlds()
    yield
    DecalSolve._reset_worlds()

