"""decalsolve 的补充规格测试：在题面 15 个用例之外，按题面文字逐条核对
构造校验、异常分支、深度决胜/平局先提交、闭区间边界、容量淘汰以及
与独立流式参考实现的随机对拍。仅使用 pytest 与标准库。
"""

import math
import random
import time

import pytest

from decalsolve import DecalSolve


def test_capacity_must_be_positive_integer():
    assert isinstance(DecalSolve(1), DecalSolve)
    assert isinstance(DecalSolve(8), DecalSolve)
    for bad in (0, -1, -100, 1.0, 8.0, "8", None, True, False):
        with pytest.raises(ValueError):
            DecalSolve(bad)


def test_push_returns_bool_and_owner_basic():
    d = DecalSolve(8)
    assert d.push("a", 0, 0, 1, 1, 0.5) is True
    assert d.owner(0, 0) == "a"
    assert d.owner(1, 1) == "a"
    assert d.owner(2, 2) is None
    assert d.count() == 1
    assert d.evicted() == 0


def test_invalid_arguments_raise_value_error():
    d = DecalSolve(4)
    with pytest.raises(ValueError):
        d.push("", 0, 0, 1, 1, 0.5)
    with pytest.raises(ValueError):
        d.push("b", 0, 0, 1, 1, float("nan"))
    with pytest.raises(ValueError):
        d.push("b", 0, 0, 1, 1, float("inf"))
    with pytest.raises(ValueError):
        d.push("b", 0, 0, 1, 1, float("-inf"))
    with pytest.raises(ValueError):
        d.push("b", 5, 0, 1, 1, 0.5)
    with pytest.raises(ValueError):
        d.push("b", 0, 5, 1, 1, 0.5)
    # 非法提交不得登记任何贴花
    assert d.count() == 0


def test_duplicate_active_decal_returns_false():
    d = DecalSolve(8)
    assert d.push("a", 0, 0, 2, 2, 0.5) is True
    # 同名重复（即使带不同深度/矩形）不生效
    assert d.push("a", 9, 9, 10, 10, 0.1) is False
    assert d.count() == 1
    assert d.owner(1, 1) == "a"
    assert d.owner(9, 9) is None


@pytest.mark.parametrize("first_depth,second_depth,expected_owner", [
    (0.9, 0.1, "second"),  # 后提交的更近：替换
    (0.1, 0.9, "first"),   # 后提交的更远：保留
    (0.5, 0.5, "first"),   # 等深：保留先提交者
])
def test_depth_resolution_and_tie_keeps_earlier(first_depth, second_depth, expected_owner):
    d = DecalSolve(8)
    d.push("first", 0, 0, 3, 3, first_depth)
    d.push("second", 0, 0, 3, 3, second_depth)
    assert d.owner(1, 1) == expected_owner
    assert d.owner(3, 3) == expected_owner


def test_rectangle_coordinates_are_inclusive_pixels():
    d = DecalSolve(8)
    d.push("a", 2, 2, 4, 4, 0.5)
    assert d.owner(2, 2) == "a"
    assert d.owner(4, 4) == "a"
    assert d.owner(3, 3) == "a"
    assert d.owner(1, 3) is None
    assert d.owner(5, 3) is None


def test_capacity_evicts_max_depth_and_counts():
    d = DecalSolve(2)
    d.push("a", 0, 0, 0, 0, 0.1)
    d.push("b", 1, 0, 1, 0, 0.2)
    assert d.count() == 2
    assert d.evicted() == 0
    # 容量满：淘汰 depth 最大的 b(0.2)，c 入队
    assert d.push("c", 2, 0, 2, 0, 0.3) is True
    assert d.count() == 2
    assert d.evicted() == 1
    assert set(d._world.decals) == {"a", "c"}
    # 再来一个：当前最大深度是 c(0.3)，淘汰 c
    assert d.push("d", 3, 0, 3, 0, 0.05) is True
    assert d.evicted() == 2
    assert set(d._world.decals) == {"a", "d"}
    # 被淘汰的名字可以作为新提交重新入队
    assert d.push("b", 4, 0, 4, 0, 0.01) is True
    assert d.evicted() == 3
    assert "b" in d._world.decals


def test_eviction_tie_keeps_earliest_registered():
    d = DecalSolve(2)
    d.push("a", 0, 0, 0, 0, 0.5)
    d.push("b", 1, 0, 1, 0, 0.5)
    d.push("c", 2, 0, 2, 0, 0.5)
    # 三者等深，max 取登记最早的 a
    assert d.evicted() == 1
    assert set(d._world.decals) == {"b", "c"}


def _streaming_oracle(seed, steps):
    """独立参考：对所有已接受提交按 (depth, 提交序号) 取每像素最优，
    容量/去重/淘汰按题面规则另维护生效集合。"""
    rnd = random.Random(seed)
    cap = rnd.choice([1, 2, 3, 5, 8])
    DecalSolve._reset_worlds()
    d = DecalSolve(cap)

    best = {}
    active = {}
    evicted = 0
    seq = 0
    names = ["a", "b", "c", "d", "e", "f"]

    for _ in range(steps):
        name = rnd.choice(names)
        x0 = rnd.randint(-3, 6)
        y0 = rnd.randint(-3, 6)
        x1 = x0 + rnd.randint(0, 4)
        y1 = y0 + rnd.randint(0, 4)
        depth = rnd.choice([0.0, 0.1, 0.5, 1.0, -1.0, 2.0, rnd.random() * 3.0])

        result = d.push(name, x0, y0, x1, y1, depth)
        if name in active:
            assert result is False
            continue

        if len(active) >= cap:
            victim = max(active, key=lambda n: active[n])
            del active[victim]
            evicted += 1
        seq += 1
        active[name] = depth
        assert result is True

        for x in range(x0, x1 + 1):
            for y in range(y0, y1 + 1):
                key = (x, y)
                cand = (depth, seq, name)
                cur = best.get(key)
                if cur is None or cand[:2] < cur[:2]:
                    best[key] = cand

        for _ in range(4):
            qx = rnd.randint(-4, 9)
            qy = rnd.randint(-4, 9)
            got = d.owner(qx, qy)
            expected = best.get((qx, qy))
            expected_name = None if expected is None else expected[2]
            assert got == expected_name

    assert d.count() == len(active)
    assert d.evicted() == evicted


def test_randomized_differential_against_oracle():
    for seed in range(60):
        _streaming_oracle(seed, steps=200)


def test_perf_single_instance_100k_alternation():
    d = DecalSolve(8)
    t0 = time.perf_counter()
    for i in range(100_000):
        d.push("d%d" % (i % 12), i % 40, 0, i % 40 + 2, 2, (i % 12) / 12.0)
        d.owner(i % 40, 0)
    elapsed = time.perf_counter() - t0
    assert elapsed < 0.3, elapsed
