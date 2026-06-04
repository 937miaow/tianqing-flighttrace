# python_data_pre/live_broadcast_parser.py

import os
import csv
import glob
import re
import math
from typing import List, Dict, Any
from tqdm import tqdm

from constants import LIVE_BROADCAST_OUTPUT_FILENAME, LIVE_BROADCAST_DATA_OUTPUT_FILENAME

# 定义旧文件的列名
OLD_COLUMN_NAMES = [
    "Report_ID", "Is_Corrected", "Report_Datetime_UTC", "Report_Type", "Station_ICAO",
    "Wind_Direction_Degrees", "Wind_Speed_Knots", "Wind_Gust_Knots", "Visibility_Meters",
    "RVR_Raw", "Weather_Phenomena", "Cloud_Layer_1", "Cloud_Layer_2", "Cloud_Layer_3",
    "Temperature_Celsius", "Dewpoint_Celsius", "Pressure_hPa", "Raw_Report_Content"
]

# 定义新文件的列名，严格按照你的要求
NEW_COLUMN_NAMES = [
    "Report_ID", "Is_Corrected", "Report_Datetime_UTC", "Report_Type", "Station_ICAO",
    "Wind_Direction_Degrees", "Wind_Speed_Knots", "Wind_Gust_Knots", "Visibility_Meters",
    "RVR_Raw", "Weather_Phenomena", "Temperature_Celsius", "Dewpoint_Celsius", "Pressure_hPa",
    "Raw_Report_Content", "Cloud_Layer_1_Amount", "Cloud_Layer_1_Height",
    "Cloud_Layer_1_Type", "Cloud_Layer_2_Amount", "Cloud_Layer_2_Height",
    "Cloud_Layer_2_Type", "Cloud_Layer_3_Amount", "Cloud_Layer_3_Height",
    "Cloud_Layer_3_Type"
]

def _parse_cloud_layer(cloud_str: str) -> Dict[str, str]:
    """
    解析云层原始描述字符串，返回云量、云高和云状。
    """
    if not cloud_str or cloud_str.upper() == "NAN":
        return {"amount": "NaN", "height": "NaN", "type": "NaN"}

    # 正则表达式匹配 (云量)(云高)(云状)
    match = re.match(r'(FEW|SCT|BKN|OVC|VV)(\d{3})(CB|TCU)?', cloud_str.upper())
    if match:
        return {
            "amount": match.group(1),
            "height": match.group(2),
            "type": match.group(3) if match.group(3) else "NaN"
        }
    return {"amount": "NaN", "height": "NaN", "type": "NaN"}

def _convert_date_format(date_str: str) -> str:
    """
    将日期格式从 YYYY/M/D 或 YYYY-MM-DD hh:mm:ss 转换为 MM-DD-HH。
    """
    try:
        if '/' in date_str:
            # 格式如 2001/1/6
            parts = date_str.split('/')
            return f"{int(parts[1]):02d}-{int(parts[2]):02d}-00"
        elif '-' in date_str and ' ' in date_str:
            # 格式如 2025-05-01 00:00:00
            date_part, time_part = date_str.split(' ')
            month, day = date_part.split('-')[1:]
            hour = time_part.split(':')[0]
            return f"{month}-{day}-{hour}"
        else:
            return "NaN"
    except (ValueError, IndexError):
        return "NaN"

