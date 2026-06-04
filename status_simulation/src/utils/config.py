# -*- coding: utf-8 -*-

from pathlib import Path
import os

# --- 核心配置 ---
# 项目根目录 (自动获取)
BASE_PATH = Path(__file__).resolve().parent.parent.parent

# 目标机场代码 (主要分析机场)
TARGET_AIRPORT_ICAO = 'ZGGG'  # 广州白云机场

# --- 任务1集成配置 ---
# 任务1项目路径
TASK1_BASE_PATH = BASE_PATH.parent / "traffic_prediction" / "Part2"

# 任务1模型路径
TASK1_MODELS_DIR = TASK1_BASE_PATH / "models"
DEPARTURE_MODEL_PATH = TASK1_MODELS_DIR / "lgbm_departure_global_hybrid.pkl"
ARRIVAL_MODEL_PATH = TASK1_MODELS_DIR / "lgbm_arrival_global_hybrid.pkl"

# 任务1特征数据路径
TASK1_FEATURE_TABLE_PATH = TASK1_BASE_PATH / "data" / "processed" / "feature_table_global_hybrid.csv"

# --- 原始数据路径 ---
RAW_DATA_DIR = BASE_PATH / "data" / "raw"

# 航班计划数据
FLIGHT_SCHEDULE_24H_PATH = RAW_DATA_DIR / "flight_schedule_24h.csv"
CURRENT_FLIGHT_STATUS_PATH = RAW_DATA_DIR / "current_flight_status.csv"

# 机场配置数据
AIRPORT_CAPACITY_CONFIG_PATH = RAW_DATA_DIR / "airport_capacity_config.json"

# 天气预报数据
WEATHER_FORECAST_PATH = RAW_DATA_DIR / "weather_forecast_24h.csv"

# --- 处理后数据路径 ---
PROCESSED_DATA_DIR = BASE_PATH / "data" / "processed"
SIMULATION_INPUT_FEATURES_PATH = PROCESSED_DATA_DIR / "simulation_input_features.csv"
SIMULATION_SCENARIOS_PATH = PROCESSED_DATA_DIR / "simulation_scenarios.csv"

# --- 模型路径 ---
MODELS_DIR = BASE_PATH / "models"
CAPACITY_MODELS_DIR = MODELS_DIR / "capacity_models"
SIMULATION_RULES_DIR = MODELS_DIR / "simulation_rules"

# --- 输出路径 ---
OUTPUT_DIR = BASE_PATH / "output"
SIMULATIONS_DIR = OUTPUT_DIR / "simulations"
SCENARIOS_DIR = OUTPUT_DIR / "scenarios"
REPORTS_DIR = OUTPUT_DIR / "reports"

# --- 仿真参数配置 ---
# 时间步长 (分钟)
SIMULATION_TIME_STEP = 60  # 1小时

# 仿真总时长 (小时)
SIMULATION_DURATION = 24

# 延误阈值 (分钟)
DELAY_THRESHOLD = 15

# 容量缓冲系数 (考虑实际操作中的安全裕度)
CAPACITY_BUFFER_RATIO = 1.0  # 暂时设为1.0以便验证延误逻辑

# --- 机场容量配置 ---
# 默认机场容量 (架次/小时)
DEFAULT_AIRPORT_CAPACITY = {
    'ZGGG': {'departure': 60, 'arrival': 60},  # 广州白云
    'ZBAA': {'departure': 80, 'arrival': 80},  # 北京首都
    'ZSPD': {'departure': 70, 'arrival': 70},  # 上海浦东
    'ZGSZ': {'departure': 45, 'arrival': 45},  # 深圳宝安
}

# 恶劣天气下的容量折减系数
WEATHER_CAPACITY_REDUCTION = {
    'thunderstorm': 0.3,  # 雷暴：容量减少70%
    'heavy_rain': 0.6,    # 大雨：容量减少40%
    'fog': 0.4,           # 大雾：容量减少60%
    'strong_wind': 0.7,   # 强风：容量减少30%
    'normal': 1.0         # 正常天气：无减少
}

# --- 场景配置 ---
SIMULATION_SCENARIOS = {
    'normal': {
        'name': '正常运行场景',
        'weather_condition': 'normal',
        'capacity_reduction': 1.0,
        'description': '正常天气条件下的航班运行'
    },
    'thunderstorm': {
        'name': '雷暴场景',
        'weather_condition': 'thunderstorm',
        'capacity_reduction': 0.3,
        'description': '雷暴天气导致的大面积延误'
    },
    'fog': {
        'name': '大雾场景',
        'weather_condition': 'fog',
        'capacity_reduction': 0.4,
        'description': '大雾天气影响能见度'
    },
    'runway_closure': {
        'name': '跑道关闭场景',
        'weather_condition': 'normal',
        'capacity_reduction': 0.5,
        'description': '跑道维修或故障导致容量减半'
    },
    'atc_restriction': {
        'name': '流控场景',
        'weather_condition': 'normal',
        'capacity_reduction': 0.7,
        'description': '空中交通管制限制'
    }
}

# --- 优先级配置 ---
# 航班优先级权重
FLIGHT_PRIORITY_WEIGHTS = {
    'international': 1.5,    # 国际航班
    'domestic_trunk': 1.2,   # 国内干线
    'domestic_regional': 1.0, # 国内支线
    'cargo': 0.8            # 货运航班
}

# 延误成本权重 (元/分钟)
DELAY_COST_WEIGHTS = {
    'passenger_time': 50,    # 旅客时间成本
    'fuel_cost': 30,         # 燃油成本
    'crew_cost': 20,         # 机组成本
    'slot_cost': 100         # 时刻损失成本
}

# 容量调整因子
CAPACITY_ADJUSTMENT_FACTORS = {
    'peak_hour_reduction': 0.85,    # 高峰时段容量折减
    'night_hour_reduction': 0.7,    # 夜间时段容量折减
    'weekend_adjustment': 1.1,      # 周末容量调整
    'holiday_adjustment': 1.2       # 节假日容量调整
}
