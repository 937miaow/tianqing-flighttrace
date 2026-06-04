# python_data_pre/taf_parser_core.py

"""
TAF 报文核心解析模块

此文件包含 TAF 报文的底层解析逻辑和天气内容分析逻辑，不涉及文件 I/O。
它负责将报文的原始文本内容解析为结构化的字段。
"""
import re
import pandas as pd

def parse_taf_section(section_str):
    """
    解析TAF报文中的风向风速、能见度、天气现象、云量云高部分，并返回组合字符串数组。
    """
    # Updated regex for wind to be more robust, including optional P (plus) for speeds
    wind_match = re.search(r'(\d{3}(P\d{2})?G?\d{0,3}(KT|MPS)|VRB\d{2}KT|00000KT)', section_str)
    
    # Updated regex for visibility to include 'SM' for statute miles, though TAFs primarily use meters/9999
    visibility_match = re.search(r'((\d{4}(SM)?)|9999|CAVOK)', section_str)
    
    # Comprehensive list of weather phenomena abbreviations based on ICAO Annex 3
    weather_pattern = r'(-|\+|VC|MI|BC|SH|PR|DZ|RA|SN|SG|IC|PL|GR|GS|UP|BR|FG|FU|VA|DU|SA|HZ|PY|PO|SQ|FC|SS|DS|TS|FZ|DR|BL)\w*'
    weather_match = re.search(weather_pattern, section_str)
    
    # Cloud pattern also improved to capture multiple cloud layers if present (though only first is taken by re.search)
    cloud_match = re.search(r'(FEW|SCT|BKN|OVC|SKC|CLR|VV)(\d{3}|///)?', section_str)

    wind = wind_match.group(0) if wind_match else 'NaN'
    visibility = visibility_match.group(0) if visibility_match else 'NaN'
    weather = weather_match.group(0) if weather_match else 'NaN'
    cloud = cloud_match.group(0) if cloud_match else 'NaN'

    # Note: For simplicity, this still extracts only the first match for each category.
    # For more complex scenarios (e.g., multiple weather phenomena like TSRA BR),
    # a more sophisticated parsing approach (e.g., iterative regex, dedicated parser library) would be needed.
    
    content_array = [wind, visibility, weather, cloud]
    return content_array