def process_to_live_broadcast_data(icao_output_dir: str):
    """
    遍历每个ICAO文件夹，将 live_broadcast.csv 转换为 live_broadcast_data.csv。
    """
    print("--- 开始生成 live_broadcast_data.csv 文件 ---")

    icao_folders = glob.glob(os.path.join(icao_output_dir, '*'))
    if not icao_folders:
        print(f"警告: 在目录 '{icao_output_dir}' 中未找到任何ICAO站点文件夹。")
        return

    for icao_folder in tqdm(icao_folders, desc="正在处理ICAO站点"):
        input_path = os.path.join(icao_folder, LIVE_BROADCAST_OUTPUT_FILENAME)
        output_path = os.path.join(icao_folder, LIVE_BROADCAST_DATA_OUTPUT_FILENAME)

        if not os.path.exists(input_path):
            continue

        processed_rows = []
        try:
            with open(input_path, 'r', encoding='utf-8', newline='') as infile:
                reader = csv.DictReader(infile, fieldnames=OLD_COLUMN_NAMES)
                next(reader)  # 跳过标题行，因为DictReader的fieldnames已经设定
                
                for row_dict in reader:
                    new_row = {}
                    
                    # 1. 直接复制
                    new_row['Report_ID'] = row_dict.get('Report_ID', '')
                    new_row['Is_Corrected'] = row_dict.get('Is_Corrected', '')
                    new_row['Report_Type'] = row_dict.get('Report_Type', '')
                    new_row['Station_ICAO'] = row_dict.get('Station_ICAO', '')
                    new_row['Raw_Report_Content'] = row_dict.get('Raw_Report_Content', '')
                    new_row['Weather_Phenomena'] = row_dict.get('Weather_Phenomena', 'NaN')
                    new_row['Temperature_Celsius'] = row_dict.get('Temperature_Celsius', '')
                    new_row['Dewpoint_Celsius'] = row_dict.get('Dewpoint_Celsius', '')
                    new_row['Pressure_hPa'] = row_dict.get('Pressure_hPa', '')

                    # 2. 日期格式转换
                    new_row['Report_Datetime_UTC'] = _convert_date_format(
                        row_dict.get('Report_Datetime_UTC', '')
                    )

                    # 3. 度数转弧度
                    wind_dir_deg_str = row_dict.get('Wind_Direction_Degrees', '')
                    try:
                        if wind_dir_deg_str.upper() == 'VRB':
                            new_row['Wind_Direction_Degrees'] = 'VRB'
                        else:
                            new_row['Wind_Direction_Degrees'] = float(wind_dir_deg_str) * math.pi / 180.0
                    except (ValueError, TypeError):
                        new_row['Wind_Direction_Degrees'] = 'NaN'

                    # 4. 风速
                    new_row['Wind_Speed_Knots'] = row_dict.get('Wind_Speed_Knots', '')
                    
                    # 5. 阵风，空值设为 -1
                    wind_gust = row_dict.get('Wind_Gust_Knots', '')
                    new_row['Wind_Gust_Knots'] = wind_gust if wind_gust else -1

                    # 6. 能见度
                    visibility_str = row_dict.get('Visibility_Meters', '')
                    try:
                        visibility_val = float(visibility_str)
                        if visibility_val == 9999:
                            new_row['Visibility_Meters'] = 1.0
                        else:
                            new_row['Visibility_Meters'] = visibility_val / 10000.0
                    except (ValueError, TypeError):
                        new_row['Visibility_Meters'] = -1

                    # 7. RVR
                    rvr_raw = row_dict.get('RVR_Raw', '')
                    new_row['RVR_Raw'] = rvr_raw if rvr_raw else -1
                    
                    # 8. 云层拆分
                    cloud_1_info = _parse_cloud_layer(row_dict.get('Cloud_Layer_1', ''))
                    new_row['Cloud_Layer_1_Amount'] = cloud_1_info['amount']
                    new_row['Cloud_Layer_1_Height'] = cloud_1_info['height']
                    new_row['Cloud_Layer_1_Type'] = cloud_1_info['type']
                    
                    cloud_2_info = _parse_cloud_layer(row_dict.get('Cloud_Layer_2', ''))
                    new_row['Cloud_Layer_2_Amount'] = cloud_2_info['amount']
                    new_row['Cloud_Layer_2_Height'] = cloud_2_info['height']
                    new_row['Cloud_Layer_2_Type'] = cloud_2_info['type']
                    
                    cloud_3_info = _parse_cloud_layer(row_dict.get('Cloud_Layer_3', ''))
                    new_row['Cloud_Layer_3_Amount'] = cloud_3_info['amount']
                    new_row['Cloud_Layer_3_Height'] = cloud_3_info['height']
                    new_row['Cloud_Layer_3_Type'] = cloud_3_info['type']

                    # 将字典转换为列表，并按照新列顺序排列
                    processed_rows.append([str(new_row.get(col, '')) for col in NEW_COLUMN_NAMES])

        except Exception as e:
            print(f"处理文件 {input_path} 时发生错误: {e}")
            continue

        # 写入新文件
        try:
            with open(output_path, 'w', encoding='utf-8', newline='') as outfile:
                writer = csv.writer(outfile)
                writer.writerow(NEW_COLUMN_NAMES)
                writer.writerows(processed_rows)
        except Exception as e:
            print(f"写入文件 {output_path} 时发生错误: {e}")

    print("--- live_broadcast_data.csv 文件生成完成 ---")

def remove_empty_rows(icao_output_dir: str):
    """
    遍历所有 live_broadcast_data.csv 文件，并删除其中的空行。
    """
    print("--- 开始移除 live_broadcast_data.csv 文件中的空行 ---")

    data_files = glob.glob(os.path.join(icao_output_dir, '*', LIVE_BROADCAST_DATA_OUTPUT_FILENAME))
    
    if not data_files:
        print("警告: 未找到任何 live_broadcast_data.csv 文件，跳过此步骤。")
        return

    for file_path in tqdm(data_files, desc="移除空行"):
        rows_to_keep = []
        try:
            with open(file_path, 'r', encoding='utf-8', newline='') as infile:
                reader = csv.reader(infile)
                header = next(reader)
                rows_to_keep.append(header)
                
                for row in reader:
                    # 检查行是否为空（即所有单元格都为空或只包含空格）
                    is_empty = all(not cell.strip() for cell in row)
                    if not is_empty:
                        rows_to_keep.append(row)

            # 将非空行写回文件
            with open(file_path, 'w', encoding='utf-8', newline='') as outfile:
                writer = csv.writer(outfile)
                writer.writerows(rows_to_keep)

        except Exception as e:
            print(f"\n错误: 处理文件 {file_path} 时发生异常: {e}")
            continue

    print("--- 移除空行完成 ---")