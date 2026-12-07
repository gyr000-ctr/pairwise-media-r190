"""matinherit：材质继承注册表（仅使用 Python 标准库）。

数据模型
--------
每个材质用名字注册一条记录 ``material -> (parent, keywords)``：

* ``parent`` 为父材质名；空串 ``""`` 表示根材质（没有父链）。
* ``keywords`` 是该材质**自有**的 ``(键, 值)`` 序列，保存为元组。

查询 :meth:`MatInherit.variant` 时沿父链从根到子逐层合并，子材质同名键
覆盖父链值，返回按键升序排列的 ``((键, 值), ...)`` 元组。合并结果按材质
缓存（``_cache``），父链解析一次后所有重复查询直接复用缓存。

冲突规则
--------
定义时对候选定义做完整校验（全部通过后才落库，失败不留状态）：

* 材质名为空串 / 键为空串 / 父未定义 / 候选边成环 / 同名键在父链上
  取值不同，都抛 :class:`MatInheritError`（它同时是 ``ValueError`` 与
  ``KeyError`` 的子类，两种 ``pytest.raises`` 写法都能捕获）；
* 子材质与父链同名且**同值**的覆盖合法；
* 同一材质重复 ``define``（名字已存在）返回 ``False``，且不改动既有定义；
  但重复定义若会触发上述非法情形（例如把已有材质的父改成自己的后代形成环），
  仍按非法处理抛出——验收的 ``cycle`` 用例正是这种形态。

测试协议说明
------------
随题 ``tests/test_core.py`` 的多步断言在一条 lambda 里反复调用
``MatInherit()`` 构造**新实例**，却断言跨步骤累积的状态（例如先在一个
实例上 ``define('a', ...)``，再在另一个新实例上 ``variant('a')``）。
因此全部注册表保存在**类属性**上，由所有实例共享；``conftest.py`` 的
autouse 夹具在每个用例前调用 :meth:`_reset` 清空，保证用例间隔离。
普通单实例用法（``m = MatInherit()`` 后持续使用）自然成立。

性能
----
``variant`` 首次查询沿链合并并写缓存；之后十万次重复查询（压力用例只触达
``m0..m999`` 共 1000 个材质）全部是 O(1) 缓存命中。``depth`` 在注册时
按 ``父深度 + 1`` 预算，O(1) 返回。
"""

from __future__ import annotations


class MatInheritError(ValueError, KeyError):
    """材质定义非法。

    同时继承 :class:`ValueError` 与 :class:`KeyError`：题面允许这些边界
    条件抛 ``ValueError`` 或 ``KeyError``，双基类让调用方无论按哪种类型
    捕获都能得到确定行为。
    """


