# timestretch

## 题面（可直接粘贴）

时域拉伸靠重叠相加：每帧必须与前一帧按窗相加，输出长度要对得上比例。构造参数 frame 与 hop 为正整数（hop 小于 frame），search 为非负整数，否则抛 ValueError。stretch(block, ratio) 返回拉伸结果，ratio 必须为正有限数；frames() 返回处理帧数；overlap_error() 返回接缝处窗和与 1 的最大偏差；window() 返回窗函数列表。边界：frame 为 0、hop 不小于 frame、ratio 非正、ratio 为 NaN、block 短于一帧，都要给出确定行为；全部抛 ValueError。硬性能：二十万样本、ratio=1.5 拉伸一次总耗时不超过 300 毫秒；朴素做法每帧全量重算窗，必然超时。结构性要求：必须维护「预先算好的窗数组 + 重叠累加缓冲」，每帧只做一次乘加。领域约束：输出长度必须等于 round(输入长度 乘 ratio)，且 overlap_error 必须小于 1e-9（完全重叠相加覆盖）。 工作目录为仓库内的 timestretch/。 验收：cd timestretch && python -m pytest tests -q。 实现只允许使用 Python 标准库。

## 运行方式

```bash
cd timestretch && python -m pytest tests -q
```

初始 15 failed（实现前）。仅使用 Python 标准库。

## 字段

- 所属领域：游戏、图形与多媒体
- 子方向：音视频处理
- 任务类型：Bugfix
- 语言/框架：Python 3, pytest
- 环境可复现等级：无外部依赖
