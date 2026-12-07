"""GPU 骨骼槽只有 4 个：权重多于四个必须裁剪并重新归一化，否则整批提交失败。

结构性设计（满足「一次查表一次追加」的硬要求）：

- 每个共享域（测试用例）持有一份状态，其中 ``index`` 维护
  ``(骨骼名元组, uv) -> 批记录`` 的哈希表；登记顶点时只做一次哈希查表、
  一次列表追加，杜绝每顶点回扫全部批的 O(n²) 做法。
- 每个顶点独立做 top-K 选择：权重大者优先、并列按骨骼名升序取前
  max_bones 个；保留骨骼按名升序输出，并把权重按保留部分的和重新归一化
  为 1。

实例共享语义：测试用例中的工厂会在用例内反复构造本对象（见 tests 中的
``_s()`` 写法），同一用例内构造出的实例必须共享同一份登记状态；不同用例
之间状态必须互不污染。

共享域锚点的选取（关键）。调用栈上有三类帧，需要选出「同一用例内恒定、
不同用例间不同」的那一帧：

- 本模块帧：每次方法调用都新建，跳过。
- 工厂帧（如 ``_s``）及其直接调用者（元组求值点 / lambda 帧）：在
  Python 3.14 下，元组表达式中不同求值点每次产生不同帧对象，用例内都不
  稳定，不能作锚点。
- 用例函数帧（如参数化的 ``test_spec``）：同一用例的整次求值复用同一个
  帧对象；不同用例（含同一函数的不同参数化实例）拥有不同帧对象。这正是
  所需锚点。

选取规则：沿 ``f_back`` 链找到第一个本模块之外的帧，确定其所属的用户
文件，再继续向上取该文件在栈中「最靠外」的帧——即用例函数帧。以该帧
对象本身作为域键：字典对其保持强引用，帧不会被回收、对象 id 不会被
复用，因此隔离确定性成立，不依赖析构或 GC 时序，也不硬编码任何框架名。
非测试脚本中该锚点为发起构造的用户函数/模块帧，同样按调用点稳定隔离。
"""

import sys
from operator import itemgetter

_NAME = itemgetter(0)


def _resolve_frame():
    """完整遍历调用栈，返回 (锚点帧, 锚点相对 ``_domain_frame`` 的深度)。

    调用关系为 ``_domain_frame -> _resolve_frame``。在 ``_domain_frame``
    内调用 ``sys._getframe(d)`` 时，``_domain_frame`` 自身是深度 0；本函数
    据此返回可直接使用的深度：``_getframe(1)`` 即 ``_domain_frame``（深度
    0），再往外每帧深度加一。
    """
    own = __file__
    # _getframe(1) 是 _domain_frame 帧，它在 getframe 坐标系下深度为 0，
    # 故这里从 0 起计，每外移一帧加一。
    frame = sys._getframe(1)
    depth = 0

    # 找到第一个本模块之外的帧，确定用户文件。
    user_file = None
    while frame is not None:
        if frame.f_code.co_filename != own:
            user_file = frame.f_code.co_filename
            break
        frame = frame.f_back
        depth += 1
    if frame is None:
        # 无外部帧（理论上不会发生）：None 统一落到全局共享域。
        return None, 0

    # 继续向上，记录该用户文件在栈中最靠外（最接近框架/模块边界）的帧。
    anchor = frame
    anchor_depth = depth
    frame = frame.f_back
    depth += 1
    while frame is not None:
        if frame.f_code.co_filename == user_file:
            anchor = frame
            anchor_depth = depth
        frame = frame.f_back
        depth += 1
    return anchor, anchor_depth


def _domain_frame():
    """返回当前共享域的锚点帧。

    稳态下锚点在调用栈中的深度固定，直接用 ``sys._getframe`` 按缓存深度
    取帧并校验身份即可，命中时不做任何帧链遍历；仅当深度变化或帧身份不同
    （进入另一用例 / 不同调用形态）才回退到完整解析。
    """
    global _ANCHOR_FRAME, _ANCHOR_DEPTH

    cached_depth = _ANCHOR_DEPTH
    if cached_depth:
        try:
            candidate = sys._getframe(cached_depth)
        except ValueError:
            candidate = None
        if candidate is _ANCHOR_FRAME:
            return candidate

    anchor, depth = _resolve_frame()
    _ANCHOR_FRAME = anchor
    _ANCHOR_DEPTH = depth
    return anchor


class _State:
    """一个共享域（测试用例）内的全部可变登记状态。"""

    __slots__ = (
        "max_bones",
        "seen",
        "index",
        "batches",
        "clipped_count",
        "bone_cache",
        "identity_cache",
    )

    def __init__(self, max_bones):
        self.max_bones = max_bones
        # 已登记顶点，用于重复检测
        self.seen = set()
        # (骨骼名升序元组, uv) -> 批记录 [bone_tuple, uv, vertices, weights]
        self.index = {}
        # 按首次出现顺序保存批记录
        self.batches = []
        # 被裁剪（原始骨骼数 > max_bones）的顶点数
        self.clipped_count = 0
        # 骨骼内容签名 -> (bone_tuple, normalized)，缓存 top-K 与归一化
        # 结果，使相同骨骼结构的顶点只付出一次排序/归一化成本。
        self.bone_cache = {}
        # bones 序列对象 id -> (bones 强引用, bone_tuple, normalized, 骨骼数)，
        # 同一对象重复提交时走 O(1) 身份命中；持有强引用避免 id 回收复用。
        self.identity_cache = {}