def parse_taf_report(report_text):
    """
    解析单条 TAF 报文。
    返回一个字典，包含解析后的所有字段。
    """
    report_text = report_text.strip()
    if not report_text.startswith("TAF"):
        return None # 跳过非TAF报文

    parts = report_text.split()
    if len(parts) < 5: # TAF CCCC YYGGggZ Y1Y1G1G1/Y2Y2G2G2 ...至少5部分
        return None

    parsed_data = {
        'Report_Type_Modifier': 'NaN', # For AMD, COR, CNL
        'Airport_ICAO_Code': 'NaN',
        'Issue_Time_UTC': 'NaN',
        'Validity_Period_UTC': 'NaN',
        'Base_Forecast_Content': ['NaN', 'NaN', 'NaN', 'NaN'], # Wind, Visibility, Weather, Cloud
        'Change_Group_1_Type': 'NaN',
        'Change_Group_1_Probability': 'NaN',
        'Change_Group_1_Time': 'NaN',
        'Change_Group_1_Content': ['NaN', 'NaN', 'NaN', 'NaN'],
        'Change_Group_2_Type': 'NaN',
        'Change_Group_2_Probability': 'NaN',
        'Change_Group_2_Time': 'NaN',
        'Change_Group_2_Content': ['NaN', 'NaN', 'NaN', 'NaN'],
        'Change_Group_3_Type': 'NaN',
        'Change_Group_3_Probability': 'NaN',
        'Change_Group_3_Time': 'NaN',
        'Change_Group_3_Content': ['NaN', 'NaN', 'NaN', 'NaN'],
    }

    current_index = 0

    # 1. Report Type and Modifier (TAF, AMD, COR, CNL)
    if parts[current_index] == 'TAF':
        current_index += 1
        # Check for AMD, COR, CNL
        modifiers = []
        while current_index < len(parts) and parts[current_index] in ['AMD', 'COR', 'CNL']:
            modifiers.append(parts[current_index])
            current_index += 1
        if modifiers:
            parsed_data['Report_Type_Modifier'] = ' '.join(modifiers)
        else:
            parsed_data['Report_Type_Modifier'] = 'NaN'
    else:
        return None # Should not happen if initial check passes

    if current_index >= len(parts): return None

    # 2. Airport ICAO Code
    parsed_data['Airport_ICAO_Code'] = parts[current_index]
    current_index += 1
    if current_index >= len(parts): return None

    # 3. Issue Time (YYGGggZ)
    parsed_data['Issue_Time_UTC'] = parts[current_index]
    current_index += 1
    if current_index >= len(parts): return None

    # 4. Validity Period (Y1Y1G1G1/Y2Y2G2G2)
    parsed_data['Validity_Period_UTC'] = parts[current_index]
    current_index += 1
    if current_index >= len(parts): return None

    # 5. Base Forecast - This is the tricky part, needs to parse until a change group or end
    base_forecast_tokens = []
    # Identify common tokens that mark the start of a change group or special forecast
    change_group_starters = ['TEMPO', 'BECMG', 'PROB30', 'PROB40', 'FM', 'TX', 'TN', 'RMK'] # RMK for remarks
    
    while current_index < len(parts):
        token = parts[current_index]
        if token in change_group_starters or token.startswith('PROB') or token.startswith('FM'):
            break # Reached a change group or special section
        base_forecast_tokens.append(token)
        current_index += 1
    
    base_forecast_str = ' '.join(base_forecast_tokens)
    parsed_data['Base_Forecast_Content'] = parse_taf_section(base_forecast_str)

    # 6. Change Groups (up to 3)
    change_group_count = 0
    while current_index < len(parts) and change_group_count < 3:
        token = parts[current_index]
        change_type = 'NaN'
        change_prob = 'NaN'
        change_time = 'NaN'
        change_content_tokens = []

        if token.startswith('PROB'):
            change_type = token # e.g., PROB30, PROB40
            change_prob = token[4:] # Extract 30 or 40
            current_index += 1
            if current_index < len(parts):
                change_time = parts[current_index] # e.g., YYGG/YYGG
                current_index += 1
        elif token in ['TEMPO', 'BECMG']:
            change_type = token
            current_index += 1
            if current_index < len(parts):
                change_time = parts[current_index] # e.g., YYGG/YYGG
                current_index += 1
        elif token.startswith('FM'):
            change_type = token
            change_time = token[2:] # e.g., GGggSS
            current_index += 1
        else:
            # Not a recognized change group, or temperature/remarks group, break
            # For robustness, you might want to specifically handle TX/TN/RMK if needed
            break

        # Collect content for the current change group
        while current_index < len(parts):
            content_token = parts[current_index]
            if content_token in change_group_starters or content_token.startswith('PROB') or content_token.startswith('FM'):
                break # Reached next change group or special section
            change_content_tokens.append(content_token)
            current_index += 1
        
        change_content_str = ' '.join(change_content_tokens)
        
        change_group_count += 1
        parsed_data[f'Change_Group_{change_group_count}_Type'] = change_type
        parsed_data[f'Change_Group_{change_group_count}_Probability'] = change_prob
        parsed_data[f'Change_Group_{change_group_count}_Time'] = change_time
        parsed_data[f'Change_Group_{change_group_count}_Content'] = parse_taf_section(change_content_str)
    
    return parsed_data

def analyze_and_classify_content(content_array):
    """
    此函数用于解析并分类由 TAF 报文解析器生成的天气内容组合（字符串数组）。
    传入的 content_array 格式为 [Wind, Visibility, Weather, Cloud]。
    你可以根据需要在此处添加复杂的逻辑来进一步解析这些字符串，
    例如，将风速从KT转换为MPS，将能见度从米转换为公里，
    或将天气现象和云量分解为更细粒度的分类。

    例如：
    content_array = ['27010KT', '8000', '-SHRA', 'BKN015']
    返回值可以是：
    {
        'wind_direction_deg': 270,
        'wind_speed_kt': 10,
        'visibility_m': 8000,
        'weather_phenomena': ['-SHRA'],
        'cloud_layers': [{'type': 'BKN', 'height_ft': 1500}],
        'overall_category': 'Marginal VFR' # 根据所有因素进行的综合分类
    }
    """
    wind = content_array[0]
    visibility = content_array[1]
    weather = content_array[2]
    cloud = content_array[3]

    # TODO: 在这里添加你的具体解析和分类逻辑
    # 示例：简单的打印
    # print(f"Analyzing content: Wind={wind}, Visibility={visibility}, Weather={weather}, Cloud={cloud}")

    # 返回一个字典或你希望的任何结构
    return {
        'original_wind': wind,
        'original_visibility': visibility,
        'original_weather': weather,
        'original_cloud': cloud,
        # 'parsed_wind_speed_kt': None, # 示例：待解析的字段
        # 'classified_weather_type': None, # 示例：待分类的字段
    }
