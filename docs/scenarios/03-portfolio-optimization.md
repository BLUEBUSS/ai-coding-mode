# 大类 3：组合构建与优化

## 1. 场景概述

### 定义

组合构建与优化是将投资观点转化为具体持仓权重的过程，核心是在收益与风险之间寻找最优平衡。它回答的核心问题是："给定一组候选资产，每个资产应该配置多少权重？"

### 为什么必须用代码

组合优化是约束优化问题，需要：

- **协方差矩阵计算**：N 个资产需要计算 N×N 的协方差矩阵（50个资产 = 1,275 个协方差值）
- **二次规划求解**：均值-方差优化是标准的二次规划问题，需要数值求解器
- **迭代求解**：风险平价需要迭代算法使各资产风险贡献相等
- **矩阵求逆**：Black-Litterman 模型涉及多次矩阵求逆运算

当前 `asset-allocation` 技能只能用经验值估算波动率（A股 18-22%、美股 14-18%），无法基于真实历史数据计算精确的协方差矩阵，更无法求解约束优化问题。

### 目标用户画像

| 用户角色 | 典型需求 | 使用频率 |
|----------|----------|----------|
| 基金经理 | 组合权重优化、再平衡决策 | 每周/每月 |
| 资产配置顾问 | 大类资产配置方案 | 每月/每季 |
| FOF 管理人 | 基金组合优化 | 每月 |

### 与现有技能的关系

| 现有技能 | 路径 | 当前能力 | Coding 模式增强 |
|----------|------|----------|-----------------|
| `asset-allocation` | 路径A：SAA | 经验值估算的配置方案 | 精确优化求解 |
| `asset-allocation` | 路径D：再平衡 | 简单偏离度计算 | 含成本的再平衡优化 |
| `quant-strategy` | 路径G：组合优化 | 概念性描述 | 可执行的优化代码 |

---

## 2. 子场景清单

### 3.1 均值-方差优化

**优先级**：P0 | **复杂度**：高

**描述**：基于 Markowitz 均值-方差框架，计算有效前沿、最大夏普比率组合和最小方差组合。这是现代组合理论的基石。

**典型用户问题**：
- "给我沪深300、中证500、国债、黄金这4个资产的有效前沿图"
- "用过去3年的数据，帮我找到最大夏普比率的资产配置方案"
- "在股票60%上限的约束下，最优的股债配比是多少？"
- "帮我计算最小方差组合的权重，标的是5只行业ETF"

**输入数据需求**：

| 数据 | FinClaw 工具 | 参数 |
|------|-------------|------|
| 资产日K线 | `a_stock_index` / `a_stock_fund` | sub_domain="指数行情"/"基金行情" |
| 无风险利率 | `bond` | sub_domain="国债"（10Y国债收益率） |
| 期货行情（商品） | `futures` | sub_domain="期货行情" |

**核心计算逻辑**：

```
输入: 资产收益率矩阵 R (T×N), 无风险利率 rf
输出: 有效前沿, 最大夏普组合, 最小方差组合

1. 估计参数
   μ = R.mean() * 252          # 年化预期收益率向量 (N×1)
   Σ = R.cov() * 252           # 年化协方差矩阵 (N×N)

2. 最小方差组合
   min  w'Σw
   s.t. Σw_i = 1, w_i >= 0
   
   # 使用 scipy.optimize.minimize 或 cvxpy 求解

3. 最大夏普比率组合
   max  (w'μ - rf) / sqrt(w'Σw)
   s.t. Σw_i = 1, w_i >= 0
   
   # 等价于: min w'Σw / (w'μ - rf)^2

4. 有效前沿
   for target_return in linspace(min_return, max_return, 100):
       min  w'Σw
       s.t. w'μ = target_return
            Σw_i = 1
            w_i >= 0
       
       efficient_frontier.append((sqrt(w'Σw), target_return))

5. 可视化
   plot(efficient_frontier)
   mark(最小方差组合, 最大夏普组合)
   plot(资本市场线: rf → 最大夏普组合的延长线)
```

**输出形式**：
- 有效前沿图（风险-收益散点 + 曲线 + 特殊组合标注）
- 最优组合权重表
- 组合特征表（预期收益、波动率、夏普比率）
- 各资产的风险贡献分解

---

