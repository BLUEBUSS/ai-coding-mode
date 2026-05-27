# -*- coding: utf-8 -*-
"""
风险价值(VaR)计算模板
支持历史模拟法、参数法和蒙特卡洛法
"""
import numpy as np
import pandas as pd
from scipy import stats


def var_historical(returns, confidence_level=0.95):
    """
    历史模拟法计算 VaR
    使用历史收益率的分位数

    Args:
        returns: 收益率序列
        confidence_level: 置信水平（如 0.95 表示 95% VaR）

    Returns:
        VaR值（负数表示损失）
    """
    return np.percentile(returns, (1 - confidence_level) * 100)


def var_parametric(returns, confidence_level=0.95):
    """
    参数法（方差-协方差法）计算 VaR
    假设收益率服从正态分布

    Args:
        returns: 收益率序列
        confidence_level: 置信水平

    Returns:
        VaR值
    """
    mean = returns.mean()
    std = returns.std()
    z_score = stats.norm.ppf(1 - confidence_level)
    return mean + z_score * std


def var_monte_carlo(returns, confidence_level=0.95, n_simulations=10000):
    """
    蒙特卡洛模拟法计算 VaR
    通过随机模拟生成大量可能情景

    Args:
        returns: 收益率序列
        confidence_level: 置信水平
        n_simulations: 模拟次数

    Returns:
        VaR值
    """
    mean = returns.mean()
    std = returns.std()

    # 生成随机收益率
    simulated_returns = np.random.normal(mean, std, n_simulations)

    return np.percentile(simulated_returns, (1 - confidence_level) * 100)


def cvar_historical(returns, confidence_level=0.95):
    """
    条件风险价值(CVaR/Expected Shortfall)
    超过 VaR 阈值时的平均损失
    """
    var = var_historical(returns, confidence_level)
    return returns[returns <= var].mean()


def calculate_var_all_methods(returns, confidence_level=0.95):
    """
    综合计算各种 VaR 方法

    Returns:
        dict: 包含各种 VaR 方法结果
    """
    results = {
        'Confidence Level': f"{confidence_level:.0%}",
        'Historical VaR': var_historical(returns, confidence_level),
        'Parametric VaR': var_parametric(returns, confidence_level),
        'Monte Carlo VaR': var_monte_carlo(returns, confidence_level),
        'Historical CVaR': cvar_historical(returns, confidence_level),
        'Return Mean': returns.mean(),
        'Return Std': returns.std(),
        'Skewness': stats.skew(returns),
        'Kurtosis': stats.kurtosis(returns)
    }
    return results


def rolling_var(returns, window=252, confidence_level=0.95):
    """
    滚动 VaR 计算
    评估风险随时间的变化
    """
    return returns.rolling(window=window).quantile((1 - confidence_level))


# ==================== 组合 VaR 计算 ====================

def portfolio_var(returns_df, weights, confidence_level=0.95):
    """
    计算投资组合的 VaR

    Args:
        returns_df: DataFrame，各资产收益率
        weights: 权重数组
        confidence_level: 置信水平

    Returns:
        Portfolio VaR
    """
    # 计算组合收益率序列
    portfolio_returns = (returns_df * weights).sum(axis=1)

    return var_historical(portfolio_returns, confidence_level)


# ==================== 使用示例 ====================

def example_usage():
    """示例用法"""
    np.random.seed(42)

    # 构造收益率数据（带有偏度的实际分布）
    returns = np.random.standard_t(df=5, size=1000) * 0.02  # t分布，厚尾

    # 计算各种 VaR
    results = calculate_var_all_methods(returns, confidence_level=0.95)

    print("VaR 分析结果:")
    print(f"  置信水平: {results['Confidence Level']}")
    print(f"  历史模拟 VaR: {results['Historical VaR']:.2%}")
    print(f"  参数法 VaR: {results['Parametric VaR']:.2%}")
    print(f"  蒙特卡洛 VaR: {results['Monte Carlo VaR']:.2%}")
    print(f"  历史 CVaR: {results['Historical CVaR']:.2%}")
    print(f"\n收益分布特征:")
    print(f"  均值: {results['Return Mean']:.4f}")
    print(f"  标准差: {results['Return Std']:.4f}")
    print(f"  偏度: {results['Skewness']:.2f}")
    print(f"  峰度: {results['Kurtosis']:.2f}")

    return results


if __name__ == '__main__':
    example_usage()
