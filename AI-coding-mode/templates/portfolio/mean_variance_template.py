# -*- coding: utf-8 -*-
"""
均值-方差组合优化模板
使用 cvxpy 求解马科维茨最优组合
"""
import numpy as np
import pandas as pd
import cvxpy as cp


def mean_variance_optimization(returns_df,
                                target_return=None,
                                risk_aversion=1.0,
                                allow_short=False,
                                max_position=1.0,
                                min_position=0.0):
    """
    均值-方差组合优化

    Args:
        returns_df: DataFrame，每列一个资产的收益率序列
        target_return: 目标收益率（可选）
        risk_aversion: 风险厌恶系数（越大越保守）
        allow_short: 是否允许做空
        max_position: 单个资产最大权重
        min_position: 单个资产最小权重

    Returns:
        weights: 最优权重向量
        opt_result: 优化结果信息
    """
    # 计算期望收益和协方差矩阵
    mu = returns_df.mean().values * 252  # 年化收益
    Sigma = returns_df.cov().values * 252  # 年化协方差

    n = len(mu)
    w = cp.Variable(n)  # 权重变量

    # 目标函数：最大化收益 - 风险惩罚
    # 或等价于：最小化风险 - 收益
    portfolio_return = mu @ w
    portfolio_variance = cp.quad_form(w, Sigma)

    if target_return is not None:
        # 达到目标收益下的最小风险
        objective = cp.Minimize(portfolio_variance)
        constraints = [portfolio_return >= target_return]
    else:
        # 最大化效用：收益 - 0.5 * 风险厌恶 * 方差
        objective = cp.Maximize(portfolio_return - 0.5 * risk_aversion * portfolio_variance)
        constraints = []

    # 添加约束
    constraints += [cp.sum(w) == 1]  # 权重和为 1

    if not allow_short:
        constraints += [w >= 0]  # 不允许做空

    constraints += [w <= max_position, w >= min_position]  # 单个权重限制

    # 求解
    problem = cp.Problem(objective, constraints)
    problem.solve()

    if problem.status != 'optimal':
        print(f"警告：优化状态为 {problem.status}")

    weights = pd.Series(w.value, index=returns_df.columns)

    opt_result = {
        'weights': weights,
        'expected_return': mu @ w.value,
        'expected_volatility': np.sqrt(w.value @ Sigma @ w.value),
        'sharpe_ratio': (mu @ w.value) / np.sqrt(w.value @ Sigma @ w.value) if np.sqrt(w.value @ Sigma @ w.value) > 0 else 0,
        'status': problem.status
    }

    return weights, opt_result


def calculate_efficient_frontier(returns_df, n_points=50):
    """
    计算有效前沿

    Args:
        returns_df: 收益率数据
        n_points: 前沿上的点数

    Returns:
        frontier_df: 有效前沿数据
    """
    mu = returns_df.mean().values * 252
    Sigma = returns_df.cov().values * 252

    # 确定收益范围
    min_return = mu.min()
    max_return = mu.max()
    target_returns = np.linspace(min_return, max_return, n_points)

    frontier_points = []
    for target in target_returns:
        try:
            _, result = mean_variance_optimization(
                returns_df,
                target_return=target
            )
            if result['status'] == 'optimal':
                frontier_points.append({
                    'return': result['expected_return'],
                    'volatility': result['expected_volatility'],
                    'sharpe': result['sharpe_ratio']
                })
        except:
            pass

    return pd.DataFrame(frontier_points)


def risk_parity_optimization(returns_df):
    """
    风险平价组合
    使每个资产对组合风险的边际贡献相等
    """
    Sigma = returns_df.cov().values * 252
    n = Sigma.shape[0]

    w = cp.Variable(n)
    risk_contrib = cp.multiply(w, Sigma @ w)  # 风险贡献

    # 目标：最小化风险贡献的方差（使其尽可能相等）
    objective = cp.Minimize(cp.sum_squares(risk_contrib - cp.sum(risk_contrib) / n))

    constraints = [
        cp.sum(w) == 1,
        w >= 0
    ]

    problem = cp.Problem(objective, constraints)
    problem.solve()

    weights = pd.Series(w.value, index=returns_df.columns)
    return weights


# ==================== 使用示例 ====================

def example_usage():
    """示例用法"""
    np.random.seed(42)

    # 构造示例收益率数据
    dates = pd.date_range('2023-01-01', '2023-12-31', freq='B')
    assets = ['股票A', '股票B', '股票C', '债券', '黄金']

    returns_data = {}
    for asset in assets:
        if asset == '债券':
            returns_data[asset] = np.random.normal(0.0002, 0.005, len(dates))
        elif asset == '黄金':
            returns_data[asset] = np.random.normal(0.0003, 0.01, len(dates))
        else:
            returns_data[asset] = np.random.normal(0.0005, 0.02, len(dates))

    returns_df = pd.DataFrame(returns_data, index=dates)

    # 均值方差优化
    weights, result = mean_variance_optimization(
        returns_df,
        risk_aversion=2.0
    )

    print("最优权重:")
    for asset, weight in weights.items():
        print(f"  {asset}: {weight:.2%}")

    print(f"\n预期年化收益: {result['expected_return']:.2%}")
    print(f"预期年化波动: {result['expected_volatility']:.2%}")
    print(f"夏普比率: {result['sharpe_ratio']:.2f}")

    # 计算有效前沿
    frontier = calculate_efficient_frontier(returns_df, n_points=20)
    print(f"\n有效前沿点数: {len(frontier)}")

    return weights, result


if __name__ == '__main__':
    example_usage()