### 3.2 风险平价组合

**优先级**：P0 | **复杂度**：中

**描述**：构建各资产风险贡献相等的组合，不依赖收益率预测，仅基于风险分散化原则。桥水基金的"全天候策略"即基于此理念。

**典型用户问题**：
- "帮我构建一个风险平价组合，标的是股票、债券、黄金、商品"
- "用风险平价方法配置沪深300、中证500、国债指数、黄金ETF"
- "对比风险平价和等权组合在过去5年的表现"

**输入数据需求**：同 3.1。

**核心计算逻辑**：

```
输入: 资产收益率矩阵 R (T×N)
输出: 风险平价权重

1. 计算协方差矩阵
   Σ = R.cov() * 252

2. 风险平价目标
   # 每个资产的风险贡献 RC_i = w_i * (Σw)_i
   # 组合总风险 σ_p = sqrt(w'Σw)
   # 风险贡献占比 RC_i / σ_p = 1/N (对所有 i)
   
   # 等价优化问题
   min  Σ_i Σ_j (w_i*(Σw)_i - w_j*(Σw)_j)^2
   s.t. Σw_i = 1, w_i >= 0

3. 迭代求解（Spinu 2013 算法）
   w = equal_weight  # 初始等权
   for iteration in range(max_iter):
       marginal_risk = Σ @ w
       risk_contribution = w * marginal_risk
       target_rc = np.sum(risk_contribution) / N
       w_new = target_rc / marginal_risk
       w_new = w_new / np.sum(w_new)  # 归一化
       if converged(w, w_new): break
       w = w_new
```

**输出形式**：
- 风险平价权重表
- 风险贡献分解饼图（验证各资产风险贡献相等）
- 与等权组合的绩效对比

---

### 3.3 Black-Litterman 模型

**优先级**：P1 | **复杂度**：高

**描述**：将市场均衡收益（先验）与投资者主观观点（后验）融合，生成更稳定的预期收益估计，解决均值-方差模型对输入参数过度敏感的问题。

**典型用户问题**：
- "我认为未来半年A股会跑赢港股5个百分点，用BL模型调整配置"
- "基于当前市场均衡，加入我对科技板块看多的观点，优化组合权重"
- "用Black-Litterman模型，融入以下观点：看多债券、看空商品"

**输入数据需求**：同 3.1，加上市场组合权重（市值加权）。

**核心计算逻辑**：

```
输入: Σ(协方差矩阵), w_mkt(市场权重), P(观点矩阵), Q(观点收益), Ω(观点不确定性)
输出: BL后验收益, BL最优权重

1. 计算隐含均衡收益（先验）
   λ = (市场收益 - rf) / σ²_mkt    # 风险厌恶系数
   Π = λ * Σ @ w_mkt                # 隐含均衡收益 (N×1)

2. 融合主观观点（后验）
   τ = 0.05  # 不确定性缩放因子
   
   # 后验收益
   μ_BL = inv(inv(τΣ) + P'inv(Ω)P) @ (inv(τΣ)@Π + P'inv(Ω)@Q)
   
   # 后验协方差
   Σ_BL = inv(inv(τΣ) + P'inv(Ω)P) + Σ

3. 基于后验收益做均值-方差优化
   w_BL = (1/λ) * inv(Σ_BL) @ μ_BL
```

**输出形式**：
- 先验 vs 后验收益对比表
- BL 最优权重 vs 市场权重对比
- 观点对权重的影响分析

---

### 3.4 协方差矩阵估计

**优先级**：P1 | **复杂度**：高

**描述**：协方差矩阵是组合优化的核心输入，其估计质量直接影响优化结果。提供多种估计方法，从简单样本协方差到高级收缩估计。

**典型用户问题**：
- "50只股票的样本协方差矩阵不稳定，帮我用Ledoit-Wolf收缩估计"
- "对比样本协方差和收缩协方差对组合优化结果的影响"
- "用因子模型降维估计协方差矩阵"

**输入数据需求**：多资产日收益率矩阵。

**核心计算逻辑**：