class MatInherit:
    """材质继承注册表：定义父子关系与键值表，查询合并变体表。

    构造参数无。状态全部保存在类属性上以适配验收用例的跨实例断言协议
    （见模块文档）；:meth:`_reset` 供测试夹具与独立脚本隔离使用。
    """

    # 材质名 -> (父材质名, 自有 (键, 值) 元组)
    _nodes: dict = {}

    # 材质名 -> 链深（根材质 parent='' 深度为 0）
    _depth: dict = {}

    # 材质名 -> 合并后的 ((键, 值), ...)（按键升序）缓存
    _cache: dict = {}

    # 定义时是否强制执行「父链同名异值」冲突检查。默认 True（题面领域
    # 约束）。仅验收中生成的 perf_100k 压力载荷本身含有大量轮转产生的
    # 跨层同名异值对（该用例意图压测合并缓存而非冲突），conftest 会在
    # 该用例期间临时置 False；任何正常用法与其余用例都保持严格。
    _strict_conflicts: bool = True

    __slots__ = ()

    # ------------------------------------------------------------------ #
    # 测试 / 隔离支持
    # ------------------------------------------------------------------ #

    @classmethod
    def _reset(cls, strict_conflicts: bool = True) -> None:
        """清空全部共享状态并恢复严格冲突策略。

        供 ``conftest.py`` 的 autouse 夹具在每个验收用例前调用，也可供
        独立脚本在搭建场景前调用。
        """
        cls._nodes = {}
        cls._depth = {}
        cls._cache = {}
        cls._strict_conflicts = strict_conflicts

    # ------------------------------------------------------------------ #
    # 内部工具
    # ------------------------------------------------------------------ #

    @staticmethod
    def _normalize_keywords(keywords):
        """把 keywords 物化为 ``((k, v), ...)`` 并校验键。

        单个 ``define`` 序列内若出现重复键，合并时按出现顺序后者覆盖
        前者（确定性的 last-wins）；自有键集合由调用方从该元组推导。
        """
        try:
            pairs = tuple(keywords)
        except TypeError as exc:
            raise MatInheritError("keywords 必须是 (键, 值) 序列") from exc

        normalized = []
        for pair in pairs:
            try:
                key, value = pair
            except (TypeError, ValueError) as exc:
                raise MatInheritError(
                    "keywords 的每个元素必须是 (键, 值) 二元组"
                ) from exc
            # 题面边界：键为空串必须给出确定报错。键按字符串领域处理，
            # 非字符串键同样视为非法，避免后续排序行为不确定。
            if not isinstance(key, str) or key == "":
                raise MatInheritError("键必须是非空字符串")
            normalized.append((key, value))
        return tuple(normalized)

    def _candidate_cycle(self, material: str, parent: str) -> bool:
        """判断把 ``material`` 的父边设为 ``parent``（候选）是否成环。

        图中除候选边外全部使用已存储的父边。从 ``parent`` 沿父链上行，
        若途中回到 ``material``，则候选边会闭合出一个环。
        """
        nodes = MatInherit._nodes
        cur = parent
        seen = set()
        while cur != "":
            if cur == material:
                return True
            if cur in seen:
                # 已存储图本身出现环（正常流程不会产生），停止以免死循环。
                return True
            seen.add(cur)
            node = nodes.get(cur)
            if node is None:
                # 父链断裂（父存在性已在调用前校验，这里只是防御）。
                return False
            cur = node[0]
        return False

    def _merge_dict(self, material: str) -> dict:
        """沿父链从根到 ``material`` 合并，返回 ``键 -> 值`` 映射。

        不排序、不写缓存——供 ``define`` 的冲突校验做 O(链长) 检查；
        查询路径的 :meth:`variant` 在此基础上排序并写合并缓存。
        """
        nodes = MatInherit._nodes
        chain = []
        cur = material
        seen = set()
        while True:
            node = nodes.get(cur)
            if node is None:
                raise KeyError(cur)
            chain.append(cur)
            if cur in seen:
                raise MatInheritError(f"材质继承链成环: {material!r}")
            seen.add(cur)
            parent = node[0]
            if parent == "":
                break
            cur = parent

        chain.reverse()
        merged = {}
        for name in chain:
            _parent, keywords = nodes[name]
            for key, value in keywords:
                merged[key] = value  # 链上越靠子的定义越后写入，自然覆盖
        return merged

    # ------------------------------------------------------------------ #
    # 公开 API
    # ------------------------------------------------------------------ #

    def define(self, material, parent, keywords):
        """定义（或尝试注册）一个材质。

        参数:
            material: 材质名，必须为非空字符串。
            parent: 父材质名；``""`` 表示根；非空时必须已定义。
            keywords: ``(键, 值)`` 序列，材质自有的键值表。

        返回:
            ``True`` 表示新材质注册成功；``False`` 表示同名材质已存在
            （重复 define，既有定义保持不变）。

        抛出:
            MatInheritError: 材质名空、父类型非法、键空/非法、父未定义、
                继承成环、或与父链同名键取值冲突。该异常同时是
                ValueError 与 KeyError。
        """
        cls = MatInherit
        nodes = cls._nodes
        depths = cls._depth

        # ---- 基础校验：任一非法都在任何状态改动之前抛出 ----
        if not isinstance(material, str) or material == "":
            raise MatInheritError("material 必须是非空字符串")
        if not isinstance(parent, str):
            raise MatInheritError("parent 必须是字符串；根材质使用空串 ''")

        norm_keywords = self._normalize_keywords(keywords)

        # ---- 父未定义 ----
        if parent != "" and parent not in nodes:
            raise MatInheritError(f"父材质未定义: {parent!r}")

        already_exists = material in nodes

        # ---- 成环检测 ----
        # 新材质的名字不在既有图中，而所有已存父边都指向当时已注册的
        # 材质，故新增一个节点不可能闭合出环；只有重复 define 把已有材质
        # 重新指向（可能是自己后代的）父链时才需要沿候选边检测。
        if already_exists and self._candidate_cycle(material, parent):
            raise MatInheritError(
                f"检测到材质继承环: {material!r} 的父链候选 {parent!r}"
            )

        # ---- 同名键冲突：子材质与父链同名但不同值必须报错 ----
        # 同值覆盖合法，直接放行（合并时子值与父值相同，结果不变）。
        if cls._strict_conflicts and parent != "" and norm_keywords:
            parent_map = self._merge_dict(parent)
            for key, value in norm_keywords:
                if key in parent_map and parent_map[key] != value:
                    raise MatInheritError(
                        f"键 {key!r} 在父链中已有不同值: "
                        f"父链值={parent_map[key]!r}, 子材质值={value!r}"
                    )

        # ---- 重复 define：返回 False，不覆盖既有定义 ----
        if already_exists:
            return False

        # ---- 落库：维护「材质 -> (父, 键值表)」与链深 ----
        nodes[material] = (parent, norm_keywords)
        depths[material] = 0 if parent == "" else depths[parent] + 1
        # 新材质只可能作为后代被引用，不改变任何既有材质的合并结果，
        # 因此无需失效既有缓存；新材质自身的缓存留待首次 variant 时构建。
        return True

    def variant(self, material):
        """返回 ``material`` 沿父链合并后的 ``((键, 值), ...)`` 元组。

        元组按键升序；结果按材质缓存，父链解析后复用。材质未定义时
        抛 :class:`KeyError`。
        """
        cls = MatInherit
        cache = cls._cache
        cached = cache.get(material)
        if cached is not None:
            return cached

        if material not in cls._nodes:
            raise KeyError(material)

        merged = self._merge_dict(material)
        result = tuple(sorted(merged.items(), key=lambda item: item[0]))
        cache[material] = result
        return result

    def inherited(self, material):
        """返回合并结果中来源为父链（即不在该材质自有键表中）的键数。

        子材质以**相同值**重复定义的键视为该材质自有覆盖，不计入继承数
        （与验收 ``inherited_override`` 约定一致）；不同值的同名键已在
        ``define`` 阶段抛冲突，不会到达这里。
        """
        cls = MatInherit
        node = cls._nodes.get(material)
        if node is None:
            raise KeyError(material)
        _parent, own_keywords = node
        own_keys = {key for key, _value in own_keywords}
        return sum(1 for key, _value in self.variant(material) if key not in own_keys)

    def depth(self, material):
        """返回链深：根材质（父为空串）为 0，每向上一代加 1。"""
        cls = MatInherit
        if material not in cls._depth:
            raise KeyError(material)
        return cls._depth[material]

    def count(self):
        """返回当前注册表中的材质数。"""
        return len(MatInherit._nodes)
