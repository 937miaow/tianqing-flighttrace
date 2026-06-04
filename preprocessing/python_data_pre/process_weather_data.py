# python_data_pre/process_weather_data.py

import time
import os
from data_extractor import get_all_icao_codes, get_csv_headers, get_all_data_rows
from file_organizer import create_output_structure
from data_writer import write_categorized_data

def run_weather_data_processor(live_broadcast_dir: str, predict_dir: str, icao_output_dir: str):
    """
    运行气象数据处理程序，包括：
    1. 收集所有不重复的ICAO码。
    2. 获取CSV文件的标题行。
    3. 创建输出目录结构和带标题的CSV文件。
    4. 将原始数据按ICAO码分类写入到对应的CSV文件中。

    参数：
    - live_broadcast_dir: live_broadcast CSV文件的输入目录。
    - predict_dir: predict CSV文件的输入目录。
    - icao_output_dir: 最终分类文件的输出目录。
    """
    print("---------------------------------------")
    print("开始气象报文数据分类处理程序...")
    print("---------------------------------------")

    start_time = time.time()

    # 步骤 1: 收集所有不重复的ICAO码
    print("\n[步骤 1/4] 正在收集所有不重复的ICAO码...")
    all_icao_codes = get_all_icao_codes(live_broadcast_dir, predict_dir)
    if not all_icao_codes:
        print("未找到任何ICAO码，程序终止。请检查输入文件是否存在或格式是否正确。")
        return
    print(f"共收集到 {len(all_icao_codes)} 个不重复的ICAO码。")

    # 步骤 2: 获取CSV文件的标题行
    print("\n[步骤 2/4] 正在获取CSV文件标题行...")
    live_header, predict_header = get_csv_headers(live_broadcast_dir, predict_dir)
    if not live_header:
        print("警告: 未能获取live_broadcast文件标题。")
    if not predict_header:
        print("警告: 未能获取predict文件标题。")
    print("标题行获取完成。")

    # 步骤 3: 创建输出目录结构和带标题的CSV文件
    print("\n[步骤 3/4] 正在创建输出目录结构和空的CSV文件...")
    create_output_structure(all_icao_codes, live_header, predict_header, icao_output_dir)
    print("输出目录结构和文件创建完成。")

    # 步骤 4: 获取并写入所有数据行
    print("\n[步骤 4/4] 正在读取所有原始数据并按站点分类写入...")
    live_broadcast_data, predict_data = get_all_data_rows(live_broadcast_dir, predict_dir)
    write_categorized_data(live_broadcast_data, predict_data, icao_output_dir)
    print("所有数据写入完成。")

    end_time = time.time()
    duration = end_time - start_time
    print("\n---------------------------------------")
    print(f"数据处理完成！总耗时: {duration:.2f} 秒")
    print(f"处理后的文件已保存到：{icao_output_dir}")
    print("---------------------------------------")

if __name__ == "__main__":
    # 如果单独运行此文件，可以给一个默认路径
    default_root = os.path.dirname(os.path.dirname(__file__))
    default_live_broadcast_dir = os.path.join(default_root, 'weather_report_live_broadcast')
    default_predict_dir = os.path.join(default_root, 'weather_report_predict')
    default_icao_output_dir = os.path.join(default_root, 'weather_report_ICAO')
    run_weather_data_processor(default_live_broadcast_dir, default_predict_dir, default_icao_output_dir)