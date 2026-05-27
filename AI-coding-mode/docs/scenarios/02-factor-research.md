# 大类 2：因子研究与多因子模型

## 1. 场景概述

### 定义

因子研究是量化投资的核心方法论，通过识别能预测股票未来收益的特征（因子），构建系统化的选股模型。因子可以是基本面指标（PE、ROE）、技术面指标（动量、波动率）、另类数据（资金流向、分析师预期）等。多因子模型则是将多个有效因子合成为综合评分，构建更稳健的选股体系。

### 为什么必须用代码

因子分析需要对数百只股票的截面数据做去极值、标准化、中性化处理，计算 Rank IC 序列、分位组合收益、因子衰减曲线。以沪深300成分股的单因子检验为例：

- 300只股票 × 250个截面日 = 75,000 个因子值需要处理
- 每个截面日需要：去极值 → 标准化 → 中性化 → 排序 → 计算 IC
- 分位组合需要：每期分5组 × 计算组合收益 × 250期累积
- 统计检验需要：IC 均值、标准差、t统计量、IC>0 占比

这些涉及大规模矩阵运算和统计检验，LLM 无法可靠完成。当前 `quant-strategy` 技能的路径B（因子分析）只能给出"描述性"的因子分析结论，无法提供精确的 IC 序列和分位组合净值。

### 目标用户画像

| 用户角色 | 典型需求 | 使用频率 |
|----------|----------|----------|
| 量化研究员 | 因子挖掘、因子检验、多因子模型构建 | 每日 |
| 策略开发者 | 因子有效性验证、因子组合优化 | 每周 |

### 与现有技能的关系

| 现有技能 | 路径 | 当前能力 | Coding 模式增强 |
|----------|------|----------|-----------------|
| `quant-strategy` | 路径B：因子分析 | 描述性因子分析 | 精确因子检验全流程 |
| `quant-strategy` | 因子模板 | 因子定义和计算公式 | 可执行的因子计算代码 |

---

## 2. 子场景清单

### 2.1 单因子有效性检验

**优先级**：P0 | **复杂度**：中

**描述**：对单个因子进行全面的有效性检验，包括 IC 分析、t 检验、IC 时序稳定性等，判断因子是否具有选股能力。

**典型用户问题**：
- "帮我检验EP因子（1/PE）在沪深300上的有效性，计算月度IC和IR"
- "ROE因子在中证500成分股上的选股能力如何？给我完整的IC分析报告"
- "检验过去3年20日动量因子的有效性，包括IC均值、IR、t统计量"
- "帮我测试一个自定义因子：营收增速/PE，看看在全A股上是否有效"

**输入数据需求**：

| 数据 | FinClaw 工具 | 参数 |
|------|-------------|------|
| 标的日K线 | `a_stock_equity` | sub_domain="日K线" |
| 指数成分股 | `a_stock_index` | sub_domain="指数成分股" |
| 估值数据 | `a_stock_equity` | sub_domain="个股估值" |
| 财务指标 | `a_stock_equity` | sub_domain="财务指标" |
| 行业分类 | `a_stock_industry` | sub_domain="行业分类" |

**核心计算逻辑**：

```
输入: 因子值矩阵(stock × date), 收益率矩阵(stock × date)
输出: IC序列, IR, t统计量, IC>0占比

1. 因子预处理（每个截面日独立处理）
   for each date in 截面日期:
       factor_cross = factor_matrix[:, date]
       
       # 去极值（MAD法）
       median = np.median(factor_cross)
       mad = np.median(np.abs(factor_cross - median))
       factor_cross = np.clip(factor_cross, median - 3*1.4826*mad, median + 3*1.4826*mad)
       
       # Z-score 标准化
       factor_cross = (factor_cross - np.mean(factor_cross)) / np.std(factor_cross)

2. IC 计算（Rank IC = Spearman 秩相关）
   ic_series = []
   for each date in 截面日期:
       ic = spearmanr(factor[date], forward_return[date])[0]
       ic_series.append(ic)

3. 统计检验
   ic_mean = np.mean(ic_series)
   ic_std = np.std(ic_series)
   ir = ic_mean / ic_std                    # 信息比率
   t_stat = ic_mean / (ic_std / sqrt(N))    # t统计量
   ic_positive_ratio = count(ic > 0) / N    # IC>0 占比

4. 有效性判断
   有效因子标准：
   - |IC均值| > 0.03
   - |IR| > 0.5
   - IC>0 占比 > 55%（正向因子）或 < 45%（反向因子）
   - |t统计量| > 2.0（5%显著性水平）
```

**输出形式**：