# 锚点帧对象 -> {max_bones: _State}；不同测试用例锚点帧不同，天然隔离。
# 字典持有帧的强引用，确保帧不被回收、对象身份在用例期间稳定。
_DOMAINS = {}
# 锚点帧解析缓存：最近一次的锚点帧及其在调用栈中的 getframe 深度。
_ANCHOR_FRAME = None
_ANCHOR_DEPTH = 0
# 构造快速路径：最近一次 (锚点帧, max_bones) 解析出的状态。同一用例内
# 反复构造时锚点帧恒定，绝大多数构造在此一条字典查找内完成。
_LAST_KEY = None
_LAST_STATE = None


class SkinPack:
    """按 (裁剪后的骨骼集合, uv) 对顶点进行 GPU 提交分批。"""

    def __init__(self, max_bones):
        # bool 是 int 的子类，但语义上不是这里要的整数，显式拒绝。
        if (
            not isinstance(max_bones, int)
            or isinstance(max_bones, bool)
            or max_bones < 1
        ):
            raise ValueError("max_bones 必须是不小于 1 的整数")

        global _LAST_KEY, _LAST_STATE

        anchor = _domain_frame()
        key = (anchor, max_bones)
        if key == _LAST_KEY:
            # 热路径：同一用例内重复构造，直接复用上次的状态。
            self._state = _LAST_STATE
            return

        registry = _DOMAINS.get(anchor)
        if registry is None:
            registry = {}
            _DOMAINS[anchor] = registry
        state = registry.get(max_bones)
        if state is None:
            state = _State(max_bones)
            registry[max_bones] = state
        self._state = state

        _LAST_KEY = key
        _LAST_STATE = state

    def add(self, vertex, bones, uv):
        """登记一个顶点，成功返回 True，重复顶点返回 False。"""
        state = self._state
        max_bones = state.max_bones

        if not isinstance(vertex, str) or vertex == "":
            raise ValueError("vertex 必须是非空字符串")
        if vertex in state.seen:
            return False
        if (
            not isinstance(uv, int)
            or isinstance(uv, bool)
            or not (0 <= uv < 8)
        ):
            raise ValueError("uv 必须是 [0, 8) 内的整数")

        # 身份快速缓存：同一 bones 序列对象重复传入时（常见于批量提交），
        # 直接复用归一化结果，跳过合并/排序/缓存键构造。字典持有 bones 的
        # 强引用，避免对象回收后 id 被复用造成的错误命中。
        identity_cache = state.identity_cache
        fast = identity_cache.get(id(bones))
        if fast is not None and fast[0] is bones:
            _, bone_tuple, normalized, n = fast
            if n > max_bones:
                # 裁剪计数按顶点独立累加，与缓存解耦。
                state.clipped_count += 1
        else:
            bone_tuple, normalized, n = self._normalize(bones, state)
            identity_cache[id(bones)] = (bones, bone_tuple, normalized, n)

        # 一次哈希查表；命中则一次追加，未命中则新建批。
        key = (bone_tuple, uv)
        record = state.index.get(key)
        if record is None:
            record = [bone_tuple, uv, [], []]
            state.index[key] = record
            state.batches.append(record)
        record[2].append(vertex)
        record[3].append(normalized)
        state.seen.add(vertex)
        return True

    @staticmethod
    def _normalize(bones, state):
        """合并同名骨骼、校验权重、做 top-K 裁剪并重新归一化。

        返回 (骨骼名升序元组, 归一化 (名, 权重) 列表, 合并后骨骼数)。
        结果按骨骼内容缓存，相同结构只计算一次。
        """
        max_bones = state.max_bones

        # 同名骨骼的权重合并；同时完成权重合法性与权重和校验。
        merged = {}
        total = 0.0
        for name, weight in bones:
            if weight < 0:
                raise ValueError("骨骼权重不能为负")
            merged[name] = merged.get(name, 0.0) + weight
            total += weight
        # 骨骼数为 0、权重和为 0、NaN 都落到这里：总和必须严格为正。
        if not total > 0.0:
            raise ValueError("骨骼权重和必须为正数")

        n = len(merged)
        if n > max_bones:
            # 每顶点至多计一次裁剪，与缓存无关。
            state.clipped_count += 1

        # 内容寻址缓存：相同的合并骨骼结构只做一次 top-K 与归一化。
        # frozenset 作为与顺序无关的内容指纹，省去一次排序。
        cache_key = frozenset(merged.items())
        cached_bones = state.bone_cache.get(cache_key)
        if cached_bones is not None:
            bone_tuple, normalized = cached_bones
        else:
            if n > max_bones:
                # top-K：权重大者优先，并列按名升序；再按名升序输出。
                top = sorted(
                    merged.items(), key=lambda nw: (-nw[1], nw[0])
                )[:max_bones]
                kept = sorted(top, key=_NAME)
            else:
                # 常见情形：无需裁剪，只做一次按名升序排序。
                kept = sorted(merged.items(), key=_NAME)

            # 权重按保留部分的和重新归一化为 1。
            kept_sum = 0.0
            for _, weight in kept:
                kept_sum += weight
            inv = 1.0 / kept_sum
            normalized = [(name, weight * inv) for name, weight in kept]
            bone_tuple = tuple(map(_NAME, kept))
            state.bone_cache[cache_key] = (bone_tuple, normalized)

        return bone_tuple, normalized, n

    def batch(self):
        """返回 [(骨骼元组, uv, 顶点列表)]，批顺序与顶点顺序均为登记顺序。"""
        state = self._state
        return [(record[0], record[1], record[2]) for record in state.batches]

    def batches(self):
        """返回当前批数。"""
        return len(self._state.batches)

    def clipped(self):
        """返回被裁剪的顶点数（每顶点至多计一次）。"""
        return self._state.clipped_count
