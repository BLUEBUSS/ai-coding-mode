# -*- coding: utf-8 -*-
"""
数据加载工具模板
FinClaw 数据底座与 Python 环境的桥接
"""
import pandas as pd
import json


def load_finclaw_data(data_source, start_date=None, end_date=None, symbols=None):
    """
    从 FinClaw 数据底座加载数据

    这是一个模板函数，实际实现需要对接 FinClaw 数据 API

    Args:
        data_source: 数据源名称（如 'a_stock', 'hk_stock', 'fund'）
        start_date: 开始日期 'YYYY-MM-DD'
        end_date: 结束日期 'YYYY-MM-DD'
        symbols: 股票代码列表

    Returns:
        DataFrame 格式的数据
    """
    # TODO: 实际实现需要调用 FinClaw 数据 API
    # 伪代码：
    # response = finclaw_api.query(
    #     data_source=data_source,
    #     start_date=start_date,
    #     end_date=end_date,
    #     symbols=symbols
    # )
    # return pd.DataFrame(response)

    raise NotImplementedError(
        "需要接入 FinClaw 数据 API。\n"
        "当前为模板代码，请根据实际数据接口实现。"
    )


def format_dataframe(df, index_cols=None, sort_by=None):
    """
    格式化 DataFrame 为标准金融数据格式

    Args:
        df: 原始 DataFrame
        index_cols: 设为索引的列（如 ['date', 'symbol']）
        sort_by: 排序列

    Returns:
        格式化后的 DataFrame
    """
    df = df.copy()

    # 转换日期列
    if 'date' in df.columns:
        df['date'] = pd.to_datetime(df['date'])

    # 设置索引
    if index_cols:
        df = df.set_index(index_cols)

    # 排序
    if sort_by:
        df = df.sort_values(sort_by)
    elif index_cols:
        df = df.sort_index()

    return df


def resample_to_weekly(df):
    """日频数据转为周频"""
    return df.resample('W').last()


def resample_to_monthly(df):
    """日频数据转为月频"""
    return df.resample('M').last()


def calculate_returns(df, price_col='close', method='simple'):
    """
    计算收益率

    Args:
        df: DataFrame，包含价格数据
        price_col: 价格列名
        method: 'simple' 简单收益率 或 'log' 对数收益率

    Returns:
        收益率序列
    """
    if method == 'simple':
        return df[price_col].pct_change()
    elif method == 'log':
        return np.log(df[price_col] / df[price_col].shift(1))
    else:
        raise ValueError(f"Unknown method: {method}")


# ==================== 使用示例 ====================

def example_usage():
    """
    示例用法

    注意：以下代码仅为演示结构，实际使用前需要完成数据 API 对接
    """
    # 加载股票数据
    # df = load_finclaw_data(
    #     data_source='a_stock',
    #     start_date='2023-01-01',
    #     end_date='2023-12-31',
    #     symbols=['000001.SZ', '000002.SZ']
    # )

    # 格式化数据
    # df = format_dataframe(df, index_cols=['date', 'symbol'])

    # 计算收益率
    # df['returns'] = calculate_returns(df)

    print("数据加载工具模板")
    print("请根据实际 FinClaw 数据 API 实现 load_finclaw_data 函数")


if __name__ == '__main__':
    example_usage()
