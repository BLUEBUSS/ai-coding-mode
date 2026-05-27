# -*- coding: utf-8 -*-
"""
期权定价模板
Black-Scholes 模型及希腊值计算
"""
import numpy as np
from scipy import stats
from scipy.optimize import brentq


def black_scholes_call(S, K, T, r, sigma):
    """
    Black-Scholes 欧式看涨期权定价

    Args:
        S: 标的价格
        K: 行权价
        T: 剩余期限（年化，如 0.25 表示 3 个月）
        r: 无风险利率（年化）
        sigma: 波动率（年化）

    Returns:
         Call 期权价格
    """
    d1 = (np.log(S / K) + (r + 0.5 * sigma ** 2) * T) / (sigma * np.sqrt(T))
    d2 = d1 - sigma * np.sqrt(T)

    call = S * stats.norm.cdf(d1) - K * np.exp(-r * T) * stats.norm.cdf(d2)
    return call


def black_scholes_put(S, K, T, r, sigma):
    """Black-Scholes 欧式看跌期权定价（看跌-看涨平价）"""
    call = black_scholes_call(S, K, T, r, sigma)
    put = call + K * np.exp(-r * T) - S
    return put


def calculate_greeks(S, K, T, r, sigma):
    """
    计算期权希腊值

    Returns:
        dict: 包含 Delta, Gamma, Theta, Vega, Rho
    """
    d1 = (np.log(S / K) + (r + 0.5 * sigma ** 2) * T) / (sigma * np.sqrt(T))
    d2 = d1 - sigma * np.sqrt(T)

    # Delta
    call_delta = stats.norm.cdf(d1)
    put_delta = call_delta - 1

    # Gamma（Call 和 Put 相同）
    gamma = stats.norm.pdf(d1) / (S * sigma * np.sqrt(T))

    # Theta
    call_theta = (-(S * stats.norm.pdf(d1) * sigma) / (2 * np.sqrt(T))
                   - r * K * np.exp(-r * T) * stats.norm.cdf(d2)) / 365
    put_theta = (-(S * stats.norm.pdf(d1) * sigma) / (2 * np.sqrt(T))
                  + r * K * np.exp(-r * T) * stats.norm.cdf(-d2)) / 365

    # Vega（Call 和 Put 相同）
    vega = S * stats.norm.pdf(d1) * np.sqrt(T) / 100

    # Rho
    call_rho = K * T * np.exp(-r * T) * stats.norm.cdf(d2) / 100
    put_rho = -K * T * np.exp(-r * T) * stats.norm.cdf(-d2) / 100

    return {
        'Call Delta': call_delta,
        'Put Delta': put_delta,
        'Gamma': gamma,
        'Call Theta': call_theta,
        'Put Theta': put_theta,
        'Vega': vega,
        'Call Rho': call_rho,
        'Put Rho': put_rho
    }


def implied_volatility_call(S, K, T, r, market_price, tol=1e-6):
    """
    反解隐含波动率（Newton-Raphson 迭代）
    从市场价格反推波动率

    Args:
        market_price: 期权市场价格

    Returns:
        隐含波动率
    """
    def objective(sigma):
        return black_scholes_call(S, K, T, r, sigma) - market_price

    # 使用 Brent 方法求解（比牛顿法更稳健）
    try:
        iv = brentq(objective, 1e-6, 5.0, xtol=tol)
        return iv
    except ValueError:
        return np.nan


def option_payoff(S_range, K, option_type='call', premium=0):
    """
    计算期权到期损益

    Args:
        S_range: 标的价格区间（array）
        K: 行权价
        option_type: 'call' 或 'put'
        premium: 期权费（用于计算净损益）

    Returns:
        到期损益数组
    """
    if option_type == 'call':
        payoff = np.maximum(S_range - K, 0) - premium
    else:
        payoff = np.maximum(K - S_range, 0) - premium

    return payoff


# ==================== 期权策略 ====================

def straddle_strategy(S_range, K, call_premium, put_premium):
    """
    跨式策略（同时买入看涨和看跌）
    预期波动率大幅上升时使用
    """
    call_payoff = option_payoff(S_range, K, 'call', call_premium)
    put_payoff = option_payoff(S_range, K, 'put', put_premium)
    return call_payoff + put_payoff


def bull_call_spread(S_range, K1, K2, premium1, premium2):
    """
    牛市价差策略
    买入低行权价 Call，卖出高行权价 Call
    """
    long_call = option_payoff(S_range, K1, 'call', premium1)
    short_call = -option_payoff(S_range, K2, 'call', premium2)
    return long_call + short_call


# ==================== 使用示例 ====================

def example_usage():
    """示例用法"""
    # 参数
    S = 100  # 标的价格
    K = 105  # 行权价
    T = 0.25  # 3个月
    r = 0.05  # 无风险利率 5%
    sigma = 0.20  # 波动率 20%

    # 定价
    call_price = black_scholes_call(S, K, T, r, sigma)
    put_price = black_scholes_put(S, K, T, r, sigma)

    print(f"期权定价 (S={S}, K={K}, T={T}年):")
    print(f"  Call 价格: {call_price:.2f}")
    print(f"  Put 价格: {put_price:.2f}")

    # 希腊值
    greeks = calculate_greeks(S, K, T, r, sigma)
    print(f"\n希腊值:")
    for name, value in greeks.items():
        print(f"  {name}: {value:.4f}")

    # 隐含波动率
    market_price = 3.5
    iv = implied_volatility_call(S, K, T, r, market_price)
    print(f"\n当市场价格为 {market_price} 时:")
    print(f"  隐含波动率: {iv:.2%}")

    return call_price, put_price, greeks


if __name__ == '__main__':
    example_usage()
