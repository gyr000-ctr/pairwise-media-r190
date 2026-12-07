"""抖动缓冲要卡住水位：包太多不能无限堆，太少要记欠载。构造参数 target_ms 与 max_ms 为正有限数（target 小于等于 max），否则抛 ValueError。push(ms) 压入一个包返回当前水位；play(now) 返回本次可取包数；level() 返回水位；underruns() 返回欠载次数；dropped() 返回因超上限丢弃的包数。边界：ms 非正、ms 为 NaN、target 大于 max、play 传入倒退时间、空缓冲取包，都要给出确定行为；其中前三类抛 ValueError，空缓冲返回 0 并计一次欠载。硬性能：二十万次 push 与 play 交替执行总耗时不超过 200 毫秒；朴素做法每次重排全部包，必然超时。结构性要求：必须维护「FIFO 包队列 + 水位累计」两张结构，丢弃只从队头或队尾按上限处理。领域约束：水位不得超过 max_ms，低于 target_ms 时取包必须计入 underruns。"""


class JitterBuf:
    """抖动缓冲要卡住水位：包太多不能无限堆，太少要记欠载。构造参数 target_ms 与 max_ms 为正有限数（target 小于等于 max），否则抛 ValueError。push(ms) 压入一个包返回当前水位；play(now) 返回本次可取包数；level() 返回水位；underruns() 返回欠载次数；dropped() 返回因超上限丢弃的包数。边界：ms 非正、ms 为 NaN、target 大于 max、play 传入倒退时间、空缓冲取包，都要给出确定行为；其中前三类抛 ValueError，空缓冲返回 0 并计一次欠载。硬性能：二十万次 push 与 play 交替执行总耗时不超过 200 毫秒；朴素做法每次重排全部包，必然超时。结构性要求：必须维护「FIFO 包队列 + 水位累计」两张结构，丢弃只从队头或队尾按上限处理。领域约束：水位不得超过 max_ms，低于 target_ms 时取包必须计入 underruns。"""

    def __init__(self, target_ms, max_ms):
        """构造"""
        raise NotImplementedError

    def push(self, ms):
        """压包"""
        raise NotImplementedError

    def play(self, now):
        """取包"""
        raise NotImplementedError

    def level(self):
        """水位"""
        raise NotImplementedError

    def underruns(self):
        """欠载"""
        raise NotImplementedError

    def dropped(self):
        """丢弃数"""
        raise NotImplementedError
