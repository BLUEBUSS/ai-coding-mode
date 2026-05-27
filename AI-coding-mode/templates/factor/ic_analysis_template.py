# -*- coding: utf-8 -*-
"""
因子 IC 分析模板
计算因子的信息系数（Information Coefficient）
用于评估因子的预测能力
"""
import pandas as pd
import numpy as np


def calculate_ic(factor_df, price_df, forward_period=5):
    """
    计算因子 IC（Pearson 相关系数）

    Args:
        factor_df: DataFrame, index=[date, symbol], columns=['factor_value']
        price_df: DataFrame, index=[date, symbol], columns=['close']
        forward_period: 前瞻期数（预测几天后的收益）

    Returns:
        ic_series: 每日 IC 值
        ic_stats: IC 统计指标
    """
    # 计算未来收益率
    price_df = price_df.sort_index()
    price_df['future_return'] = price_df.groupby('symbol')['close'].pct_change(
        periods=forward_period
    ).shift(-forward_period)

    # 合并因子和未来收益
    merged = factor_df.join(price_df[['future_return']], how='inner')

    # 按日期分组计算 IC
    ic_list = []
    for date, group in merged.groupby('date'):
        if len(group) > 2:  # 至少需要 3 个样本
            ic = group['factor_value'].corr(
                group['future_return'],
                method='pearson'
            )
            ic_list.append({'date': date, 'ic': ic})

    ic_series = pd.DataFrame(ic_list).set_index('date')['ic']

    # 计算 IC 统计指标
    ic_stats = {
        'IC Mean': ic_series.mean(),
        'IC Std': ic_series.std(),
        'IC IR': ic_series.mean() / ic_series.std() if ic_series.std() != 0 else 0,
        'IC > 0 Ratio': (ic_series > 0).sum() / len(ic_series),
        '|IC| > 0.02 Ratio': (ic_series.abs() > 0.02).sum() / len(ic_series)
    }

    return ic_series, ic_stats


def calculate_rank_ic(factor_df, price_df, forward_period=5):
    """
    计算 Rank IC（Spearman 秩相关系数）
    更稳健，不受极端值影响
    """
    price_df = price_df.sort_index()
    price_df['future_return'] = price_df.groupby('symbol')['close'].pct_change(
        periods=forward_period
    ).shift(-forward_period)

    merged = factor_df.join(price_df[['future_return']], how='inner')

    ic_list = []
    for date, group in merged.groupby('date'):
        if len(group) > 2:
            ic = group['factor_value'].corr(
                group['future_return'],
                method='spearman'  # Spearman 秩相关
            )
            ic_list.append({'date': date, 'rank_ic': ic})

    ic_series = pd.DataFrame(ic_list).set_index('date')['rank_ic']

    ic_stats = {
        'Rank IC Mean': ic_series.mean(),
        'Rank IC Std': ic_series.std(),
        'Rank IC IR': ic_series.mean() / ic_series.std() if ic_series.std() != 0 else 0,
    }

    return ic_series, ic_stats


def calculate_ic_decay(factor_df, price_df, max_period=20):
    """
    计算 IC 衰减（不同前瞻期的 IC 变化）
    评估因子的预测持续性
    """
    decay_results = []

    for period in range(1, max_period + 1):
        ic_series, _ = calculate_ic(factor_df, price_df, forward_period=period)
        decay_results.append({
            'period': period,
            'ic_mean': ic_series.mean(),
            'ic_ir': ic_series.mean() / ic_series.std() if ic_series.std() != 0 else 0
        })

    return pd.DataFrame(decay_results)


# ==================== 使用示例 ====================

def example_usage():
    """
    示例用法
    """
    # 构造示例数据
    dates = pd.date_range('2023-01-01', '2023-12-31', freq='D')
    symbols = ['000001.SZ', '000002.SZ', '000063.SZ']

    # 因子数据
    factor_data = []
    for date in dates:
        for symbol in symbols:
            factor_data.append({
                'date': date,
                'symbol': symbol,
                'factor_value': np.random.randn()  # 随机因子值
            })
    factor_df = pd.DataFrame(factor_data).set_index(['date', 'symbol'])

    # 价格数据
    price_data = []
    for symbol in symbols:
        price_series = 100 * (1 + np.random.randn(len(dates)).cumsum() * 0.01)
        for i, date in enumerate(dates):
            price_data.append({
                'date': date,
                'symbol': symbol,
                'close': price_series[i]
            })
    price_df = pd.DataFrame(price_data).set_index(['date', 'symbol'])

    # 计算 IC
    ic_series, ic_stats = calculate_ic(factor_df, price_df, forward_period=5)

    print("IC 统计指标:")
    for key, value in ic_stats.items():
        print(f"  {key}: {value:.4f}")

    return ic_series, ic_stats


if __name__ == '__main__':
    example_usage()
