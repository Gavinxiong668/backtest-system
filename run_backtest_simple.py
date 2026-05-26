#!/usr/bin/env python3
"""
简化版回测 - 使用已下载的数据
"""

import backtrader as bt
import pandas as pd
import os
import glob

# 获取所有已下载的数据文件
data_files = glob.glob('data/*.csv')

if len(data_files) == 0:
    print("❌ 没有找到数据文件")
    exit(1)

print(f"📁 找到 {len(data_files)} 个数据文件:")
for f in data_files:
    print(f"  - {os.path.basename(f)}")

# 创建简单的测试策略
class TestStrategy(bt.Strategy):
    def __init__(self):
        self.counter = 0
        
    def next(self):
        self.counter += 1
        if self.counter == 1:
            print(f"回测开始: {len(self.datas)} 只股票")
            for d in self.datas:
                print(f"  - {d._name}: {len(d)} 条数据")

# 运行回测
cerebro = bt.Cerebro()

for filepath in data_files:
    df = pd.read_csv(filepath, index_col=0, parse_dates=True)
    data = bt.feeds.PandasData(
        dataname=df,
        open='open', high='high', low='low', close='close', volume='volume'
    )
    filename = os.path.basename(filepath)
    data._name = filename.replace('.csv', '')
    cerebro.adddata(data)

cerebro.addstrategy(TestStrategy)
cerebro.broker.set_cash(100000)

print("\n🔄 运行回测...")
results = cerebro.run()
print("\n✅ 回测完成！")
print(f"最终资金: ¥{cerebro.broker.getvalue():,.0f}")
