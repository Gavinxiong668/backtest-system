#!/usr/bin/env python3
"""
完整回测脚本 - 动量策略
"""

import backtrader as bt
import pandas as pd
import glob
import sys

# 检查backtrader是否安装
try:
    import backtrader as bt
except ImportError:
    print("❌ backtrader未安装，请运行: pip install backtrader")
    sys.exit(1)

# 动量策略类
class MomentumStrategy(bt.Strategy):
    params = (
        ('momentum_period', 20),
        ('hold_period', 5),
        ('top_n', 3),
        ('printlog', False),
    )
    
    def __init__(self):
        self.hold_counts = {}
        self.buy_prices = {}
        
    def log(self, txt):
        if self.params.printlog:
            print(f'{self.datas[0].datetime.date(0)} {txt}')
    
    def next(self):
        # 计算动量
        momentum = {}
        for d in self.datas:
            if len(d.close) > self.params.momentum_period:
                ret = d.close[0] / d.close[-self.params.momentum_period] - 1
                momentum[d._name] = ret
        
        if not momentum:
            return
        
        # 选股
        sorted_stocks = sorted(momentum.items(), key=lambda x: x[1], reverse=True)
        selected = [s[0] for s in sorted_stocks[:self.params.top_n]]
        
        # 卖出
        for d in self.datas:
            if d._name in self.positions:
                if d._name not in selected:
                    self.close(data=d)
                    self.log(f'卖出 {d._name}')
                elif self.hold_counts.get(d._name, 0) >= self.params.hold_period:
                    pnl = (d.close[0] - self.buy_prices[d._name]) / self.buy_prices[d._name] * 100
                    self.close(data=d)
                    self.log(f'卖出 {d._name} 盈亏:{pnl:.1f}%')
                    self.hold_counts[d._name] = 0
        
        # 买入
        for d in self.datas:
            if d._name in selected and d._name not in self.positions:
                size = int(self.broker.get_cash() / len(selected) / d.close[0])
                if size > 0:
                    self.buy(data=d, size=size)
                    self.buy_prices[d._name] = d.close[0]
                    self.hold_counts[d._name] = 1
                    self.log(f'买入 {d._name} @ {d.close[0]:.2f}')
        
        # 更新持有天数
        for d in self.datas:
            if d._name in self.positions:
                self.hold_counts[d._name] = self.hold_counts.get(d._name, 0) + 1

def main():
    # 加载数据
    data_files = glob.glob('data/*.csv')
    
    if len(data_files) == 0:
        print("❌ 没有找到数据文件，请先运行数据下载脚本")
        return
    
    print(f"📁 加载 {len(data_files)} 只股票数据\n")
    
    cerebro = bt.Cerebro()
    
    for filepath in data_files:
        try:
            df = pd.read_csv(filepath, index_col=0, parse_dates=True)
            
            # 确保列名正确
            if 'open' in df.columns and 'high' in df.columns and 'low' in df.columns and 'close' in df.columns:
                data = bt.feeds.PandasData(
                    dataname=df,
                    open='open',
                    high='high',
                    low='low',
                    close='close',
                    volume='volume' if 'volume' in df.columns else None
                )
                name = filepath.split('/')[-1].replace('.csv', '')
                data._name = name
                cerebro.adddata(data)
                print(f"  ✅ {name}: {len(df)} 条数据 ({df.index[0].date()} ~ {df.index[-1].date()})")
            else:
                print(f"  ⚠️ {filepath}: 列名不正确，跳过")
                
        except Exception as e:
            print(f"  ❌ 加载失败 {filepath}: {e}")
    
    if len(cerebro.datas) == 0:
        print("\n❌ 没有成功加载任何数据")
        return
    
    # 设置策略
    cerebro.addstrategy(MomentumStrategy)
    cerebro.broker.set_cash(100000)
    cerebro.broker.setcommission(commission=0.0008)  # 港股佣金0.08%
    
    # 添加分析器
    cerebro.addanalyzer(bt.analyzers.SharpeRatio, _name='sharpe')
    cerebro.addanalyzer(bt.analyzers.Returns, _name='returns')
    cerebro.addanalyzer(bt.analyzers.DrawDown, _name='drawdown')
    
    print(f"\n💰 初始资金: ¥{cerebro.broker.getvalue():,.0f}")
    print("🔄 运行回测...\n")
    
    results = cerebro.run()
    strat = results[0]
    
    # 结果
    sharpe = strat.analyzers.sharpe.get_analysis()
    returns = strat.analyzers.returns.get_analysis()
    drawdown = strat.analyzers.drawdown.get_analysis()
    
    final_value = cerebro.broker.getvalue()
    total_return = (final_value - 100000) / 100000 * 100
    
    print("\n" + "="*50)
    print("📊 回测结果")
    print("="*50)
    print(f"最终资金: ¥{final_value:,.0f}")
    print(f"总收益率: {total_return:.2f}%")
    print(f"年化收益率: {returns.get('rnorm100', 0):.2f}%")
    print(f"夏普比率: {sharpe.get('sharperatio', 0):.2f}")
    print(f"最大回撤: {drawdown.get('max', {}).get('drawdown', 0):.2f}%")
    print("="*50)

if __name__ == '__main__':
    main()
