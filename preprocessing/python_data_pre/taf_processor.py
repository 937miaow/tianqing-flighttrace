# python_data_pre/taf_processor.py

"""
TAF 报文处理模块

此文件包含了对 TAF 报文进行端到端处理的逻辑。
它从指定目录读取原始报文，调用 taf_parser_core.py 中的核心解析函数，
然后将解析后的结构化数据保存为 CSV 文件。
"""

import os
import pandas as pd
import numpy as np
from tqdm.auto import tqdm
import shutil

# 从新的 column_definitions.py 导入列信息
from column_definitions import TAF_COLUMNS_INFO

# 导入 taf_parser_core 中的解析函数
from taf_parser_core import parse_taf_report

def generate_column_description_file(output_dir, columns_info):
    """
    生成一个 CSV 文件，其中包含列名、中英文标题和详细描述。
    
    Args:
        output_dir (str): 输出目录路径。
        columns_info (dict): 包含列信息的字典。
    """
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    description_path = os.path.join(output_dir, 'taf_column_descriptions.csv')
    
    data = []
    for column, info in columns_info.items():
        data.append({
            'Column_Name': column,
            'English_Title': info['english_header'],
            'Chinese_Title': info['chinese_title'],
            'Description': info['description']
        })
    
    df_descriptions = pd.DataFrame(data)
    df_descriptions.to_csv(description_path, index=False, encoding='utf-8-sig')
    print(f"  已生成列说明文件: {description_path}")

def save_output_file(df, output_path, column_info_dict):
    """
    将 DataFrame 保存到指定路径，包含英文标题 (下划线连接)。
    """
    if df.empty:
        print(f"  > 没有数据可保存到: {os.path.basename(output_path)}")
        return

    # 确保所有目标列都在 DataFrame 中，不在的填充 NaN
    for col in column_info_dict.keys():
        if col not in df.columns:
            df[col] = np.nan
    
    # 按照 column_info_dict 的定义顺序排列列
    final_cols = list(column_info_dict.keys())
    df_to_save = df[final_cols].copy()

    english_headers_underscored = [column_info_dict[col]['english_header'] for col in final_cols]

    with open(output_path, 'w', encoding='utf-8-sig', newline='') as f:
        f.write(','.join(english_headers_underscored) + '\n')
        df_to_save.to_csv(f, index=False, header=False, float_format='%.0f')

    print(f"  > 数据已保存到: {os.path.basename(output_path)}")

def process_taf_reports(input_dir, output_taf_dir):
    """
    从指定目录读取 TAF 报文文件，解析并生成结构化的 CSV 文件。

    Args:
        input_dir (str): 包含原始报文文件的输入目录路径。
        output_taf_dir (str): 存放解析后 TAF CSV 文件的输出目录路径。
    """
    if not os.path.exists(input_dir):
        print(f"警告：输入目录不存在: {input_dir}")
        return

    if not os.path.exists(output_taf_dir):
        os.makedirs(output_taf_dir)

    # 首先生成列说明文件
    generate_column_description_file(output_taf_dir, TAF_COLUMNS_INFO)

    cleaned_csv_files = [f for f in os.listdir(input_dir) if f.endswith('.csv')]
    cleaned_csv_files.sort()

    if not cleaned_csv_files:
        print(f"在 '{input_dir}' 目录中没有找到任何 .csv 文件。")
        return

    print(f"  > 在 '{input_dir}' 目录中发现 {len(cleaned_csv_files)} 个 .csv 文件，开始处理 TAF 报文...")
    
    for file_name in tqdm(cleaned_csv_files, desc="总文件处理进度"):
        file_path = os.path.join(input_dir, file_name)
        output_file_name = file_name
        
        taf_data_for_current_file = []
        
        try:
            df_cleaned = pd.read_csv(file_path, encoding='utf-8-sig')
        except Exception as e:
            print(f"警告：无法读取CSV文件 {file_name}，跳过。详细信息: {e}")
            continue
        
        if df_cleaned.empty or 'Raw_Report_Content' not in df_cleaned.columns or 'Report_ID' not in df_cleaned.columns:
            print(f"警告：文件 {file_name} 为空或缺少 'Raw_Report_Content' 或 'Report_ID' 列，跳过。")
            continue

        # 使用 tqdm 包装内层循环，显示文件内部的进度
        for index, row in tqdm(df_cleaned.iterrows(), total=df_cleaned.shape[0], desc=f"解析 {file_name}"):
            report_id = row['Report_ID']
            raw_content = str(row['Raw_Report_Content']).strip() if pd.notna(row['Raw_Report_Content']) else ""
            
            if raw_content.startswith("TAF"):
                parsed_data = parse_taf_report(raw_content)
                if parsed_data:
                    parsed_data['Report_ID'] = report_id
                    parsed_data['Raw_Report_Content'] = raw_content
                    taf_data_for_current_file.append(parsed_data)

        if taf_data_for_current_file:
            # 展平 'Base_Forecast_Content' 和 'Change_Group_X_Content' 数组
            flattened_data = []
            for record in taf_data_for_current_file:
                flat_record = record.copy()
                
                # 展平 Base Forecast
                base_content = flat_record.pop('Base_Forecast_Content')
                flat_record['Base_Wind'] = base_content[0]
                flat_record['Base_Visibility'] = base_content[1]
                flat_record['Base_Weather'] = base_content[2]
                flat_record['Base_Cloud'] = base_content[3]
                
                # 展平 Change Groups
                for i in range(1, 4):
                    change_content = flat_record.pop(f'Change_Group_{i}_Content')
                    flat_record[f'Change_Group_{i}_Wind'] = change_content[0]
                    flat_record[f'Change_Group_{i}_Visibility'] = change_content[1]
                    flat_record[f'Change_Group_{i}_Weather'] = change_content[2]
                    flat_record[f'Change_Group_{i}_Cloud'] = change_content[3]
                
                flattened_data.append(flat_record)
            
            df_taf = pd.DataFrame(flattened_data)
            save_output_file(df_taf, os.path.join(output_taf_dir, output_file_name), TAF_COLUMNS_INFO)
        else:
            print(f"  > 文件 '{file_name}' 中没有识别到 TAF 报文进行解析。")
    
    print("\n所有 TAF 报文内容处理完成。")