```
# 方法1：样本协方差
Σ_sample = R.cov()

# 方法2：Ledoit-Wolf 收缩
# Σ_shrink = δ*F + (1-δ)*Σ_sample
# F = 结构化目标（如对角矩阵、单因子模型）
# δ = 最优收缩强度（解析解）
from sklearn.covariance import LedoitWolf
Σ_lw = LedoitWolf().fit(R).covariance_

# 方法3：因子模型
# R = B*F + ε
# Σ = B*Σ_F*B' + D（D为特异性风险对角矩阵）
```

**输出形式**：
- 协方差矩阵热力图
- 不同估计方法的对比分析
- 特征值分布图（检查矩阵条件数）

---

### 3.5 组合再平衡模拟

**优先级**：P1 | **复杂度**：中

**描述**：模拟不同再平衡策略（定期、阈值触发）在历史数据上的表现，评估再平衡频率和成本的权衡。

**典型用户问题**：
- "对比月度再平衡和季度再平衡的效果差异"
- "设置5%偏离阈值触发再平衡，回测过去3年的表现"
- "再平衡的交易成本对组合收益的影响有多大？"

**输入数据需求**：同 3.1。

**核心计算逻辑**：

```
strategies = ['monthly', 'quarterly', 'threshold_5pct', 'buy_and_hold']

for strategy in strategies:
    nav = [1.0]
    current_weights = target_weights.copy()
    
    for date in trading_dates:
        # 权重漂移
        current_weights *= (1 + daily_returns[date])
        current_weights /= current_weights.sum()
        
        # 判断是否再平衡
        if should_rebalance(strategy, date, current_weights, target_weights):
            turnover = abs(current_weights - target_weights).sum()
            cost = turnover * transaction_cost
            current_weights = target_weights.copy()
            nav[-1] *= (1 - cost)
        
        nav.append(nav[-1] * (1 + current_weights @ daily_returns[date]))
```

**输出形式**：
- 不同再平衡策略的净值曲线对比
- 再平衡次数和总换手率统计
- 成本-收益权衡分析

---

### 3.6 约束优化

**优先级**：P1 | **复杂度**：高

**描述**：在基础优化模型上添加实际投资约束，如行业上限、个股上限、换手率约束、跟踪误差约束等。

**典型用户问题**：
- "优化组合权重，但单个行业不超过30%，单只股票不超过5%"
- "在跟踪误差不超过3%的约束下，最大化超额收益"
- "换手率不超过20%的约束下，调整组合到最优权重"

**输入数据需求**：同 3.1，加上行业分类数据。

**核心计算逻辑**：

```
import cvxpy as cp

w = cp.Variable(N)
ret = mu @ w
risk = cp.quad_form(w, Sigma)

# 目标函数
objective = cp.Maximize(ret - lambda_ * risk)

# 约束条件
constraints = [
    cp.sum(w) == 1,           # 权重之和为1
    w >= 0,                    # 不允许做空
    w <= 0.05,                 # 个股上限5%
]

# 行业约束
for industry in industries:
    mask = industry_mask[industry]
    constraints.append(w @ mask <= 0.30)  # 行业上限30%

# 换手率约束
constraints.append(cp.norm(w - w_current, 1) <= 0.20)

# 跟踪误差约束
tracking_error = cp.quad_form(w - w_benchmark, Sigma)
constraints.append(tracking_error <= 0.03**2)

problem = cp.Problem(objective, constraints)
problem.solve()
```

**输出形式**：
- 约束优化后的权重表
- 约束绑定情况分析（哪些约束是活跃的）
- 约束对组合效率的影响（约束前后夏普比率对比）

---

### 3.7 目标日期/目标风险组合

**优先级**：P2 | **复杂度**：中

**描述**：根据投资者的退休日期或风险目标，自动调整资产配置的下滑曲线（Glide Path）。

**典型用户问题**：
- "我计划20年后退休，帮我设计一个目标日期组合的下滑曲线"
- "构建一个目标波动率8%的组合，动态调整股债比例"
- "模拟目标日期基金从激进到保守的权重变化路径"

**输入数据需求**：同 3.1，加上投资者画像信息。

**核心计算逻辑**：

