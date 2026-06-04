# python_data_pre/file_processor.py

import os
import pandas as pd
import numpy as np 
import re           
from tqdm.auto import tqdm
from datetime import datetime

# 从新的metar解析器中导入解析函数和列信息
from metar_parser_core import parse_metar_report, LIVE_BROADCAST_COLUMNS_INFO

# TAF 和其他报文的列定义保持不变，但在此次任务中，我们只关心 METAR
from taf_parser_logic import parse_taf_report
from taf_parser_columns import TAF_COLUMNS_INFO

# Other 报文输出的列定义
OTHER_COLUMNS_INFO = {
    'Report_ID': {'english_header': 'Report_ID', 'chinese_title': '报文唯一标识', 'description': '原始报文的唯一标识符。'},
    'Raw_Report_Content': {'english_header': 'Raw_Report_Content', 'chinese_title': '原始报文内容', 'description': '无法识别类型的报文原始文本。'},
    'Reason': {'english_header': 'Reason', 'chinese_title': '未解析原因', 'description': '报文未被解析或被跳过的原因。'}
}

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

    # 创建输出目录
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    with open(output_path, 'w', encoding='utf-8-sig', newline='') as f:
        f.write(','.join(english_headers_underscored) + '\n')
        df_to_save.to_csv(f, index=False, header=False)
    
    print(f"  > 数据已保存到: {os.path.basename(output_path)}")

def process_metar_speci_reports(input_dir, output_live_broadcast_dir, output_other_dir):
    """
    读取输入目录中的每个CSV文件，解析报文，并将结果保存到对应的输出目录。
    """
    print("输出文件夹已准备就绪。")

    cleaned_csv_files = [f for f in os.listdir(input_dir) 
                         if f.endswith('.csv')]
    cleaned_csv_files.sort()

    if not cleaned_csv_files:
        print(f"在 '{input_dir}' 目录中没有找到任何 .csv 文件。")
    else:
        print(f"在 '{input_dir}' 目录中发现 {len(cleaned_csv_files)} 个 .csv 文件，开始处理报文内容...")
        
        for file_name in tqdm(cleaned_csv_files, desc="总文件处理进度"):
            file_path = os.path.join(input_dir, file_name)
            
            match_date = re.search(r'20(\d{6})', file_name) 
            report_date_str = None
            if match_date:
                report_date_str = "20" + match_date.group(1) 
            
            report_full_date = None
            if report_date_str:
                try:
                    report_full_date = datetime.strptime(report_date_str, '%Y%m%d')
                except ValueError:
                    report_full_date = datetime.now() 

            output_file_date_name = file_name.replace("weather_caac_report_", "")

            metar_data_for_current_file = []
            other_data_for_current_file = []
            
            try:
                df_cleaned = pd.read_csv(file_path, encoding='utf-8')
            except UnicodeDecodeError:
                try:
                    df_cleaned = pd.read_csv(file_path, encoding='gbk')
                except Exception as e:
                    print(f"错误：无法读取CSV文件 {file_name}，跳过。详细信息: {e}")
                    continue
            
            if df_cleaned.empty or 'Raw_Report_Content' not in df_cleaned.columns or 'Report_ID' not in df_cleaned.columns:
                print(f"警告：文件 {file_name} 为空或缺少 'Raw_Report_Content' 或 'Report_ID' 列，跳过。")
                continue

            print(f"\n--- 正在处理文件: {file_name} ---")
            for index, row in tqdm(df_cleaned.iterrows(), total=df_cleaned.shape[0], desc=f"解析 {file_name}"):
                report_id = row['Report_ID']
                raw_content = str(row['Raw_Report_Content']).strip() if pd.notna(row['Raw_Report_Content']) else ""
                
                if not raw_content:
                    other_data_for_current_file.append({
                        'Report_ID': report_id, 
                        'Raw_Report_Content': raw_content, 
                        'Reason': 'Empty_Content'
                    })
                    continue

                # 优先尝试解析 METAR/SPECI 报文
                parsed_metar_result = parse_metar_report(report_id, raw_content, report_full_date)

                if parsed_metar_result:
                    metar_data_for_current_file.append(parsed_metar_result)
                else:
                    # 如果不是 METAR/SPECI，检查是否是 TAF
                    if raw_content.upper().startswith('TAF '):
                         # 根据您的要求，TAF报文在此次解析中被忽略
                         pass
                    else:
                        other_data_for_current_file.append({
                            'Report_ID': report_id, 
                            'Raw_Report_Content': raw_content, 
                            'Reason': 'Unrecognized_Report_Type'
                        })

            if metar_data_for_current_file:
                df_metar = pd.DataFrame(metar_data_for_current_file)
                # 使用 LIVE_BROADCAST_COLUMNS_INFO 来确保所有列都被正确处理和保存
                save_output_file(df_metar, os.path.join(output_live_broadcast_dir, output_file_date_name), LIVE_BROADCAST_COLUMNS_INFO)
            else:
                print(f"  > 文件 '{file_name}' 中没有识别到 METAR/SPECI 报文进行解析。")

            if other_data_for_current_file:
                df_other = pd.DataFrame(other_data_for_current_file)
                save_output_file(df_other, os.path.join(output_other_dir, output_file_date_name), OTHER_COLUMNS_INFO)
            else:
                print(f"  > 文件 '{file_name}' 中没有识别到其他类型报文。")
        
        print("\n所有报文内容处理完成。")
        print(f"解析后的 METAR/SPECI 报文已按日期文件保存到: '{output_live_broadcast_dir}'")
        print(f"无法识别或跳过的报文（原始内容）已按日期文件保存到: '{output_other_dir}'")
        print("TAF 报文在此次解析中被忽略。")