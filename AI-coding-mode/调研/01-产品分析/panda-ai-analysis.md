# Panda AI (PandaFactor) 深度源码分析

> 调研日期：2026-04-18
> 源码版本：panda_factor-main（本地源码）
> 调研类型：源码深度分析 + 网络调研

---

## 1. 产品概述

### 1.1 定位

PandaFactor 是一个**开源量化因子研究平台**，提供因子编写、计算、回测分析和可视化的全流程能力。核心特色是支持**两种因子编写模式**（公式模式和 Python 模式），并集成了 **LLM 智能助手**辅助因子开发。

### 1.2 目标用户

量化研究员、因子开发者。

### 1.3 技术栈

| 层次 | 技术选型 |
|------|---------|
| Web 框架 | FastAPI (主) + Flask (辅) |
| 数据库 | MongoDB (核心存储) |
| 数据处理 | pandas + numpy + scipy |
| LLM 接入 | OpenAI SDK (兼容 DeepSeek) |
| 数据源 | Tushare / RiceQuant / 迅投(XtQuant) |
| 前端 | Vue.js (静态文件托管) |
| 任务调度 | APScheduler |

### 1.4 八大子模块

| 模块 | 职责 | 核心文件 |
|------|------|---------| 
| **panda_common** | 公共配置、日志、数据库连接、通用模型 | `config.py`, `database_handler.py` |
| **panda_data** | 数据访问层：从 MongoDB 读取行情和因子数据 | `market_data_reader.py`, `factor_reader.py` |
| **panda_data_hub** | 数据 ETL 管道：从外部数据源清洗并入库 | 三种数据源 cleaner + scheduler |
| **panda_factor** | 因子计算引擎核心：DSL 解析、算子库、代码执行 | `macro_factor.py`, `factor_utils.py`, `factor_loader.py` |
| **panda_factor_server** | 因子服务 API：CRUD、运行、分析结果查询 | `user_factor_service.py`, `user_factor_pro.py` |
| **panda_llm** | LLM 智能助手：基于 OpenAI 协议的对话服务 | `llm_service.py`, `chat_service.py` |
| **panda_web** | 前端静态资源托管（Vue.js 打包产物） | `main.py` |
| **server** | 备用/旧版服务路由 | `user_factor_pro.py` |

### 1.5 整体架构

```
用户 -> panda_web(Vue前端) -> panda_factor_server(FastAPI API)
                                  |
                    +-------------+-------------+
                    |             |             |
               panda_llm    panda_factor   panda_data
               (LLM对话)    (因子引擎)     (数据读取)
                                  |             |
                            panda_common   panda_data_hub
                            (配置/DB)      (数据ETL)
                                  |
                              MongoDB
```

---

## 2. 场景覆盖分析

### 2.1 支持的分析场景

| 场景 | 支持程度 | 说明 |
|------|---------|------|
| 因子编写 | ★★★★★ | 公式模式 + Python 模式双模式 |
| 因子回测分析 | ★★★★☆ | 分组收益、IC 分析、衰减分析 |
| 因子可视化 | ★★★★☆ | 11 种图表类型 |
| LLM 辅助因子开发 | ★★★☆☆ | 仅对话辅助，无闭环执行 |
| 策略回测 | ★☆☆☆☆ | 仅因子层面，无完整策略回测 |
| 组合优化 | ☆☆☆☆☆ | 不支持 |
| 风险度量 | ☆☆☆☆☆ | 不支持 |
| 衍生品定价 | ☆☆☆☆☆ | 不支持 |

### 2.2 与 FinClaw 7 大类对比

PandaFactor 仅覆盖 FinClaw 7 大类中的**第 2 类（因子研究）**，且深度较好。其他 6 大类均不覆盖。

---

## 3. 技术实现分析（重点）

### 3.1 LLM 代码生成策略

**文件路径**: `panda_llm/panda_llm/services/llm_service.py`

LLM 模块采用**纯 Prompt Engineering** 方案，没有使用 RAG、代码模板库或多轮规划。

#### System Prompt 设计（三段式）

