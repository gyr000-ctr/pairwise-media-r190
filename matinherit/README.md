# matinherit

## 题面（可直接粘贴）

材质继承不是拼关键字：同名键在子材质改值必须检查冲突，否则变体会静默错版。构造参数 无；define(material, parent, keywords) 返回是否成功，keywords 是 (键, 值) 序列。variant(material) 返回合并后的 (键, 值) 元组（按键升序）；inherited(material) 返回来源为父链的键数；depth(material) 返回链深；count() 返回材质数。边界：material 为空串、父未定义、成环、键为空串、同名键不同值、重复 define，都要给出确定行为；其中前四类与冲突抛 ValueError 或 KeyError，重复 define 返回 False，同值覆盖允许。硬性能：十万次 variant 查询总耗时不超过 250 毫秒；朴素做法每次重建整链，必然超时。结构性要求：必须维护「材质→(父, 键值表)」+ 合并缓存，父链解析后缓存复用。领域约束：子材质与父链同名但不同值必须抛 ValueError；同值允许覆盖并计入 inherited。 工作目录为仓库内的 matinherit/。 验收：cd matinherit && python -m pytest tests -q。 实现只允许使用 Python 标准库。

## 运行方式

```bash
cd matinherit && python -m pytest tests -q
```

初始 15 failed（实现前）。仅使用 Python 标准库。

## 字段

- 所属领域：游戏、图形与多媒体
- 子方向：图形渲染
- 任务类型：Bugfix
- 语言/框架：Python 3, pytest
- 环境可复现等级：无外部依赖
