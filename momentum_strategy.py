#!/usr/bin/env python3
"""
动量策略 - 适用于港股和A股
逻辑：买入过去N日涨幅最高的股票，持有M日后卖出
"""

import backtrader as bt

class MomentumStrategy(bt.Strategy):
    """动量策略"""
    
    params = (
        ('momentum_period', 20),   # 动量计算周期
        ('hold_period', 5),        # 持有周期
        ('top_n', 3),              # 选前N只
        ('printlog', False),       # 是否打印日志
    )
    
    def __init__(self):
        self.orders = {}
        self.hold_counts = {}
        self.buy_prices = {}
        
    def log(self, txt, dt=None):
        if self.params.printlog:
            dt = dt or self.datas[0].datetime.date(0)
            print(f'{dt.isoformat()} {txt}')
    
    def next(self):
        current_date = self.datas[0].datetime.date(0)
        
        # 计算每只股票的动量
        momentum_scores = {}
        for d in self.datas:
            if len(d.close) > self.params.momentum_period:
                past_return = (d.close[0] / d.close[-self.params.momentum_period]) - 1
                momentum_scores[d._name] = past_return
        
        if not momentum_scores:
            return
        
        # 选择动量最强的股票
        sorted_stocks = sorted(momentum_scores.items(), 
                              key=lambda x: x[1], reverse=True)
        selected = [s[0] for s in sorted_stocks[:self.params.top_n]]
        
        # 卖出不在持仓或持有到期的股票
        for d in self.datas:
            if d._name in self.positions:
                if d._name not in selected:
                    self.close(data=d)
                    self.log(f'卖出 {d._name} (不在选中列表)')
                elif self.hold_counts.get(d._name, 0) >= self.params.hold_period:
                    self.close(data=d)
                    pnl = (d.close[0] - self.buy_prices[d._name]) / self.buy_prices[d._name] * 100
                    self.log(f'卖出 {d._name} (持有到期) 盈亏: {pnl:.2f}%')
                    self.hold_counts[d._name] = 0
        
        # 买入新选中的股票
        for d in self.datas:
            if d._name in selected and d._name not in self.positions:
                cash_per_stock = self.broker.get_cash() / len(selected)
                size = int(cash_per_stock / d.close[0])
                if size > 0:
                    self.buy(data=d, size=size)
                    self.buy_prices[d._name] = d.close[0]
                    self.hold_counts[d._name] = 1
                    self.log(f'买入 {d._name} 价格: {d.close[0]:.2f}')
        
        # 更新持有天数
        for d in self.datas:
            if d._name in self.positions:
                self.hold_counts[d._name] = self.hold_counts.get(d._name, 0) + 1
