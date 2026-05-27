# -*- coding: utf-8 -*-
"""
图表工具模板
统一的图表输出和结果格式化
"""
import base64
import io
import json


def save_figure(fig, filename=None, dpi=150, fmt='png'):
    """
    保存 matplotlib 图表

    Args:
        fig: matplotlib Figure 对象
        filename: 文件名（可选，None 时返回 base64）
        dpi: 分辨率
        fmt: 格式 ('png', 'jpg', 'svg')

    Returns:
        如果有 filename 返回文件路径，否则返回 base64 编码的图片
    """
    if filename:
        fig.savefig(filename, dpi=dpi, format=fmt, bbox_inches='tight')
        return filename
    else:
        # 输出为 base64 字符串（用于返回给前端）
        buf = io.BytesIO()
        fig.savefig(buf, dpi=dpi, format=fmt, bbox_inches='tight')
        buf.seek(0)
        img_base64 = base64.b64encode(buf.read()).decode('utf-8')
        return img_base64


def create_output(text=None, data=None, figure=None, tables=None):
    """
    创建统一的输出格式
    与 FinClaw 输出格式兼容

    Args:
        text: 文本结论
        data: 原始数据（DataFrame/dict）
        figure: 图表（base64 或文件路径）
        tables: 表格数据列表

    Returns:
        dict: 结构化输出
    """
    output = {
        'conclusion': text,
        'data_summary': None,
        'charts': None,
        'tables': tables or []
    }

    if data is not None:
        import pandas as pd
        if isinstance(data, pd.DataFrame):
            output['data_summary'] = {
                'shape': data.shape,
                'columns': list(data.columns),
                'head': data.head().to_dict()
            }
        elif isinstance(data, dict):
            output['data_summary'] = data

    if figure is not None:
        output['charts'] = [figure] if isinstance(figure, str) else figure

    return output


def format_number(value, precision=2, unit=None):
    """
    格式化数字输出

    Args:
        value: 数值
        precision: 小数位数
        unit: 单位（如 '%'）

    Returns:
        格式化后的字符串
    """
    if value is None:
        return 'N/A'

    if unit == '%':
        return f"{value * 100:.{precision}f}%"
    else:
        return f"{value:.{precision}f}"


def output_to_json(output, filename=None):
    """
    将输出保存为 JSON 格式

    Args:
        output: 结构化输出
        filename: 文件名（可选）

    Returns:
        JSON 字符串或保存到文件
    """
    class NumpyEncoder(json.JSONEncoder):
        def default(self, obj):
            if isinstance(obj, (np.ndarray,)):
                return obj.tolist()
            if isinstance(obj, (pd.DataFrame,)):
                return obj.to_dict()
            if isinstance(obj, (pd.Series,)):
                return obj.to_dict()
            return super().default(obj)

    json_str = json.dumps(output, cls=NumpyEncoder, ensure_ascii=False, indent=2)

    if filename:
        with open(filename, 'w', encoding='utf-8') as f:
            f.write(json_str)
        return filename
    else:
        return json_str


# ==================== 使用示例 ====================

def example_usage():
    """示例用法"""
    import matplotlib.pyplot as plt
    import numpy as np

    # 创建示例图表
    fig, ax = plt.subplots()
    x = np.linspace(0, 10, 100)
    ax.plot(x, np.sin(x))
    ax.set_title('示例图表')

    # 保存为 base64（用于返回给前端）
    img_base64 = save_figure(fig)
    print(f"图表 base64 长度: {len(img_base64)}")

    # 创建结构化输出
    output = create_output(
        text='这是一个分析结论',
        data={'指标A': 0.5, '指标B': 0.8},
        figure=img_base64
    )

    print("\n结构化输出:")
    print(json.dumps(output, ensure_ascii=False, indent=2))

    plt.close(fig)


if __name__ == '__main__':
    example_usage()
