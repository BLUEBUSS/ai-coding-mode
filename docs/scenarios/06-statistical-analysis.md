# 大类 6：统计分析与数据挖掘

## 1. 场景概述

### 定义

统计分析与数据挖掘是利用统计学方法从金融数据中发现规律、验证假设、提取信号的过程。它是金融研究的基础工具，贯穿于投资决策的各个环节——从资产相关性分析到因果关系检验，从收益分布特征到事件影响评估。

### 为什么必须用代码

- **相关性矩阵**：10个资产的相关性矩阵有 45 个独立元素，需要精确计算
- **回归分析**：Fama-MacBeth 两步回归需要对每个截面做回归，再对时间序列做统计检验
- **协整检验**：Engle-Granger 两步法涉及 ADF 单位根检验，需要查临界值表
- **时间序列分析**：ACF/PACF 计算、STL 分解都需要精确的数学运算

当前系统中跨资产相关性分析只能"描述正/负/弱相关关系"，无法给出精确的相关系数矩阵和统计显著性。

### 目标用户画像

| 用户角色 | 典型需求 | 使用频率 |
|----------|----------|----------|
| 行业研究员 | 相关性分析、事件研究 | 每周 |
| 量化研究员 | 回归分析、协整检验 | 每日 |
| 分析师 | 数据探索、分布分析 | 每周 |

### 与现有技能的关系

| 现有技能 | 路径 | 当前能力 | Coding 模式增强 |
|----------|------|----------|-----------------|
| `asset-allocation` | 路径C：跨资产分析 | 描述性相关关系 | 精确相关系数矩阵 |
| `quant-strategy` | 路径F：套利策略 | 概念性协整描述 | 精确协整检验 |

---

## 2. 子场景清单

### 6.1 相关性矩阵与热力图

**优先级**：P0 | **复杂度**：低

**描述**：计算多个资产之间的相关系数矩阵，并以热力图形式可视化，帮助理解资产间的联动关系和分散化效果。

**典型用户问题**：
- "帮我计算沪深300、中证500、创业板指、国债、黄金之间的相关性矩阵"
- "画一个A股主要行业指数的相关性热力图"
- "计算过去1年和过去3年的相关性矩阵，看看相关性是否稳定"
- "用滚动窗口计算沪深300和黄金的动态相关性"

**输入数据需求**：

| 数据 | FinClaw 工具 | 参数 |
|------|-------------|------|
| 指数行情 | `a_stock_index` | sub_domain="指数行情" |
| 个股行情 | `a_stock_equity` | sub_domain="日K线" |
| 期货行情 | `futures` | sub_domain="期货行情" |
| 汇率 | `forex` | sub_domain="即期外汇" |
| 债券 | `bond` | sub_domain="国债" |

**核心计算逻辑**：

```
输入: 多资产日收益率矩阵 R (T×N)
输出: 相关系数矩阵, 热力图

# Pearson 相关系数
corr_pearson = R.corr(method='pearson')

# Spearman 秩相关（对非线性关系更稳健）
corr_spearman = R.corr(method='spearman')

# 滚动相关性
rolling_corr = R['asset1'].rolling(window=60).corr(R['asset2'])

# 统计显著性检验
from scipy.stats import pearsonr
for i in range(N):
    for j in range(i+1, N):
        corr, p_value = pearsonr(R.iloc[:, i], R.iloc[:, j])
        # p_value < 0.05 → 相关性显著
```

**输出形式**：
- 相关系数矩阵表（含 p 值标注）
- 热力图（seaborn.heatmap，带数值标注）
- 聚类热力图（seaborn.clustermap，自动聚类相似资产）
- 滚动相关性时序图

---

### 6.2 回归分析

**优先级**：P0 | **复杂度**：中

**描述**：使用回归方法分析变量之间的定量关系，包括单因子回归、多因子回归和 Fama-MacBeth 两步回归。

**典型用户问题**：
- "帮我做一个CAPM回归：计算这只股票相对沪深300的Beta"
- "用Fama-French三因子模型回归，分解这只基金的收益来源"
- "做一个Fama-MacBeth截面回归，检验PE因子对收益率的解释力"
- "回归分析GDP增速对A股收益率的影响"

**输入数据需求**：

| 数据 | FinClaw 工具 | 参数 |
|------|-------------|------|
| 资产收益率 | `a_stock_equity` / `a_stock_index` | sub_domain="日K线"/"指数行情" |
| 因子数据 | `a_stock_equity` | sub_domain="财务指标"/"估值" |
| 宏观数据 | `macro` | sub_domain 视需求 |

**核心计算逻辑**：