**第一段：角色限定**
```
You are PandaAI Factor Development Assistant...
I will ONLY answer questions related to factor development...
I WILL ALWAYS RESPOND IN CHINESE regardless of the input language.
```

**第二段：知识注入 - 完整算子库文档**

将所有内置函数的签名和参数直接写入 Prompt，分为四类：
- 基础计算函数（10 个）：`RANK`, `RETURNS`, `STDDEV`, `CORRELATION`, `IF`, `MIN`, `MAX`, `ABS`, `LOG`, `POWER`
- 时间序列函数（10 个）：`DELAY`, `SUM`, `TS_MEAN`, `TS_MIN`, `TS_MAX`, `TS_RANK`, `MA`, `EMA`, `SMA`, `WMA`
- 技术指标函数（6 个）：`MACD`, `KDJ`, `RSI`, `BOLL`, `CCI`, `ATR`
- 核心工具函数（5 个）：`RD`, `REF`, `DIFF`, `CROSS`, `FILTER`

**第三段：示例教学**

公式模式示例：
```python
"RANK((CLOSE / DELAY(CLOSE, 20)) - 1)"
```

Python 模式示例：
```python
class MomentumFactor(Factor):
    def calculate(self, factors):
        close = factors['close']
        returns = (close / DELAY(close, 20)) - 1
        return RANK(returns)
```

**第四段：安全约束**
```
IMPORTANT: I will not reference functions that don't exist in the system.
I will avoid using future data...
```

### 3.2 因子 DSL 与算子库

#### 双模式因子定义

**公式模式**（`macro_factor.py:425-498`）：
1. 正则提取公式中的变量名 → 映射到基础因子（`CLOSE -> close`）
2. 从 MongoDB 获取基础因子数据
3. 构建执行上下文（context），注入所有 FactorUtils 方法和数据
4. **直接 `eval()` 执行公式**

```python
# macro_factor.py 第488行
result = eval(result_expr, context)
```

**Python 模式**（`macro_factor.py:625-733`）：
1. AST 安全检查（`_is_safe_ast()`）
2. `FactorLoader.load_factor_class()` 动态加载类
3. 从 AST 中提取 `factors['xxx']` 找到所需基础因子
4. 获取数据并用 `FactorDataWrapper` 包装
5. 调用 `factor.calculate(wrapped_factors)` 执行

**动态类加载机制**（`factor_loader.py:123-182`）：
```python
# 将 FactorUtils 所有方法注入全局命名空间
for method_name in dir(FactorUtils):
    if not method_name.startswith('_'):
        method_code += f"{method_name} = FactorUtils.{method_name}\n"

full_code = setup_code + "\n" + class_code
exec(full_code, module.__dict__)  # 执行用户代码
```

#### 算子库（FactorUtils）

**文件**: `panda_factor/panda_factor/generate/factor_utils.py`（~900 行）

采用**纯静态方法类**设计，所有函数都是 `@staticmethod`，分为三个层级：

| 层级 | 函数数量 | 代表函数 |
|------|---------|---------|
| Level 0 - 核心工具 | 27 个 | `RD`, `RET`, `REF`, `DIFF`, `STD`, `SUM`, `MA`, `EMA`, `SMA`, `WMA` |
| Level 1 - 应用函数 | 10 个 | `COUNT`, `EVERY`, `EXIST`, `FILTER`, `CROSS`, `LONGCROSS` |
| Level 2 - 技术指标 | 20+ 个 | `MACD`, `KDJ`, `RSI`, `BOLL`, `CCI`, `ATR`, `DMI`, `OBV` |
| 高级算子 | 15+ 个 | `RANK`, `INDUSTRY_NEUTRALIZE`, `SCALE`, `COVARIANCE`, `TS_RANK` |

**数据约定**：所有 Series 都使用 `['date', 'symbol']` 双层 MultiIndex，按 `symbol` 分组计算时间序列操作，按 `date` 分组计算截面操作。

#### FactorDataWrapper（代理模式）

