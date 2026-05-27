# 大类 7：专业可视化与报告生成

## 1. 场景概述

### 定义

专业可视化与报告生成是将金融分析结果以专业级图表和结构化报告形式呈现的过程。好的可视化能让复杂的数据分析结果一目了然，是金融研究成果交付的"最后一公里"。

### 为什么用代码更高效

当前系统仅支持 ECharts 代码块，存在以下限制：

| 限制 | ECharts 现状 | Python 可视化方案 |
|------|-------------|-------------------|
| K线图 | 需要手动构建 OHLC 数据结构 | mplfinance 一行代码 |
| 热力图 | 基础热力图，无聚类 | seaborn.clustermap 自动聚类 |
| 3D 曲面 | 支持有限 | plotly 交互式 3D |
| 瀑布图 | 需要复杂配置 | matplotlib 原生支持 |
| 子图布局 | 不支持多子图 | matplotlib subplot 灵活布局 |
| 统计图 | 无 | seaborn 丰富的统计图表 |
| 导出格式 | 仅网页展示 | PNG/SVG/PDF/HTML |

代码模式可以使用 matplotlib/plotly/seaborn 生成专业级金融图表，支持更丰富的图表类型和更灵活的定制能力。

### 目标用户画像

| 用户角色 | 典型需求 | 使用频率 |
|----------|----------|----------|
| 所有用户 | 分析结果可视化 | 每次分析 |
| 研究员 | 研报级图表 | 每周 |
| 基金经理 | 组合报告 | 每月 |

### 与现有技能的关系

可视化是所有分析场景的输出层，增强所有技能的图表输出能力：
- 从 ECharts 单一方案扩展到 matplotlib/plotly/seaborn 多方案
- 从基础图表扩展到专业金融图表（K线、水下图、瀑布图等）
- 从静态展示扩展到交互式图表和报告

---

## 2. 子场景清单

### 7.1 专业 K 线图

**优先级**：P0 | **复杂度**：中

**描述**：绘制带成交量、均线系统、技术指标子图的专业 K 线图，是金融可视化的基础图表。

**典型用户问题**：
- "帮我画贵州茅台最近3个月的K线图，带5日和20日均线"
- "画一个专业的K线图：主图K线+均线，副图MACD和成交量"
- "在K线图上标注买卖信号点"
- "画出沪深300最近1年的周K线图"

**输入数据需求**：

| 数据 | FinClaw 工具 | 参数 |
|------|-------------|------|
| 日K线 | `a_stock_equity` | sub_domain="日K线" |
| 技术指标 | `a_stock_equity` | sub_domain="技术指标" |

**核心实现逻辑**：

```python
import mplfinance as mpf
import pandas as pd

# 数据准备（mplfinance 要求 DatetimeIndex + OHLCV 列名）
df = pd.DataFrame(data)
df.index = pd.DatetimeIndex(df['date'])
df = df.rename(columns={
    'open': 'Open', 'high': 'High', 
    'low': 'Low', 'close': 'Close', 'volume': 'Volume'
})

# 均线
ma_periods = [5, 10, 20, 60]

# 附加指标（MACD 子图）
macd = df['Close'].ewm(span=12).mean() - df['Close'].ewm(span=26).mean()
signal = macd.ewm(span=9).mean()
histogram = macd - signal

apds = [
    mpf.make_addplot(macd, panel=2, color='blue', ylabel='MACD'),
    mpf.make_addplot(signal, panel=2, color='orange'),
    mpf.make_addplot(histogram, panel=2, type='bar', color='dimgray'),
]

# 绘图
mpf.plot(df, type='candle', mav=ma_periods, volume=True,
         addplot=apds, style='charles',
         title='贵州茅台 日K线图',
         figsize=(14, 10), panel_ratios=(4, 1, 2))
```

**输出形式**：
- 主图：K线 + 均线系统
- 副图1：成交量柱状图
- 副图2：MACD 指标
- 可选：买卖信号标注

---

### 7.2 相关性热力图

**优先级**：P0 | **复杂度**：低

**描述**：以热力图形式展示多资产相关性矩阵，支持聚类排序以发现资产分组结构。

**典型用户问题**：
- "画一个A股主要指数的相关性热力图"
- "用聚类热力图展示行业指数之间的关系"
- "画出股债商三类资产的相关性矩阵"

**输入数据需求**：相关性矩阵（由大类6计算得到）。

