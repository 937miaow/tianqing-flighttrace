# -*- coding: utf-8 -*-

from pathlib import Path

# --- 核心配置 ---
# 项目根目录 (自动获取)
BASE_PATH = Path(__file__).resolve().parent.parent.parent

# 目标机场代码
# AIRPORT_CODE = 'ZGGG'
TARGET_AIRPORT_ICAO = 'ZGGG'


# --- 原始数据路径 ---
RAW_DATA_DIR = BASE_PATH / "data" / "raw" / "flightforecast_1"
# FLIGHT_DATA_PATH = RAW_DATA_DIR / "5月航班运行数据（脱敏）.xlsx"
FLIGHT_DETAIL_PATH = RAW_DATA_DIR / "5月航班运行数据（脱敏）.xlsx"
# WEATHER_DATA_PATH = RAW_DATA_DIR / "weather_report_ICAO" / AIRPORT_CODE / "live_broadcast_data.csv"
# RADAR_IMAGE_DIR = RAW_DATA_DIR / "ZGGG_radar_4"
# DEPENDENT_DATA_PATH = RAW_DATA_DIR / "dependent_data_final.csv"
# FINAL_DATA_SOURCE_PATH = RAW_DATA_DIR / "dependent_data2.csv"
# BASE_DATA_SOURCE_PATH = RAW_DATA_DIR / "dependent_data2.csv"
GLOBAL_DATA_SOURCE_PATH = RAW_DATA_DIR / "merge_data.csv"


# --- 处理后数据路径 ---
PROCESSED_DATA_DIR = BASE_PATH / "data" / "processed"
# ACTUAL_TRAFFIC_PATH = PROCESSED_DATA_DIR / f"{AIRPORT_CODE}_hourly_actual_traffic.csv"
# CROPPED_RADAR_DIR = PROCESSED_DATA_DIR / f"{AIRPORT_CODE}_radar_cropped"
# FINAL_FEATURE_TABLE_PATH = PROCESSED_DATA_DIR / "final_feature_table.csv"
# FINAL_FEATURE_TABLE_PATH = PROCESSED_DATA_DIR / "final_feature_table_dependent.csv"
# FINAL_FEATURE_TABLE_PATH = PROCESSED_DATA_DIR / "final_feature_table_v2.csv"
# FINAL_FEATURE_TABLE_PATH = PROCESSED_DATA_DIR / "feature_table_hybrid.csv"
# FINAL_FEATURE_TABLE_PATH = PROCESSED_DATA_DIR / "feature_table_global.csv"
FINAL_FEATURE_TABLE_PATH = PROCESSED_DATA_DIR / "feature_table_global_hybrid.csv"

# --- 特征工程常量 ---
# 雷达图裁剪后的尺寸 (像素)，180x180 约等于 30x30km
RADAR_CROP_SIZE = 180

# 定义需要特别关注的、对航班影响显著的天气现象
# 将从 'Present_Weather' 列中提取这些现象作为特征
# SIGNIFICANT_WEATHER = [
#     'TS',  # 雷暴 (Thunderstorm)
#     'RA',  # 雨 (Rain)
#     'FG',  # 雾 (Fog)
#     'BR',  # 轻雾 (Mist)
#     'HZ',  # 霾 (Haze)
#     'SH'   # 阵雨 (Showers)
# ]
