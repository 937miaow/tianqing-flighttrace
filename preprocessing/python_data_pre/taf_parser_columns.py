import pandas as pd # 导入 pandas 仅仅是为了 np.nan 的兼容性，实际这里不处理数据
import numpy as np  # 导入 numpy 仅仅是为了 np.nan 的兼容性

# 设置一个最大变化段数量，用于展平列。
# TAF报文通常不会有太多变化段，5个足以覆盖大部分情况，也可以根据需要调整。
N_MAX_CHANGES = 5 

# TAF 报文解析后输出的基础列及其说明
# 注意：不包含任何变化段的列，这些将在下面动态生成
BASE_TAF_COLUMNS_INFO = {
    'Report_ID': {'english_header': 'Report_ID', 'chinese_title': '报文唯一标识', 'description': '原始报文的唯一标识符。'},
    'Station_ICAO': {'english_header': 'Station_ICAO', 'chinese_title': '站点ICAO代码', 'description': '发布TAF预报的气象站或航班站ICAO代码。'},
    'Report_Publish_Time_UTC': {'english_header': 'Report_Publish_Time_UTC', 'chinese_title': '报文发布时间 (UTC)', 'description': 'TAF预报的发布日期和时间（YYYYMMDDHHMM）。'},
    'Forecast_Validity_Start_UTC': {'english_header': 'Forecast_Validity_Start_UTC', 'chinese_title': '预报有效开始时间 (UTC)', 'description': '预报有效时段的开始日期和时间（YYYYMMDDHH）。'},
    'Forecast_Validity_End_UTC': {'english_header': 'Forecast_Validity_End_UTC', 'chinese_title': '预报有效结束时间 (UTC)', 'description': '预报有效时段的结束日期和时间（YYYYMMDDHH）。'},
    
    # 初始预报段（Base Forecast）
    'Initial_Wind_Direction_Degrees': {'english_header': 'Initial_Wind_Direction_Degrees', 'chinese_title': '初始风向 (度)', 'description': '预报初始段的地面风向，单位为度，如 270 或 VRB。'},
    'Initial_Wind_Speed_Knots': {'english_header': 'Initial_Wind_Speed_Knots', 'chinese_title': '初始风速 (节)', 'description': '预报初始段的风速，单位为节。'},
    'Initial_Wind_Gust_Knots': {'english_header': 'Initial_Wind_Gust_Knots', 'chinese_title': '初始阵风 (节)', 'description': '预报初始段的阵风风速，单位为节。'},
    'Initial_Visibility_Meters': {'english_header': 'Initial_Visibility_Meters', 'chinese_title': '初始能见度 (米)', 'description': '预报初始段的主导能见度，单位为米。'},
    'Initial_Weather_Phenomena': {'english_header': 'Initial_Weather_Phenomena', 'chinese_title': '初始天气现象', 'description': '预报初始段的预期天气现象。'},
    'Initial_Cloud_Layer_1': {'english_header': 'Initial_Cloud_Layer_1', 'chinese_title': '初始云层1', 'description': '预报初始段的第一层云的原始描述（如 FEW033CB）。'},
    'Initial_Cloud_Layer_2': {'english_header': 'Initial_Cloud_Layer_2', 'chinese_title': '初始云层2', 'description': '预报初始段的第二层云的原始描述。'},
    'Initial_Cloud_Layer_3': {'english_header': 'Initial_Cloud_Layer_3', 'chinese_title': '初始云层3', 'description': '预报初始段的第三层云的原始描述。'},
    
    # 最高和最低温度预报 (通常在报文末尾)
    'Max_Temperature_Celsius': {'english_header': 'Max_Temperature_Celsius', 'chinese_title': '最高温度 (摄氏度)', 'description': '预报时段内的最高温度，单位为摄氏度。'},
    'Max_Temperature_Time_UTC': {'english_header': 'Max_Temperature_Time_UTC', 'chinese_title': '最高温度出现时间 (UTC)', 'description': '最高温度预计出现的日期和时间（YYYYMMDDHHMM）。'},
    'Min_Temperature_Celsius': {'english_header': 'Min_Temperature_Celsius', 'chinese_title': '最低温度 (摄氏度)', 'description': '预报时段内的最低温度，单位为摄氏度。'},
    'Min_Temperature_Time_UTC': {'english_header': 'Min_Temperature_Time_UTC', 'chinese_title': '最低温度出现时间 (UTC)', 'description': '最低温度预计出现的日期和时间（YYYYMMDDHHMM）。'},
    
    'Raw_Report_Content': {'english_header': 'Raw_Report_Content', 'chinese_title': '原始报文内容', 'description': '原始 TAF 报文的完整文本。'}
}

