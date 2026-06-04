import re
import pandas as pd
import numpy as np
from datetime import datetime
import math

# METAR/SPECI 报文解析后输出的列及其说明
# 严格按照 live_broadcast_explanation.csv 文件定义
LIVE_BROADCAST_COLUMNS_INFO = {
    'Report_ID': {'english_header': 'Report_ID', 'chinese_title': '报文唯一标识', 'description': '原始报文的唯一标识符。'},
    'Is_Corrected': {'english_header': 'Is_Corrected', 'chinese_title': '是否修正报文', 'description': '标识报文是否为修正报文（1表示是，0表示否）。'},
    'Report_Datetime_UTC': {'english_header': 'Report_Datetime_UTC', 'chinese_title': '报文时间 (UTC)', 'description': '报文中解析出的观测时间。格式为xx-xx-xx，即日期-小时-分钟。'},
    'Report_Type': {'english_header': 'Report_Type', 'chinese_title': '报文类型', 'description': 'METAR 或 SPECI。读取时读取数据前5个字符即可判断。'},
    'Station_ICAO': {'english_header': 'Station_ICAO', 'chinese_title': '站点ICAO代码', 'description': '发布报文的气象站或航班站ICAO代码，这一列可以忽略。'},
    'Wind_Direction_Degrees': {'english_header': 'Wind_Direction_Degrees', 'chinese_title': '风向 (度)', 'description': '真北方向为0，顺时针。'},
    'Wind_Speed_Knots': {'english_header': 'Wind_Speed_Knots', 'chinese_title': '风速 (节)', 'description': '风速，单位为节。'},
    'Wind_Gust_Knots': {'english_header': 'Wind_Gust_Knots', 'chinese_title': '阵风 (节)', 'description': '阵风风速，单位为节。'},
    'Visibility_Meters': {'english_header': 'Visibility_Meters', 'chinese_title': '能见度 (米)', 'description': '主导能见度，能见度（米）＝9999时，设置值为1.0；否则将该数值/10000。若没有给出数据，则标为-1'},
    'RVR_Raw': {'english_header': 'RVR_Raw', 'chinese_title': '跑道视程原始数据', 'description': '原始报文中的跑道视程RVR数据段数值。若未给出，则标为-1'},
    'Weather_Phenomena': {'english_header': 'Weather_Phenomena', 'chinese_title': '天气现象', 'description': '报文中的现在天气现象（组合）。若未给出，则标为NaN.若给出，具体字符含义参照文档。'},
    'Cloud_Layer_1': {'english_header': 'Cloud_Layer_1', 'chinese_title': '云层1', 'description': '第一层云的描述，若无，则为NaN。'},
    'Cloud_Layer_2': {'english_header': 'Cloud_Layer_2', 'chinese_title': '云层2', 'description': '第二层云的描述，若无，则为NaN。'},
    'Cloud_Layer_3': {'english_header': 'Cloud_Layer_3', 'chinese_title': '云层3', 'description': '第三层云的描述，若无，则为NaN。'},
    'Temperature_Celsius': {'english_header': 'Temperature_Celsius', 'chinese_title': '温度 (摄氏度)', 'description': '气温。'},
    'Dewpoint_Celsius': {'english_header': 'Dewpoint_Celsius', 'chinese_title': '露点 (摄氏度)', 'description': '露点温度。'},
    'Pressure_hPa': {'english_header': 'Pressure_hPa', 'chinese_title': '海平面气压 (hPa)', 'description': 'QNH海平面气压，单位为百帕。'},
    'Raw_Report_Content': {'english_header': 'Raw_Report_Content', 'chinese_title': '原始报文内容', 'description': '原始报文的完整文本。'}
}


def convert_temperature(temp_str):
    """转换温度字符串为数值"""
    if temp_str is None or not temp_str:
        return np.nan
    temp_val = int(temp_str.strip('M'))
    return -temp_val if temp_str.startswith('M') else temp_val

def convert_visibility(vis_str):
    """转换能见度字符串为数值，并遵循规则"""
    if vis_str is None or not vis_str:
        return -1
    
    if vis_str == '9999':
        return 1.0
    
    # 假设能见度总是以米为单位的四位数
    try:
        vis_meters = int(vis_str)
        if vis_meters == 9999: # 再次检查
            return 1.0
        return vis_meters / 10000.0
    except (ValueError, TypeError):
        return -1


