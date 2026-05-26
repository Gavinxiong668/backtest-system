#!/usr/bin/env python3
"""
东方财富数据下载器 - 修复版
增加重试机制和延迟，避免连接断开
"""

import requests
import pandas as pd
import time
import os
from datetime import datetime, timedelta

# 股票池配置（简化为已成功的5只港股 + 部分A股）
STOCK_POOL = {
    'HK': [
        {'code': '00700', 'name': '腾讯控股'},
        {'code': '09988', 'name': '阿里巴巴'},
        {'code': '01810', 'name': '小米集团'},
        {'code': '03690', 'name': '美团'},
        {'code': '09618', 'name': '京东集团'},
    ],
    'A': [
        {'code': '600519', 'market': '1', 'name': '贵州茅台'},
        {'code': '000858', 'market': '0', 'name': '五粮液'},
        {'code': '300750', 'market': '0', 'name': '宁德时代'},
        {'code': '002415', 'market': '0', 'name': '海康威视'},
        {'code': '601318', 'market': '1', 'name': '中国平安'},
    ]
}

def fetch_eastmoney_data(secid, start_date, end_date, max_retries=3):
    """带重试的数据获取"""
    url = "https://push2his.eastmoney.com/api/qt/stock/kline/get"
    params = {
        'secid': secid,
        'fields1': 'f1,f2,f3,f4,f5,f6',
        'fields2': 'f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61',
        'klt': '101',
        'fqt': '1',
        'beg': start_date,
        'end': end_date,
        'ut': 'fa5fd1943c7b386f172d6893dbfba10b'
    }
    
    for attempt in range(max_retries):
        try:
            resp = requests.get(url, params=params, timeout=15)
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
            print(f"    尝试 {attempt+1}/{max_retries} 失败: {e}")
            if attempt < max_retries - 1:
                time.sleep(3)  # 等待3秒后重试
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
        filename = f'data/hk_{symbol}_{name}.csv'
        df.to_csv(filename)
        print(f"  ✅ 成功: {len(df)} 条记录 -> {filename}")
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
        filename = f'data/a_{code}_{name}.csv'
        df.to_csv(filename)
        print(f"  ✅ 成功: {len(df)} 条记录 -> {filename}")
        return df
    else:
        print(f"  ❌ 失败: 无数据")
        return None

def main():
    print("="*60)
    print("📊 东方财富数据下载器 (修复版)")
    print("="*60)
    
    os.makedirs('data', exist_ok=True)
    
    # 下载港股
    print("\n🇭🇰 下载港股数据...")
    for i, stock in enumerate(STOCK_POOL['HK']):
        print(f"\n[{i+1}/{len(STOCK_POOL['HK'])}]")
        download_hk_data(stock['code'], stock['name'], years=2)
        time.sleep(2)  # 增加延迟
    
    # 下载A股
    print("\n🇨🇳 下载A股数据...")
    for i, stock in enumerate(STOCK_POOL['A']):
        print(f"\n[{i+1}/{len(STOCK_POOL['A'])}]")
        download_a_data(stock['code'], stock['market'], stock['name'], years=2)
        time.sleep(2)
    
    print("\n✅ 数据下载完成！")
    print("📁 数据保存在: ~/backtest/data/")
    
    # 列出已下载的文件
    print("\n📂 已下载文件:")
    for f in os.listdir('data'):
        if f.endswith('.csv'):
            print(f"  - {f}")

if __name__ == '__main__':
    main()