**核心实现逻辑**：

```python
import seaborn as sns
import matplotlib.pyplot as plt

# 基础热力图
fig, ax = plt.subplots(figsize=(10, 8))
sns.heatmap(corr_matrix, annot=True, fmt='.2f', cmap='RdBu_r',
            center=0, vmin=-1, vmax=1, square=True,
            linewidths=0.5, ax=ax)
ax.set_title('资产相关性矩阵')

# 聚类热力图（自动按相似性排序）
g = sns.clustermap(corr_matrix, annot=True, fmt='.2f', cmap='RdBu_r',
                   center=0, vmin=-1, vmax=1,
                   figsize=(12, 10), linewidths=0.5)
g.fig.suptitle('资产相关性聚类热力图', y=1.02)
```

**输出形式**：
- 标准热力图（带数值标注）
- 聚类热力图（带树状图）

---

### 7.3 有效前沿图

**优先级**：P1 | **复杂度**：中

**描述**：展示组合优化的有效前沿曲线，标注最大夏普组合、最小方差组合和各资产位置。

**典型用户问题**：
- "画出这4个资产的有效前沿图"
- "在有效前沿上标注我当前组合的位置"
- "画出资本市场线和有效前沿"

**输入数据需求**：有效前沿数据（由大类3计算得到）。

**核心实现逻辑**：

```python
fig, ax = plt.subplots(figsize=(10, 7))

# 有效前沿曲线
ax.plot(ef_volatilities, ef_returns, 'b-', linewidth=2, label='有效前沿')

# 最大夏普组合
ax.scatter(max_sharpe_vol, max_sharpe_ret, marker='*', s=300, 
           c='red', zorder=5, label=f'最大夏普 (SR={max_sharpe:.2f})')

# 最小方差组合
ax.scatter(min_var_vol, min_var_ret, marker='o', s=200,
           c='green', zorder=5, label='最小方差')

# 各资产散点
for i, asset in enumerate(assets):
    ax.scatter(asset_vols[i], asset_rets[i], s=100, zorder=4)
    ax.annotate(asset, (asset_vols[i], asset_rets[i]), 
                textcoords="offset points", xytext=(10, 5))

# 资本市场线
cml_x = np.linspace(0, max(ef_volatilities)*1.2, 100)
cml_y = rf + (max_sharpe_ret - rf) / max_sharpe_vol * cml_x
ax.plot(cml_x, cml_y, 'r--', alpha=0.5, label='资本市场线')

ax.set_xlabel('年化波动率')
ax.set_ylabel('年化收益率')
ax.set_title('有效前沿与最优组合')
ax.legend()
ax.grid(True, alpha=0.3)
```

**输出形式**：
- 有效前沿曲线 + 特殊组合标注 + 资产散点 + 资本市场线

---

### 7.4 风险归因瀑布图

**优先级**：P1 | **复杂度**：中

**描述**：以瀑布图形式展示各因子或资产对组合风险/收益的贡献分解。

**典型用户问题**：
- "用瀑布图展示各行业对组合收益的贡献"
- "画一个风险归因瀑布图，展示各因子的风险贡献"
- "展示压力测试中各资产的损益贡献"

**输入数据需求**：风险/收益归因数据（由大类4计算得到）。

**核心实现逻辑**：

```python
def waterfall_chart(categories, values, title='风险归因瀑布图'):
    fig, ax = plt.subplots(figsize=(12, 6))
    
    cumulative = np.zeros(len(values) + 1)
    for i in range(len(values)):
        cumulative[i+1] = cumulative[i] + values[i]
    
    colors = ['#2ecc71' if v >= 0 else '#e74c3c' for v in values]
    
    for i in range(len(values)):
        bottom = min(cumulative[i], cumulative[i+1])
        height = abs(values[i])
        ax.bar(categories[i], height, bottom=bottom, color=colors[i],
               edgecolor='white', linewidth=0.5)
        
        # 数值标注
        ax.text(i, cumulative[i+1], f'{values[i]:+.2%}',
                ha='center', va='bottom' if values[i] > 0 else 'top',
                fontsize=9)
    
    # 总计柱
    ax.bar('总计', cumulative[-1], color='#3498db', edgecolor='white')
    ax.text(len(values), cumulative[-1], f'{cumulative[-1]:.2%}',
            ha='center', va='bottom', fontweight='bold')
    
    ax.set_title(title)
    ax.axhline(y=0, color='black', linewidth=0.5)
    ax.grid(axis='y', alpha=0.3)
```

