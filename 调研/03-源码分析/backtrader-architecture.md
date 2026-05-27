# backtrader 回测架构分析

> 调研日期：2026-04-18
> 源码版本：backtrader-master（本地源码）
> 调研类型：源码深度分析

---

## 1. 产品概述

### 1.1 定位

backtrader 是一个成熟的 **Python 事件驱动回测框架**，支持策略回测、实盘交易、多数据源适配。是 Python 量化社区最广泛使用的回测框架之一。

### 1.2 核心特点

- 事件驱动架构
- 丰富的内置指标（40+）
- 多数据源适配（17 个适配器）
- 实盘交易支持（IB、OANDA）
- 完整的订单系统（8 种订单类型）

---

## 2. 事件驱动回测架构

### 2.1 整体架构

```
Cerebro (大脑/引擎)
  ├── Data Feeds (数据源)
  ├── Strategy (策略)
  │     ├── Indicators (指标)
  │     ├── Observers (观察者)
  │     └── Analyzers (分析器)
  ├── Broker (经纪商模拟)
  │     ├── Orders (订单)
  │     ├── Trades (交易)
  │     └── Positions (持仓)
  └── Sizers (仓位管理)
```

### 2.2 事件循环设计

**核心文件**：`cerebro.py`（约 1717 行）

两种运行模式：

**模式一：`_runnext()` — 纯事件驱动**
```python
def _runnext(self, runstrats):
    while d0ret or d0ret is None:
        self._storenotify()      # 1. 存储通知
        self._datanotify()       # 2. 数据通知
        # 3. 推进所有数据源到下一个 bar
        for d in datas:
            drets.append(d.next(ticks=False))
        # 4. 找到最小时间戳，同步多数据源
        dt0 = min(dts)
        # 5. 经纪商通知（处理订单撮合）
        self._brokernotify()
        # 6. 调用策略的 next()
        for strat in runstrats:
            strat._next()
```

**模式二：`_runonce()` — 向量化预计算 + 伪事件（默认，更快）**
```python
def _runonce(self, runstrats):
    # 1. 先对所有指标做向量化计算
    for strat in runstrats:
        strat._once()
    # 2. 然后逐 bar 推进，调用策略的 next
    while True:
        dts = [d.advance_peek() for d in datas]
        dt0 = min(dts)
        if dt0 == float('inf'):
            break
        self._brokernotify()
        for strat in runstrats:
            strat._oncepost(dt0)
```

### 2.3 Strategy 策略类接口

**核心文件**：`strategy.py`（约 1716 行）

| 方法 | 调用时机 | 用途 |
|------|---------|------|
| `__init__()` | 策略实例化时 | 定义指标、变量 |
| `start()` | 回测开始前 | 初始化操作 |
| `prenext()` | 最小周期未满足时 | 预热期逻辑 |
| `next()` | 每个 bar 到达时 | **核心交易逻辑** |
| `notify_order(order)` | 订单状态变化时 | 订单回调 |
| `notify_trade(trade)` | 交易状态变化时 | 交易回调 |
| `stop()` | 回测结束时 | 清理操作 |

**交易方法**：
- `buy()` / `sell()` — 下单
- `close()` — 平仓
- `cancel()` — 撤单
- `buy_bracket()` / `sell_bracket()` — 括号订单
- `order_target_size()` / `order_target_value()` / `order_target_percent()` — 目标仓位

### 2.4 Broker 经纪商模拟

- 初始资金管理（默认 10000）
- 订单撮合（Market/Close/Limit/Stop/StopLimit 等）
- 滑点模拟（百分比/固定）
- 手续费（百分比/固定）
- 保证金交易
- 部分成交

### 2.5 Order 订单系统

**订单类型**：Market, Close, Limit, Stop, StopLimit, StopTrail, StopTrailLimit, Historical

**订单状态**：Created → Submitted → Accepted → Partial/Completed/Canceled/Expired/Margin/Rejected

---

## 3. 指标计算框架

40+ 个内置指标：
- 移动平均：SMA, EMA, DEMA, WMA, HMA, KAMA
- 振荡器：RSI, MACD, Stochastic, CCI, Williams %R
- 波动率：ATR, Bollinger Bands
- 趋势：Ichimoku, Aroon, ADX, PSAR
- 其他：OBV, Pivot Points

---

## 4. LLM 友好度评估

### 4.1 典型策略代码

```python
class MyStrategy(bt.Strategy):
    params = (('period', 20),)
    
    def __init__(self):
        self.sma = bt.indicators.SMA(self.data.close, period=self.p.period)
    
    def next(self):
        if self.data.close[0] > self.sma[0]:
            self.buy()
        elif self.data.close[0] < self.sma[0]:
            self.sell()
```

### 4.2 LLM 生成难度：中高

**优势**：
- 策略模板结构清晰
- 丰富的内置指标
- `self.buy()`/`self.sell()` 接口直观

**劣势**：
- Lines 系统复杂（`self.data.close[0]` 索引方式反直觉）
- 元类系统深度嵌套
- 参数系统特殊（`params = (('period', 20),)` 元组语法）
- 完整策略通常需要 30-80 行

---

## 5. 性能特点

- **逐 bar 事件循环**：策略的 `next()` 是逐 bar 调用的 Python 函数
- **纯 Python 实现**：无 Numba/Cython 加速
- **适合场景**：中小规模回测（数千到数万条 bar）、复杂策略逻辑、实盘对接

---

## 6. 对 FinClaw 的启示

### 6.1 可借鉴的设计

1. **完整的订单系统**：8 种订单类型、完整的状态机，适合精确的策略回测
2. **多数据源适配**：17 个数据源适配器的设计模式
3. **Analyzer 分析器**：可插拔的绩效分析组件

### 6.2 不推荐直接使用的原因

1. **LLM 生成难度高**：Lines 系统和元类系统增加了代码生成的复杂度
2. **性能瓶颈**：纯 Python 实现，大规模回测性能不足
3. **GPL v3 许可证**：商业使用有限制

### 6.3 行动建议

- 不推荐作为 FinClaw 的默认回测引擎
- 可以作为高级用户的可选引擎（需要复杂订单管理时）
- 参考其订单系统和 Analyzer 设计
