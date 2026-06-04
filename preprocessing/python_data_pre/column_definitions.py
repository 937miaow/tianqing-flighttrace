# python_data_pre/column_definitions.py

"""
此文件用于集中定义所有报文类型（METAR, SPECI, TAF）的列名、中英文标题和详细描述。
这有助于在不同处理模块中保持列名的一致性，并自动生成列说明文件。
"""

# METAR/SPECI 报文的列信息
LIVE_BROADCAST_COLUMNS_INFO = {
    'Report_ID': {'english_header': 'Report_ID', 'chinese_title': '报文唯一标识', 'description': '该报文的唯一标识符。'},
    'Raw_Report_Content': {'english_header': 'Raw_Report_Content', 'chinese_title': '原始报文内容', 'description': '气象报文的原始文本。'},
    'Report_Type': {'english_header': 'Report_Type', 'chinese_title': '报文类型', 'description': 'METAR 或 SPECI。'},
    'Airport_ICAO_Code': {'english_header': 'Airport_ICAO_Code', 'chinese_title': '机场ICAO代码', 'description': '发布报文的机场的国际民航组织四字地名代码。'},
    'Observation_Time_UTC': {'english_header': 'Observation_Time_UTC', 'chinese_title': '观测时间 (UTC)', 'description': '报文的观测时间，UTC格式。'},
    'Report_Modifier': {'english_header': 'Report_Modifier', 'chinese_title': '报文修正符', 'description': '报文的特殊修正信息（如 AUTO, COR）。'},
    'Wind_Direction_Degrees': {'english_header': 'Wind_Direction_Degrees', 'chinese_title': '风向 (度)', 'description': '风向，以真北为0度，顺时针方向，以度为单位。'},
    'Wind_Speed_KT': {'english_header': 'Wind_Speed_KT', 'chinese_title': '风速 (节)', 'description': '风速，以节为单位。'},
    'Wind_Gust_KT': {'english_header': 'Wind_Gust_KT', 'chinese_title': '阵风速 (节)', 'description': '最大阵风速，以节为单位。'},
    'Wind_Variation_From_Degrees': {'english_header': 'Wind_Variation_From_Degrees', 'chinese_title': '风向变化起始 (度)', 'description': '风向变化范围的起始角度。'},
    'Wind_Variation_To_Degrees': {'english_header': 'Wind_Variation_To_Degrees', 'chinese_title': '风向变化结束 (度)', 'description': '风向变化范围的结束角度。'},
    'Visibility_Meters': {'english_header': 'Visibility_Meters', 'chinese_title': '能见度 (米)', 'description': '能见度，以米为单位。'},
    'Runway_Visual_Range_Meters': {'english_header': 'Runway_Visual_Range_Meters', 'chinese_title': '跑道视程 (米)', 'description': '跑道视程，以米为单位。'},
    'Present_Weather': {'english_header': 'Present_Weather', 'chinese_title': '当前天气', 'description': '当前天气现象，如 RA (雨), SN (雪)。'},
    'Cloud_Cover_1': {'english_header': 'Cloud_Cover_1', 'chinese_title': '云量 1', 'description': '第一层云量。'},
    'Cloud_Base_Height_1_FT': {'english_header': 'Cloud_Base_Height_1_FT', 'chinese_title': '云底高 1 (英尺)', 'description': '第一层云的云底高度，以英尺为单位。'},
    'Cloud_Type_1': {'english_header': 'Cloud_Type_1', 'chinese_title': '云类型 1', 'description': '第一层云的类型。'},
    'Cloud_Cover_2': {'english_header': 'Cloud_Cover_2', 'chinese_title': '云量 2', 'description': '第二层云量。'},
    'Cloud_Base_Height_2_FT': {'english_header': 'Cloud_Base_Height_2_FT', 'chinese_title': '云底高 2 (英尺)', 'description': '第二层云的云底高度，以英尺为单位。'},
    'Cloud_Type_2': {'english_header': 'Cloud_Type_2', 'chinese_title': '云类型 2', 'description': '第二层云的类型。'},
    'Cloud_Cover_3': {'english_header': 'Cloud_Cover_3', 'chinese_title': '云量 3', 'description': '第三层云量。'},
    'Cloud_Base_Height_3_FT': {'english_header': 'Cloud_Base_Height_3_FT', 'chinese_title': '云底高 3 (英尺)', 'description': '第三层云的云底高度，以英尺为单位。'},
    'Cloud_Type_3': {'english_header': 'Cloud_Type_3', 'chinese_title': '云类型 3', 'description': '第三层云的类型。'},
    'Vertical_Visibility_FT': {'english_header': 'Vertical_Visibility_FT', 'chinese_title': '垂直能见度 (英尺)', 'description': '垂直能见度，以英尺为单位。'},
    'Temperature_C': {'english_header': 'Temperature_C', 'chinese_title': '温度 (摄氏度)', 'description': '温度，以摄氏度为单位。'},
    'Dew_Point_C': {'english_header': 'Dew_Point_C', 'chinese_title': '露点 (摄氏度)', 'description': '露点，以摄氏度为单位。'},
    'Altimeter_InHg': {'english_header': 'Altimeter_InHg', 'chinese_title': 'QNH (英寸汞柱)', 'description': '海平面气压，以英寸汞柱为单位。'},
    'Altimeter_hPa': {'english_header': 'Altimeter_hPa', 'chinese_title': 'QNH (百帕)', 'description': '海平面气压，以百帕为单位。'},
    'Remark': {'english_header': 'Remark', 'chinese_title': '备注', 'description': '报文中的备注部分。'},
    'Trend_Forecast': {'english_header': 'Trend_Forecast', 'chinese_title': '趋势预报', 'description': '报文中的趋势预报部分，如 BECMG, TEMPO。'},
}

