#!/usr/bin/env python3
"""
修复版动量策略
"""

import backtrader as bt

class MomentumStrategy(bt.Strategy):
    params = (
        ('momentum_period', 20),
        ('hold_period', 10),
        ('top_n', 2),
        ('printlog', True),
    )
    
    def __init__(self):
        self.hold_counts = {}
        self.buy_prices = {}
        self.orders = {}
        
    def log(self, txt):
        if self.params.printlog:
            print(f'{self.datas[0].datetime.date(0)} {txt}')
    
    def next(self):
        # 计算每只股票的动量（过去N日收益率）
        momentum = {}
        for d in self.datas:
            if len(d.close) > self.params.momentum_period:
                past_price = d.close[-self.params.momentum_period]
                current_price = d.close[0]
                ret = (current_price - past_price) / past_price * 100
                momentum[d._name] = ret
        
        if not momentum:
            return
        
        # 按动量排序
        sorted_stocks = sorted(momentum.items(), key=lambda x: x[1], reverse=True)
        selected = [s[0] for s in sorted_stocks[:self.params.top_n]]
        
        self.log(f"动量排名: {sorted_stocks[:3]}")
        self.log(f"选中股票: {selected}")
        
        # 卖出逻辑
        for d in self.datas:
            if d._name in self.positions:
                # 如果不在选中列表中，卖出
                if d._name not in selected:
                    self.close(data=d)
                    self.log(f'卖出 {d._name} (不在选中)')
                # 如果持有到期，卖出
                elif self.hold_counts.get(d._name, 0) >= self.params.hold_period:
                    pnl = (d.close[0] - self.buy_prices[d._name]) / self.buy_prices[d._name] * 100
                    self.close(data=d)
                    self.log(f'卖出 {d._name} (持有到期) 盈亏:{pnl:.1f}%')
                    self.hold_counts[d._name] = 0
        
        # 买入逻辑
        for d in self.datas:
            if d._name in selected and d._name not in self.positions:
                # 等权重分配资金
                cash_per_stock = self.broker.get_cash() / len(selected)
                size = int(cash_per_stock / d.close[0])
                if size > 0:
                    self.buy(data=d, size=size)
                    self.buy_prices[d._name] = d.close[0]
                    self.hold_counts[d._name] = 1
                    self.log(f'买入 {d._name} @ {d.close[0]:.2f} 数量:{size}')
        
        # 更新持有天数
        for d in self.datas:
            if d._name in self.positions:
                self.hold_counts[d._name] = self.hold_counts.get(d._name, 0) + 1

# 运行回测
cerebro = bt.Cerebro()

import pandas as pd
import glob

data_files = glob.glob('data/*.csv')
data_files = [f for f in data_files if 'summary' not in f]

for filepath in data_files:
    df = pd.read_csv(filepath, index_col=0, parse_dates=True)
    data = bt.feeds.PandasData(
        dataname=df,
        open='open', high='high', low='low', close='close', volume='volume'
    )
    name = filepath.split('/')[-1].replace('.csv', '')
    data._name = name
    cerebro.adddata(data)

cerebro.addstrategy(MomentumStrategy)
cerebro.broker.set_cash(100000)
cerebro.broker.setcommission(commission=0.0008)
cerebro.addanalyzer(bt.analyzers.SharpeRatio, _name='sharpe')
cerebro.addanalyzer(bt.analyzers.Returns, _name='returns')
cerebro.addanalyzer(bt.analyzers.DrawDown, _name='drawdown')

print(f"💰 初始资金: ¥{cerebro.broker.getvalue():,.0f}")
print("🔄 运行回测...\n")

results = cerebro.run()
strat = results[0]

sharpe = strat.analyzers.sharpe.get_analysis()
returns = strat.analyzers.returns.get_analysis()
drawdown = strat.analyzers.drawdown.get_analysis()

final_value = cerebro.broker.getvalue()
total_return = (final_value - 100000) / 100000 * 100

print("\n" + "="*60)
print("📊 动量策略回测结果")
print("="*60)
print(f"最终资金: ¥{final_value:,.0f}")
print(f"总收益率: {total_return:.2f}%")
print(f"年化收益率: {returns.get('rnorm100', 0):.2f}%")
print(f"夏普比率: {sharpe.get('sharperatio', 0):.2f}")
print(f"最大回撤: {drawdown.get('max', {}).get('drawdown', 0):.2f}%")
print("="*60)
