# hizcull

## 题面（可直接粘贴）

遮挡剔除要沿深度金字塔从粗到细下降：某块整体在遮挡物后面就整枝剪掉。构造参数 levels 为不小于 1 的整数，否则抛 ValueError。build(depths) 建链，depths 是等宽等高非负有限数矩阵；cull(depth) 返回可见叶子坐标列表（按行优先升序）；visited() 返回本次访问节点数；levels_count() 返回级数。边界：depths 为空、行宽不等、含 NaN 或负数、levels 为 0、depth 为 NaN，都要给出确定行为；全部抛 ValueError（空矩阵除外，返回空列表）。硬性能：一百万个深度值建链加一次 cull 总耗时不超过 400 毫秒；朴素做法逐叶判断，必然超时。结构性要求：必须维护「逐级 2x2 最大值链」并自顶向下遍历，父块整体被遮挡时立即返回不再下探。领域约束：cull 结果必须与逐叶「叶深度大于给定 depth」完全一致，visited 不得超过该查询实际需要的节点数上界（叶数乘级数）。 工作目录为仓库内的 hizcull/。 验收：cd hizcull && python -m pytest tests -q。 实现只允许使用 Python 标准库。

## 运行方式

```bash
cd hizcull && python -m pytest tests -q
```

初始 15 failed（实现前）。仅使用 Python 标准库。

## 字段

- 所属领域：游戏、图形与多媒体
- 子方向：图形渲染
- 任务类型：Bugfix
- 语言/框架：Python 3, pytest
- 环境可复现等级：无外部依赖