**输出形式**：
- 瀑布图（正贡献绿色、负贡献红色、总计蓝色）

---

### 7.5 波动率曲面 3D 图

**优先级**：P2 | **复杂度**：高

**描述**：以 3D 曲面图展示期权隐含波动率随行权价和到期日的变化。

**典型用户问题**：
- "画出50ETF期权的波动率曲面3D图"
- "用交互式3D图展示波动率曲面"

**输入数据需求**：波动率曲面数据（由大类5计算得到）。

**核心实现逻辑**：

```python
import plotly.graph_objects as go

fig = go.Figure(data=[go.Surface(
    x=strike_grid,
    y=maturity_grid,
    z=iv_surface,
    colorscale='Viridis',
    colorbar=dict(title='隐含波动率')
)])

fig.update_layout(
    title='期权隐含波动率曲面',
    scene=dict(
        xaxis_title='行权价',
        yaxis_title='到期日（天）',
        zaxis_title='隐含波动率',
    ),
    width=800, height=600
)
```

**输出形式**：
- 交互式 3D 曲面图（plotly HTML）

---

### 7.6 回撤水下图

**优先级**：P0 | **复杂度**：低

**描述**：展示组合或策略的回撤深度随时间的变化，直观呈现"水下"时间和深度。

**典型用户问题**：
- "画出这个策略的回撤水下图"
- "展示沪深300过去5年的回撤情况"
- "对比两个策略的回撤水下图"

**输入数据需求**：净值序列（由大类1计算得到）。

**核心实现逻辑**：

```python
def underwater_chart(nav_series, title='回撤水下图'):
    # 计算回撤序列
    cummax = nav_series.cummax()
    drawdown = (nav_series - cummax) / cummax
    
    fig, ax = plt.subplots(figsize=(14, 5))
    ax.fill_between(drawdown.index, drawdown.values, 0,
                    color='#e74c3c', alpha=0.5)
    ax.plot(drawdown.index, drawdown.values, color='#c0392b', linewidth=0.8)
    
    ax.set_title(title)
    ax.set_ylabel('回撤幅度')
    ax.set_xlabel('日期')
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda y, _: f'{y:.0%}'))
    ax.grid(True, alpha=0.3)
    
    # 标注最大回撤
    max_dd_idx = drawdown.idxmin()
    max_dd_val = drawdown.min()
    ax.annotate(f'最大回撤: {max_dd_val:.2%}',
                xy=(max_dd_idx, max_dd_val),
                xytext=(max_dd_idx, max_dd_val - 0.05),
                arrowprops=dict(arrowstyle='->', color='black'),
                fontsize=10, fontweight='bold')
```

**输出形式**：
- 红色填充的回撤区域图，标注最大回撤点

---

### 7.7 滚动指标图

**优先级**：P0 | **复杂度**：低

**描述**：展示滚动窗口计算的各类指标（夏普比率、Beta、相关性等）的时序变化。

**典型用户问题**：
- "画出这个策略的滚动252日夏普比率"
- "展示这只股票相对沪深300的滚动Beta"
- "画出两个资产的滚动60日相关性"

**输入数据需求**：收益率序列。

**核心实现逻辑**：

```python
def rolling_metrics_chart(returns, benchmark_returns=None, window=252):
    fig, axes = plt.subplots(3, 1, figsize=(14, 12), sharex=True)
    
    # 滚动夏普比率
    rolling_sharpe = (returns.rolling(window).mean() / 
                      returns.rolling(window).std()) * np.sqrt(252)
    axes[0].plot(rolling_sharpe, color='#2980b9', linewidth=1.2)
    axes[0].axhline(y=0, color='gray', linestyle='--', alpha=0.5)
    axes[0].set_title(f'滚动{window}日夏普比率')
    axes[0].grid(True, alpha=0.3)
    
    # 滚动波动率
    rolling_vol = returns.rolling(window).std() * np.sqrt(252)
    axes[1].plot(rolling_vol, color='#e67e22', linewidth=1.2)
    axes[1].set_title(f'滚动{window}日年化波动率')
    axes[1].yaxis.set_major_formatter(plt.FuncFormatter(lambda y, _: f'{y:.0%}'))
    axes[1].grid(True, alpha=0.3)
    
    # 滚动Beta（如果有基准）
    if benchmark_returns is not None:
        rolling_cov = returns.rolling(window).cov(benchmark_returns)
        rolling_var = benchmark_returns.rolling(window).var()
        rolling_beta = rolling_cov / rolling_var
        axes[2].plot(rolling_beta, color='#27ae60', linewidth=1.2)
        axes[2].axhline(y=1, color='gray', linestyle='--', alpha=0.5)
        axes[2].set_title(f'滚动{window}日Beta')
        axes[2].grid(True, alpha=0.3)
    
    plt.tight_layout()
```

