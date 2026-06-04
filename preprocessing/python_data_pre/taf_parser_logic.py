import pandas as pd
import numpy as np
import re
from datetime import datetime, timedelta
# 从新的列定义文件中导入 TAF 列信息和最大变化段数量
from taf_parser_columns import TAF_COLUMNS_INFO, TAF_CHANGE_SEGMENT_SUB_COLUMNS_INFO, N_MAX_CHANGES

def convert_empty_to_nan(value):
    """辅助函数：将空字符串转换为 NaN"""
    return np.nan if value == '' else value

def parse_taf_segment(segment_text, default_values={}):
    """
    解析TAF报文中的一个单独的预测时段（可以是初始段或变化段）。
    根据“非变化即延续”的原则，使用 default_values 作为基础。
    """
    parsed_segment = default_values.copy() # 继承上一个时段的默认值
    segment_text_upper = segment_text.strip().upper()

    # 风 (dddffGfmfmMPS) - 使用非贪婪匹配，直到遇到下一个主要字段
    wind_match = re.search(r'(VRB|\d{3})(P?\d{2,3})(G(\d{2,3}))?(MPS|KT)', segment_text_upper)
    if wind_match:
        parsed_segment['Wind_Direction_Degrees'] = wind_match.group(1)
        speed_val = int(wind_match.group(2).replace('P',''))
        unit = wind_match.group(5)
        if unit == 'MPS':
            parsed_segment['Wind_Speed_Knots'] = round(speed_val * 1.94384)
            if wind_match.group(4):
                parsed_segment['Wind_Gust_Knots'] = round(int(wind_match.group(4)) * 1.94384)
        else: # KT
            parsed_segment['Wind_Speed_Knots'] = speed_val
            if wind_match.group(4):
                parsed_segment['Wind_Gust_Knots'] = int(wind_match.group(4))
        # 移除已解析的风组，避免干扰后续解析
        segment_text_upper = segment_text_upper.replace(wind_match.group(0), '', 1).strip()
    else: # 如果没有风组，清除风相关字段（表示非延续）
        # 对于变化段，如果未提及，则延续，所以这里不设为NaN，而是保持 default_values 的值
        # 只有在 initial_segment_data 中，这些才会是 np.nan
        if 'Wind_Direction_Degrees' in parsed_segment: del parsed_segment['Wind_Direction_Degrees']
        if 'Wind_Speed_Knots' in parsed_segment: del parsed_segment['Wind_Speed_Knots']
        if 'Wind_Gust_Knots' in parsed_segment: del parsed_segment['Wind_Gust_Knots']


    # 能见度 (VVVV 或 CAVOK)
    visib_match = re.search(r'(CAVOK|\d{4}(?:SM)?|9999)\s', segment_text_upper)
    if visib_match:
        vis_str = visib_match.group(1)
        if vis_str == 'CAVOK':
            parsed_segment['Visibility_Meters'] = 9999
        elif vis_str.endswith('SM'):
            parsed_segment['Visibility_Meters'] = round(float(vis_str[:-2]) * 1609.34)
        else:
            parsed_segment['Visibility_Meters'] = int(vis_str)
        segment_text_upper = segment_text_upper.replace(visib_match.group(0), '', 1).strip()
    elif re.search(r'^\d{4}$', segment_text_upper.split(' ')[0]): # 处理能见度是第一个非风组的情况
         vis_str = segment_text_upper.split(' ')[0]
         if vis_str.isdigit() and len(vis_str) == 4:
            parsed_segment['Visibility_Meters'] = int(vis_str)
            segment_text_upper = segment_text_upper.replace(vis_str, '', 1).strip()
         else:
             if 'Visibility_Meters' in parsed_segment: del parsed_segment['Visibility_Meters'] # 保持延续
    elif 'NSW' in segment_text_upper: # NSW: No Significant Weather
        parsed_segment['Weather_Phenomena'] = 'NSW'
        segment_text_upper = segment_text_upper.replace('NSW', '', 1).strip()
    else:
        if 'Visibility_Meters' in parsed_segment: del parsed_segment['Visibility_Meters'] # 保持延续


    # 天气现象 (w′w′)
    weather_patterns = r'(?:VC)?(?:MI|PR|BC|DR|BL|SH|TS|FZ)?(?:DZ|RA|SN|SG|IC|PL|GR|GS|UP|BR|FG|FU|VA|DU|SA|HZ|PO|SQ|FC|SS|DS|VCSH|VCTS)'
    nowweather_matches = re.findall(weather_patterns, segment_text_upper)
    parsed_weather = []
    if nowweather_matches:
        for m in nowweather_matches:
            if m.strip():
                parsed_weather.append(m.strip())
        if parsed_weather:
            parsed_segment['Weather_Phenomena'] = ' '.join(sorted(list(set(parsed_weather))))
            for w in parsed_weather:
                segment_text_upper = segment_text_upper.replace(w, '', 1).strip()
    else:
        if 'Weather_Phenomena' in parsed_segment: del parsed_segment['Weather_Phenomena']

    # 云层 (NSNSNShShShS, VVhShShS, SKC, NSC)
    cloud_re_pattern = r'(FEW|SCT|BKN|OVC|VV)(\d{3})(CB|TCU)?|(?P<NoCloud>(NSC|NCD|SKC|CLR))'
    cloud_matches = re.findall(cloud_re_pattern, segment_text_upper)
    cloud_layers = []
    special_phenomena = [] 

    for i in range(1, 4):
        if f'Cloud_Layer_{i}' in parsed_segment: del parsed_segment[f'Cloud_Layer_{i}']
    if 'Special_Phenomena_Identifiers' in parsed_segment: del parsed_segment['Special_Phenomena_Identifiers']
    
    # 优先匹配无云/天空状况
    matched_no_cloud = False
    for match_tuple in cloud_matches:
        if match_tuple[3]: 
            cloud_layers.append(match_tuple[3])
            segment_text_upper = segment_text_upper.replace(match_tuple[3], '', 1).strip()
            matched_no_cloud = True
            break

    if not matched_no_cloud:
        for i, match_tuple in enumerate(cloud_matches):
            if i >= 3: break 
            
            if match_tuple[0]: 
                layer = f"{match_tuple[0]}{match_tuple[1]}" 
                if match_tuple[2]: 
                    layer += match_tuple[2]
                    special_phenomena.append(match_tuple[2]) 
                cloud_layers.append(layer)
                segment_text_upper = segment_text_upper.replace(layer, '', 1).strip()

    for i, cloud_str in enumerate(cloud_layers):
        parsed_segment[f'Cloud_Layer_{i+1}'] = cloud_str


    # 收集特殊现象标识 (基于已解析的天气现象)
    if parsed_segment.get('Weather_Phenomena'):
        if 'TSRA' in parsed_segment['Weather_Phenomena']:
            special_phenomena.append('TSRA')
        elif 'TS' in parsed_segment['Weather_Phenomena'] and 'TSRA' not in special_phenomena: 
            special_phenomena.append('TS')
    
    parsed_segment['Special_Phenomena_Identifiers'] = ','.join(sorted(list(set(special_phenomena)))) if special_phenomena else np.nan

    for key, value in parsed_segment.items():
        parsed_segment[key] = convert_empty_to_nan(value)

    return parsed_segment


