"""频谱扭曲要按频率线性重采样：端点必须钉死，否则直流和奈奎斯特会漂。构造参数 src_bins 与 dst_bins 为不小于 2 的整数，否则抛 ValueError。map_freq(f) 返回映射后频率（归一化 0 到 1 输入输出）；warp(mag) 返回长度为 dst_bins 的重采样幅度；identity() 返回是否恒等映射；energy_ratio() 返回重采样后能量比。边界：bins 小于 2、mag 长度不符、分量为负、f 越界、f 为 NaN，都要给出确定行为；全部抛 ValueError。硬性能：五十万次 warp（bins=64）总耗时不超过 300 毫秒；朴素做法每次重算插值索引，必然超时。结构性要求：必须维护「源下标→目标下标」的预计算映射表，warp 只做一次查表与线性插值。领域约束：map_freq(0) 必须为 0、map_freq(1) 必须为 1，恒等映射下 energy_ratio 必须为 1。"""


class SpectrumWarp:
    """频谱扭曲要按频率线性重采样：端点必须钉死，否则直流和奈奎斯特会漂。构造参数 src_bins 与 dst_bins 为不小于 2 的整数，否则抛 ValueError。map_freq(f) 返回映射后频率（归一化 0 到 1 输入输出）；warp(mag) 返回长度为 dst_bins 的重采样幅度；identity() 返回是否恒等映射；energy_ratio() 返回重采样后能量比。边界：bins 小于 2、mag 长度不符、分量为负、f 越界、f 为 NaN，都要给出确定行为；全部抛 ValueError。硬性能：五十万次 warp（bins=64）总耗时不超过 300 毫秒；朴素做法每次重算插值索引，必然超时。结构性要求：必须维护「源下标→目标下标」的预计算映射表，warp 只做一次查表与线性插值。领域约束：map_freq(0) 必须为 0、map_freq(1) 必须为 1，恒等映射下 energy_ratio 必须为 1。"""

    def __init__(self, src_bins, dst_bins):
        """构造"""
        raise NotImplementedError

    def map_freq(self, f):
        """频率映射"""
        raise NotImplementedError

    def warp(self, mag):
        """重采样"""
        raise NotImplementedError

    def identity(self):
        """是否恒等"""
        raise NotImplementedError

    def energy_ratio(self):
        """能量比"""
        raise NotImplementedError