```
# 1. 单因子回归（CAPM）
# R_i - R_f = α + β(R_m - R_f) + ε
import statsmodels.api as sm

X = sm.add_constant(market_excess_return)
model = sm.OLS(stock_excess_return, X).fit()
alpha = model.params[0]
beta = model.params[1]
r_squared = model.rsquared
t_stats = model.tvalues
p_values = model.pvalues

# 2. 多因子回归（Fama-French 三因子）
# R_i - R_f = α + β1*MKT + β2*SMB + β3*HML + ε
X = sm.add_constant(pd.DataFrame({
    'MKT': market_excess_return,
    'SMB': smb_factor,
    'HML': hml_factor
}))
model = sm.OLS(stock_excess_return, X).fit()

# 3. Fama-MacBeth 两步回归
# Step 1: 每个截面日做截面回归 R_i = γ0 + γ1*factor_i + ε_i
gammas = []
for date in dates:
    X = sm.add_constant(factor_values[date])
    model = sm.OLS(returns[date], X).fit()
    gammas.append(model.params)

# Step 2: 对 γ 的时间序列做 t 检验
gamma_mean = np.mean(gammas, axis=0)
gamma_std = np.std(gammas, axis=0)
t_stat = gamma_mean / (gamma_std / np.sqrt(len(gammas)))
```

**输出形式**：
- 回归结果摘要表（系数、t统计量、p值、R²）
- 残差诊断图（残差分布、Q-Q图、残差自相关）
- 因子暴露度柱状图
- Fama-MacBeth γ 时序图

---

### 6.3 协整检验与配对交易

**优先级**：P1 | **复杂度**：中

**描述**：检验两个或多个时间序列之间是否存在长期均衡关系（协整），为配对交易策略提供统计基础。

**典型用户问题**：
- "检验中国平安和中国人寿的股价是否协整"
- "在银行板块中找出所有协整的股票对"
- "帮我构建一个配对交易策略：找到协整对，价差偏离2倍标准差时交易"

**输入数据需求**：两只或多只标的的日K线数据。

**核心计算逻辑**：

```
# Engle-Granger 两步法
from statsmodels.tsa.stattools import adfuller, coint

# Step 1: 协整检验
t_stat, p_value, crit_values = coint(price_A, price_B)
# p_value < 0.05 → 存在协整关系

# Step 2: 估计协整系数
model = sm.OLS(price_A, sm.add_constant(price_B)).fit()
hedge_ratio = model.params[1]

# Step 3: 计算价差（spread）
spread = price_A - hedge_ratio * price_B

# Step 4: 价差的 ADF 检验（确认平稳性）
adf_stat, adf_p = adfuller(spread)[:2]

# Step 5: 配对交易信号
z_score = (spread - spread.mean()) / spread.std()
# z_score > 2: 做空价差（卖A买B）
# z_score < -2: 做多价差（买A卖B）
# |z_score| < 0.5: 平仓
```

**输出形式**：
- 协整检验结果表（t统计量、p值、临界值）
- 价差时序图（含±2σ通道）
- Z-score 信号图
- 配对交易回测结果（如果用户要求）

---

### 6.4 时间序列分析

**优先级**：P1 | **复杂度**：中

**描述**：对金融时间序列进行趋势分解、季节性分析、自相关分析等，揭示数据的内在结构。

**典型用户问题**：
- "帮我对沪深300月度收益率做趋势分解"
- "A股是否存在月份效应？帮我做季节性分析"
- "画出这只股票收益率的ACF和PACF图"
- "检验A股收益率是否存在自相关（可预测性）"

**输入数据需求**：资产价格或收益率时间序列。

**核心计算逻辑**：

```
from statsmodels.tsa.seasonal import STL
from statsmodels.tsa.stattools import acf, pacf

# 趋势分解（STL）
stl = STL(price_series, period=12)  # 月度数据，周期12
result = stl.fit()
trend = result.trend
seasonal = result.seasonal
residual = result.resid

# 自相关函数（ACF）
acf_values = acf(returns, nlags=20)
pacf_values = pacf(returns, nlags=20)

# Ljung-Box 检验（检验自相关是否显著）
from statsmodels.stats.diagnostic import acorr_ljungbox
lb_stat, lb_pvalue = acorr_ljungbox(returns, lags=10)

# 季节性分析
monthly_returns = returns.groupby(returns.index.month).mean()
```

**输出形式**：
- 趋势分解图（原始序列、趋势、季节性、残差四子图）
- ACF/PACF 图（带置信区间）
- 月度收益率柱状图（季节性效应）
- Ljung-Box 检验结果表

---

### 6.5 收益分布分析

**优先级**：P0 | **复杂度**：低

**描述**：分析资产收益率的分布特征，包括偏度、峰度、正态性检验和尾部风险，帮助理解收益的非正态特性。

