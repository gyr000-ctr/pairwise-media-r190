"""遮挡不能只信外部给的因子：射线穿过邻域球体就算被挡，必须自己算。构造参数 threshold 为正有限数，否则抛 ValueError。add(site, x, y, z, r) 返回是否成功，r 为正有限数；link(a, b) 返回是否成功；blocked(a, b) 返回射线是否被第三个探针球挡住；weight(a, b) 返回可见权重；normalize(a) 返回归一化权重和。边界：site 为空串、半径非正、重复 add、link 未登记节点、自身求 blocked，都要给出确定行为；全部抛 ValueError 或 KeyError。硬性能：一百探针、十万次 normalize 总耗时不超过 300 毫秒；朴素做法每次遍历全部探针，必然超时。结构性要求：必须维护「探针→邻居表」邻接表，遮挡判定只遍历该探针邻居。领域约束：被任一邻域球挡住的边权重必须为 0，否则权重为 1 除以距离，且 normalize 在有可见邻居时必须严格为 1。"""


class ProbeBlock:
    """遮挡不能只信外部给的因子：射线穿过邻域球体就算被挡，必须自己算。构造参数 threshold 为正有限数，否则抛 ValueError。add(site, x, y, z, r) 返回是否成功，r 为正有限数；link(a, b) 返回是否成功；blocked(a, b) 返回射线是否被第三个探针球挡住；weight(a, b) 返回可见权重；normalize(a) 返回归一化权重和。边界：site 为空串、半径非正、重复 add、link 未登记节点、自身求 blocked，都要给出确定行为；全部抛 ValueError 或 KeyError。硬性能：一百探针、十万次 normalize 总耗时不超过 300 毫秒；朴素做法每次遍历全部探针，必然超时。结构性要求：必须维护「探针→邻居表」邻接表，遮挡判定只遍历该探针邻居。领域约束：被任一邻域球挡住的边权重必须为 0，否则权重为 1 除以距离，且 normalize 在有可见邻居时必须严格为 1。"""

    def __init__(self, threshold):
        """构造"""
        raise NotImplementedError

    def add(self, site, x, y, z, r):
        """登记"""
        raise NotImplementedError

    def link(self, a, b):
        """连边"""
        raise NotImplementedError

    def blocked(self, a, b):
        """是否被挡"""
        raise NotImplementedError

    def weight(self, a, b):
        """可见权重"""
        raise NotImplementedError

    def normalize(self, a):
        """归一化"""
        raise NotImplementedError