```
# 目标日期下滑曲线
def glide_path(years_to_retirement, total_years=40):
    equity_ratio = max(0.2, 0.9 - 0.7 * (1 - years_to_retirement/total_years)**1.5)
    bond_ratio = 1 - equity_ratio
    return {'equity': equity_ratio, 'bond': bond_ratio}

# 目标风险（波动率目标）
def target_volatility(target_vol, asset_vols, correlation_matrix):
    # 求解使组合波动率等于目标值的权重
    # 通常用风险平价作为起点，然后缩放
    w_rp = risk_parity_weights(correlation_matrix)
    portfolio_vol = sqrt(w_rp @ Sigma @ w_rp)
    leverage = target_vol / portfolio_vol
    return w_rp * leverage
```

**输出形式**：
- 下滑曲线图（年份 vs 股债比例）
- 各阶段组合特征表
- 历史模拟净值曲线

---

## 3. 数据桥接方案

### 所需 FinClaw 工具清单

| 工具 | sub_domain | 用途 |
|------|-----------|------|
| `a_stock_index` | 指数行情 | 大类资产收益率 |
| `a_stock_index` | 指数估值 | 估值数据辅助 |
| `a_stock_fund` | 基金行情/净值 | ETF 收益率 |
| `a_stock_equity` | 日K线 | 个股收益率 |
| `a_stock_industry` | 行业分类 | 行业约束 |
| `bond` | 国债 | 无风险利率 |
| `futures` | 期货行情 | 商品资产收益率 |
| `macro` | GDP/CPI | 宏观环境判断 |

### 数据格式转换

```python
# 多资产收益率矩阵构建
def build_return_matrix(assets, start_date, end_date):
    """构建 T×N 的日收益率矩阵"""
    returns = pd.DataFrame()
    for asset in assets:
        price = get_asset_price(asset, start_date, end_date)
        returns[asset.name] = price['close'].pct_change()
    return returns.dropna()
```

---

## 4. Python 环境需求

### 必需库

| 库 | 版本 | 用途 |
|----|------|------|
| numpy | >=1.24 | 矩阵运算 |
| pandas | >=2.0 | 数据处理 |
| scipy | >=1.10 | 优化求解器 |
| cvxpy | >=1.3 | 凸优化建模 |
| matplotlib | >=3.7 | 有效前沿图等 |

### 可选库

| 库 | 版本 | 用途 |
|----|------|------|
| scikit-learn | >=1.3 | Ledoit-Wolf 协方差估计 |
| pypfopt | >=1.5 | 组合优化工具包 |

---

## 5. 代码模式设计

### 优化问题的标准化建模

所有优化问题统一使用 cvxpy 建模，遵循以下模式：

```python
# 标准化优化模板
def optimize_portfolio(mu, Sigma, constraints_config):
    w = cp.Variable(len(mu))
    
    # 目标函数（可配置）
    objective = build_objective(w, mu, Sigma, constraints_config['objective'])
    
    # 约束条件（可配置）
    constraints = build_constraints(w, constraints_config)
    
    problem = cp.Problem(objective, constraints)
    problem.solve(solver=cp.ECOS)
    
    return w.value
```

### 代码审查要点

1. **协方差矩阵正定性**：优化前检查矩阵是否正定
2. **数值稳定性**：避免矩阵条件数过大
3. **约束可行性**：检查约束是否存在可行解
4. **权重归一化**：确保权重之和为1

---

## 6. 测试与验证

### 精度基准

| 验证项 | 基准 | 容差 |
|--------|------|------|
| 最小方差组合权重 | 解析解（无约束时） | ±0.1% |
| 有效前沿形状 | 理论抛物线 | 视觉一致 |
| 风险平价风险贡献 | 各资产相等 | ±0.5% |

### 边界条件测试

| 测试场景 | 预期行为 |
|----------|----------|
| 2个资产 | 正常运行，有效前沿为抛物线 |
| 协方差矩阵奇异 | 使用收缩估计或报错提示 |
| 约束无可行解 | 明确报错，提示放松约束 |
| 所有资产收益率相同 | 最小方差组合为等权 |

---

## 7. 迭代路线图

### MVP（第一阶段）

- 均值-方差优化（3.1）：有效前沿 + 最大夏普 + 最小方差
- 风险平价组合（3.2）
- 有效前沿可视化

### 二期

- Black-Litterman 模型（3.3）
- 协方差矩阵估计（3.4）：样本 + Ledoit-Wolf
- 约束优化（3.6）：行业/个股上限

### 三期

- 组合再平衡模拟（3.5）
- 目标日期/目标风险组合（3.7）
