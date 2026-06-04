# python_data_pre/trend_remover.py

"""
模块功能：
该模块用于后处理解析后的气象报文文件。
它会遍历指定目录下的所有 CSV 文件，如果发现 'Trend_Forecast' 列，
则将其移除，并覆盖保存原文件。
"""
import os
import pandas as pd
from tqdm.auto import tqdm

def remove_trend_forecast_column(directory):
    """
    遍历指定目录下的所有CSV文件，如果存在'Trend_Forecast'列则将其移除并覆盖保存。
    """
    if not os.path.exists(directory):
        print(f"  > 错误：目录 '{directory}' 不存在。")
        return

    csv_files = [f for f in os.listdir(directory) if f.endswith('.csv')]
    csv_files.sort()

    if not csv_files:
        print(f"  > 在 '{directory}' 目录中没有找到任何 .csv 文件。")
        return

    print(f"  > 在 '{directory}' 目录中发现 {len(csv_files)} 个 .csv 文件，开始处理...")

    for file_name in tqdm(csv_files, desc="处理文件"):
        file_path = os.path.join(directory, file_name)
        
        try:
            df = pd.read_csv(file_path, encoding='utf-8-sig')
            
            if 'Trend_Forecast' in df.columns:
                print(f"  > 文件 '{file_name}' 中发现 'Trend_Forecast' 列，正在移除...")
                df = df.drop(columns=['Trend_Forecast'])
                
                df.to_csv(file_path, index=False, encoding='utf-8-sig', newline='')
                print(f"  > 文件 '{file_name}' 已更新。")
            else:
                print(f"  > 文件 '{file_name}' 中未发现 'Trend_Forecast' 列，跳过。")

        except Exception as e:
            print(f"  > 处理文件 '{file_name}' 时发生错误：{e}")
            continue

    print("\n所有文件处理完毕。")