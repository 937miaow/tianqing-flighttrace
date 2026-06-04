# python_data_pre/main.py

"""
数据预处理主入口文件
该文件负责调度整个数据清洗、解析和后处理的流程，并根据配置开关执行不同模块。
"""
import os
# 从你的 config.py 文件中导入所有配置项，这些是程序运行的开关和路径
from config import (
    RUN_REPORT_CLEANING,
    RUN_METAR_SPECI_PARSING,
    RUN_TAF_PARSING,
    RUN_POST_PROCESSING,
    RUN_WEATHER_REPORT_CLASSIFICATION,
    INPUT_REPORTS_DIR,
    OUTPUT_ROOT_DIR,
    REPORT_FOLDERS_TO_PROCESS,
    RUN_FURTHER_ANALYSIS_LIVE,
    RADAR_FOLDERS_TO_PROCESS,
    RUN_RADAR_BG_REMOVAL,
    ROOT_DIR,
    RUN_RADAR_GRAYSCALE_CONVERSION,
    RUN_REMOVE_EMPTY_ROWS,
)

# 导入所有功能模块
from report_processor import clean_reports_in_folder
from file_processor import process_metar_speci_reports
# from explanation_generator import create_all_explanation_files
from taf_processor import process_taf_reports
from trend_remover import remove_trend_forecast_column
from standalone_taf_parser import taf_processing
from check_taf_data import process_checked_csv_files
from process_weather_data import run_weather_data_processor
from live_broadcast_parser import process_to_live_broadcast_data, remove_empty_rows

# 导入新的雷达图处理模块
from radar_diff import process_radar_background_removal
from radar_processor import process_radar_to_grayscale


