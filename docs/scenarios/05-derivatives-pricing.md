# 大类 5：衍生品定价与分析

## 1. 场景概述

### 定义

衍生品定价与分析涵盖期权、期货、可转债等衍生工具的理论定价、风险度量和策略分析。核心任务包括：根据市场参数计算衍生品理论价格、从市场价格反推隐含参数（如隐含波动率）、计算风险敏感度（希腊值）、分析策略损益结构。

### 为什么必须用代码

- **Black-Scholes 公式**：涉及正态分布累积函数 N(d1)、N(d2) 的精确计算
- **隐含波动率**：需要 Newton-Raphson 迭代反解，通常需要 5-15 次迭代收敛
- **二叉树模型**：需要构建 N 步二叉树（N=100+），逐节点回溯计算
- **希腊值曲面**：需要在行权价×到期日的二维网格上计算数百个点
- **波动率曲面拟合**：需要对多个行权价和到期日的 IV 数据做插值和拟合

当前 `derivatives` 技能明确标注"希腊值需基于理论计算"、"无直接IV数据"，但 LLM 做这些数值计算极不可靠——Newton-Raphson 迭代、累积正态分布函数的精确值都超出了 LLM 的可靠计算范围。

### 目标用户画像

| 用户角色 | 典型需求 | 使用频率 |
|----------|----------|----------|
| 衍生品交易员 | 定价、希腊值监控、策略分析 | 每日 |
| 量化研究员 | 波动率建模、定价模型研究 | 每周 |
| 风控人员 | 衍生品组合风险评估 | 每日 |

### 与现有技能的关系

| 现有技能 | 当前能力 | Coding 模式增强 |
|----------|----------|-----------------|
| `derivatives` | 理论描述、概念解释 | 精确数值计算 |
| `derivatives` | "希腊值需基于理论计算" | 解析公式精确计算 |
| `derivatives` | "无直接IV数据" | Newton-Raphson 反解 IV |

---

## 2. 子场景清单

### 5.1 期权定价

**优先级**：P0 | **复杂度**：中

**描述**：使用 Black-Scholes 模型或二叉树模型计算欧式/美式期权的理论价格。

**典型用户问题**：
- "帮我计算一个欧式看涨期权的理论价格：标的价格100，行权价105，到期3个月，波动率25%，无风险利率3%"
- "用二叉树模型（100步）给一个美式看跌期权定价"
- "对比BS模型和二叉树模型的定价差异"
- "标的价格从80到120变化时，看涨期权价格如何变化？画一条曲线"

**输入数据需求**：

| 数据 | FinClaw 工具 | 参数 |
|------|-------------|------|
| 标的现价 | `a_stock_equity` / `a_stock_index` | sub_domain="日K线" |
| 期权行情 | `option` | sub_domain="期权行情" |
| 无风险利率 | `bond` | sub_domain="国债" |
| 历史波动率 | 由标的日K线计算 | - |

**核心计算逻辑**：

```
# Black-Scholes 欧式期权定价
def black_scholes(S, K, T, r, sigma, option_type='call'):
    """
    S: 标的价格
    K: 行权价
    T: 到期时间（年）
    r: 无风险利率
    sigma: 波动率
    """
    d1 = (np.log(S/K) + (r + sigma**2/2)*T) / (sigma*np.sqrt(T))
    d2 = d1 - sigma*np.sqrt(T)
    
    if option_type == 'call':
        price = S*norm.cdf(d1) - K*np.exp(-r*T)*norm.cdf(d2)
    else:  # put
        price = K*np.exp(-r*T)*norm.cdf(-d2) - S*norm.cdf(-d1)
    
    return price

# 二叉树模型（CRR）
def binomial_tree(S, K, T, r, sigma, N, option_type='call', american=False):
    dt = T / N
    u = np.exp(sigma * np.sqrt(dt))    # 上涨因子
    d = 1 / u                           # 下跌因子
    p = (np.exp(r*dt) - d) / (u - d)   # 风险中性概率
    
    # 构建价格树
    price_tree = np.zeros((N+1, N+1))
    for j in range(N+1):
        price_tree[N, j] = S * u**j * d**(N-j)
    
    # 终端节点期权价值
    if option_type == 'call':
        option_tree[N, :] = np.maximum(price_tree[N, :] - K, 0)
    else:
        option_tree[N, :] = np.maximum(K - price_tree[N, :], 0)
    
    # 回溯
    for i in range(N-1, -1, -1):
        for j in range(i+1):
            hold_value = np.exp(-r*dt) * (p*option_tree[i+1,j+1] + (1-p)*option_tree[i+1,j])
            if american:
                exercise_value = max(price_tree[i,j]-K, 0) if option_type=='call' else max(K-price_tree[i,j], 0)
                option_tree[i,j] = max(hold_value, exercise_value)
            else:
                option_tree[i,j] = hold_value
    
    return option_tree[0, 0]
```