**典型用户问题**：
- "帮我分析沪深300日收益率的分布特征：偏度、峰度、是否正态"
- "对比A股和美股收益率分布的尾部风险"
- "这只股票的收益率是否服从正态分布？做一个JB检验"

**输入数据需求**：资产日收益率序列。

**核心计算逻辑**：

```
from scipy.stats import skew, kurtosis, jarque_bera, shapiro, kstest

returns = price.pct_change().dropna()

# 基本统计量
stats = {
    'mean': returns.mean(),
    'std': returns.std(),
    'skewness': skew(returns),           # 偏度（正态=0）
    'kurtosis': kurtosis(returns),       # 超额峰度（正态=0）
    'min': returns.min(),
    'max': returns.max(),
    'median': returns.median()
}

# 正态性检验
jb_stat, jb_p = jarque_bera(returns)     # Jarque-Bera 检验
# p < 0.05 → 拒绝正态性假设

sw_stat, sw_p = shapiro(returns[:5000])  # Shapiro-Wilk 检验（样本量限制）

# 尾部风险
left_tail_5pct = np.percentile(returns, 5)   # 5%分位数
right_tail_95pct = np.percentile(returns, 95)
```

**输出形式**：
- 描述性统计表
- 收益率分布直方图（叠加正态分布曲线）
- Q-Q 图（检验正态性）
- 正态性检验结果表

---

### 6.6 事件研究法

**优先级**：P1 | **复杂度**：中

**描述**：评估特定事件（如财报发布、政策变化、并购公告）对股票价格的影响，通过计算累计异常收益（CAR）来量化事件效应。

**典型用户问题**：
- "分析贵州茅台最近5次财报发布前后的股价异常收益"
- "研究降准公告对银行板块的影响，用事件研究法"
- "计算这批股票在业绩预告发布后10天的累计异常收益"

**输入数据需求**：

| 数据 | FinClaw 工具 | 参数 |
|------|-------------|------|
| 标的日K线 | `a_stock_equity` | sub_domain="日K线" |
| 基准指数 | `a_stock_index` | sub_domain="指数行情" |
| 事件日期 | 用户提供或 `open_search` | - |

**核心计算逻辑**：

```
输入: 事件日期列表, 标的收益率, 基准收益率
输出: 异常收益(AR), 累计异常收益(CAR)

# 事件窗口: [-10, +10] 交易日
# 估计窗口: [-120, -11] 交易日

for event_date in event_dates:
    # 1. 估计正常收益模型（市场模型）
    estimation_window = returns[event_date-120 : event_date-11]
    model = OLS(stock_returns, market_returns).fit()  # R_i = α + β*R_m
    
    # 2. 计算事件窗口的异常收益
    event_window = returns[event_date-10 : event_date+10]
    expected_return = model.predict(market_returns_event)
    AR = actual_return - expected_return
    
    # 3. 累计异常收益
    CAR = AR.cumsum()

# 4. 统计检验
# t统计量 = CAR / (σ_AR * sqrt(T))
t_stat = CAR_mean / (CAR_std / np.sqrt(n_events))
```

**输出形式**：
- CAR 时序图（事件窗口内的累计异常收益）
- AR 柱状图（每日异常收益）
- 统计检验结果表（CAR、t统计量、p值）
- 多事件平均 CAR 图

---

### 6.7 Granger 因果检验

**优先级**：P2 | **复杂度**：中

**描述**：检验一个时间序列是否对另一个时间序列有预测能力（Granger 因果关系）。

**典型用户问题**：
- "检验M2增速是否Granger因果于A股收益率"
- "北向资金流入是否领先于沪深300走势？做个Granger检验"
- "铜价变化是否能预测A股走势？"

**输入数据需求**：两个时间序列。

**核心计算逻辑**：

```
from statsmodels.tsa.stattools import grangercausalitytests

# 检验 X 是否 Granger 因果于 Y
# H0: X 的滞后项对 Y 没有额外解释力
data = pd.DataFrame({'Y': y_series, 'X': x_series})
results = grangercausalitytests(data, maxlag=10)

# 输出各滞后阶数的 F 统计量和 p 值
for lag in range(1, 11):
    f_stat = results[lag][0]['ssr_ftest'][0]
    p_value = results[lag][0]['ssr_ftest'][1]
    # p_value < 0.05 → X Granger 因果于 Y
```

**输出形式**：
- Granger 因果检验结果表（各滞后阶数的 F 统计量、p 值）
- 因果关系方向图
- 脉冲响应函数图（可选）

---

### 6.8 主成分分析（PCA）

**优先级**：P2 | **复杂度**：中

**描述**：对多维金融数据进行降维，提取主要驱动因素，用于理解市场结构和构建因子。

