# python_data_pre/report_processor.py

"""
报文数据清洗处理模块

此文件用于对初始报文文件夹中的数据进行清洗和预处理。
它会将清洗后的结果保存在以 'cleaned_' 开头的新文件夹中，并生成列说明文件。
"""

import pandas as pd
import numpy as np
import re
from datetime import datetime
import os
import io
from tqdm.auto import tqdm
import shutil
# 导入所有必要的配置变量
from config import DESCRIPTION_FILE_NAME

# --- 定义输出文件中的列映射和描述 ---
# 这是一个更全面的映射，包含所有最终保留的列及其详细信息
COLUMN_MAPPING = {
    'REPORT_ID': {'english_header': 'Report_ID', 'chinese_title': '报文唯一标识', 'description': '该报文的唯一标识符，包含日期时间、机场代码及随机字符串。', 'classification': '无特定分类内容，为唯一标识符。'},
    'Report_ID_Datetime_UTC': {'english_header': 'Report_ID_Datetime_UTC', 'chinese_title': '报文生成时间 (UTC)', 'description': '从报文ID中提取的精确UTC时间戳，表示报文生成的时间。', 'classification': '标准UTC时间格式。'},
    'OBCC': {'english_header': 'ICAO_Observation_Code', 'chinese_title': 'ICAO观测代码', 'description': '气象观测台站或发布台站的国际民航组织四字地名代码。', 'classification': '国际民航组织四字地名代码，数量众多，不在此一一列举。'},
    'AA': {'english_header': 'Region_Country_Code', 'chinese_title': '区域/国家代码', 'description': '报文来源所属的区域或国家代码。', 'classification': '示例：NG (尼日利亚), PA (巴拿马), US (美国), CN (中国), TS (雷暴区域), EU (欧洲区域), ZZ (未知或未指定区域), TR (热带地区), OC (海洋区)。'},
    'TT': {'english_header': 'Weather_Type', 'chinese_title': '天气现象类别代码', 'description': '天气现象类别代码。', 'classification': '常见值示例：RA (雨), SN (雪), TS (雷暴), DZ (毛毛雨), FC (龙卷风、漏斗云), SA (沙暴、尘暴), FG (雾)。'},
    'KK': {'english_header': 'Message_Type_Code', 'chinese_title': '消息类型代码', 'description': '报文的一种内部类型或分类代码。此数字字段通常由国家气象服务根据天气现象的强度、能见度影响、影响等级、警报等级来编码。', 'classification': '数字编码，常见值示例：35 (中等强度影响), 41 (较强), 99 (极端、灾害级)。'},
    'CCCC': {'english_header': 'ICAO_Location_Code_Message_Origin', 'chinese_title': 'ICAO地点代码 (报文来源)', 'description': '报文发布的机场或气象站的国际民航组织四字地名代码。', 'classification': '国际民航组织四字地名代码，数量众多，不在此一一列举。'},
    'RPT_CONTENT': {'english_header': 'Raw_Report_Content', 'chinese_title': '原始报文内容', 'description': '气象报文的原始文本内容。此列将用于后续的详细解析。', 'classification': '原始气象报文文本。'}
}

# 最终输出文件的列顺序
FINAL_COLUMN_ORDER = [
    'REPORT_ID',
    'Report_ID_Datetime_UTC',
    'OBCC',
    'AA',
    'TT',
    'KK',
    'CCCC',
    'RPT_CONTENT'
]

def process_single_file(file_path):
    """
    加载、清洗和转换单个CSV文件，并返回处理后的DataFrame。
    此函数是您提供的核心处理逻辑，已完整保留。
    """
    print(f"\n--- 正在处理文件: {os.path.basename(file_path)} ---")

    # 1. 加载文件
    try:
        df = pd.read_csv(file_path, encoding='utf-8')
    except UnicodeDecodeError:
        try:
            df = pd.read_csv(file_path, encoding='gbk')
        except Exception as e:
            print(f"错误：无法读取文件 {os.path.basename(file_path)}，请检查编码格式。详细信息: {e}")
            return None
    
    if df.empty:
        print(f"警告：文件 {os.path.basename(file_path)} 为空，没有数据可供处理。")
        return None

    print(f"文件加载成功，共 {len(df)} 行。")
    df_processed = df.copy()

    # 2. 统一处理空白字符串为 NaN
    print("正在将空白字符串转换为 NaN...")
    for col in df_processed.select_dtypes(include=['object']).columns:
        df_processed[col] = df_processed[col].replace(r'^\s*$', np.nan, regex=True)
    
    # 3. REPORT_ID 相关列的提取和处理
    if 'REPORT_ID' in df_processed.columns:
        # 提取 REPORT_ID 中的日期时间部分
        df_processed['Report_ID_Datetime_Raw'] = df_processed['REPORT_ID'].apply(
            lambda x: x[:14] if isinstance(x, str) and len(x) >= 14 else None
        )
        # 将其转换为 datetime 对象，错误值将变为 NaT
        df_processed['Report_ID_Datetime_UTC'] = pd.to_datetime(
            df_processed['Report_ID_Datetime_Raw'], format='%Y%m%d%H%M%S', errors='coerce'
        )
        
        # 移除冗余日期列 ('HEAD_DATE', 'O_DATE')，以及此次要求移除的列
        cols_to_drop_from_report_id_processing = [
            'HEAD_DATE', 'O_DATE', 'Report_ID_Datetime_Raw', 
            'CSRA_INSERT_DT', 'DB_UPDATE_DT', 'CSRA_REF_DT',
            'SOURCE_FROM', 'status', 'V_TIME',
            'CSRA_RECEIVE_DT', 'CSRA_SEND_DT', 'MQ_RECEIVE_DT', 'RPT_STATE',
            'REPORT_ID_EXTRACTED_ICAO',
            'HEAD_TIME', 'BBB', 'REPORT_TEXT'
        ]
        
        # 只删除实际存在的列
        df_processed = df_processed.drop(columns=[col for col in cols_to_drop_from_report_id_processing if col in df_processed.columns], errors='ignore')
        print(f"已删除部分冗余或不再需要的列。")

    else:
        print("警告：'REPORT_ID' 列缺失，无法从中提取日期时间信息。")
        # 如果 REPORT_ID 缺失，直接删除相关时间列
        df_processed = df_processed.drop(columns=[col for col in ['Report_ID_Datetime_UTC', 'Report_ID_Datetime_Raw'] if col in df_processed.columns], errors='ignore')

    print("数据处理完成。")
    return df_processed