**输出形式**：
- 多子图布局：滚动夏普 + 滚动波动率 + 滚动 Beta

---

### 7.8 财务数据仪表盘

**优先级**：P1 | **复杂度**：中

**描述**：将公司的关键财务指标以仪表盘形式综合展示。

**典型用户问题**：
- "帮我做一个贵州茅台的财务数据仪表盘"
- "展示这家公司近5年的关键财务指标变化趋势"
- "对比两家公司的财务指标仪表盘"

**输入数据需求**：

| 数据 | FinClaw 工具 | 参数 |
|------|-------------|------|
| 财务指标 | `a_stock_equity` | sub_domain="财务指标" |
| 利润表 | `a_stock_equity` | sub_domain="利润表" |
| 估值数据 | `a_stock_equity` | sub_domain="个股估值" |

**核心实现逻辑**：

```python
fig = plt.figure(figsize=(16, 12))
gs = fig.add_gridspec(3, 3, hspace=0.4, wspace=0.3)

# 营收与净利润趋势
ax1 = fig.add_subplot(gs[0, :2])
ax1.bar(years, revenue, alpha=0.7, label='营收')
ax1_twin = ax1.twinx()
ax1_twin.plot(years, net_profit, 'r-o', label='净利润')

# ROE 趋势
ax2 = fig.add_subplot(gs[0, 2])
ax2.plot(years, roe, 'g-o')
ax2.set_title('ROE')

# 毛利率/净利率
ax3 = fig.add_subplot(gs[1, 0])
# ... 更多子图

fig.suptitle(f'{company_name} 财务数据仪表盘', fontsize=16, fontweight='bold')
```

**输出形式**：
- 多子图仪表盘（营收趋势、盈利能力、估值水平、现金流等）

---

### 7.9 交互式报告生成

**优先级**：P2 | **复杂度**：高

**描述**：将分析结果整合为交互式 HTML 报告或 PDF 报告。

**典型用户问题**：
- "把这次回测的结果生成一份HTML报告"
- "帮我生成一份PDF格式的组合分析报告"
- "把所有图表和数据整合成一份完整的研究报告"

**输入数据需求**：各分析场景的计算结果和图表。

**核心实现逻辑**：

```python
# HTML 报告（使用 Jinja2 模板）
from jinja2 import Template
import base64

template = Template("""
<html>
<head><title>{{ title }}</title></head>
<body>
    <h1>{{ title }}</h1>
    <h2>核心结论</h2>
    <p>{{ summary }}</p>
    
    <h2>绩效指标</h2>
    {{ metrics_table }}
    
    <h2>净值曲线</h2>
    <img src="data:image/png;base64,{{ nav_chart_b64 }}" />
    
    <h2>风险分析</h2>
    {{ risk_table }}
    
    <footer>
        <p>数据来源：FinClaw | 生成时间：{{ timestamp }}</p>
        <p>⚠️ 以上分析仅供参考，不构成投资建议。</p>
    </footer>
</body>
</html>
""")

html = template.render(
    title='策略回测报告',
    summary=summary_text,
    metrics_table=metrics_df.to_html(),
    nav_chart_b64=chart_to_base64(nav_fig),
    risk_table=risk_df.to_html(),
    timestamp=datetime.now().strftime('%Y-%m-%d %H:%M')
)
```

**输出形式**：
- HTML 交互式报告
- PDF 静态报告（使用 reportlab 或 weasyprint）

---

## 3. 数据桥接方案

可视化的数据来源通常是其他大类的计算结果，不直接调用 FinClaw 工具。数据流向：

```
大类1-6 的计算结果
    │
    ▼
DataFrame / numpy array
    │
    ▼
matplotlib / plotly / seaborn
    │
    ▼
PNG / SVG / HTML / PDF
```

