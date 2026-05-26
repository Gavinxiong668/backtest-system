#!/usr/bin/env python3
"""
策略参数优化 - 修复版 v2
"""

import backtrader as bt
import pandas as pd
import glob
import itertools
import warnings
warnings.filterwarnings('ignore')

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
        self.order = None
        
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
                elif self.hold_counts.get(d._name, 0) >= self.params.hold_period:
                    self.close(data=d)
                    self.hold_counts[d._name] = 0
        
        # 买入
        for d in self.datas:
            if d._name in selected and d._name not in self.positions:
                cash_per_stock = self.broker.get_cash() / len(selected)
                size = int(cash_per_stock / d.close[0])
                if size > 0:
                    self.buy(data=d, size=size)
                    self.buy_prices[d._name] = d.close[0]
                    self.hold_counts[d._name] = 1
        
        # 更新持有天数
        for d in self.datas:
            if d._name in self.positions:
                self.hold_counts[d._name] = self.hold_counts.get(d._name, 0) + 1

def run_backtest(data_files, params):
    """运行单次回测"""
    cerebro = bt.Cerebro()
    
    for filepath in data_files:
        if 'summary' in filepath:
            continue
        try:
            df = pd.read_csv(filepath, index_col=0, parse_dates=True)
            if len(df) < 100:
                continue
            data = bt.feeds.PandasData(
                dataname=df,
                open='open', high='high', low='low', close='close', volume='volume'
            )
            cerebro.adddata(data)
        except Exception as e:
            continue
    
    if len(cerebro.datas) == 0:
        return {'sharpe': -999, 'returns': 0, 'final_value': 100000, 'success': False}
    
    cerebro.addstrategy(MomentumStrategy, 
                        momentum_period=params['momentum_period'],
                        hold_period=params['hold_period'],
                        top_n=params['top_n'])
    cerebro.broker.set_cash(100000)
    cerebro.broker.setcommission(commission=0.0008)
    cerebro.addanalyzer(bt.analyzers.SharpeRatio, _name='sharpe')
    cerebro.addanalyzer(bt.analyzers.Returns, _name='returns')
    cerebro.addanalyzer(bt.analyzers.DrawDown, _name='drawdown')
    
    try:
        results = cerebro.run()
        strat = results[0]
        
        sharpe = strat.analyzers.sharpe.get_analysis()
        returns = strat.analyzers.returns.get_analysis()
        drawdown = strat.analyzers.drawdown.get_analysis()
        
        sharpe_value = sharpe.get('sharperatio')
        if sharpe_value is None or sharpe_value == float('-inf') or sharpe_value == float('inf'):
            sharpe_value = -999
        
        returns_value = returns.get('rnorm100', 0)
        if returns_value is None:
            returns_value = 0
        
        final_value = cerebro.broker.getvalue()
        max_dd = drawdown.get('max', {}).get('drawdown', 0)
        
        return {
            'sharpe': sharpe_value,
            'returns': returns_value,
            'final_value': final_value,
            'max_drawdown': max_dd,
            'success': True
        }
    except Exception as e:
        return {'sharpe': -999, 'returns': 0, 'final_value': 100000, 'success': False}

def main():
    # 获取数据文件
    data_files = glob.glob('data/*.csv')
    data_files = [f for f in data_files if 'summary' not in f]
    
    if len(data_files) < 3:
        print("❌ 数据不足，至少需要3只股票")
        return
    
    print(f"📁 使用 {len(data_files)} 只股票\n")
    
    # 参数范围
    param_ranges = {
        'momentum_period': [10, 20, 30, 40],
        'hold_period': [3, 5, 10, 15],
        'top_n': [2, 3, 4]
    }
    
    # 生成所有组合
    combos = list(itertools.product(
        param_ranges['momentum_period'],
        param_ranges['hold_period'],
        param_ranges['top_n']
    ))
    
    print(f"🔍 开始参数优化 (共{len(combos)}种组合)...\n")
    
    best_sharpe = -999
    best_params = {'momentum_period': 20, 'hold_period': 5, 'top_n': 3}
    best_return = 0
    best_final = 100000
    best_dd = 100
    tested = 0
    success_count = 0
    
    for momentum_period, hold_period, top_n in combos:
        params = {
            'momentum_period': momentum_period,
            'hold_period': hold_period,
            'top_n': top_n
        }
        
        result = run_backtest(data_files, params)
        tested += 1
        
        if result['success']:
            success_count += 1
            if result['sharpe'] > best_sharpe:
                best_sharpe = result['sharpe']
                best_params = params
                best_return = result['returns']
                best_final = result['final_value']
                best_dd = result['max_drawdown']
                print(f"✅ [{tested}/{len(combos)}] 新最佳: 动量{params['momentum_period']} 持有{params['hold_period']} 选{params['top_n']}只")
                print(f"   夏普:{best_sharpe:.2f} 年化:{best_return:.1f}% 回撤:{best_dd:.1f}% 资金:¥{best_final:,.0f}")
        
        # 每10个组合显示进度
        if tested % 10 == 0:
            print(f"  进度: {tested}/{len(combos)} 组合 (成功:{success_count})")
    
    print("\n" + "="*60)
    print("🎯 优化结果")
    print("="*60)
    print(f"最优参数:")
    print(f"  - 动量周期: {best_params['momentum_period']}天")
    print(f"  - 持有周期: {best_params['hold_period']}天")
    print(f"  - 选股数量: {best_params['top_n']}只")
    print(f"\n最优夏普比率: {best_sharpe:.2f}")
    print(f"对应年化收益: {best_return:.1f}%")
    print(f"最终资金: ¥{best_final:,.0f}")
    print(f"最大回撤: {best_dd:.1f}%")
    print("="*60)
    
    # 保存优化结果
    with open('optimization_result.txt', 'w') as f:
        f.write("="*60 + "\n")
        f.write("策略参数优化结果\n")
        f.write("="*60 + "\n")
        f.write(f"最优参数:\n")
        f.write(f"  - 动量周期: {best_params['momentum_period']}天\n")
        f.write(f"  - 持有周期: {best_params['hold_period']}天\n")
        f.write(f"  - 选股数量: {best_params['top_n']}只\n")
        f.write(f"\n最优夏普比率: {best_sharpe:.2f}\n")
        f.write(f"对应年化收益: {best_return:.1f}%\n")
        f.write(f"最终资金: ¥{best_final:,.0f}\n")
        f.write(f"最大回撤: {best_dd:.1f}%\n")
    
    print(f"\n✅ 优化结果已保存: optimization_result.txt")
    
    # 运行最优参数回测
    print("\n" + "="*60)
    print("📊 使用最优参数重新回测")
    print("="*60)
    
    final_result = run_backtest(data_files, best_params)
    print(f"最终资金: ¥{final_result['final_value']:,.0f}")
    print(f"总收益率: {(final_result['final_value'] - 100000) / 100000 * 100:.2f}%")
    print(f"年化收益率: {final_result['returns']:.2f}%")
    print(f"夏普比率: {final_result['sharpe']:.2f}")
    print(f"最大回撤: {final_result['max_drawdown']:.1f}%")

if __name__ == '__main__':
    main()