def run_data_preprocessing():
    """
    执行整个数据预处理流程。
    """
    print("--- 开始数据预处理 ---")

    # 检查并创建总输出目录
    if not os.path.exists(OUTPUT_ROOT_DIR):
        os.makedirs(OUTPUT_ROOT_DIR)
        print(f"已创建总输出目录: {OUTPUT_ROOT_DIR}")

    if not REPORT_FOLDERS_TO_PROCESS and not RADAR_FOLDERS_TO_PROCESS:
        print("警告：REPORT_FOLDERS_TO_PROCESS 和 RADAR_FOLDERS_TO_PROCESS 列表均为空，无任务执行。")
        return
    
    # 遍历每个月份的文件夹进行处理
    for folder_name in REPORT_FOLDERS_TO_PROCESS:
        print(f"\n--- 正在处理文件夹: {folder_name} ---")

        # 【注意】您原代码中的 INPUT_REPORTS_DIR 似乎是ROOT_DIR，我将保留您原有的写法。
        input_folder_path = os.path.join(INPUT_REPORTS_DIR, folder_name)
        month_str = folder_name.split('_')[-1]
        
        # 定义当前月份的所有输出路径
        current_output_root_dir = os.path.join(OUTPUT_ROOT_DIR, month_str)
        cleaned_output_dir = os.path.join(current_output_root_dir, 'cleaned')
        live_broadcast_output_dir = os.path.join(current_output_root_dir, 'live_broadcast')
        other_output_dir = os.path.join(current_output_root_dir, 'other')
        taf_output_dir = os.path.join(current_output_root_dir, 'temp')
        taf_checked_output_dir = os.path.join(current_output_root_dir, 'taf')
        icao_output_dir = os.path.join(current_output_root_dir, 'ICAO')

        # 在开始处理前，为当前月份的输出目录生成说明文件
        # print("正在生成列说明文件...")
        # create_all_explanation_files(current_output_root_dir)

        # 1. 报文清洗模块
        if RUN_REPORT_CLEANING:
            print(f"  [步骤 1/6] 正在执行报文数据清洗...")
            clean_reports_in_folder(input_folder_path, cleaned_output_dir)
            print("  报文清洗完成。")

        # 2. METAR/SPECI 报文解析模块
        if RUN_METAR_SPECI_PARSING:
            print(f"  [步骤 2/6] 正在执行 METAR/SPECI 报文解析...")
            process_metar_speci_reports(
                input_dir=cleaned_output_dir,
                output_live_broadcast_dir=live_broadcast_output_dir,
                output_other_dir=other_output_dir
            )
            print("  METAR/SPECI 报文解析完成。")

        # 3. TAF 报文解析模块
        if RUN_TAF_PARSING:
            print(f"  [步骤 3/6] 正在执行 TAF 报文解析...")
            # 假设 taf_processing 函数存在并正确工作
            taf_processing(
                input_dir=cleaned_output_dir,
                output_taf_dir=taf_output_dir,
                month_str=month_str
            )
            print("  TAF 报文解析完成。")

        # 4. 后处理模块
        if RUN_POST_PROCESSING:
            print(f"  [步骤 4/6] 正在执行后处理...")
            # 假设这些函数存在并正确工作
            remove_trend_forecast_column(live_broadcast_output_dir)
            process_checked_csv_files(
                input_dir=taf_output_dir, 
                output_dir=taf_checked_output_dir
            )
            print("  后处理完成。")
        
        # 5. 气象报文分类模块
        if RUN_WEATHER_REPORT_CLASSIFICATION:
            print(f"  [步骤 5/6] 正在执行气象报文分类...")
            # 假设 run_weather_data_processor 函数存在并正确工作
            run_weather_data_processor(live_broadcast_output_dir, taf_checked_output_dir, icao_output_dir)
            print("  气象报文分类完成。")
        
        # 6. live_broadcast 报文二次解析模块
        if RUN_FURTHER_ANALYSIS_LIVE:
            print(f"  [步骤 6/6] 正在执行live_broadcast文件二次解析...")
            process_to_live_broadcast_data(icao_output_dir)
            print("  live_broadcast 文件二次解析完成。")
            # 7. 移除 live_broadcast_data.csv 文件中的空行
            if RUN_REMOVE_EMPTY_ROWS:
                print(f"  [步骤 7/6] 正在移除 live_broadcast_data.csv 文件中的空行...")
                remove_empty_rows(icao_output_dir)
                print("  移除空行完成。")

    # 遍历每个月份的雷达图
    for folder_name in RADAR_FOLDERS_TO_PROCESS:
        print(f"\n--- 正在处理雷达图文件夹: {folder_name} ---")

        # 根据新的文件结构，雷达图文件夹在ROOT_DIR下
        input_folder_path = os.path.join(ROOT_DIR, folder_name)
        # month_str = folder_name.split('_')[-1]
        
        # 定义当前月份的所有输出路径
        current_output_root_dir = os.path.join(OUTPUT_ROOT_DIR, folder_name)
        bgremoved_image_output_dir = os.path.join(current_output_root_dir, 'bg_removed')
        gray_image_output_dir = os.path.join(current_output_root_dir, 'gray')

        # 1.处理最初始文件，去除背景
        if RUN_RADAR_BG_REMOVAL:
            print("  [步骤 1/2] 正在执行雷达图的图像差分模块...")
            process_radar_background_removal(input_folder_path, bgremoved_image_output_dir)
            print("  雷达图的图像差分模块完成。")

        # 2.处理出雷达图灰度图
        if RUN_RADAR_GRAYSCALE_CONVERSION:
            print("  [步骤 2/2] 正在将雷达图转换为灰度图...")
            process_radar_to_grayscale(bgremoved_image_output_dir, gray_image_output_dir)
            print("  雷达图灰度图转换完成。")

        if not RUN_RADAR_BG_REMOVAL and not RUN_RADAR_GRAYSCALE_CONVERSION:
            print("  雷达图处理模块已跳过。")


    print("\n--- 所有任务执行完毕！ ---")


if __name__ == "__main__":
    run_data_preprocessing()