`FactorSeries` 类包装 pd.Series，重载了所有运算符（`+`, `-`, `*`, `/`, `**`, `<`, `>` 等），使得因子表达式可以自然地写成数学公式。

### 3.3 代码执行流程

#### 完整执行链路

```
前端提交因子 -> POST /api/v1/run_factor
  -> user_factor_service.run_factor()
    -> 创建 task 记录(MongoDB tasks 集合)
    -> 更新因子状态为运行中(status=1)
    -> 验证参数(validate_factor_params)
    -> 启动后台线程 run_factor_analysis()
      -> panda_data.get_custom_factor()
        -> factor_reader.get_custom_factor()
          -> 从 user_factors 集合读取代码和参数
          -> MacroFactor.create_factor_from_formula/class()
            -> [公式] eval() 执行 / [Python] exec() 执行
          -> 返回因子值 DataFrame
      -> factor_analysis()（因子分析）
      -> 结果写入 factor_analysis_results 集合
    -> 更新因子状态为完成(status=2)
```

#### 安全机制

**文件**: `macro_factor.py:319-390` `_is_safe_ast()`

采用**黑名单机制**（而非白名单），仅阻止已知危险操作：

```python
DANGEROUS_MODULES = {'os', 'subprocess', 'sys', 'shutil', 'pickle', ...}
DANGEROUS_FUNCS = {'eval', 'exec', 'open', 'compile', 'execfile', '__import__'}
```

**安全评价**：
- ❌ 没有进程级沙箱（无 Docker/subprocess 隔离）
- ❌ 没有资源限制（无超时、内存限制）
- ⚠️ AST 检查仅阻止直接的危险模块导入和函数调用
- ⚠️ `exec()` 在主进程中执行用户代码，安全性较弱

#### 错误处理

**文件**: `factor_error_handler.py`

- 从异常栈中定位 `calculate` 方法内的错误行号
- 显示错误上下文代码（前后 3 行）
- 对 `AttributeError` 和 `TypeError` 额外输出变量类型信息
- 自定义 `print` 函数重定向到 logger

### 3.4 数据管道

#### 数据源与存储

**存储**: MongoDB，数据库名 `panda`

| 集合名 | 用途 |
|--------|------|
| `stock_market` | 股票日行情（含 index_component 字段支持沪深 300/中证 500/中证 1000 过滤） |
| `future_market` | 期货行情 |
| `factor_base` | 基础因子数据（open/close/high/low/volume/market_cap/turnover/amount） |
| `user_factors` | 用户因子定义（代码、参数、状态） |
| `factor_analysis_results` | 因子分析结果（图表数据） |
| `tasks` | 任务状态跟踪 |
| `chat_sessions` | LLM 对话历史 |

#### 数据读取优化

- 将日期范围分块（3 个月一块），**多线程并行查询**（ThreadPoolExecutor, max_workers=8）
- 动态计算 MongoDB batch_size（基于字段数估算文档大小）
- 支持指数成分股过滤
- 一次性获取所有基础因子（单次 MongoDB 查询）
- 自动向前扩展 30 天数据（确保窗口函数有足够历史数据）

#### 数据 ETL（panda_data_hub）

支持三种数据源的自动清洗入库：
- **Tushare**: `tushare_stock_market_cleaner.py`
- **RiceQuant**: `ricequant_stock_market_cleaner.py`
- **XtQuant(迅投)**: `xtquant_stock_market_cleaner.py`

通过 APScheduler 实现定时自动更新。

### 3.5 可视化

前端是预编译的 Vue.js SPA，图表数据在后端计算后以 JSON 结构化数据存入 MongoDB，前端通过 API 查询渲染。

支持 11 种图表类型：
1. 分组收益图（各组累计收益率曲线）
2. 单组收益图（头组收益曲线）
3. 超额收益图（相对基准超额）
4. IC 序列图（IC 时序 + 累计 IC）
5. IC 衰减图（IC 随滞后期衰减）
6. IC 分布图（IC 密度分布）
7. IC 自相关图
8. Rank IC 系列（同上四种图的 Rank 版本）
9. 分组收益分析表（年化收益/最大回撤/夏普等）
10. 因子分析指标表（IC_mean/IC_IR 等）
11. 最新因子值 Top 排行

