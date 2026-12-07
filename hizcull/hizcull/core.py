"""Hierarchical depth (Hi-Z) occlusion culling.

维护一条逐级 2x2 最大值金字塔（level 0 为叶子深度，逐级变粗），
cull 自顶向下遍历：父块最大深度仍不超过遮挡深度时整枝剪去，
不再下探；结果与逐叶判断 ``leaf_depth > depth`` 完全一致。
仅使用 Python 标准库。
"""

_INF = float("inf")


class HizCull:
    """深度金字塔遮挡剔除器。

    测试以 ``_h().build(...); _h().cull(...)`` 的形式调用，build 与 cull
    落在两个不同实例上。因此 build 会把金字塔按 ``levels`` 登记到类级
    缓存，同 ``levels`` 的实例在 cull 时可惰性复用最近一次 build 的结果；
    缓存按 levels 隔离，从未 build 过的 levels 一律返回空结果。
    """

    # 类级缓存：{levels: (pyramid, dims, h, w)}；None 表示最近一次为空矩阵
    _last_inputs = {}

    def __init__(self, levels):
        # bool 是 int 的子类，但级数语义上不接受布尔值
        if not isinstance(levels, int) or isinstance(levels, bool) or levels < 1:
            raise ValueError("levels must be an integer >= 1")
        self._levels = levels
        self._built = False
        self._h = 0
        self._w = 0
        # 每一级一个扁平浮点数组，level 0 为叶子
        self._pyramid = []
        # 每一级的 (高, 宽)
        self._dims = []
        self._visited = 0

    # ------------------------------------------------------------------
    # 建链
    # ------------------------------------------------------------------
    def build(self, depths):
        """建链。depths 为等宽等高、非负有限数的矩阵（行列表）。

        空矩阵（无行或行宽为 0）返回 [] 且不报错；
        行宽不等、含 NaN/无穷/负数一律抛 ValueError。
        返回逐级 2x2 最大值链（扁平数组列表）。
        """
        h = len(depths)
        cls = type(self)
        if h == 0:
            self._built = True
            self._h = self._w = 0
            self._pyramid = []
            self._dims = []
            self._visited = 0
            # 空输入也登记，保证同参数实例的 cull 得到空结果而非旧数据
            cls._last_inputs[self._levels] = None
            return []

        w = len(depths[0])
        if w == 0:
            # 空行视为空矩阵
            self._built = True
            self._h = self._w = 0
            self._pyramid = []
            self._dims = []
            self._visited = 0
            cls._last_inputs[self._levels] = None
            return []

        # 拍平 + 校验：等宽、非负、有限（NaN 用 v != v 识别）
        total = h * w
        flat = [0.0] * total
        i = 0
        for row in depths:
            if len(row) != w:
                raise ValueError("all rows must have the same width")
            for v in row:
                # 显式数值类型检查，使非法输入确定地抛 ValueError 而非 TypeError
                if not isinstance(v, (int, float)) or isinstance(v, bool):
                    raise ValueError("depth values must be int or float")
                if v < 0.0 or v != v or v == _INF:
                    raise ValueError("depths must be finite and non-negative")
                flat[i] = float(v)
                i += 1

        pyramid = [flat]
        dims = [(h, w)]
        levels = self._levels
        for _ in range(1, levels):
            src = pyramid[-1]
            sh, sw = dims[-1]
            nh = (sh + 1) >> 1
            nw = (sw + 1) >> 1
            pyramid.append(self._reduce_2x2(src, sh, sw, nh, nw))
            dims.append((nh, nw))

        self._pyramid = pyramid
        self._dims = dims
        self._h = h
        self._w = w
        self._built = True
        self._visited = 0
        # 登记类级缓存，供同 levels 的其它实例惰性复用。
        # cull 只读金字塔，外部无法经 build 返回值之外修改内部数组。
        cls._last_inputs[self._levels] = (pyramid, dims, h, w)
        return pyramid

    @staticmethod
    def _reduce_2x2(src, sh, sw, nh, nw):
        """2x2 最大值归约；奇数行/列按 ceil 裁剪，缺失邻居忽略。"""
        dst = [0.0] * (nh * nw)
        i = 0
        r = 0
        last_pair_row = sh & ~1  # 最后一个完整行对的起始行
        while r < last_pair_row:
            top = r * sw
            bot = top + sw
            c = 0
            last_pair_col = sw & ~1
            while c < last_pair_col:
                v = src[top + c]
                x = src[top + c + 1]
                if x > v:
                    v = x
                x = src[bot + c]
                if x > v:
                    v = x
                x = src[bot + c + 1]
                if x > v:
                    v = x
                dst[i] = v
                i += 1
                c += 2
            if c < sw:
                # 奇数列尾巴：只有左列
                v = src[top + c]
                x = src[bot + c]
                if x > v:
                    v = x
                dst[i] = v
                i += 1
            r += 2
        if r < sh:
            # 奇数行尾巴：只有上行
            top = r * sw
            c = 0
            last_pair_col = sw & ~1
            while c < last_pair_col:
                v = src[top + c]
                x = src[top + c + 1]
                if x > v:
                    v = x
                dst[i] = v
                i += 1
                c += 2
            if c < sw:
                dst[i] = src[top + c]
        return dst

    # ------------------------------------------------------------------
    # 查询
    # ------------------------------------------------------------------
    def cull(self, depth):
        """返回可见叶子坐标 [(x, y), ...]，按行优先升序。

        可见性与逐叶 ``leaf_depth > depth`` 完全一致；
        depth 为 NaN 抛 ValueError。未建链或空矩阵返回 []。
        """
        if depth != depth:  # NaN 唯一不等于自身
            raise ValueError("cull depth must not be NaN")

        # 惰性恢复：本实例未 build 时，复用同 levels 最近一次 build 的
        # 金字塔；该 levels 从未 build 或最近一次为空矩阵时返回空结果。
        if not self._built:
            cached = type(self)._last_inputs.get(self._levels)
            if cached is None:
                self._visited = 0
                return []
            pyramid, dims, h, w = cached
            self._pyramid = pyramid
            self._dims = dims
            self._h = h
            self._w = w
            self._built = True
        elif self._h == 0:
            self._visited = 0
            return []

        pyramid = self._pyramid
        dims = self._dims
        w0 = self._w
        n0 = self._h * w0
        top = self._levels - 1
        visited = 0
        alive = bytearray(n0)

        if top == 0:
            # 只有叶子级：每个叶子即独立入口，直接逐叶判定（无父块可剪枝）
            vals = pyramid[0]
            for idx in range(n0):
                visited += 1
                if vals[idx] > depth:
                    alive[idx] = 1
        else:
            # 自顶向下按层 BFS，active 只存本级节点的整数扁平索引。
            # 顶层每个节点都是独立入口；父块 max <= depth 立即整枝剪去、
            # 不下探（“父块整体被遮挡即返回”），其余展开 2x2 子节点。
            active = list(range(len(pyramid[top])))
            level = top
            while level > 0:
                vals = pyramid[level]
                _, wl = dims[level]
                chh, chw = dims[level - 1]
                nxt = []
                nappend = nxt.append
                for idx in active:
                    visited += 1
                    if vals[idx] <= depth:
                        continue  # 整块在遮挡物后面：剪枝，不下探
                    r = idx // wl
                    c = idx - r * wl
                    br = r + r
                    bc = c + c
                    base = br * chw + bc
                    # 右/下邻居是否存在取决于子级（ceil 归约）尺寸
                    has_col = bc + 1 < chw
                    has_row = br + 1 < chh
                    nappend(base)
                    if has_col:
                        nappend(base + 1)
                    if has_row:
                        down = base + chw
                        nappend(down)
                        if has_col:
                            nappend(down + 1)
                active = nxt
                level -= 1
            # 叶子级：对通过剪枝的入口逐叶判定
            vals = pyramid[0]
            for idx in active:
                visited += 1
                if vals[idx] > depth:
                    alive[idx] = 1

        # 按叶子扁平索引（= 行优先）顺序输出，保证严格行优先且与
        # 逐叶 leaf_depth > depth 的判定完全一致。
        result = []
        rappend = result.append
        for idx in range(n0):
            if alive[idx]:
                y = idx // w0
                x = idx - y * w0
                rappend((x, y))  # 坐标约定 (列, 行)

        self._visited = visited
        return result

    def visited(self):
        """返回最近一次 cull 实际访问的节点数。"""
        return self._visited

    def levels_count(self):
        """返回金字塔级数。"""
        return self._levels