**典型用户问题**：
- "对A股28个行业指数做PCA，看看主要驱动因素是什么"
- "用PCA提取收益率矩阵的前3个主成分，解释方差占比是多少？"
- "PCA降维后的因子能否用于选股？"

**输入数据需求**：多资产收益率矩阵。

**核心计算逻辑**：

```
from sklearn.decomposition import PCA

# 标准化
returns_standardized = (returns - returns.mean()) / returns.std()

# PCA
pca = PCA(n_components=5)
components = pca.fit_transform(returns_standardized)

# 解释方差比
explained_variance_ratio = pca.explained_variance_ratio_
cumulative_variance = np.cumsum(explained_variance_ratio)

# 因子载荷矩阵
loadings = pd.DataFrame(
    pca.components_.T,
    columns=[f'PC{i+1}' for i in range(5)],
    index=returns.columns
)
```

**输出形式**：
- 解释方差比柱状图 + 累计曲线
- 因子载荷热力图
- 主成分时序图
- 碎石图（Scree Plot）

---

## 3. 数据桥接方案

### 所需 FinClaw 工具清单

| 工具 | sub_domain | 用途 |
|------|-----------|------|
| `a_stock_equity` | 日K线 | 个股收益率 |
| `a_stock_index` | 指数行情 | 指数收益率 |
| `a_stock_industry` | 行业分类 | 行业指数 |
| `macro` | GDP/CPI/PMI/M2 等 | 宏观变量 |
| `bond` | 国债 | 利率数据 |
| `futures` | 期货行情 | 商品价格 |
| `forex` | 即期外汇 | 汇率数据 |

### 多资产收益率矩阵构建

```python
def build_multi_asset_returns(assets_config, start_date, end_date):
    """
    assets_config: [
        {'name': '沪深300', 'tool': 'a_stock_index', 'symbol': '000300.SH'},
        {'name': '黄金', 'tool': 'futures', 'symbol': 'AU'},
        ...
    ]
    """
    returns = pd.DataFrame()
    for asset in assets_config:
        price = get_price(asset['tool'], asset['symbol'], start_date, end_date)
        returns[asset['name']] = price['close'].pct_change()
    
    # 对齐交易日（取交集）
    returns = returns.dropna()
    return returns
```

---

## 4. Python 环境需求

### 必需库

| 库 | 版本 | 用途 |
|----|------|------|
| numpy | >=1.24 | 数值计算 |
| pandas | >=2.0 | 数据处理 |
| scipy | >=1.10 | 统计检验 |
| statsmodels | >=0.14 | 回归分析、时间序列、Granger 检验 |
| matplotlib | >=3.7 | 基础可视化 |
| seaborn | >=0.12 | 热力图、统计图 |

### 可选库

| 库 | 版本 | 用途 |
|----|------|------|
| scikit-learn | >=1.3 | PCA |
| arch | >=6.0 | GARCH 模型 |

---

## 5. 代码模式设计

### 模板化组件

| 组件 | 策略 |
|------|------|
| 相关性矩阵计算 | **模板化** |
| 回归分析框架 | **半模板化**（OLS 框架固定，变量可配） |
| 协整检验流程 | **模板化** |
| 正态性检验套件 | **模板化**（JB + Shapiro + Q-Q 图） |

### 代码审查要点

1. **p 值解读**：明确显著性水平（通常 5%）
2. **多重检验校正**：多个检验时使用 Bonferroni 或 FDR 校正
3. **平稳性前提**：回归和相关性分析前检查序列平稳性
4. **样本量要求**：统计检验的最小样本量提示

---

## 6. 测试与验证

### 精度基准

| 验证项 | 基准 | 容差 |
|--------|------|------|
| Pearson 相关系数 | numpy.corrcoef | 精确匹配 |
| OLS 回归系数 | statsmodels | 精确匹配 |
| ADF 检验统计量 | statsmodels | 精确匹配 |

### 边界条件测试

| 测试场景 | 预期行为 |
|----------|----------|
| 完全相关的两个序列 | 相关系数 = 1.0 |
| 常数序列 | 相关系数未定义，返回 NaN |
| 样本量 < 30 | 警告样本量不足 |
| 非平稳序列做回归 | 警告伪回归风险 |

---

## 7. 迭代路线图

### MVP（第一阶段）

- 相关性矩阵与热力图（6.1）
- 收益分布分析（6.5）
- 基础回归分析（6.2）：CAPM Beta

### 二期

- 完整回归分析（6.2）：Fama-MacBeth
- 协整检验与配对交易（6.3）
- 时间序列分析（6.4）
- 事件研究法（6.6）

### 三期

- Granger 因果检验（6.7）
- 主成分分析（6.8）