| 输出项 | 格式 |
|--------|------|
| IC 统计摘要表 | Markdown 表格（IC均值、IC标准差、IR、t统计量、IC>0占比） |
| IC 时序图 | matplotlib 柱状图 + 滚动均值线 |
| IC 分布直方图 | matplotlib 直方图 |
| 因子有效性结论 | 文字描述 |

---

### 2.2 分位组合构建与收益分析

**优先级**：P0 | **复杂度**：中

**描述**：按因子值将股票等分为 Q1-Q5（或更多）组，计算各组的累计收益和多空组合收益，直观展示因子的选股能力和单调性。

**典型用户问题**：
- "把沪深300按EP因子分5组，看看Q1到Q5的收益是否单调递增"
- "帮我构建ROE因子的分位组合，月度调仓，计算多空组合的年化收益"
- "动量因子的分位组合收益是什么样的？Q1和Q5的收益差有多大？"

**输入数据需求**：同 2.1。

**核心计算逻辑**：

```
输入: 因子值矩阵, 收益率矩阵, 分组数N=5
输出: 各分位组合净值, 多空组合净值

for each 调仓日:
    # 按因子值排序分组
    sorted_stocks = sort_by_factor(stocks, factor_values)
    groups = split_into_N_groups(sorted_stocks, N)
    
    # 各组等权持有到下一调仓日
    for group_id in range(N):
        group_return = equal_weight_return(groups[group_id], 持仓期收益率)
        group_nav[group_id] *= (1 + group_return)

# 多空组合 = Q1(因子最大组) - Q5(因子最小组)
long_short_nav = Q1_nav / Q5_nav
```

**输出形式**：
- 分位组合累计净值曲线（Q1-Q5 + 基准）
- 分位组合年化收益柱状图
- 多空组合净值曲线
- 分位组合绩效指标表

---

### 2.3 因子预处理流水线

**优先级**：P0 | **复杂度**：中

**描述**：标准化的因子预处理流程，包括去极值、标准化、中性化三个步骤，是所有因子分析的前置环节。

**典型用户问题**：
- "帮我对EP因子做标准的预处理：MAD去极值、Z-score标准化、市值和行业中性化"
- "我有一个自定义因子，需要做行业中性化处理，消除行业偏差"
- "对比去极值前后、中性化前后因子的IC变化"

**输入数据需求**：

| 数据 | FinClaw 工具 | 参数 |
|------|-------------|------|
| 因子原始值 | 依因子类型而定 | - |
| 市值数据 | `a_stock_equity` | sub_domain="个股估值"（取总市值） |
| 行业分类 | `a_stock_industry` | sub_domain="行业分类" |

**核心计算逻辑**：

```
输入: 因子原始值矩阵(stock × date)
输出: 预处理后的因子值矩阵

for each date in 截面日期:
    raw = factor_matrix[:, date]
    
    # Step 1: MAD 去极值
    median = np.median(raw)
    mad = np.median(np.abs(raw - median))
    upper = median + 3 * 1.4826 * mad
    lower = median - 3 * 1.4826 * mad
    winsorized = np.clip(raw, lower, upper)
    
    # Step 2: Z-score 标准化
    standardized = (winsorized - np.mean(winsorized)) / np.std(winsorized)
    
    # Step 3: 市值 + 行业中性化（截面回归取残差）
    # factor = β0 + β1*ln(market_cap) + Σβ_k*industry_dummy_k + ε
    X = np.column_stack([
        np.log(market_cap[:, date]),           # 对数市值
        industry_dummies[:, date]               # 行业哑变量
    ])
    X = sm.add_constant(X)
    model = sm.OLS(standardized, X).fit()
    neutralized = model.resid  # 残差即为中性化后的因子值
```

**输出形式**：
- 预处理前后因子分布对比图（直方图）
- 预处理前后 IC 对比表
- 中性化效果验证（因子与市值/行业的相关性应趋近于0）

---

### 2.4 因子衰减分析

**优先级**：P1 | **复杂度**：中

**描述**：分析因子在不同持仓周期下的预测能力变化，判断因子的信息衰减速度，为确定最优调仓频率提供依据。

**典型用户问题**：
- "EP因子的IC在1天、5天、10天、20天持仓期下分别是多少？衰减快吗？"
- "动量因子的信息半衰期是多少天？"
- "对比价值因子和动量因子的衰减速度"

**输入数据需求**：同 2.1。

**核心计算逻辑**：

