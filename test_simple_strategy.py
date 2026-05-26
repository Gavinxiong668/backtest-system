#!/usr/bin/env python3
"""
简单测试策略 - 验证数据是否可用
"""

import backtrader as bt
import pandas as pd
import glob

class SimpleTestStrategy(bt.Strategy):
    """简单测试策略 - 每天买入第一只股票"""
    
    def __init__(self):
        self.counter = 0
        
    def next(self):
        self.counter += 1
        if self.counter == 1:
            print(f"第一个交易日: {self.datas[0].datetime.date(0)}")
            print(f"股票数量: {len(self.datas)}")
            for d in self.datas:
                print(f"  {d._name}: 价格 {d.close[0]:.2f}")
        
        # 简单的买入持有策略
        if not self.position:
            # 买入第一只股票
            cash = self.broker.get_cash()
            size = int(cash / self.datas[0].close[0] * 0.9)
            if size > 0:
                self.buy(data=self.datas[0], size=size)
                print(f"买入 {self.datas[0]._name} @ {self.datas[0].close[0]:.2f} 数量:{size}")

# 加载数据
data_files = glob.glob('data/*.csv')
data_files = [f for f in data_files if 'summary' not in f]

print(f"📁 加载 {len(data_files)} 只股票\n")

cerebro = bt.Cerebro()

for filepath in data_files:
    df = pd.read_csv(filepath, index_col=0, parse_dates=True)
    print(f"{filepath}: {len(df)} 条数据")
    data = bt.feeds.PandasData(
        dataname=df,
        open='open',
        high='high', 
        low='low',
        close='close',
        volume='volume'
    )
    data._name = filepath.split('/')[-1].replace('.csv', '')
    cerebro.adddata(data)

cerebro.addstrategy(SimpleTestStrategy)
cerebro.broker.set_cash(100000)
cerebro.broker.setcommission(commission=0.0008)

print(f"\n💰 初始资金: ¥{cerebro.broker.getvalue():,.0f}")
print("🔄 运行回测...\n")

results = cerebro.run()
strat = results[0]

final_value = cerebro.broker.getvalue()
print(f"\n最终资金: ¥{final_value:,.0f}")
print(f"收益率: {(final_value - 100000) / 100000 * 100:.2f}%")
