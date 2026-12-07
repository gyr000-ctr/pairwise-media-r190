# loudnorm2

## 题面（可直接粘贴）

响度归一化要积分分块能量，并且低于门限的段落不参与统计。构造参数 target 为负有限数目标分贝，gate 为负有限数门限分贝，否则抛 ValueError。push(block) 累积分块能量返回是否参与统计；gain() 返回目标增益（分贝）；blocks() 返回参与统计的块数；ceiling() 返回增益上限（分贝）。边界：target 非负、gate 非负、block 为空、样本 NaN、ceiling 小于 target，都要给出确定行为；全部抛 ValueError。硬性能：一百万个样本 push 总耗时不超过 300 毫秒；朴素做法每块重算全量积分，必然超时。结构性要求：必须维护「参与块能量和 + 块计数」两个累加器，push 只做一次乘加。领域约束：低于 gate 的块不得进入统计，增益不得超过 ceiling，且增益随能量增大单调下降。 工作目录为仓库内的 loudnorm2/。 验收：cd loudnorm2 && python -m pytest tests -q。 实现只允许使用 Python 标准库。

## 运行方式

```bash
cd loudnorm2 && python -m pytest tests -q
```

初始 15 failed（实现前）。仅使用 Python 标准库。

## 字段

- 所属领域：游戏、图形与多媒体
- 子方向：音视频处理
- 任务类型：Bugfix
- 语言/框架：Python 3, pytest
- 环境可复现等级：无外部依赖