```
holding_periods = [1, 5, 10, 20, 40, 60]  # 持仓天数
ic_by_period = {}

for period in holding_periods:
    forward_return = 计算N日前瞻收益率(prices, period)
    ic_series = 计算IC序列(factor, forward_return)
    ic_by_period[period] = {
        'ic_mean': np.mean(ic_series),
        'ir': np.mean(ic_series) / np.std(ic_series)
    }

# 绘制衰减曲线
plot_decay_curve(holding_periods, [ic_by_period[p]['ic_mean'] for p in holding_periods])
```

**输出形式**：
- 因子衰减曲线（持仓期 vs IC均值）
- 各持仓期 IC/IR 对比表
- 最优持仓期建议

---

### 2.5 多因子合成与正交化

**优先级**：P1 | **复杂度**：高

**描述**：将多个有效因子合成为综合因子，包括因子正交化（消除因子间共线性）和加权合成（等权、IC加权、ICIR加权）。

**典型用户问题**：
- "把EP、ROE、动量三个因子合成一个综合因子，用IC加权"
- "这几个因子之间相关性很高，帮我做正交化处理后再合成"
- "对比等权合成和ICIR加权合成的效果差异"

**输入数据需求**：多个因子的预处理后值矩阵。

**核心计算逻辑**：

```
# 因子正交化（施密特正交化）
def orthogonalize(factors):
    """对因子矩阵做施密特正交化"""
    orthogonal = np.zeros_like(factors)
    orthogonal[:, 0] = factors[:, 0]
    for i in range(1, factors.shape[1]):
        residual = factors[:, i]
        for j in range(i):
            projection = np.dot(factors[:, i], orthogonal[:, j]) / np.dot(orthogonal[:, j], orthogonal[:, j])
            residual = residual - projection * orthogonal[:, j]
        orthogonal[:, i] = residual
    return orthogonal

# 加权合成
def composite_factor(factors, method='ic_weighted'):
    if method == 'equal':
        weights = np.ones(n_factors) / n_factors
    elif method == 'ic_weighted':
        weights = ic_means / np.sum(np.abs(ic_means))
    elif method == 'icir_weighted':
        weights = ic_irs / np.sum(np.abs(ic_irs))
    
    return factors @ weights
```

**输出形式**：
- 因子相关性矩阵（正交化前后对比）
- 合成因子的 IC 分析报告
- 不同合成方法的效果对比表

---

### 2.6 Barra 风格因子暴露计算

**优先级**：P2 | **复杂度**：高

**描述**：计算组合或个股在 Barra 风格因子（市值、估值、动量、波动率、流动性、盈利质量等）上的暴露度，用于风险归因和风格分析。

**典型用户问题**：
- "帮我计算这个组合在Barra十大风格因子上的暴露度"
- "我的策略是不是在小盘和动量因子上暴露过大？"
- "对比两个组合的风格因子暴露差异"

**输入数据需求**：标的行情、财务数据、行业分类、市值数据。

**核心计算逻辑**：

```
# Barra 风格因子定义
barra_factors = {
    'Size': log(market_cap),
    'Value': EP + BP + SP + DP,
    'Momentum': 过去12个月收益率（剔除最近1个月）,
    'Volatility': 过去252日收益率标准差,
    'Liquidity': 过去20日日均换手率,
    'Quality': ROE + 资产负债率 + 盈利稳定性,
    'Growth': 营收增速 + 净利润增速,
    'Beta': 对市场收益的回归系数,
    'Leverage': 资产负债率,
    'Dividend': 股息率
}

# 截面回归计算因子收益率
# R_i = α + Σ β_k * f_ik + ε_i
for each date:
    X = factor_exposure_matrix[date]  # N_stocks × K_factors
    y = stock_returns[date]           # N_stocks × 1
    factor_returns[date] = OLS(y, X).params
```

**输出形式**：
- 因子暴露度柱状图
- 因子收益率时序
- 风格偏离分析

---

### 2.7 因子拥挤度监控

**优先级**：P2 | **复杂度**：中

**描述**：监控因子的拥挤程度，当过多资金追逐同一因子时，因子收益可能反转。

**典型用户问题**：
- "当前市场上价值因子是否过于拥挤？"
- "动量因子最近的拥挤度指标怎么样？"
- "帮我监控主要风格因子的拥挤度变化"

**输入数据需求**：因子收益率序列、成交量数据。

**核心计算逻辑**：

```
# 拥挤度指标
1. 因子收益波动率：近期因子收益的波动率上升 → 拥挤度上升
2. 因子估值离散度：因子多头组与空头组的估值差异
3. 因子换手率：因子多头组的平均换手率
4. 因子相关性集中度：因子多头组内股票的平均相关性
```

