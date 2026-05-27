# -*- coding: utf-8 -*-
"""
单策略回测模板
使用 backtrader 框架进行量化策略回测
"""
import backtrader as bt
import pandas as pd


class MyStrategy(bt.Strategy):
    """
    策略模板类
    继承 bt.Strategy，实现 __init__ 和 next 方法
    """
    # 策略参数（可外部传入）
    params = (
        ('period', 20),       # 均线周期
        ('printlog', False),  # 是否打印日志
    )

    def __init__(self):
        """初始化指标和数据"""
        # 保存收盘价引用
        self.dataclose = self.datas[0].close

        # 初始化简单移动平均指标
        self.sma = bt.indicators.SMA(
            self.datas[0],
            period=self.p.period
        )

        # 初始化订单追踪
        self.order = None

    def log(self, txt, dt=None):
        """统一日志格式"""
        if self.p.printlog:
            dt = dt or self.datas[0].datetime.date(0)
            print(f'{dt.isoformat()} {txt}')

    def notify_order(self, order):
        """订单状态回调"""
        if order.status in [order.Submitted, order.Accepted]:
            return

        if order.status in [order.Completed]:
            if order.isbuy():
                self.log(f'买入执行, 价格: {order.executed.price:.2f}')
            elif order.issell():
                self.log(f'卖出执行, 价格: {order.executed.price:.2f}')

        self.order = None

    def next(self):
        """
        每个交易日调用一次，核心交易逻辑
        访问当前数据用 [0]，上一期用 [-1]
        """
        # 如果有未完成的订单，不操作
        if self.order:
            return

        # 交易逻辑：价格上穿均线买入，下穿卖出
        if not self.position:  # 没有持仓
            if self.dataclose[0] > self.sma[0]:  # 收盘价 > 均线
                self.order = self.buy()  # 买入
                self.log(f'买入信号, 价格: {self.dataclose[0]:.2f}')
        else:  # 有持仓
            if self.dataclose[0] < self.sma[0]:  # 收盘价 < 均线
                self.order = self.sell()  # 卖出
                self.log(f'卖出信号, 价格: {self.dataclose[0]:.2f}')


# ==================== 回测执行配置 ====================

def run_backtest(data_df, initial_cash=100000.0, commission=0.001):
    """
    运行回测的通用函数

    Args:
        data_df: DataFrame，包含列 ['open', 'high', 'low', 'close', 'volume']
        initial_cash: 初始资金
        commission: 手续费率

    Returns:
        cerebro: 回测引擎实例
    """
    cerebro = bt.Cerebro()

    # 添加策略
    cerebro.addstrategy(MyStrategy, period=20, printlog=True)

    # 加载数据
    data = bt.feeds.PandasData(dataname=data_df)
    cerebro.adddata(data)

    # 设置初始资金
    cerebro.broker.setcash(initial_cash)

    # 设置手续费
    cerebro.broker.setcommission(commission=commission)

    # 添加分析器
    cerebro.addanalyzer(bt.analyzers.SharpeRatio, _name='sharpe')
    cerebro.addanalyzer(bt.analyzers.Returns, _name='returns')
    cerebro.addanalyzer(bt.analyzers.DrawDown, _name='drawdown')

    # 运行回测
    print(f'初始资金: {initial_cash:.2f}')
    results = cerebro.run()
    strat = results[0]
    print(f'最终资金: {cerebro.broker.getvalue():.2f}')

    # 输出绩效指标
    sharpe = strat.analyzers.sharpe.get_analysis()
    returns = strat.analyzers.returns.get_analysis()
    drawdown = strat.analyzers.drawdown.get_analysis()

    print(f"\n绩效指标:")
    print(f"  夏普比率: {sharpe.get('sharperatio', 0):.2f}")
    print(f"  年化收益: {returns.get('rnorm100', 0):.2f}%")
    print(f"  最大回撤: {drawdown.get('max', {}).get('drawdown', 0):.2f}%")

    return cerebro


# ==================== 使用示例 ====================

if __name__ == '__main__':
    # 示例：加载数据（实际使用时替换为真实数据）
    # data = pd.read_csv('stock_data.csv', index_col=0, parse_dates=True)
    # run_backtest(data)
    pass