**输出形式**：
- 期权理论价格
- 定价参数敏感性表
- 期权价格 vs 标的价格曲线图
- 二叉树价格收敛图（步数 vs 价格）

---

### 5.2 隐含波动率计算

**优先级**：P0 | **复杂度**：中

**描述**：从期权市场价格反推隐含波动率（IV），使用 Newton-Raphson 迭代法。

**典型用户问题**：
- "这个期权市场价格是5.2元，帮我算出隐含波动率"
- "计算50ETF期权各行权价的隐含波动率，画出波动率微笑"
- "对比看涨和看跌期权的隐含波动率差异"

**输入数据需求**：

| 数据 | FinClaw 工具 | 参数 |
|------|-------------|------|
| 期权市场价格 | `option` | sub_domain="期权行情" |
| 标的现价 | `a_stock_equity` | sub_domain="日K线" |
| 无风险利率 | `bond` | sub_domain="国债" |

**核心计算逻辑**：

```
def implied_volatility(market_price, S, K, T, r, option_type='call', 
                       tol=1e-8, max_iter=100):
    """Newton-Raphson 迭代反解隐含波动率"""
    sigma = 0.25  # 初始猜测
    
    for i in range(max_iter):
        # 计算 BS 价格
        price = black_scholes(S, K, T, r, sigma, option_type)
        
        # 计算 Vega（BS价格对sigma的偏导数）
        d1 = (np.log(S/K) + (r + sigma**2/2)*T) / (sigma*np.sqrt(T))
        vega = S * norm.pdf(d1) * np.sqrt(T)
        
        # 价格差
        diff = price - market_price
        
        if abs(diff) < tol:
            return sigma
        
        if vega < 1e-12:  # Vega 过小，无法收敛
            break
        
        # Newton-Raphson 更新
        sigma = sigma - diff / vega
        sigma = max(sigma, 0.001)  # 波动率下限
    
    return sigma  # 或返回 NaN 表示未收敛
```

**输出形式**：
- 隐含波动率数值
- 迭代收敛过程表（可选）
- 波动率微笑曲线（行权价 vs IV）

---

### 5.3 希腊值计算与可视化

**优先级**：P0 | **复杂度**：中

**描述**：计算期权的五个主要希腊值（Delta、Gamma、Theta、Vega、Rho），并可视化其随标的价格和到期时间的变化。

**典型用户问题**：
- "帮我计算这个期权的所有希腊值"
- "画出Delta随标的价格变化的曲线"
- "展示Gamma在不同到期时间下的变化"
- "我持有一个期权组合，帮我计算组合的净Delta和净Gamma"

**输入数据需求**：期权参数（S, K, T, r, σ）。

**核心计算逻辑**：

```
# 希腊值解析公式（欧式期权）
def greeks(S, K, T, r, sigma, option_type='call'):
    d1 = (np.log(S/K) + (r + sigma**2/2)*T) / (sigma*np.sqrt(T))
    d2 = d1 - sigma*np.sqrt(T)
    
    # Delta: ∂C/∂S
    if option_type == 'call':
        delta = norm.cdf(d1)
    else:
        delta = norm.cdf(d1) - 1
    
    # Gamma: ∂²C/∂S²
    gamma = norm.pdf(d1) / (S * sigma * np.sqrt(T))
    
    # Theta: ∂C/∂t（每日）
    theta_term1 = -S * norm.pdf(d1) * sigma / (2 * np.sqrt(T))
    if option_type == 'call':
        theta = (theta_term1 - r*K*np.exp(-r*T)*norm.cdf(d2)) / 365
    else:
        theta = (theta_term1 + r*K*np.exp(-r*T)*norm.cdf(-d2)) / 365
    
    # Vega: ∂C/∂σ（每1%波动率变化）
    vega = S * norm.pdf(d1) * np.sqrt(T) / 100
    
    # Rho: ∂C/∂r（每1%利率变化）
    if option_type == 'call':
        rho = K * T * np.exp(-r*T) * norm.cdf(d2) / 100
    else:
        rho = -K * T * np.exp(-r*T) * norm.cdf(-d2) / 100
    
    return {'delta': delta, 'gamma': gamma, 'theta': theta, 
            'vega': vega, 'rho': rho}
```

**输出形式**：
- 希腊值汇总表
- Delta 曲线图（标的价格 vs Delta）
- Gamma 曲线图
- 希腊值随到期时间变化的动态图

