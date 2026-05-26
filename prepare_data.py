#!/usr/bin/env python3
"""
准备回测数据 - 简化版
"""

import pandas as pd
import os
import glob

def load_all_data(data_dir='data'):
    """加载所有股票数据"""
    all_data = {}
    
    # 查找所有CSV文件
    files = glob.glob(f'{data_dir}/*.csv')
    
    if len(files) == 0:
        print(f"⚠️ 在 {data_dir} 目录下未找到CSV文件")
        return all_data
    
    print(f"📁 找到 {len(files)} 个文件")
    print("-" * 50)
    
    for filepath in files:
        filename = os.path.basename(filepath)
        # 解析文件名: hk_00700_腾讯控股.csv
        parts = filename.replace('.csv', '').split('_')
        
        if len(parts) >= 3:
            market = parts[0]
            code = parts[1]
            name = '_'.join(parts[2:])
            
            try:
                # 直接读取CSV，不处理缺失值
                df = pd.read_csv(filepath, index_col=0, parse_dates=True)
                
                # 检查必要的列
                required_cols = ['open', 'high', 'low', 'close', 'volume']
                missing_cols = [c for c in required_cols if c not in df.columns]
                
                if missing_cols:
                    print(f"⚠️ {name}: 缺少列 {missing_cols}")
                    continue
                
                # 确保数据按日期排序
                df = df.sort_index()
                
                # 只保留需要的列
                df = df[['open', 'high', 'low', 'close', 'volume']]
                
                # 确保列名正确
                df.columns = ['open', 'high', 'low', 'close', 'volume']
                
                # 删除包含NaN的行
                df = df.dropna()
                
                all_data[code] = {
                    'name': name,
                    'market': market,
                    'code': code,
                    'data': df,
                    'file': filepath,
                    'rows': len(df),
                    'start': df.index[0],
                    'end': df.index[-1]
                }
                print(f"✅ {market.upper()} | {code} | {name}: {len(df)}条 ({df.index[0].date()} ~ {df.index[-1].date()})")
                
            except Exception as e:
                print(f"❌ 加载失败 {filename}: {e}")
    
    return all_data

def main():
    print("="*60)
    print("📊 回测数据准备工具")
    print("="*60)
    print()
    
    # 检查data目录
    if not os.path.exists('data'):
        print("❌ data目录不存在")
        return
    
    # 列出所有文件
    print("📂 data目录内容:")
    for f in os.listdir('data'):
        if f.endswith('.csv'):
            print(f"  - {f}")
    print()
    
    # 加载数据
    all_data = load_all_data('data')
    
    if len(all_data) == 0:
        print("\n❌ 没有成功加载任何股票数据")
        print("\n尝试直接读取文件测试:")
        # 尝试直接读取第一个CSV文件
        csv_files = glob.glob('data/*.csv')
        if csv_files:
            test_file = csv_files[0]
            print(f"\n测试读取: {test_file}")
            try:
                df = pd.read_csv(test_file, index_col=0, parse_dates=True)
                print(f"✅ 成功读取，行数: {len(df)}")
                print(f"列名: {list(df.columns)}")
                print(f"\n前5行数据:")
                print(df.head())
            except Exception as e:
                print(f"❌ 读取失败: {e}")
        return
    
    # 统计信息
    print("\n" + "="*60)
    print("📊 数据统计")
    print("="*60)
    
    hk_count = sum(1 for info in all_data.values() if info['market'] == 'hk')
    a_count = sum(1 for info in all_data.values() if info['market'] == 'a')
    
    print(f"总计: {len(all_data)} 只股票")
    print(f"  - 港股: {hk_count} 只")
    print(f"  - A股: {a_count} 只")
    
    # 数据时间范围
    all_starts = [info['start'] for info in all_data.values()]
    all_ends = [info['end'] for info in all_data.values()]
    
    if all_starts and all_ends:
        print(f"\n数据时间范围: {min(all_starts).date()} ~ {max(all_ends).date()}")
    
    # 生成数据摘要报告
    summary_data = []
    for code, info in all_data.items():
        summary_data.append({
            '市场': info['market'].upper(),
            '代码': code,
            '名称': info['name'],
            '数据量': info['rows'],
            '开始日期': info['start'].date(),
            '结束日期': info['end'].date()
        })
    
    summary_df = pd.DataFrame(summary_data)
    summary_df.to_csv('data/data_summary.csv', index=False, encoding='utf-8-sig')
    print(f"\n✅ 数据摘要已保存: data/data_summary.csv")
    
    print("\n" + "="*60)
    print("✅ 数据准备完成！")
    print("="*60)

if __name__ == '__main__':
    main()
