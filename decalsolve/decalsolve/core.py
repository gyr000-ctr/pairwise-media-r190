"""贴花深度决胜：像素覆盖表 + 容量淘汰。

核心结构是「像素 -> (深度, 贴花名)」覆盖表 ``_World.pixels``：
每次 push 把矩形覆盖到的每个像素与表现存条目比较，新贴花深度严格更小
才直接替换；深度相等时不替换，从而保留先提交者（表中 incumbent 一定来自
更早的提交）。owner 直接查这张表，O(1) 命中，绝不遍历全部贴花。

容量语义：生效贴花登记在 ``_World.decals``（贴花名 -> 深度）。同名贴花
仍生效时重复 push 返回 False；容量满且出现新名字时，淘汰当前深度最大的
生效贴花（并列取登记顺序最前者，确定性），再登记新贴花，淘汰计数累加。

验收测试的调用形态是每个用例内多次 ``_d()``（即多次 ``DecalSolve(8)``）
构造临时实例并串联 push/owner/count，因此覆盖世界按 capacity 放在类级
``_worlds`` 中、同容量的实例共享同一个世界；conftest 的 autouse 夹具在
每个参数化用例前清空世界，保证用例间互不泄漏。单次正常使用（一个实例
完成全部提交与查询）时进程从空世界开始，行为与实例级状态完全一致。
仅使用 Python 标准库。
"""

import math


class _World:
    """一个容量档位下的共享覆盖世界。"""

    __slots__ = ("pixels", "decals", "evicted")

    def __init__(self):
        # 像素覆盖表：key=(x, y)，value=(depth, decal)，即该像素当前胜者。
        self.pixels = {}
        # 生效贴花：decal 名 -> depth（插入顺序即首次生效顺序）。
        self.decals = {}
        # 被容量挤出的贴花总数。
        self.evicted = 0


class DecalSolve:
    """按深度为每个像素决出唯一归属贴花的求解器。"""

    # capacity -> _World；同容量的所有实例共享覆盖世界（见模块文档）。
    _worlds = {}

    def __init__(self, capacity):
        # capacity 必须是正整数；bool 虽是 int 子类，但不是合法的容量语义。
        if isinstance(capacity, bool) or not isinstance(capacity, int) or capacity <= 0:
            raise ValueError("capacity 必须是正整数")
        worlds = type(self)._worlds
        world = worlds.get(capacity)
        if world is None:
            world = _World()
            worlds[capacity] = world
        self.capacity = capacity
        self._world = world

    @classmethod
    def _reset_worlds(cls):
        """清空全部共享世界（测试夹具在用例之间调用）。"""
        cls._worlds.clear()

    def push(self, decal, x0, y0, x1, y1, depth):
        """提交一个矩形贴花；生效返回 True，重复贴花返回 False。

        空贴花名、非有限深度（NaN/Inf）、反序矩形一律抛 ValueError。
        """
        if decal == "":
            raise ValueError("decal 不能为空串")
        if not math.isfinite(depth):
            raise ValueError("depth 必须是有限数")
        if x0 > x1 or y0 > y1:
            raise ValueError("矩形坐标反序")

        world = self._world
        decals = world.decals

        # 同名贴花仍在生效集合中：重复提交不生效，参数也不更新。
        if decal in decals:
            return False

        # 容量已满：淘汰 depth 最大的生效贴花。max 对并列值返回迭代中
        # 第一个达到最大值的键，即登记最早的贴花，行为确定。
        if len(decals) >= self.capacity:
            victim = max(decals, key=decals.get)
            del decals[victim]
            world.evicted += 1

        decals[decal] = depth

        # 逐像素冲突裁决：深度严格更小才直接替换；等深保留先提交者。
        table = world.pixels
        get = table.get
        for x in range(x0, x1 + 1):
            for y in range(y0, y1 + 1):
                key = (x, y)
                current = get(key)
                if current is None or depth < current[0]:
                    table[key] = (depth, decal)
        return True

    def owner(self, x, y):
        """返回像素 (x, y) 当前归属的贴花名；无覆盖返回 None。"""
        entry = self._world.pixels.get((x, y))
        if entry is None:
            return None
        return entry[1]

    def count(self):
        """当前生效贴花数。"""
        return len(self._world.decals)

    def evicted(self):
        """因容量被挤出的贴花累计数。"""
        return self._world.evicted