### 图表输出格式

| 格式 | 用途 | 库 |
|------|------|-----|
| PNG | 默认静态图表 | matplotlib |
| SVG | 高质量矢量图 | matplotlib |
| HTML | 交互式图表 | plotly |
| PDF | 正式报告 | reportlab / weasyprint |

---

## 4. Python 环境需求

### 必需库

| 库 | 版本 | 用途 |
|----|------|------|
| matplotlib | >=3.7 | 基础可视化引擎 |
| seaborn | >=0.12 | 统计可视化 |
| mplfinance | >=0.12 | K线图 |

### 可选库

| 库 | 版本 | 用途 |
|----|------|------|
| plotly | >=5.15 | 交互式图表、3D 曲面 |
| jinja2 | >=3.1 | HTML 报告模板 |
| reportlab | >=4.0 | PDF 生成 |
| weasyprint | >=60 | HTML→PDF 转换 |

---

## 5. 代码模式设计

### 图表风格统一化

```python
# FinClaw 标准图表风格
FINCLAW_STYLE = {
    'figure.figsize': (14, 7),
    'figure.dpi': 150,
    'font.family': 'Microsoft YaHei',  # 中文字体
    'font.size': 11,
    'axes.titlesize': 14,
    'axes.labelsize': 12,
    'axes.grid': True,
    'grid.alpha': 0.3,
    'lines.linewidth': 1.5,
}

# 品牌色系
COLORS = {
    'primary': '#2980b9',    # 主色调蓝
    'secondary': '#27ae60',  # 辅助绿
    'accent': '#e74c3c',     # 强调红
    'warning': '#f39c12',    # 警告橙
    'neutral': '#7f8c8d',    # 中性灰
    'positive': '#2ecc71',   # 正向绿
    'negative': '#e74c3c',   # 负向红
}

# 应用风格
plt.rcParams.update(FINCLAW_STYLE)
```

### 中文字体支持

```python
import matplotlib
matplotlib.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
matplotlib.rcParams['axes.unicode_minus'] = False  # 解决负号显示问题
```

### 图表尺寸标准

| 图表类型 | 推荐尺寸 | 说明 |
|----------|----------|------|
| 单图 | (14, 7) | 标准宽幅 |
| 双子图（上下） | (14, 10) | 两行布局 |
| 三子图（上下） | (14, 12) | 三行布局 |
| 热力图 | (10, 8) | 正方形偏好 |
| 仪表盘 | (16, 12) | 大画布 |
| K线图 | (14, 10) | 含副图 |

### 代码审查要点

1. **中文显示**：确保设置了中文字体，负号正常显示
2. **图表标题**：每个图表必须有标题
3. **坐标轴标签**：必须有 x/y 轴标签和单位
4. **图例**：多系列图表必须有图例
5. **数据来源**：图表底部标注数据来源和日期
6. **分辨率**：DPI >= 150

---

## 6. 测试与验证

### 视觉质量检查

| 检查项 | 标准 |
|--------|------|
| 中文显示 | 无乱码、无方框 |
| 负号显示 | 正常显示"-"而非方框 |
| 图表清晰度 | DPI >= 150，文字可读 |
| 颜色对比度 | 色盲友好，正负值颜色区分明显 |
| 标注完整性 | 标题、轴标签、图例、数据来源齐全 |

### 兼容性测试

| 测试场景 | 预期行为 |
|----------|----------|
| 大规模数据（1000+点） | 图表不卡顿，自动降采样 |
| 极端值 | 坐标轴自动调整，不遮挡主要数据 |
| 空数据 | 显示"无数据"提示，不报错 |
| 中文标签过长 | 自动换行或旋转 |

---

## 7. 迭代路线图

### MVP（第一阶段）

- 专业 K 线图（7.1）：mplfinance 基础 K 线 + 均线 + 成交量
- 相关性热力图（7.2）：seaborn 热力图 + 聚类
- 回撤水下图（7.6）：matplotlib 填充图
- 滚动指标图（7.7）：多子图布局
- 图表风格统一化

### 二期

- 有效前沿图（7.3）
- 风险归因瀑布图（7.4）
- 财务数据仪表盘（7.8）
- K 线图增强（买卖信号标注、多技术指标）

### 三期

- 波动率曲面 3D 图（7.5）
- 交互式报告生成（7.9）
- plotly 交互式图表全面支持
