# python_data_pre/config.py

"""
数据预处理配置模块

此文件用于集中管理数据预处理过程中所需的所有配置参数。
用户可以在此文件中修改路径、文件名等参数，以及需要处理的报文文件夹。
"""
import os

# --- 文件路径配置 ---
# 项目根目录路径，用于构建相对路径
ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))

# 存放所有原始报文数据的输入根目录
INPUT_REPORTS_DIR = ROOT_DIR

# --- 输出配置 ---
# 存放所有处理结果的输出根目录
OUTPUT_ROOT_DIR = os.path.join(ROOT_DIR, 'processed_data')

# 列说明文件名称
DESCRIPTION_FILE_NAME = "列说明.csv"


# --- 报文文件夹处理配置 ---
# 用户在此处添加或注释掉需要处理的报文文件夹名称。
REPORT_FOLDERS_TO_PROCESS = [
    'caac_report_05',
    # 'caac_report_06',
]

# --- 雷达图文件夹处理配置 ---
# 在这里添加或注释掉需要处理的雷达图文件夹名称。
RADAR_FOLDERS_TO_PROCESS = [
    '05_radar',
    # '06_radar',
]


# --- 运行控制 ---
# 用户可以注释掉不需要运行的模块，从而控制main.py的执行流程。

# 是否运行报文数据清洗模块（将原始报文数据按日期、类别等整理为CSV）
RUN_REPORT_CLEANING = False

# 是否运行METAR/SPECI报文解析模块
RUN_METAR_SPECI_PARSING = False

# 是否运行TAF报文解析模块
RUN_TAF_PARSING = False

# 是否运行后处理模块（移除解析后的文件中指定的列，例如 'Trend_Forecast'）
RUN_POST_PROCESSING = False

# 是否运行气象报文分类模块（按站点ICAO码分类文件）
RUN_WEATHER_REPORT_CLASSIFICATION = False

# 是否运行 live_broadcast 报文的二次解析模块（将 Raw_Report_Content 解析为各列数据）
RUN_FURTHER_ANALYSIS_LIVE = True

# 是否在生成 live_broadcast_data.csv 后，移除其中的空行
RUN_REMOVE_EMPTY_ROWS = True

# 是否运行雷达图的图像差分模块（将最初始的图象进行第一层解析）
RUN_RADAR_BG_REMOVAL = False

# 是否运行雷达图灰度转换模块
RUN_RADAR_GRAYSCALE_CONVERSION = False