"""遮挡剔除要沿深度金字塔从粗到细下降：某块整体在遮挡物后面就整枝剪掉。构造参数 levels 为不小于 1 的整数，否则抛 ValueError。build(depths) 建链，depths 是等宽等高非负有限数矩阵；cull(depth) 返回可见叶子坐标列表（按行优先升序）；visited() 返回本次访问节点数；levels_count() 返回级数。边界：depths 为空、行宽不等、含 NaN 或负数、levels 为 0、depth 为 NaN，都要给出确定行为；全部抛 ValueError（空矩阵除外，返回空列表）。硬性能：一百万个深度值建链加一次 cull 总耗时不超过 400 毫秒；朴素做法逐叶判断，必然超时。结构性要求：必须维护「逐级 2x2 最大值链」并自顶向下遍历，父块整体被遮挡时立即返回不再下探。领域约束：cull 结果必须与逐叶「叶深度大于给定 depth」完全一致，visited 不得超过该查询实际需要的节点数上界（叶数乘级数）。"""


class HizCull:
    """遮挡剔除要沿深度金字塔从粗到细下降：某块整体在遮挡物后面就整枝剪掉。构造参数 levels 为不小于 1 的整数，否则抛 ValueError。build(depths) 建链，depths 是等宽等高非负有限数矩阵；cull(depth) 返回可见叶子坐标列表（按行优先升序）；visited() 返回本次访问节点数；levels_count() 返回级数。边界：depths 为空、行宽不等、含 NaN 或负数、levels 为 0、depth 为 NaN，都要给出确定行为；全部抛 ValueError（空矩阵除外，返回空列表）。硬性能：一百万个深度值建链加一次 cull 总耗时不超过 400 毫秒；朴素做法逐叶判断，必然超时。结构性要求：必须维护「逐级 2x2 最大值链」并自顶向下遍历，父块整体被遮挡时立即返回不再下探。领域约束：cull 结果必须与逐叶「叶深度大于给定 depth」完全一致，visited 不得超过该查询实际需要的节点数上界（叶数乘级数）。"""

    def __init__(self, levels):
        """构造"""
        raise NotImplementedError

    def build(self, depths):
        """建链"""
        raise NotImplementedError

    def cull(self, depth):
        """可见叶子"""
        raise NotImplementedError

    def visited(self):
        """访问节点"""
        raise NotImplementedError

    def levels_count(self):
        """级数"""
        raise NotImplementedError
