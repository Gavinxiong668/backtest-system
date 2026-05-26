#!/usr/bin/env python3
"""
东方财富数据下载器 - 支持港股和A股
使用东方财富API获取历史K线数据
"""

import requests
import pandas as pd
import time
import os
from datetime import datetime, timedelta

# 股票池配置
STOCK_POOL = {
    # 港股 (东方财富格式: 116.代码)
    'HK': [
        {'code': '00700', 'name': '腾讯控股'},
        {'code': '09988', 'name': '阿里巴巴'},
        {'code': '01810', 'name': '小米集团'},
        {'code': '03690', 'name': '美团'},
        {'code': '09618', 'name': '京东集团'},
        {'code': '01024', 'name': '快手'},
        {'code': '09999', 'name': '网易'},
        {'code': '00388', 'name': '香港交易所'},
        {'code': '00939', 'name': '建设银行'},
        {'code': '01398', 'name': '工商银行'},
        {'code': '02318', 'name': '中国平安'},
        {'code': '02628', 'name': '中国人寿'},
        {'code': '00981', 'name': '中芯国际'},
    ],
    # A股 (东方财富格式: 市场.代码, 1=上海, 0=深圳)
    'A': [
        {'code': '600519', 'market': '1', 'name': '贵州茅台'},
        {'code': '000858', 'market': '0', 'name': '五粮液'},
        {'code': '300750', 'market': '0', 'name': '宁德时代'},
        {'code': '002415', 'market': '0', 'name': '海康威视'},
        {'code': '601318', 'market': '1', 'name': '中国平安'},
        {'code': '600036', 'market': '1', 'name': '招商银行'},
        {'code': '000001', 'market': '0', 'name': '平安银行'},
        {'code': '002594', 'market': '0', 'name': '比亚迪'},
        {'code': '601012', 'market': '1', 'name': '隆基绿能'},
        {'code': '603259', 'market': '1', 'name': '药明康德'},
        {'code': '000333', 'market': '0', 'name': '美的集团'},
        {'code': '600309', 'market': '1', 'name': '万华化学'},
    ]
}

def fetch_eastmoney_data(secid, start_date, end_date):
    """
    从东方财富获取K线数据
    secid格式: 市场.代码 (如: 1.600519 或 116.00700)
    """
    url = "https://push2his.eastmoney.com/api/qt/stock/kline/get"
    params = {
        'secid': secid,
        'fields1': 'f1,f2,f3,f4,f5,f6',
        'fields2': 'f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61',
        'klt': '101',  # 日K
        'fqt': '1',    # 前复权
        'beg': start_date,
        'end': end_date,
        'ut': 'fa5fd1943c7b386f172d6893dbfba10b'
    }
    
    try:
        resp = requests.get(url, params=params, timeout=10)
        data = resp.json()
        
        if data.get('data') and data['data'].get('klines'):
            klines = data['data']['klines']
            records = []
            for k in klines:
                parts = k.split(',')
                records.append({
                    'date': parts[0],
                    'open': float(parts[1]),
                    'close': float(parts[2]),
                    'high': float(parts[3]),
                    'low': float(parts[4]),
                    'volume': float(parts[5]),
                    'amount': float(parts[6])
                })
            
            df = pd.DataFrame(records)
            df['date'] = pd.to_datetime(df['date'])
            df.set_index('date', inplace=True)
            df = df[['open', 'high', 'low', 'close', 'volume', 'amount']]
            return df
        else:
            return None
    except Exception as e:
        print(f"  错误: {e}")
        return None

def download_hk_data(symbol, name, years=2):
    """下载港股数据"""
    secid = f"116.{symbol}"
    end_date = datetime.now()
    start_date = end_date - timedelta(days=years*365)
    
    start_str = start_date.strftime('%Y%m%d')
    end_str = end_date.strftime('%Y%m%d')
    
    print(f"下载港股: {name} ({secid})")
    df = fetch_eastmoney_data(secid, start_str, end_str)
    
    if df is not None and not df.empty:
        df.to_csv(f'data/hk_{symbol}_{name}.csv')
        print(f"  ✅ 成功: {len(df)} 条记录")
        return df
    else:
        print(f"  ❌ 失败: 无数据")
        return None

def download_a_data(code, market, name, years=2):
    """下载A股数据"""
    secid = f"{market}.{code}"
    end_date = datetime.now()
    start_date = end_date - timedelta(days=years*365)
    
    start_str = start_date.strftime('%Y%m%d')
    end_str = end_date.strftime('%Y%m%d')
    
    print(f"下载A股: {name} ({secid})")
    df = fetch_eastmoney_data(secid, start_str, end_str)
    
    if df is not None and not df.empty:
        df.to_csv(f'data/a_{code}_{name}.csv')
        print(f"  ✅ 成功: {len(df)} 条记录")
        return df
    else:
        print(f"  ❌ 失败: 无数据")
        return None

def main():
    print("="*60)
    print("📊 东方财富数据下载器 (港股+A股)")
    print("="*60)
    
    os.makedirs('data', exist_ok=True)
    
    # 下载港股
    print("\n🇭🇰 下载港股数据...")
    for stock in STOCK_POOL['HK']:
        download_hk_data(stock['code'], stock['name'], years=2)
        time.sleep(1)  # 避免限流
    
    # 下载A股
    print("\n🇨🇳 下载A股数据...")
    for stock in STOCK_POOL['A']:
        download_a_data(stock['code'], stock['market'], stock['name'], years=2)
        time.sleep(1)
    
    print("\n✅ 数据下载完成！")
    print("📁 数据保存在: ~/backtest/data/")

if __name__ == '__main__':
    main()