OTHER_COLUMNS_INFO = {
    'Report_ID': {'english_header': 'Report_ID', 'chinese_title': '报文唯一标识', 'description': '该报文的唯一标识符。'},
    'Raw_Report_Content': {'english_header': 'Raw_Report_Content', 'chinese_title': '原始报文内容', 'description': '气象报文的原始文本。'},
    'Report_Type': {'english_header': 'Report_Type', 'chinese_title': '报文类型', 'description': '其他类型的报文，例如 TAF。'},
}

# TAF 报文的列信息
TAF_COLUMNS_INFO = {
    'Report_ID': {'english_header': 'Report_ID', 'chinese_title': '报文唯一标识', 'description': '该报文的唯一标识符。'},
    'Raw_Report_Content': {'english_header': 'Raw_Report_Content', 'chinese_title': '原始报文内容', 'description': '气象报文的原始文本。'},
    'Report_Type_Modifier': {'english_header': 'Report_Type_Modifier', 'chinese_title': '报文类型修正符', 'description': '如 AMD, COR, CNL 等。'},
    'Airport_ICAO_Code': {'english_header': 'Airport_ICAO_Code', 'chinese_title': '机场ICAO代码', 'description': '发布报文的机场的国际民航组织四字地名代码。'},
    'Issue_Time_UTC': {'english_header': 'Issue_Time_UTC', 'chinese_title': '发布时间 (UTC)', 'description': '报文的发布时间，UTC格式。'},
    'Validity_Period_UTC': {'english_header': 'Validity_Period_UTC', 'chinese_title': '有效期 (UTC)', 'description': '报文的有效期范围，UTC格式。'},
    'Base_Wind': {'english_header': 'Base_Wind', 'chinese_title': '基本预报-风', 'description': '基本预报部分的风向风速信息。'},
    'Base_Visibility': {'english_header': 'Base_Visibility', 'chinese_title': '基本预报-能见度', 'description': '基本预报部分的能见度信息。'},
    'Base_Weather': {'english_header': 'Base_Weather', 'chinese_title': '基本预报-天气', 'description': '基本预报部分的天气现象。'},
    'Base_Cloud': {'english_header': 'Base_Cloud', 'chinese_title': '基本预报-云量', 'description': '基本预报部分的云量和云高。'},
    'Change_Group_1_Type': {'english_header': 'Change_Group_1_Type', 'chinese_title': '变化组 1 类型', 'description': '第一个变化组的类型，如 TEMPO, BECMG, PROB。'},
    'Change_Group_1_Probability': {'english_header': 'Change_Group_1_Probability', 'chinese_title': '变化组 1 概率', 'description': '第一个变化组的概率。'},
    'Change_Group_1_Time': {'english_header': 'Change_Group_1_Time', 'chinese_title': '变化组 1 时间', 'description': '第一个变化组的生效时间。'},
    'Change_Group_1_Wind': {'english_header': 'Change_Group_1_Wind', 'chinese_title': '变化组 1-风', 'description': '第一个变化组的风向风速信息。'},
    'Change_Group_1_Visibility': {'english_header': 'Change_Group_1_Visibility', 'chinese_title': '变化组 1-能见度', 'description': '第一个变化组的能见度信息。'},
    'Change_Group_1_Weather': {'english_header': 'Change_Group_1_Weather', 'chinese_title': '变化组 1-天气', 'description': '第一个变化组的天气现象。'},
    'Change_Group_1_Cloud': {'english_header': 'Change_Group_1_Cloud', 'chinese_title': '变化组 1-云量', 'description': '第一个变化组的云量和云高。'},
    'Change_Group_2_Type': {'english_header': 'Change_Group_2_Type', 'chinese_title': '变化组 2 类型', 'description': '第二个变化组的类型。'},
    'Change_Group_2_Probability': {'english_header': 'Change_Group_2_Probability', 'chinese_title': '变化组 2 概率', 'description': '第二个变化组的概率。'},
    'Change_Group_2_Time': {'english_header': 'Change_Group_2_Time', 'chinese_title': '变化组 2 时间', 'description': '第二个变化组的生效时间。'},
    'Change_Group_2_Wind': {'english_header': 'Change_Group_2_Wind', 'chinese_title': '变化组 2-风', 'description': '第二个变化组的风向风速信息。'},
    'Change_Group_2_Visibility': {'english_header': 'Change_Group_2_Visibility', 'chinese_title': '变化组 2-能见度', 'description': '第二个变化组的能见度信息。'},
    'Change_Group_2_Weather': {'english_header': 'Change_Group_2_Weather', 'chinese_title': '变化组 2-天气', 'description': '第二个变化组的天气现象。'},
    'Change_Group_2_Cloud': {'english_header': 'Change_Group_2_Cloud', 'chinese_title': '变化组 2-云量', 'description': '第二个变化组的云量和云高。'},
    'Change_Group_3_Type': {'english_header': 'Change_Group_3_Type', 'chinese_title': '变化组 3 类型', 'description': '第三个变化组的类型。'},
    'Change_Group_3_Probability': {'english_header': 'Change_Group_3_Probability', 'chinese_title': '变化组 3 概率', 'description': '第三个变化组的概率。'},
    'Change_Group_3_Time': {'english_header': 'Change_Group_3_Time', 'chinese_title': '变化组 3 时间', 'description': '第三个变化组的生效时间。'},
    'Change_Group_3_Wind': {'english_header': 'Change_Group_3_Wind', 'chinese_title': '变化组 3-风', 'description': '第三个变化组的风向风速信息。'},
    'Change_Group_3_Visibility': {'english_header': 'Change_Group_3_Visibility', 'chinese_title': '变化组 3-能见度', 'description': '第三个变化组的能见度信息。'},
    'Change_Group_3_Weather': {'english_header': 'Change_Group_3_Weather', 'chinese_title': '变化组 3-天气', 'description': '第三个变化组的天气现象。'},
    'Change_Group_3_Cloud': {'english_header': 'Change_Group_3_Cloud', 'chinese_title': '变化组 3-云量', 'description': '第三个变化组的云量和云高。'},
}