def parse_taf_report(report_id, raw_report_content, report_full_date: datetime, n_max_changes=N_MAX_CHANGES):
    """
    解析完整的 TAF 报文，包括初始预报和所有变化段，并将变化段展平。
    Args:
        report_id (str): 报文ID。
        raw_report_content (str): 原始报文内容。
        report_full_date (datetime): 报文所属的完整日期信息 (年、月、日)，用于推断发布时间和有效期。
        n_max_changes (int): 最多解析的变化段数量。
    """
    report_content = str(raw_report_content).strip() if pd.notna(raw_report_content) else ""
    if not report_content.upper().startswith('TAF'):
        return None 

    content_upper = report_content.upper()
    
    parts = content_upper.split(' ', 1)
    if len(parts) < 2:
        return None 
    
    taf_body = parts[1].strip()

    # 初始化 parsed_taf 字典，包含所有预期的展平列
    parsed_taf = {col: np.nan for col in TAF_COLUMNS_INFO.keys()} # 使用完整的 TAF_COLUMNS_INFO
    parsed_taf['Report_ID'] = report_id
    parsed_taf['Raw_Report_Content'] = raw_report_content

    # 1. 站点 ICAO 代码 (CCCC)
    match_icao = re.match(r'([A-Z]{4})\s', taf_body)
    if match_icao:
        parsed_taf['Station_ICAO'] = match_icao.group(1)
        taf_body = taf_body[len(match_icao.group(0)):].strip()

    # 2. 报文发布时间 (YYGGggZ)
    match_publish_time = re.match(r'(\d{6}Z)\s', taf_body)
    if match_publish_time:
        publish_day_str = match_publish_time.group(1)[0:2]
        publish_time_hhmm = match_publish_time.group(1)[2:6]

        try:
            target_date = report_full_date.replace(day=int(publish_day_str))
            
            if (target_date.month == report_full_date.month) and (target_date.day > report_full_date.day) and (report_full_date.day < 5):
                pass
            elif target_date > report_full_date + timedelta(days=2): 
                prev_month_year = (report_full_date.year, report_full_date.month - 1)
                if prev_month_year[1] == 0:
                    prev_month_year = (prev_month_year[0] - 1, 12)
                
                try: 
                    test_date = datetime(prev_month_year[0], prev_month_year[1], int(publish_day_str))
                    if abs((test_date - report_full_date).days) < abs((target_date - report_full_date).days):
                        target_date = test_date 
                except ValueError:
                    pass

            report_publish_datetime_utc = datetime.strptime(
                f"{target_date.year}{target_date.month:02d}{publish_day_str}{publish_time_hhmm}",
                '%Y%m%d%H%M'
            )
            parsed_taf['Report_Publish_Time_UTC'] = report_publish_datetime_utc.strftime('%Y%m%d%H%M')

        except ValueError:
            parsed_taf['Report_Publish_Time_UTC'] = np.nan

        taf_body = taf_body[len(match_publish_time.group(0)):].strip()
        
    else:
        return None 

    # 3. 预报有效日期和时段 (Y1Y1G1G1G2G2)
    match_validity = re.match(r'(\d{4}/\d{4})\s', taf_body)
    if match_validity:
        validity_period_raw = match_validity.group(1)
        start_day_hour = validity_period_raw.split('/')[0] 
        end_day_hour = validity_period_raw.split('/')[1]   

        if pd.notna(parsed_taf['Report_Publish_Time_UTC']):
            try:
                publish_dt = datetime.strptime(parsed_taf['Report_Publish_Time_UTC'], '%Y%m%d%H%M')
                
                start_day = int(start_day_hour[0:2])
                start_hour = int(start_day_hour[2:4])
                
                valid_start_dt = publish_dt.replace(day=start_day, hour=start_hour, minute=0)
                
                if valid_start_dt < publish_dt.replace(hour=0, minute=0) and (publish_dt.replace(hour=0, minute=0) - valid_start_dt).days > 15:
                    month = publish_dt.month - 1
                    year = publish_dt.year
                    if month == 0:
                        month = 12
                        year -= 1
                    valid_start_dt = valid_start_dt.replace(year=year, month=month)
                elif valid_start_dt < publish_dt: 
                     valid_start_dt = valid_start_dt + timedelta(days=30) 
                     valid_start_dt = valid_start_dt.replace(day=start_day) 

                parsed_taf['Forecast_Validity_Start_UTC'] = valid_start_dt.strftime('%Y%m%d%H')

                end_day = int(end_day_hour[0:2])
                end_hour = int(end_day_hour[2:4])

                valid_end_dt = valid_start_dt.replace(day=end_day, hour=end_hour)
                if valid_end_dt < valid_start_dt:
                    valid_end_dt = valid_end_dt + timedelta(days=1)
                    if valid_end_dt < valid_start_dt:
                        valid_end_dt = valid_end_dt + timedelta(days=30) 
                        valid_end_dt = valid_end_dt.replace(day=end_day)
                
                parsed_taf['Forecast_Validity_End_UTC'] = valid_end_dt.strftime('%Y%m%d%H')

            except ValueError:
                parsed_taf['Forecast_Validity_Start_UTC'] = np.nan
                parsed_taf['Forecast_Validity_End_UTC'] = np.nan
        else:
             parsed_taf['Forecast_Validity_Start_UTC'] = np.nan
             parsed_taf['Forecast_Validity_End_UTC'] = np.nan

        taf_body = taf_body[len(match_validity.group(0)):].strip()

    # 4. 最高和最低温度预报 (TXTFTF/GFGFZ TNTFTF/GFGFZ)
    temp_matches = re.findall(r'(TX|TN)(M?\d{2})\/(\d{2}\d{2}Z)', taf_body)
    
    temp_groups_to_remove = []

    for tm_type, temp_val_str, time_str in temp_matches:
        temp_val = int(temp_val_str) if not temp_val_str.startswith('M') else -int(temp_val_str[1:])
        time_ddhhmm = time_str[:-1] 

        base_dt_for_temp = None
        if pd.notna(parsed_taf.get('Forecast_Validity_Start_UTC')):
            base_dt_for_temp = datetime.strptime(parsed_taf['Forecast_Validity_Start_UTC'] + "00", '%Y%m%d%H%M')
        elif pd.notna(parsed_taf.get('Report_Publish_Time_UTC')):
             base_dt_for_temp = datetime.strptime(parsed_taf['Report_Publish_Time_UTC'], '%Y%m%d%H%M')
        
        if base_dt_for_temp:
            try:
                temp_day = int(time_ddhhmm[0:2])
                temp_hour_minute = time_ddhhmm[2:6]

                temp_dt = base_dt_for_temp.replace(day=temp_day, hour=int(temp_hour_minute[0:2]), minute=int(temp_hour_minute[2:4]))
                if temp_dt < base_dt_for_temp:
                    temp_dt += timedelta(days=30) 
                    temp_dt = temp_dt.replace(day=temp_day) 
                
                full_temp_time_utc = temp_dt.strftime('%Y%m%d%H%M')

                if tm_type == 'TX':
                    parsed_taf['Max_Temperature_Celsius'] = temp_val
                    parsed_taf['Max_Temperature_Time_UTC'] = full_temp_time_utc
                elif tm_type == 'TN':
                    parsed_taf['Min_Temperature_Celsius'] = temp_val
                    parsed_taf['Min_Temperature_Time_UTC'] = full_temp_time_utc

            except ValueError:
                pass 
        else:
             if tm_type == 'TX':
                 parsed_taf['Max_Temperature_Celsius'] = temp_val
             elif tm_type == 'TN':
                 parsed_taf['Min_Temperature_Celsius'] = temp_val
        
        temp_groups_to_remove.append(f"{tm_type}{temp_val_str}/{time_str}")

    for tg in temp_groups_to_remove:
        taf_body = taf_body.replace(tg, '').strip()

    # 5. 分割和解析初始预报和变化段
    segments_raw = re.split(r'(FM\s+\d{6}|BECMG\s+\d{4}\/\d{4}|TEMPO\s+\d{4}\/\d{4}|PROB(?:30|40)\s+\d{4}\/\d{4})\s*', taf_body)
    
    initial_forecast_text = segments_raw[0].strip()
    
    initial_segment_data = parse_taf_segment(initial_forecast_text) 
    
    parsed_taf['Initial_Wind_Direction_Degrees'] = initial_segment_data.get('Wind_Direction_Degrees')
    parsed_taf['Initial_Wind_Speed_Knots'] = initial_segment_data.get('Wind_Speed_Knots')
    parsed_taf['Initial_Wind_Gust_Knots'] = initial_segment_data.get('Wind_Gust_Knots')
    parsed_taf['Initial_Visibility_Meters'] = initial_segment_data.get('Visibility_Meters')
    parsed_taf['Initial_Weather_Phenomena'] = initial_segment_data.get('Weather_Phenomena')
    parsed_taf['Initial_Cloud_Layer_1'] = initial_segment_data.get('Cloud_Layer_1')
    parsed_taf['Initial_Cloud_Layer_2'] = initial_segment_data.get('Cloud_Layer_2')
    parsed_taf['Initial_Cloud_Layer_3'] = initial_segment_data.get('Cloud_Layer_3')
    parsed_taf['Special_Phenomena_Identifiers'] = initial_segment_data.get('Special_Phenomena_Identifiers') 

    # 解析变化段并展平
    current_default_values = initial_segment_data.copy() 

    change_idx = 0
    for i in range(1, len(segments_raw), 2):
        if change_idx >= n_max_changes: 
            break
        if i + 1 >= len(segments_raw):
            break 

        change_indicator_raw = segments_raw[i].strip()
        change_segment_content = segments_raw[i+1].strip()

        change_data = {} 
        
        change_type_match = re.match(r'(FM|BECMG|TEMPO|PROB(?:30|40))\s+(\d{4}\/\d{4}|\d{6})', change_indicator_raw)
        if change_type_match:
            change_type = change_type_match.group(1)
            time_group = change_type_match.group(2)
            
            change_data['Change_Type'] = change_type

            base_dt_for_change = None
            if pd.notna(parsed_taf.get('Forecast_Validity_Start_UTC')):
                base_dt_for_change = datetime.strptime(parsed_taf['Forecast_Validity_Start_UTC'] + '00', '%Y%m%d%H%M')
            elif pd.notna(parsed_taf.get('Report_Publish_Time_UTC')):
                 base_dt_for_change = datetime.strptime(parsed_taf['Report_Publish_Time_UTC'], '%Y%m%d%H%M')
            
            if base_dt_for_change:
                try:
                    if '/' in time_group: 
                        start_day_hour = time_group.split('/')[0]
                        end_day_hour = time_group.split('/')[1]

                        start_dt = base_dt_for_change.replace(day=int(start_day_hour[0:2]), hour=int(start_day_hour[2:4]), minute=0)
                        if start_dt < base_dt_for_change.replace(hour=0, minute=0) and (base_dt_for_change.replace(hour=0, minute=0) - start_dt).days > 15:
                             month = base_dt_for_change.month - 1
                             year = base_dt_for_change.year
                             if month == 0:
                                 month = 12
                                 year -= 1
                             start_dt = start_dt.replace(year=year, month=month)
                        elif start_dt < base_dt_for_change:
                             start_dt += timedelta(days=30)
                             start_dt = start_dt.replace(day=int(start_day_hour[0:2]))
                        
                        change_data['Start_Time_UTC'] = start_dt.strftime('%Y%m%d%H%M')

                        end_dt = start_dt.replace(day=int(end_day_hour[0:2]), hour=int(end_day_hour[2:4]), minute=0)
                        if end_dt < start_dt:
                            end_dt += timedelta(days=1)
                            if end_dt < start_dt:
                                end_dt += timedelta(days=30)
                                end_dt = end_dt.replace(day=int(end_day_hour[0:2]))
                        
                        change_data['End_Time_UTC'] = end_dt.strftime('%Y%m%d%H%M')

                    else: 
                        fm_day_hour_minute = time_group 
                        fm_dt = base_dt_for_change.replace(day=int(fm_day_hour_minute[0:2]), hour=int(fm_day_hour_minute[2:4]), minute=int(fm_day_hour_minute[4:6]))
                        if fm_dt < base_dt_for_change.replace(hour=0, minute=0) and (base_dt_for_change.replace(hour=0, minute=0) - fm_dt).days > 15:
                             month = base_dt_for_change.month - 1
                             year = base_dt_for_change.year
                             if month == 0:
                                 month = 12
                                 year -= 1
                             fm_dt = fm_dt.replace(year=year, month=month)
                        elif fm_dt < base_dt_for_change:
                             fm_dt += timedelta(days=30)
                             fm_dt = fm_dt.replace(day=int(fm_day_hour_minute[0:2]))
                        
                        change_data['Start_Time_UTC'] = fm_dt.strftime('%Y%m%d%H%M')
                except ValueError:
                    pass 

        # 解析变化段的具体天气要素
        segment_parsed_data = parse_taf_segment(change_segment_content, 
                                                default_values={} if change_type == 'FM' else current_default_values)
        
        # 将解析结果合并到 change_data
        for key, value in segment_parsed_data.items():
            if key in ['Wind_Direction_Degrees', 'Wind_Speed_Knots', 'Wind_Gust_Knots', 
                        'Visibility_Meters', 'Weather_Phenomena', 
                        'Cloud_Layer_1', 'Cloud_Layer_2', 'Cloud_Layer_3', 'Special_Phenomena_Identifiers']:
                # 针对变化段，字段名需要映射
                mapped_key = f"Segment_{key}" if not key.startswith('Special') else key 
                change_data[mapped_key] = value

        # 更新 current_default_values 以实现延续性原则
        if change_type == 'FM': 
            current_default_values = segment_parsed_data.copy()
        else: 
            for key, value in segment_parsed_data.items():
                if key in ['Wind_Direction_Degrees', 'Wind_Speed_Knots', 'Wind_Gust_Knots', 
                            'Visibility_Meters', 'Weather_Phenomena', 
                            'Cloud_Layer_1', 'Cloud_Layer_2', 'Cloud_Layer_3', 'Special_Phenomena_Identifiers']:
                    current_default_values[key] = value
        
        # 将当前变化段的数据添加到 parsed_taf 中，并使用 ChangeX_ 前缀
        for col_name, value in change_data.items():
            # 确保只填充 TAF_CHANGE_SEGMENT_SUB_COLUMNS_INFO 中定义的子列
            if col_name in TAF_CHANGE_SEGMENT_SUB_COLUMNS_INFO:
                parsed_taf[f"Change{change_idx+1}_{col_name}"] = value
        
        change_idx += 1


    for key, value in parsed_taf.items():
        parsed_taf[key] = convert_empty_to_nan(value)

    return parsed_taf