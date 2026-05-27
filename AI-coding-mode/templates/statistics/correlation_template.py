# -*- coding: utf-8 -*-
"""
相关性分析模板
包括相关性矩阵、热力图、显著性检验
"""
import numpy as np
import pandas as pd
from scipy import stats


def correlation_matrix(df, method='pearson'):
    """
    计算相关性矩阵

    Args:
        df: DataFrame，每列一个变量
        method: 'pearson', 'spearman', 'kendall'

    Returns:
        corr_matrix: 相关系数矩阵
        pvalue_matrix: p值矩阵（显著性）
    """
    corr_matrix = df.corr(method=method)

    # 计算 p 值矩阵
    n = len(df)
    pvalue_matrix = pd.DataFrame(np.zeros_like(corr_matrix),
                                  index=corr_matrix.index,
                                  columns=corr_matrix.columns)

    for i, col1 in enumerate(df.columns):
        for j, col2 in enumerate(df.columns):
            if i == j:
                pvalue_matrix.iloc[i, j] = 0
            else:
                # 计算相关系数和 p 值
                if method == 'pearson':
                    _, pval = stats.pearsonr(df[col1].dropna(), df[col2].dropna())
                elif method == 'spearman':
                    _, pval = stats.spearmanr(df[col1], df[col2])
                else:
                    pval = 0
                pvalue_matrix.iloc[i, j] = pval

    return corr_matrix, pvalue_matrix


def significant_correlations(corr_matrix, pvalue_matrix, alpha=0.05):
    """
    提取显著相关的结果

    Args:
        alpha: 显著性水平（默认 0.05）

    Returns:
        显著相关的配对列表
    """
    significant_pairs = []

    for i in corr_matrix.index:
        for j in corr_matrix.columns:
            if i < j:  # 避免重复
                pval = pvalue_matrix.loc[i, j]
                if pval < alpha:
                    significant_pairs.append({
                        'Variable 1': i,
                        'Variable 2': j,
                        'Correlation': corr_matrix.loc[i, j],
                        'P-value': pval
                    })

    return pd.DataFrame(significant_pairs)


def rolling_correlation(series1, series2, window=252):
    """
    滚动相关系数
    观察相关性随时间的变化
    """
    return series1.rolling(window=window).corr(series2)


def variance_inflation_factor(df):
    """
    计算方差膨胀因子(VIF)
    检测多重共线性

    VIF > 10 表示严重的多重共线性
    """
    from scipy.stats import pearsonr

    vif_data = []
    for col in df.columns:
        # 用其他变量预测当前变量
        others = [c for c in df.columns if c != col]
        if others:
            # 简化的 VIF 计算（用 R^2）
            corr_matrix = df.corr()
            r_squared = 1 - (1 / corr_matrix[col].drop(col).apply(lambda x: x**2).sum())
            vif = 1 / (1 - r_squared) if r_squared < 0.99 else np.inf
        else:
            vif = 1

        vif_data.append({'Variable': col, 'VIF': vif})

    return pd.DataFrame(vif_data)


# ==================== 使用示例 ====================

def example_usage():
    """示例用法"""
    np.random.seed(42)

    # 构造相关数据
    n = 1000
    x1 = np.random.randn(n)
    x2 = 0.7 * x1 + 0.3 * np.random.randn(n)  # 与 x1 相关
    x3 = np.random.randn(n)  # 独立
    x4 = -0.5 * x1 + 0.5 * np.random.randn(n)  # 与 x1 负相关

    df = pd.DataFrame({
        '股票A': x1,
        '股票B': x2,
        '股票C': x3,
        '股票D': x4
    })

    # 计算相关性矩阵
    corr, pval = correlation_matrix(df, method='pearson')

    print("相关系数矩阵:")
    print(corr.round(3))

    print("\nP值矩阵:")
    print(pval.round(4))

    # 显著相关
    sig_corr = significant_correlations(corr, pval, alpha=0.05)
    print(f"\n显著相关配对 (p<0.05):")
    print(sig_corr)

    return corr, pval


if __name__ == '__main__':
    example_usage()