---

### 5.4 波动率微笑与曲面拟合

**优先级**：P1 | **复杂度**：高

**描述**：从多个行权价和到期日的期权市场价格中提取隐含波动率，构建波动率曲面。

**典型用户问题**：
- "帮我画出50ETF期权当月合约的波动率微笑"
- "构建50ETF期权的完整波动率曲面（行权价×到期日）"
- "当前的波动率曲面形态是正常的微笑还是偏斜？"

**输入数据需求**：多个行权价和到期日的期权行情。

**核心计算逻辑**：

```
# 1. 获取所有期权合约的市场价格
# 2. 对每个合约计算隐含波动率
# 3. 构建 (行权价, 到期日, IV) 的三维数据
# 4. 使用插值/拟合方法构建平滑曲面

from scipy.interpolate import griddata

strikes = [...]      # 行权价列表
maturities = [...]   # 到期日列表
ivs = [...]          # 对应的隐含波动率

# 网格插值
strike_grid, maturity_grid = np.meshgrid(
    np.linspace(min(strikes), max(strikes), 50),
    np.linspace(min(maturities), max(maturities), 20)
)
iv_surface = griddata((strikes, maturities), ivs, 
                       (strike_grid, maturity_grid), method='cubic')
```

**输出形式**：
- 波动率微笑曲线（2D，单一到期日）
- 波动率曲面 3D 图（plotly）
- 波动率期限结构（ATM IV vs 到期日）

---

### 5.5 期权策略损益图

**优先级**：P1 | **复杂度**：中

**描述**：计算并可视化常见期权策略（牛市价差、熊市价差、跨式、蝶式等）在到期日的损益结构。

**典型用户问题**：
- "画出牛市看涨价差的到期损益图：买入K=100的Call，卖出K=110的Call"
- "帮我分析一个铁鹰策略的最大盈利、最大亏损和盈亏平衡点"
- "对比跨式和宽跨式策略的损益差异"

**输入数据需求**：期权参数、策略腿的定义。

**核心计算逻辑**：

```
def option_payoff(S_range, legs):
    """计算期权策略在到期日的损益"""
    total_payoff = np.zeros_like(S_range, dtype=float)
    total_premium = 0
    
    for leg in legs:
        K = leg['strike']
        premium = leg['premium']
        position = leg['position']  # 1=买入, -1=卖出
        opt_type = leg['type']      # 'call' or 'put'
        
        if opt_type == 'call':
            payoff = np.maximum(S_range - K, 0)
        else:
            payoff = np.maximum(K - S_range, 0)
        
        total_payoff += position * payoff
        total_premium += position * premium
    
    # 净损益 = 到期收益 - 净权利金支出
    pnl = total_payoff - total_premium
    return pnl
```

**输出形式**：
- 到期损益图（标的价格 vs 损益）
- 策略关键指标表（最大盈利、最大亏损、盈亏平衡点）
- 到期前不同时间点的损益曲线族

---

### 5.6 期货基差分析

**优先级**：P1 | **复杂度**：中

**描述**：分析期货与现货之间的基差（Basis = 期货价格 - 现货价格），包括基差时序、年化基差率和期限结构。

**典型用户问题**：
- "帮我分析沪深300股指期货的基差走势，过去1年"
- "当前IF主力合约的年化基差率是多少？是升水还是贴水？"
- "画出股指期货的期限结构曲线（当月、下月、当季、下季）"

**输入数据需求**：

| 数据 | FinClaw 工具 | 参数 |
|------|-------------|------|
| 期货行情 | `futures` | sub_domain="期货行情" |
| 现货指数 | `a_stock_index` | sub_domain="指数行情" |

**核心计算逻辑**：

```
basis = futures_price - spot_price
basis_rate = basis / spot_price
annualized_basis_rate = basis_rate / T * 365  # T为剩余到期天数
```

**输出形式**：
- 基差时序图
- 年化基差率时序图
- 期限结构曲线

---

### 5.7 可转债定价

**优先级**：P2 | **复杂度**：高

**描述**：将可转债分解为纯债价值和转股期权价值，分别定价后合成。

**典型用户问题**：
- "帮我给这只可转债定价，分解纯债价值和期权价值"
- "当前可转债的转股溢价率是多少？是否有投资价值？"

**输入数据需求**：可转债条款、正股价格、信用利差、无风险利率。

**核心计算逻辑**：

