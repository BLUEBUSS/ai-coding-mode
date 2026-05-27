# -*- coding: utf-8 -*-
"""
金融可视化模板
包括 K 线图、热力图、有效前沿图等
"""
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import seaborn as sns
import numpy as np
import pandas as pd

# 设置中文字体
plt.rcParams['font.sans-serif'] = ['SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False


def plot_kline_with_indicators(df, title='K线图', figsize=(12, 8)):
    """
    绘制带技术指标的 K 线图

    Args:
        df: DataFrame，包含列 ['open', 'high', 'low', 'close', 'volume']
        title: 图表标题
        figsize: 图表尺寸

    Returns:
        fig, axes: matplotlib 图表对象
    """
    import mplfinance as mpf

    # 准备数据
    df_plot = df[['open', 'high', 'low', 'close', 'volume']].copy()

    # 添加移动平均线
    df_plot['MA5'] = df_plot['close'].rolling(5).mean()
    df_plot['MA20'] = df_plot['close'].rolling(20).mean()

    # 绘制 K 线图
    apds = [
        mpf.make_addplot(df_plot['MA5'], color='blue', width=1),
        mpf.make_addplot(df_plot['MA20'], color='orange', width=1)
    ]

    fig, axes = mpf.plot(
        df_plot,
        type='candle',
        volume=True,
        addplot=apds,
        title=title,
        figsize=figsize,
        returnfig=True
    )

    return fig, axes


def plot_correlation_heatmap(corr_matrix, title='相关性热力图', figsize=(10, 8)):
    """
    绘制相关性矩阵热力图

    Args:
        corr_matrix: 相关系数矩阵
        title: 图表标题
        figsize: 图表尺寸

    Returns:
        fig, ax: matplotlib 图表对象
    """
    fig, ax = plt.subplots(figsize=figsize)

    mask = np.triu(np.ones_like(corr_matrix, dtype=bool))

    sns.heatmap(
        corr_matrix,
        mask=mask,
        annot=True,
        fmt='.2f',
        cmap='RdYlGn',
        center=0,
        square=True,
        linewidths=0.5,
        cbar_kws={"shrink": 0.8},
        ax=ax
    )

    ax.set_title(title, fontsize=14, fontweight='bold')
    plt.tight_layout()

    return fig, ax


def plot_efficient_frontier(frontier_df, portfolio_return, portfolio_volatility,
                               title='有效前沿', figsize=(10, 6)):
    """
    绘制马科维茨有效前沿

    Args:
        frontier_df: 有效前沿数据（包含 return, volatility）
        portfolio_return: 当前组合收益
        portfolio_volatility: 当前组合波动率

    Returns:
        fig, ax: matplotlib 图表对象
    """
    fig, ax = plt.subplots(figsize=figsize)

    # 绘制有效前沿
    ax.plot(frontier_df['volatility'], frontier_df['return'],
            'b-', linewidth=2, label='有效前沿')

    # 标记当前组合
    ax.scatter(portfolio_volatility, portfolio_return,
               c='red', s=100, marker='*', label='当前组合', zorder=5)

    # 添加夏普比率等高线（可选）
    if 'sharpe' in frontier_df.columns:
        scatter = ax.scatter(frontier_df['volatility'], frontier_df['return'],
                             c=frontier_df['sharpe'], cmap='viridis',
                             alpha=0.5, s=20)
        plt.colorbar(scatter, ax=ax, label='夏普比率')

    ax.set_xlabel('波动率 (标准差)', fontsize=12)
    ax.set_ylabel('预期收益', fontsize=12)
    ax.set_title(title, fontsize=14, fontweight='bold')
    ax.legend()
    ax.grid(True, alpha=0.3)

    return fig, ax


def plot_drawdown_underwater(returns, title='回撤水下图', figsize=(12, 5)):
    """
    绘制回撤水下图
    展示组合从历史高点回撤的百分比

    Args:
        returns: 收益率序列

    Returns:
        fig, ax: matplotlib 图表对象
    """
    # 计算累计收益和回撤
    cumulative = (1 + returns).cumprod()
    running_max = cumulative.expanding().max()
    drawdown = (cumulative - running_max) / running_max

    fig, ax = plt.subplots(figsize=figsize)

    ax.fill_between(drawdown.index, drawdown.values, 0,
                    color='red', alpha=0.3, label='回撤')
    ax.plot(drawdown.index, drawdown.values, color='darkred', linewidth=1)

    ax.set_xlabel('时间', fontsize=12)
    ax.set_ylabel('回撤 (%)', fontsize=12)
    ax.set_title(title, fontsize=14, fontweight='bold')
    ax.legend()
    ax.grid(True, alpha=0.3)

    # 格式化 y 轴为百分比
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda y, _: '{:.0%}'.format(y)))

    return fig, ax


