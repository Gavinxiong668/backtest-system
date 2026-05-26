#!/usr/bin/env python3
"""
均值回归策略 - 适用于港股和A股
逻辑：价格偏离均线过多时买入，回归时卖出
"""

import backtrader as bt

class MeanReversionStrategy(bt.Strategy):
    """均值回归策略"""
    
    params = (
        ('ma_period', 20),      # 均线周期
        ('entry_zscore', 2.0),  # 入场Z值
        ('exit_zscore', 0.5),   # 出场Z值
        ('position_pct', 0.1),  # 单只仓位比例
    )
    
    def __init__(self):
        self.ma = {}
        self.std = {}
        
        for d in self.datas:
            self.ma[d] = bt.indicators.SimpleMovingAverage(d.close, period=self.params.ma_period)
            self.std[d] = bt.indicators.StdDev(d.close, period=self.params.ma_period)
    
    def next(self):
        for d in self.datas:
            if len(d.close) < self.params.ma_period:
                continue
            
            price = d.close[0]
            ma = self.ma[d][0]
            std = self.std[d][0]
            
            if std > 0:
                zscore = (price - ma) / std
                
                # 买入信号：价格远低于均线（超卖）
                if not self.getposition(d):
                    if zscore < -self.params.entry_zscore:
                        cash = self.broker.get_cash()
                        size = int(cash * self.params.position_pct / price)
                        if size > 0:
                            self.buy(data=d, size=size)
                
                # 卖出信号：价格回归
                else:
                    if zscore > -self.params.exit_zscore:
                        self.close(data=d)