图表数据格式统一为：
```json
{
  "title": "图表标题",
  "x": [{"name": "轴名", "data": [...]}],
  "y": [{"name": "系列名", "data": [...]}]
}
```

---

## 4. 交互体验分析

### 4.1 用户交互模式

- **因子编辑器**：代码编辑器模式，支持公式和 Python 两种语法
- **LLM 对话**：独立的聊天窗口，辅助因子开发（但不与编辑器联动）
- **结果展示**：图表 + 数据表格

### 4.2 输出质量

- 因子分析结果丰富（11 种图表）
- 但 LLM 生成的代码需要手动复制粘贴
- 缺少代码自动验证和执行闭环

---

## 5. 对 FinClaw Coding 模式的启示

### 5.1 可借鉴的设计

1. **System Prompt 知识注入模式**：将完整的 DSL/API 文档直接嵌入 System Prompt，让 LLM 在生成代码时能"看到"所有可用函数。这比 RAG 更简单直接，适合算子库规模有限的场景。FinClaw 可以将金融计算 API 文档嵌入 Prompt。

2. **双模式因子定义**：公式模式（低门槛）+ Python 模式（高灵活性）的组合。FinClaw 可以设计类似的"表达式模式"和"代码模式"。

3. **统一的数据约定**：所有数据使用 `['date', 'symbol']` MultiIndex 的 pd.Series 格式，使得算子可以自由组合。这种"数据合约"设计值得借鉴。

4. **运算符重载的 FactorSeries**：让用户代码可以写出 `close / DELAY(close, 20) - 1` 这样的自然表达式。

5. **后台线程异步执行 + 状态轮询**：因子计算通过 `threading.Thread` 后台执行，前端通过轮询获取进度。

### 5.2 需要超越的方面

1. **LLM 代码生成缺少闭环验证**：PandaFactor 的 LLM 只是"聊天助手"，生成的代码需要用户手动复制粘贴。FinClaw 应该设计 **LLM 生成 → 自动校验 → 自动执行 → 结果反馈 → 迭代修正** 的闭环。

2. **安全沙箱缺失**：直接在主进程中 `exec()` 用户代码，仅有 AST 黑名单检查。FinClaw 应该使用**进程隔离/容器隔离**，并设置 CPU/内存/时间限制。

3. **缺少代码模板库**：LLM 的 Prompt 中只有 2 个简单示例。FinClaw 可以构建**因子代码模板库**，基于用户需求检索最相似的模板作为 Few-shot。

4. **缺少增量计算**：每次运行都是全量计算。对于持久化因子，应该支持增量更新。

5. **图表数据耦合**：图表数据格式在后端硬编码。FinClaw 可以设计更灵活的图表 DSL，让 LLM 也能生成可视化配置。

### 5.3 差异化机会

- PandaFactor 仅覆盖因子研究场景，FinClaw 的 7 大类 52 子场景覆盖面远超
- PandaFactor 的 LLM 集成较浅（仅对话辅助），FinClaw 可以做到深度集成（代码生成-执行-解读全闭环）
- PandaFactor 无安全沙箱，FinClaw 面向 P 端专业用户需要企业级安全

---

## 6. 行动建议

1. **借鉴 System Prompt 知识注入模式**：为 FinClaw 的每个场景类别构建专属的 API 文档 Prompt，嵌入可用的数据工具和计算函数
2. **设计数据合约**：定义 FinClaw 代码执行环境中的标准数据格式（类似 PandaFactor 的 MultiIndex 约定）
3. **构建因子算子库**：参考 PandaFactor 的 FactorUtils 设计，为 FinClaw 构建金融计算工具库
4. **实现代码生成闭环**：LLM 生成代码 → 沙箱执行 → 结果提取 → LLM 解读 → 用户反馈 → 迭代修正
5. **安全沙箱必须从第一天就有**：不能像 PandaFactor 那样直接 `exec()`，需要容器级隔离
