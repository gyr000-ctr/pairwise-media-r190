# skinpack

## 题面（可直接粘贴）

GPU 骨骼槽只有 4 个：权重多于四个必须裁剪并重新归一化，否则整批提交失败。构造参数 max_bones 为不小于 1 的整数，否则抛 ValueError。add(vertex, bones, uv) 登记顶点，bones 是 (骨骼名, 权重) 序列，uv 是 [0,8) 的整数；batch() 返回 [(骨骼元组, uv, 顶点列表)]，骨骼元组为裁剪后按名升序的前 max_bones 大权重骨骼；batches() 返回批数；clipped() 返回被裁剪的顶点数。边界：vertex 为空串、重复 vertex、骨骼数为 0、权重和为 0、uv 越界、权重为负，都要给出确定行为；其中 vertex 与权重非法抛 ValueError，重复 vertex 返回 False，权重多于 max_bones 计入 clipped 并裁剪。硬性能：二十万顶点分组一次总耗时不超过 300 毫秒；朴素做法每顶点回扫全部批，必然超时。结构性要求：必须维护「(骨骼集合, uv)→批编号」哈希表 + 每顶点 top-K 选择，一次查表一次追加。领域约束：裁剪必须保留权重最大的 max_bones 个骨骼（并列按名升序），且裁剪后权重和必须重新归一化为 1。 工作目录为仓库内的 skinpack/。 验收：cd skinpack && python -m pytest tests -q。 实现只允许使用 Python 标准库。

## 运行方式

```bash
cd skinpack && python -m pytest tests -q
```

初始 15 failed（实现前）。仅使用 Python 标准库。

## 字段

- 所属领域：游戏、图形与多媒体
- 子方向：图形渲染
- 任务类型：Bugfix
- 语言/框架：Python 3, pytest
- 环境可复现等级：无外部依赖