def save_processed_file(df_processed, original_file_name, output_dir):
    """
    将处理后的DataFrame保存到指定输出文件夹，只包含英文标题 (下划线连接)。
    此函数是您提供的核心保存逻辑，已完整保留。
    """
    if df_processed is None or df_processed.empty:
        print(f"无数据可保存到文件: {original_file_name}")
        return

    output_file_path = os.path.join(output_dir, original_file_name)
    print(f"正在保存处理后的文件: {os.path.basename(output_file_path)}...")

    # 根据 FINAL_COLUMN_ORDER 筛选和重新排序列
    df_to_save = df_processed[[col for col in FINAL_COLUMN_ORDER if col in df_processed.columns]].copy()

    # 生成英文标题 (下划线连接)
    english_headers_underscored = []
    for col_name in df_to_save.columns:
        # 从 COLUMN_MAPPING 获取英文标题，并替换空格为下划线
        mapped_header = COLUMN_MAPPING.get(col_name, {}).get('english_header', col_name.replace(' ', '_'))
        english_headers_underscored.append(mapped_header)

    # 写入最终文件
    with open(output_file_path, 'w', encoding='utf-8-sig', newline='') as f:
        f.write(','.join(english_headers_underscored) + '\n')
        df_to_save.to_csv(f, index=False, header=False, float_format='%.0f')

    print(f"文件 '{os.path.basename(output_file_path)}' 保存完毕。")

def create_description_file(output_dir):
    """
    创建列说明文件，包含英文标题、中文标题、中文注释和分类内容。
    此函数是您提供的核心说明文件生成逻辑，已完整保留。
    """
    description_file_path = os.path.join(output_dir, DESCRIPTION_FILE_NAME)
    print(f"正在生成列说明文件: {os.path.basename(description_file_path)}...")

    description_data = []
    for col_name in FINAL_COLUMN_ORDER:
        mapping = COLUMN_MAPPING.get(col_name, {})
        
        english_header = mapping.get('english_header', col_name.replace(' ', '_'))
        chinese_title = mapping.get('chinese_title', f"{col_name} (未定义中文)")
        description = mapping.get('description', f"列 '{col_name}' 的含义未明确定义。")
        classification = mapping.get('classification', '无特定分类。')
        
        description_data.append({
            '英文标题': english_header,
            '中文标题': chinese_title,
            '中文注释': description,
            '分类内容': classification
        })
    
    df_description = pd.DataFrame(description_data)
    df_description.to_csv(description_file_path, index=False, encoding='utf-8-sig')

    print(f"列说明文件 '{os.path.basename(description_file_path)}' 生成完毕。")

def clean_reports_in_folder(input_folder_path, output_dir):
    """
    对指定报文文件夹进行数据清洗。此函数作为 main.py 的调用接口。
    它将遍历输入文件夹中的所有CSV文件，并依次调用处理和保存函数。

    参数:
    input_folder_path (str): 待处理的报文文件夹的完整路径。
    output_dir (str): 存放清洗结果的子目录路径。
    """
    folder_name = os.path.basename(input_folder_path)
    print(f"--- 开始处理报文文件夹: {folder_name} ---")

    # 检查输入文件夹是否存在
    if not os.path.exists(input_folder_path):
        print(f"错误：文件夹 '{input_folder_path}' 不存在，跳过处理。")
        return

    # 创建输出文件夹，如果已存在则先删除
    if os.path.exists(output_dir):
        shutil.rmtree(output_dir)
        print(f"已删除旧的输出文件夹: {output_dir}")

    os.makedirs(output_dir)
    print(f"已创建新的输出文件夹: {output_dir}")

    # 获取所有待处理的CSV文件
    csv_files = [f for f in os.listdir(input_folder_path) if f.endswith('.csv')]
    
    if not csv_files:
        print(f"在 '{input_folder_path}' 目录中没有找到任何 .csv 文件。")
        return
    else:
        print(f"在 '{input_folder_path}' 目录中发现 {len(csv_files)} 个 .csv 文件，开始处理...")
    
        # 使用 tqdm 包装文件列表，提供总进度条
        for file_name in tqdm(csv_files, desc=f"文件处理进度 ({folder_name})"):
            file_path = os.path.join(input_folder_path, file_name)
            
            try:
                processed_df = process_single_file(file_path)
                if processed_df is not None:
                    save_processed_file(processed_df, file_name, output_dir)
            except Exception as e:
                print(f"处理文件 '{file_name}' 时发生错误：{e}")
                import traceback
                traceback.print_exc()
                print(f"文件 '{file_name}' 处理失败，跳过。")

    # 在所有文件处理完毕后创建说明文件
    create_description_file(output_dir)

    print(f"报文文件夹 '{folder_name}' 处理完成。结果保存在 '{output_dir}'")