def plot_rolling_metrics(returns, window=252, figsize=(12, 8)):
    """
    绘制滚动指标图（滚动夏普、滚动波动率）

    Args:
        returns: 收益率序列
        window: 滚动窗口（默认 252 个交易日 = 1 年）

    Returns:
        fig, axes: matplotlib 图表对象
    """
    # 计算滚动指标
    rolling_mean = returns.rolling(window).mean() * 252
    rolling_std = returns.rolling(window).std() * np.sqrt(252)
    rolling_sharpe = rolling_mean / rolling_std

    fig, axes = plt.subplots(3, 1, figsize=figsize, sharex=True)

    # 滚动收益
    rolling_mean.plot(ax=axes[0], color='blue')
    axes[0].set_ylabel('年化收益')
    axes[0].set_title('滚动指标分析')
    axes[0].grid(True, alpha=0.3)

    # 滚动波动率
    rolling_std.plot(ax=axes[1], color='orange')
    axes[1].set_ylabel('年化波动率')
    axes[1].grid(True, alpha=0.3)

    # 滚动夏普
    rolling_sharpe.plot(ax=axes[2], color='green')
    axes[2].set_ylabel('夏普比率')
    axes[2].axhline(y=0, color='red', linestyle='--', alpha=0.5)
    axes[2].grid(True, alpha=0.3)

    plt.tight_layout()

    return fig, axes


# ==================== 使用示例 ====================

def example_usage():
    """示例用法"""
    np.random.seed(42)

    # 构造示例数据
    dates = pd.date_range('2023-01-01', '2023-12-31', freq='B')
    n = len(dates)

    # 构造价格数据
    returns = np.random.normal(0.0005, 0.02, n)
    close = 100 * np.exp(np.cumsum(returns))

    # 构造 OHLC 数据
    df = pd.DataFrame({
        'open': close * (1 + np.random.randn(n) * 0.01),
        'high': close * (1 + abs(np.random.randn(n)) * 0.02),
        'low': close * (1 - abs(np.random.randn(n)) * 0.02),
        'close': close,
        'volume': np.random.randint(1000000, 5000000, n)
    }, index=dates)

    # 绘制回撤图
    returns_series = pd.Series(returns, index=dates)
    fig, ax = plot_drawdown_underwater(returns_series)
    plt.savefig('drawdown_example.png', dpi=150, bbox_inches='tight')
    print("已保存回撤图到 drawdown_example.png")
    plt.close()

    # 绘制相关性热力图
    corr_data = pd.DataFrame({
        'A': np.random.randn(100),
        'B': np.random.randn(100),
        'C': np.random.randn(100)
    })
    corr_matrix = corr_data.corr()
    fig, ax = plot_correlation_heatmap(corr_matrix, title='资产相关性')
    plt.savefig('correlation_example.png', dpi=150, bbox_inches='tight')
    print("已保存相关性热力图到 correlation_example.png")
    plt.close()

    return df


if __name__ == '__main__':
    example_usage()