**输出形式**：
- 拥挤度指标时序图
- 拥挤度预警信号

---

## 3. 数据桥接方案

### 所需 FinClaw 工具清单

| 工具 | sub_domain | 用途 |
|------|-----------|------|
| `a_stock_equity` | 日K线 | 收益率计算 |
| `a_stock_equity` | 个股估值 | PE/PB/PS 等估值因子 |
| `a_stock_equity` | 财务指标 | ROE/ROA/营收增速等 |
| `a_stock_equity` | 利润表 | 净利润、营收 |
| `a_stock_equity` | 资产负债表 | 资产负债率 |
| `a_stock_equity` | 个股资金流向 | 资金流因子 |
| `a_stock_index` | 指数成分股 | 标的池定义 |
| `a_stock_industry` | 行业分类 | 行业中性化 |
| `smart_screener` | - | 批量筛选 |

### 数据格式转换

因子研究需要构建面板数据（Panel Data）：

```python
# 构建 stock × date × factor 的面板数据
panel = {}
for stock in stock_pool:
    stock_data = finclaw_to_dataframe(get_stock_data(stock))
    panel[stock] = stock_data

# 转换为截面格式（每个日期一个截面）
cross_sections = {}
for date in trading_dates:
    cross_sections[date] = pd.DataFrame({
        stock: panel[stock].loc[date] for stock in stock_pool
    }).T
```

### 数据质量处理

| 问题 | 处理方式 |
|------|----------|
| 因子值缺失 | 截面中位数填充或剔除 |
| ST/退市股 | 默认剔除 |
| 新股（上市不足60日） | 剔除 |
| 财务数据滞后 | 使用最近一期已披露数据（避免前视偏差） |
| 行业分类变更 | 使用当期行业分类 |

---

## 4. Python 环境需求

### 必需库

| 库 | 版本 | 用途 |
|----|------|------|
| numpy | >=1.24 | 矩阵运算 |
| pandas | >=2.0 | 面板数据处理 |
| scipy | >=1.10 | Spearman 秩相关、统计检验 |
| statsmodels | >=0.14 | 截面回归（中性化） |
| matplotlib | >=3.7 | IC 时序图、分位组合图 |

### 可选库

| 库 | 版本 | 用途 |
|----|------|------|
| scikit-learn | >=1.3 | PCA、正交化 |
| seaborn | >=0.12 | 因子相关性热力图 |

---

## 5. 代码模式设计

### 模板化组件

| 组件 | 策略 | 说明 |
|------|------|------|
| 因子预处理流水线 | **强制模板化** | MAD→Z-score→中性化是标准流程，不允许跳过 |
| IC 计算 | **强制模板化** | 必须使用 Spearman 秩相关（Rank IC） |
| 分位组合构建 | **模板化** | 等分组 + 等权持有是标准方法 |
| 因子定义 | **自由生成** | 用户自定义因子逻辑 |

### 关键规则

1. **Rank IC 优先**：A股因子分布偏态严重，必须用 Spearman 秩相关而非 Pearson 相关
2. **MAD 去极值**：使用中位数 ± 3 × 1.4826 × MAD，而非均值 ± 3σ（对异常值更稳健）
3. **中性化必做**：至少做市值中性化，行业中性化视需求
4. **财务数据滞后**：使用 point-in-time 数据，避免前视偏差

---

## 6. 测试与验证

### 精度基准

| 验证项 | 基准来源 | 容差 |
|--------|----------|------|
| IC 均值 | 券商研报/学术论文 | ±0.005 |
| 分位组合年化收益 | 同上 | ±1% |
| 因子衰减曲线形状 | 同上 | 定性一致 |

### 边界条件测试

| 测试场景 | 预期行为 |
|----------|----------|
| 因子值全部相同 | IC = 0，不报错 |
| 截面股票数 < 30 | 警告样本量不足 |
| 因子值含 NaN > 50% | 跳过该截面，记录警告 |
| 极端异常值（>100σ） | MAD 去极值后正常处理 |

---

## 7. 迭代路线图

### MVP（第一阶段）

- 单因子有效性检验（2.1）：IC/IR/t统计量
- 分位组合构建（2.2）：Q1-Q5 净值曲线
- 因子预处理流水线（2.3）：MAD → Z-score → 中性化
- 内置因子库：EP、BP、ROE、动量（20日）、波动率（60日）

### 二期

- 因子衰减分析（2.4）
- 多因子合成与正交化（2.5）
- 自定义因子表达式引擎

### 三期

- Barra 风格因子暴露（2.6）
- 因子拥挤度监控（2.7）
- 因子择时模型
