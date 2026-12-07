"""贴花会叠在同一像素上：必须按深度决胜，最终每个像素只属于一个贴花。构造参数 capacity 为正整数，否则抛 ValueError。push(decal, x0, y0, x1, y1, depth) 返回是否生效，depth 必须有限；owner(x, y) 返回该像素最终贴花名或 None；count() 返回生效贴花数；evicted() 返回被容量挤出的贴花数。边界：decal 为空串、重复 push、depth 为 NaN、矩形反序、容量满，都要给出确定行为；其中前三类抛 ValueError，重复 push 返回 False，容量满时淘汰 depth 最大的贴花再入队并计入 evicted。硬性能：二十万次 push 与 owner 交替执行总耗时不超过 300 毫秒；朴素做法每次遍历全部贴花，必然超时。结构性要求：必须维护「像素→(深度, 贴花)」覆盖表，冲突时用深度比较直接替换。领域约束：owner 必须返回覆盖该像素的贴花中深度最小值那个，深度相同则保留先提交者。"""


class DecalSolve:
    """贴花会叠在同一像素上：必须按深度决胜，最终每个像素只属于一个贴花。构造参数 capacity 为正整数，否则抛 ValueError。push(decal, x0, y0, x1, y1, depth) 返回是否生效，depth 必须有限；owner(x, y) 返回该像素最终贴花名或 None；count() 返回生效贴花数；evicted() 返回被容量挤出的贴花数。边界：decal 为空串、重复 push、depth 为 NaN、矩形反序、容量满，都要给出确定行为；其中前三类抛 ValueError，重复 push 返回 False，容量满时淘汰 depth 最大的贴花再入队并计入 evicted。硬性能：二十万次 push 与 owner 交替执行总耗时不超过 300 毫秒；朴素做法每次遍历全部贴花，必然超时。结构性要求：必须维护「像素→(深度, 贴花)」覆盖表，冲突时用深度比较直接替换。领域约束：owner 必须返回覆盖该像素的贴花中深度最小值那个，深度相同则保留先提交者。"""

    def __init__(self, capacity):
        """构造"""
        raise NotImplementedError

    def push(self, decal, x0, y0, x1, y1, depth):
        """提交"""
        raise NotImplementedError

    def owner(self, x, y):
        """像素归属"""
        raise NotImplementedError

    def count(self):
        """生效数"""
        raise NotImplementedError

    def evicted(self):
        """淘汰数"""
        raise NotImplementedError