# 用于定义单个变化段内部的子字段及其说明
TAF_CHANGE_SEGMENT_SUB_COLUMNS_INFO = {
    'Change_Type': {'english_header': 'Change_Type', 'chinese_title': '段落类型', 'description': '变化段类型，如 FM, BECMG, TEMPO, PROB30, PROB40。'},
    'Start_Time_UTC': {'english_header': 'Start_Time_UTC', 'chinese_title': '段落开始时间 (UTC)', 'description': '变化段的开始日期和时间（YYYYMMDDHHMM）。'},
    'End_Time_UTC': {'english_header': 'End_Time_UTC', 'chinese_title': '段落结束时间 (UTC)', 'description': '变化段的结束日期和时间（YYYYMMDDHHMM），通常仅TEMPO/PROB有。'},
    'Segment_Wind_Direction_Degrees': {'english_header': 'Segment_Wind_Direction_Degrees', 'chinese_title': '该段风向 (度)', 'description': '该变化段的地面风向。'},
    'Segment_Wind_Speed_Knots': {'english_header': 'Segment_Wind_Speed_Knots', 'chinese_title': '该段风速 (节)', 'description': '该变化段的风速。'},
    'Segment_Wind_Gust_Knots': {'english_header': 'Segment_Wind_Gust_Knots', 'chinese_title': '该段阵风 (节)', 'description': '该变化段的阵风风速。'},
    'Segment_Visibility_Meters': {'english_header': 'Segment_Visibility_Meters', 'chinese_title': '该段能见度 (米)', 'description': '该变化段的主导能见度。'},
    'Segment_Weather_Phenomena': {'english_header': 'Segment_Weather_Phenomena', 'chinese_title': '该段天气现象', 'description': '该变化段的预期天气现象。'},
    'Segment_Cloud_Layer_1': {'english_header': 'Segment_Cloud_Layer_1', 'chinese_title': '该段云层1', 'description': '该变化段的第一层云的原始描述。'},
    'Segment_Cloud_Layer_2': {'english_header': 'Segment_Cloud_Layer_2', 'chinese_title': '该段云层2', 'description': '该变化段的第二层云的原始描述。'},
    'Segment_Cloud_Layer_3': {'english_header': 'Segment_Cloud_Layer_3', 'chinese_title': '该段云层3', 'description': '该变化段的第三层云的原始描述。'},
    'Special_Phenomena_Identifiers': {'english_header': 'Special_Phenomena_Identifiers', 'chinese_title': '特殊现象标识', 'description': '该段识别出的特殊天气或云类型标识，如CB, TCU, TSRA。'}
}

# 动态生成展平后的变化段的完整列信息
# 这是一个非常重要的步骤，确保 TAF_COLUMNS_INFO 包含所有预期的展平列
FLATTENED_TAF_CHANGE_COLUMNS_INFO = {}
for i in range(1, N_MAX_CHANGES + 1):
    for col_name, info in TAF_CHANGE_SEGMENT_SUB_COLUMNS_INFO.items():
        # 使用英文标题作为基础，添加前缀
        english_header_prefix = f"Change{i}_"
        chinese_title_prefix = f"变化段{i}_"
        description_prefix = f"第{i}个变化段的"
        
        new_col_name = f"Change{i}_{col_name}" # 例如 Change1_Change_Type
        FLATTENED_TAF_CHANGE_COLUMNS_INFO[new_col_name] = {
            'english_header': f"{english_header_prefix}{info['english_header']}",
            'chinese_title': f"{chinese_title_prefix}{info['chinese_title']}",
            'description': f"{description_prefix}{info['description']}"
        }

# 组合所有 TAF 相关的列信息到一个总字典中
TAF_COLUMNS_INFO = {}
TAF_COLUMNS_INFO.update(BASE_TAF_COLUMNS_INFO)
TAF_COLUMNS_INFO.update(FLATTENED_TAF_CHANGE_COLUMNS_INFO)