def parse_metar_report(report_id, raw_report_content, report_full_date: datetime):
    """
    解析单个 METAR/SPECI 报文。
    返回一个包含解析结果的字典，如果无法解析则返回 None。
    """
    report_content = str(raw_report_content).strip() if pd.notna(raw_report_content) else ""
    if not report_content:
        return None

    # 初始化一个字典，将所有列值设置为默认的 NaN 或 -1
    parsed_report = {
        col: np.nan if 'Raw' not in col else -1 for col in LIVE_BROADCAST_COLUMNS_INFO.keys()
    }
    parsed_report['Report_ID'] = report_id
    parsed_report['Raw_Report_Content'] = raw_report_content

    content_upper = report_content.upper().strip()

    # 报文类型和修正标志
    is_corrected = 0
    report_type_match = re.match(r'^(METAR|SPECI)\s', content_upper)
    if not report_type_match:
        # 尝试识别没有明确标志的报文，但包含日期时间组
        # 这种识别依赖于一个相对可靠的模式: ICAO + DDHHMMZ
        icao_time_match = re.search(r'([A-Z]{4})\s+(\d{6}Z)\s', content_upper)
        if icao_time_match:
            # 这是一个没有 METAR/SPECI 前缀的有效报文
            parsed_report['Report_Type'] = 'METAR' # 默认假定为METAR
            content_upper = content_upper[content_upper.find(icao_time_match.group(0)):].strip()
        else:
            return None # 无法识别，非METAR/SPECI报文
    else:
        parsed_report['Report_Type'] = report_type_match.group(1)
        content_upper = content_upper[len(report_type_match.group(0)):].strip()

    # 检查修正报文标志
    if content_upper.startswith('COR '):
        is_corrected = 1
        content_upper = content_upper[4:].strip()
    
    parsed_report['Is_Corrected'] = is_corrected

    # 站点 ICAO 代码
    icao_match = re.match(r'([A-Z]{4})\s', content_upper)
    if icao_match:
        parsed_report['Station_ICAO'] = icao_match.group(1)
        content_upper = content_upper[len(icao_match.group(0)):].strip()

    # 报文时间
    time_match = re.match(r'(\d{6}Z)\s', content_upper)
    if time_match:
        day_str = time_match.group(1)[0:2]
        hour_str = time_match.group(1)[2:4]
        minute_str = time_match.group(1)[4:6]
        parsed_report['Report_Datetime_UTC'] = f"{day_str}-{hour_str}-{minute_str}"
        content_upper = content_upper[len(time_match.group(0)):].strip()

    # 风 (DDDFF(G)FMTT)
    wind_match = re.match(r'(VRB|P?\d{3})(\d{2,3})(G(\d{2,3}))?(KT|MPS)', content_upper)
    if wind_match:
        wind_dir = wind_match.group(1)
        if wind_dir.isdigit():
            parsed_report['Wind_Direction_Degrees'] = float(wind_dir)
        elif wind_dir == 'VRB':
             parsed_report['Wind_Direction_Degrees'] = wind_dir
        
        speed = int(wind_match.group(2).replace('P',''))
        unit = wind_match.group(5)
        if unit == 'MPS':
            parsed_report['Wind_Speed_Knots'] = round(speed * 1.94384)
            if wind_match.group(4):
                parsed_report['Wind_Gust_Knots'] = round(int(wind_match.group(4)) * 1.94384)
        else: # KT
            parsed_report['Wind_Speed_Knots'] = speed
            if wind_match.group(4):
                parsed_report['Wind_Gust_Knots'] = int(wind_match.group(4))

        content_upper = content_upper[len(wind_match.group(0)):].strip()

    # 能见度 (VVVV 或 SM)
    vis_match = re.match(r'(CAVOK|SKC|CLR|FEW|SCT|BKN|OVC|VV)', content_upper)
    if vis_match:
        # 如果是天空状况，则能见度应被认为是9999
        if vis_match.group(1) in ['CAVOK']: # CAVOK包含能见度9999
            parsed_report['Visibility_Meters'] = 1.0
            # 后面的代码会处理其他字段
        # 如果是云层，则能见度可能在前面
        pass
    else:
        vis_match_meters = re.match(r'(\d{4})', content_upper)
        if vis_match_meters:
            parsed_report['Visibility_Meters'] = convert_visibility(vis_match_meters.group(1))
            content_upper = content_upper[len(vis_match_meters.group(0)):].strip()
        
        # 否则尝试匹配分数能见度，并转换为米
        vis_match_sm = re.match(r'M?(\d?\s?\d/\d)SM', content_upper)
        if vis_match_sm:
            vis_fraction_str = vis_match_sm.group(1).strip()
            try:
                numerator, denominator = vis_fraction_str.split('/')
                vis_meters = (int(numerator) / int(denominator)) * 1609.34
                parsed_report['Visibility_Meters'] = vis_meters / 10000.0
                content_upper = content_upper[len(vis_match_sm.group(0)):].strip()
            except (ValueError, ZeroDivisionError):
                pass
        
        # 尝试匹配 CAVOK
        cavok_match = re.match(r'CAVOK', content_upper)
        if cavok_match:
            parsed_report['Visibility_Meters'] = 1.0
            content_upper = content_upper[len(cavok_match.group(0)):].strip()
    
    # RVR (跑道视程)
    rvr_match = re.match(r'R(\d{2}[R|C|L]?)\/P?(\d{4})V?P?(\d{4})?(FT)?', content_upper)
    if rvr_match:
        rvr_raw = rvr_match.group(0)
        parsed_report['RVR_Raw'] = rvr_raw
        content_upper = content_upper[len(rvr_raw):].strip()

    # 天气现象
    weather_patterns = r'(?:VC)?(?:MI|PR|BC|DR|BL|SH|TS|FZ)?(?:DZ|RA|SN|SG|IC|PL|GR|GS|UP|BR|FG|FU|VA|DU|SA|HZ|PO|SQ|FC|SS|DS|VCSH|VCTS|NSW)'
    weather_matches = re.findall(weather_patterns, content_upper)
    parsed_weather = []
    if weather_matches:
        for m in weather_matches:
            if m.strip():
                parsed_weather.append(m.strip())
        if parsed_weather:
            parsed_report['Weather_Phenomena'] = ' '.join(sorted(list(set(parsed_weather))))
            for w in parsed_weather:
                content_upper = content_upper.replace(w, '', 1).strip()
    else:
        # 如果有NSW，但上面没匹配到
        if 'NSW' in content_upper:
            parsed_report['Weather_Phenomena'] = 'NSW'
            content_upper = content_upper.replace('NSW', '', 1).strip()


    # 云层 (Nxxxx)
    cloud_re_pattern = r'(FEW|SCT|BKN|OVC|VV)(\d{3})(CB|TCU)?|(?P<NoCloud>(SKC|NCD|CLR|NSC|CAVOK))'
    cloud_matches = re.findall(cloud_re_pattern, content_upper)
    
    cloud_layers = []
    # 优先处理无云情况
    matched_no_cloud = False
    for match_tuple in cloud_matches:
        if match_tuple[3]: # 捕获组 3 是 NSC|NCD|SKC|CLR|CAVOK
            cloud_layers.append(match_tuple[3])
            content_upper = content_upper.replace(match_tuple[3], '', 1).strip()
            matched_no_cloud = True
            break
            
    if not matched_no_cloud:
        # 只保留前三层云，这是您的明确要求
        for i, match_tuple in enumerate(cloud_matches):
            if i >= 3: break
            if match_tuple[0]:
                layer = f"{match_tuple[0]}{match_tuple[1]}"
                if match_tuple[2]:
                    layer += match_tuple[2]
                cloud_layers.append(layer)
                content_upper = content_upper.replace(layer, '', 1).strip()

    for i, cloud_str in enumerate(cloud_layers):
        if i < 3: # 再次确保只保留3层
            parsed_report[f'Cloud_Layer_{i+1}'] = cloud_str

    # 温度/露点 (T/T)
    temp_match = re.search(r'(M?\d{2})\/(M?\d{2})', content_upper)
    if temp_match:
        parsed_report['Temperature_Celsius'] = convert_temperature(temp_match.group(1))
        parsed_report['Dewpoint_Celsius'] = convert_temperature(temp_match.group(2))
        content_upper = content_upper[content_upper.find(temp_match.group(0)):].strip()

    # 气压 (QPPPP 或 APHHLL)
    pressure_match_q = re.search(r'Q(\d{4})', content_upper)
    pressure_match_a = re.search(r'A(\d{4})', content_upper)
    if pressure_match_q:
        parsed_report['Pressure_hPa'] = float(pressure_match_q.group(1))
        content_upper = content_upper[content_upper.find(pressure_match_q.group(0)):].strip()
    elif pressure_match_a:
        # 转换为 hPa
        pressure_inch_hg = float(pressure_match_a.group(1)) / 100.0
        pressure_hpa = round(pressure_inch_hg * 33.8639)
        parsed_report['Pressure_hPa'] = pressure_hpa
        content_upper = content_upper[content_upper.find(pressure_match_a.group(0)):].strip()

    return parsed_report