```
# 纯债价值 = Σ(票息/(1+r)^t) + 面值/(1+r)^T
bond_value = sum(coupon / (1+r)**t for t in range(1, T+1)) + face_value / (1+r)**T

# 转股期权价值 ≈ BS(S=正股价格, K=转股价格, T=剩余期限, σ=正股波动率)
option_value = black_scholes(stock_price, conversion_price, T, r, sigma) * conversion_ratio

# 可转债理论价值 = max(纯债价值, 转股价值) + 期权时间价值
```

**输出形式**：
- 价值分解表（纯债价值、转股价值、期权价值）
- 转股溢价率分析
- 价值随正股价格变化的曲线

---

### 5.8 Delta 对冲模拟

**优先级**：P2 | **复杂度**：高

**描述**：模拟 Delta 中性对冲策略的历史表现，评估对冲频率和对冲误差。

**典型用户问题**：
- "模拟卖出一个看涨期权后的Delta对冲过程，每日调整"
- "对比每日对冲和每周对冲的对冲误差"
- "Delta-Gamma对冲比纯Delta对冲效果好多少？"

**输入数据需求**：标的历史行情、期权参数。

**核心计算逻辑**：

```
# Delta 对冲模拟
option_position = -1  # 卖出1份看涨期权
hedge_pnl = []

for date in trading_dates:
    S = stock_price[date]
    T_remaining = (expiry - date).days / 365
    
    # 计算当前 Delta
    delta = bs_delta(S, K, T_remaining, r, sigma)
    
    # 调整对冲头寸
    hedge_shares = -option_position * delta
    
    # 计算当日损益
    option_pnl = option_position * (bs_price_today - bs_price_yesterday)
    hedge_pnl = hedge_shares * (S - S_yesterday)
    total_pnl = option_pnl + hedge_pnl
```

**输出形式**：
- 对冲损益时序图
- 累计对冲误差
- 不同对冲频率的误差对比

---

## 3. 数据桥接方案

### 所需 FinClaw 工具清单

| 工具 | sub_domain | 用途 |
|------|-----------|------|
| `option` | 期权行情 | 期权市场价格 |
| `futures` | 期货行情 | 期货价格 |
| `a_stock_equity` | 日K线 | 标的价格、历史波动率 |
| `a_stock_index` | 指数行情 | 现货指数 |
| `bond` | 国债 | 无风险利率 |

---

## 4. Python 环境需求

### 必需库

| 库 | 版本 | 用途 |
|----|------|------|
| numpy | >=1.24 | 数值计算 |
| scipy | >=1.10 | 正态分布函数、优化求解 |
| matplotlib | >=3.7 | 损益图、希腊值曲线 |

### 可选库

| 库 | 版本 | 用途 |
|----|------|------|
| plotly | >=5.15 | 3D 波动率曲面 |
| py_vollib | >=1.0 | 期权定价工具包 |

---

## 5. 代码模式设计

### 模板化组件

| 组件 | 策略 |
|------|------|
| Black-Scholes 公式 | **强制模板化**（标准公式，不允许变体） |
| 希腊值公式 | **强制模板化** |
| Newton-Raphson IV | **模板化**（收敛参数可配） |
| 期权策略损益 | **半模板化**（框架固定，腿可配） |

### 代码审查要点

1. **数值稳定性**：T→0 时避免除零，σ→0 时的退化处理
2. **边界条件**：深度实值/虚值期权的特殊处理
3. **单位一致性**：时间单位（年）、利率（年化）、波动率（年化）
4. **Put-Call Parity**：验证看涨看跌平价关系

---

## 6. 测试与验证

### 精度基准

| 验证项 | 基准 | 容差 |
|--------|------|------|
| BS 定价 | 解析公式 | 精确匹配（<1e-10） |
| 二叉树定价（N=1000） | BS 价格 | ±0.01 |
| 隐含波动率 | 已知 σ 的反解 | ±0.0001 |
| 希腊值 | 解析公式 | 精确匹配 |

### 边界条件测试

| 测试场景 | 预期行为 |
|----------|----------|
| T = 0（到期日） | 期权价值 = 内在价值 |
| σ = 0 | Call = max(S-Ke^(-rT), 0) |
| S >> K（深度实值Call） | Delta → 1 |
| S << K（深度虚值Call） | Delta → 0 |

---

## 7. 迭代路线图

### MVP（第一阶段）

- 期权定价（5.1）：Black-Scholes + 二叉树
- 隐含波动率（5.2）：Newton-Raphson
- 希腊值计算（5.3）：五个希腊值 + 基础可视化

### 二期

- 波动率微笑与曲面（5.4）
- 期权策略损益图（5.5）
- 期货基差分析（5.6）

### 三期

- 可转债定价（5.7）
- Delta 对冲模拟（5.8）
