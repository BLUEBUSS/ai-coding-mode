# vectorbt 向量化回测分析

> 调研日期：2026-04-18
> 源码版本：vectorbt-master（本地源码）
> 调研类型：源码深度分析

---

## 1. 产品概述

### 1.1 定位

vectorbt 是一个**高性能向量化回测框架**，基于 NumPy 数组和 Numba JIT 编译构建，专注于大规模参数扫描和快速原型验证。

### 1.2 核心特点

- 向量化计算（比事件驱动快 100-1000 倍）
- Numba JIT 编译加速
- NumPy 广播机制（一次性测试多参数组合）
- Plotly 交互式可视化（15+ 内置图表）
- API 极简（一行代码回测）

---

## 2. 向量化回测架构

### 2.1 核心组件

```
Portfolio (核心类, portfolio/base.py, ~5400行)
  ├── from_orders()     — 从订单数组模拟（最快）
  ├── from_signals()    — 从信号数组模拟（最常用）
  └── from_order_func() — 从自定义订单函数模拟（最灵活）
      │
      ├── nb.py (Numba 编译函数, ~7000行)
      │     ├── simulate_nb()
      │     ├── simulate_from_orders_nb()
      │     └── simulate_from_signal_func_nb()
      │
      ├── Records (订单/交易/日志记录)
      ├── Indicators (指标工厂)
      └── Plotting (Plotly 可视化)
```

### 2.2 三种模拟模式

**模式一：`from_orders()` — 最快，纯向量化**
```python
pf = vbt.Portfolio.from_orders(
    close,           # 收盘价数组
    size,            # 订单大小数组
    price=open,      # 执行价格
    fees=0.001,      # 手续费
    slippage=0.001   # 滑点
)
```

**模式二：`from_signals()` — 信号驱动，最常用**
```python
pf = vbt.Portfolio.from_signals(
    close,
    entries=entries,        # 入场信号 (bool array)
    exits=exits,            # 出场信号 (bool array)
    sl_stop=0.05,           # 止损 5%
    tp_stop=0.10,           # 止盈 10%
    size=np.inf,            # 全仓
    fees=0.001
)
```

**模式三：`from_order_func()` — 最灵活，Numba 回调**
```python
@njit
def order_func_nb(c, size):
    return nb.order_nb(
        price=c.close[c.i, c.col],
        size=size[c.i]
    )

pf = vbt.Portfolio.from_order_func(close, order_func_nb, size_array)
```

### 2.3 核心模拟引擎

**文件**：`portfolio/nb.py`（约 7000 行，全部 Numba JIT 编译）

核心循环：
```
for each group:
    pre_group_func_nb()
    for each row (time step):
        pre_segment_func_nb()
        for each column in group:
            order = order_func_nb(context)
            exec_state, order_result = execute_order_nb(state, order)
            # 更新 cash, position, debt, free_cash
            post_order_func_nb()
        post_segment_func_nb()
    post_group_func_nb()
```

---

## 3. API 简洁度（LLM 友好度）

### 3.1 一行代码回测

```python
# 完整的 MA 交叉策略回测
fast_ma = vbt.MA.run(close, 10)
slow_ma = vbt.MA.run(close, 20)
entries = fast_ma.ma_crossed_above(slow_ma.ma)
exits = fast_ma.ma_crossed_below(slow_ma.ma)
pf = vbt.Portfolio.from_signals(close, entries, exits, fees=0.001)
```

### 3.2 广播机制（参数扫描）

```python
# 同时测试 5 种参数
ma = vbt.MA.run(close, [10, 20, 30, 40, 50])
# 结果自动扩展为 5 列的 DataFrame
```

### 3.3 LLM 生成难度：低到中

**优势（LLM 友好）**：
- API 极简：`from_signals(close, entries, exits)` 三个参数即可
- 无需类继承，纯函数式调用
- Pandas 原生，LLM 非常熟悉
- 内置止损止盈参数
- 典型策略 5-15 行

**劣势**：
- `from_order_func()` 需要 Numba `@njit` 知识
- 广播规则在多维场景下可能令人困惑

---

## 4. 内置可视化

### 4.1 15+ 种内置图表（全部基于 Plotly）

| 方法 | 功能 |
|------|------|
| `plot_value()` | 组合净值曲线 |
| `plot_cum_returns()` | 累计收益率 |
| `plot_drawdowns()` | 回撤区间 |
| `plot_underwater()` | 水下曲线 |
| `plot_orders()` | 订单标记 |
| `plot_trades()` | 交易标记 |
| `plot_trade_pnl()` | 交易盈亏 |
| `plot_positions()` | 持仓标记 |
| `plot_cash()` | 现金余额 |
| `plot_asset_value()` | 资产价值 |
| `plot_gross_exposure()` | 总敞口 |
| `plot_net_exposure()` | 净敞口 |

### 4.2 Plotly 集成

- 所有绘图返回 `plotly.graph_objects.Figure`
- 支持交互式缩放、悬停提示
- 支持 Jupyter Notebook 内联显示
- 全局颜色方案配置

---

## 5. 性能优化

### 5.1 Numba JIT 编译

- `portfolio/nb.py`（270KB）— 所有订单处理、模拟循环
- `indicators/nb.py`（9KB）— 所有指标计算
- `cache=True`：编译结果缓存到磁盘

### 5.2 与 backtrader 性能对比

| 维度 | backtrader | vectorbt |
|------|-----------|----------|
| 计算方式 | Python 逐 bar 循环 | Numba JIT + 向量化 |
| 指标计算 | 可选向量化 | 全向量化 + 缓存 |
| 订单处理 | Python 对象 | Numba NamedTuple |
| 参数扫描 | multiprocessing | NumPy 广播（单进程） |
| 典型速度差 | 基准 | **快 100-1000 倍** |

---

## 6. 对 FinClaw 的启示

### 6.1 可借鉴的设计

1. **`from_signals()` 模式**：极简的 API 设计，非常适合 LLM 生成代码。FinClaw 的回测场景应该优先支持这种模式。

2. **广播机制**：一次性测试多参数组合，适合参数敏感性分析场景。

3. **Plotly 可视化**：交互式图表，比 matplotlib 更适合 Web 展示。FinClaw 的可视化输出应该优先使用 Plotly。

4. **Numba JIT 加速**：对于大规模计算（蒙特卡洛、参数扫描），Numba 加速是必要的。

5. **统计方法**：`pf.stats()` 一行代码输出完整的绩效统计，包括夏普比率、最大回撤、胜率等。

### 6.2 推荐作为 FinClaw 默认回测引擎

**理由**：
- LLM 友好度最高（`from_signals` 模式）
- 性能最优（Numba JIT）
- 可视化最好（Plotly 交互式）
- API 最简洁（5-15 行代码完成回测）
- Apache 2.0 许可证（商业友好，但有 Commons Clause）

### 6.3 行动建议

1. **将 vectorbt 作为 FinClaw 默认回测引擎**
2. **预装在沙箱模板中**
3. **为 LLM 构建 vectorbt 代码模板库**（常见策略的 from_signals 模板）
4. **将 vectorbt 的 API 文档嵌入 System Prompt**
5. **利用广播机制支持参数敏感性分析场景**
