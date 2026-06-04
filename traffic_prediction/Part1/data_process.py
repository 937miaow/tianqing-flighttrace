import os
import pandas as pd
from datetime import datetime, timedelta

from cut_radar import CenterCropper

# === 参数 ===
radar_input_folder = 'ZGGG_radar_4'
radar_output_folder = 'ZGGG_radar_cut'
scale = 0.3  # 图片裁剪规模
LIVE_CSV_PATH = 'weather_report_ICAO/ZGGG/live_broadcast_data.csv'
RADAR_FOLDER = 'ZGGG_radar_cut'
save_data_process_csv = 'data_process/dependent_data.csv'
OUTPUT_HOURS = list(range(7, 24))  # 繁忙时段
YEAR = 2025
MONTH = 5

get_Feature_folder = 'data_process/5月航班运行数据（脱敏）.xlsx'


# === 天气现象 ===
# 描述符（Descriptors）常见的（部分）
descriptors = ['MI', 'BC', 'PR', 'DR', 'BL', 'SH', 'TS','FZ']  # DZ这里算降水更合适，但部分有作描述符

# 降水现象
precipitation_codes = ['DZ', 'RA', 'SN', 'SG', 'IC', 'PE', 'GR', 'GS']

# 能见度相关
sight_codes = ['BR', 'FG', 'FU', 'VA', 'DU', 'SA', 'HZ']

descriptor_strength = {
    '': 1,   # 默认无描述
    'MI': 2, # 阵性
    'BC': 2, # 吹起的
    'PR': 3, # 雷暴
    'DR': 3,
    'BL': 4,
    'SH': 4,
    'TS': 5,
    'FZ': 5,
}


# === 加载并预处理 METAR 报文 ===
def parse_datetime(row):
    report_id = str(row['Report_ID'])
    if pd.isna(report_id) or len(report_id) < 12:
        return None
    try:
        year = int(report_id[0:4])
        month = int(report_id[4:6])
        day = int(report_id[6:8])
        hour = int(report_id[8:10])
        minute = int(report_id[10:12])
        dt = datetime(year, month, day, hour, minute)
        return dt
    except Exception as e:
        return None


def load_metar_by_hour():
    df = pd.read_csv(LIVE_CSV_PATH)
    df['Parsed_Datetime'] = df.apply(parse_datetime, axis=1)

    # 显式转换为 datetime 类型，避免 .dt 报错
    df['Parsed_Datetime'] = pd.to_datetime(df['Parsed_Datetime'], errors='coerce')

    df = df.dropna(subset=['Parsed_Datetime'])

    # 仅保留 ZGGG
    df = df[df['Station_ICAO'] == 'ZGGG']

    # 按小时聚合，保留最近一次报文
    df['Hour'] = df['Parsed_Datetime'].dt.floor('h')
    metar_hourly = df.sort_values('Parsed_Datetime').groupby('Hour').last().reset_index()

    return metar_hourly


# === 构建雷达图像与METAR对齐的样本结构 ===
def build_sample_table(metar_df):
    # print(len(metar_df))
    # print(metar_df.head())

    sample_rows = []

    for day in range(1, 32):
        date_str = f"{day:02d}"
        folder = os.path.join(RADAR_FOLDER, date_str)
        if not os.path.exists(folder):
            continue

        # 获取该日所有图像时间
        image_files = [f for f in os.listdir(folder) if f.endswith('.png')]
        image_time_map = {}
        for fname in image_files:
            try:
                hhmm = fname[:-4]
                dt = datetime.strptime(f"{YEAR}-{MONTH:02d}-{day:02d} {hhmm}", "%Y-%m-%d %H%M")
                image_time_map[dt] = fname
            except:
                continue

        all_image_times = sorted(image_time_map.keys())

        for hour in OUTPUT_HOURS:
            hour_dt = datetime(YEAR, MONTH, day, hour)

            # 找到 <= 整点时间的最近一张图
            candidates = [t for t in all_image_times if t <= hour_dt and t >= hour_dt - timedelta(minutes=10)]
            if not candidates:
                continue

            selected_time = max(candidates)
            selected_img = image_time_map[selected_time]
            img_path = os.path.join(RADAR_FOLDER, date_str, selected_img)

            # 找到METAR特征
            metar_row = metar_df[metar_df['Hour'] == hour_dt]
            if metar_row.empty:
                continue

            metar_row = metar_row.iloc[0]

            sample_rows.append({
                'datetime': hour_dt,
                'radar_img_path': img_path,
                'Wind_Direction_Degrees': metar_row['Wind_Direction_Degrees'],
                'Wind_Speed_Knots': metar_row['Wind_Speed_Knots'],
                'Wind_Gust_Knots': metar_row['Wind_Gust_Knots'],
                'Visibility_Meters': metar_row['Visibility_Meters'],
                'Temperature_Celsius': metar_row['Temperature_Celsius'],
                'Dewpoint_Celsius': metar_row['Dewpoint_Celsius'],
                'Pressure_hPa': metar_row['Pressure_hPa'],
                'Weather_Phenomena': metar_row['Weather_Phenomena']
            })

    return pd.DataFrame(sample_rows)


def extract_codes(text):
    if not isinstance(text, str) or text.strip() == '':
        return []
    parts = text.split()
    return parts


# 提取组合中的 (descriptor, phenomenon)
def decompose_code(code):
    # 可能的组合如 TSRA, SHRA, BLFG 等
    for desc in sorted(descriptor_strength, key=lambda x: -len(x)):  # 先匹配长的描述符
        if desc and code.startswith(desc):
            pheno = code[len(desc):]
            return desc, pheno
    return '', code  # 没有描述符


def quantify_phenomena(text):
    rain_scores = []
    sight_scores = []

    codes = extract_codes(text)

    for code in codes:
        desc, pheno = decompose_code(code)
        strength = descriptor_strength.get(desc, 1)

        if pheno in precipitation_codes:
            rain_scores.append(strength)
        elif pheno in sight_codes:
            sight_scores.append(strength)

    rain_score = round(sum(rain_scores) / len(rain_scores), 2) if rain_scores else 0
    sight_score = round(sum(sight_scores) / len(sight_scores), 2) if sight_scores else 0

    return rain_score, sight_score


def extract_hourly_flow_with_prefix(file_path, icao_code='ZGGG'):
    # 读取Excel文件
    flow_df = pd.read_excel(file_path)

    # 确保时间列是 datetime 类型
    time_cols = ['计划离港时间', '计划到港时间', '实际离港时间', '实际到港时间']
    for col in time_cols:
        flow_df[col] = pd.to_datetime(flow_df[col])

    start_date = datetime(2025, 5, 1, 7)
    end_date = datetime(2025, 5, 31, 23)
    # 生成所有日期
    date_range = pd.date_range(start=start_date.date(), end=end_date.date(), freq='D')

    # 为每一天生成7点到23点的小时
    datetimes = []
    for date in date_range:
        for hour in range(7, 24):  # 7 到 23 点
            datetimes.append(datetime(date.year, date.month, date.day, hour))

    # 创建DataFrame
    df = pd.DataFrame({
        'datetime': datetimes,
        'planned_dep': 0,
        'planned_arr': 0,
        'actual_dep': 0,
        'actual_arr': 0,
        'planned_traffic_count': 0,
        'actual_traffic_count': 0
    })

    filtered_dep = flow_df[flow_df['计划起飞站四字码'] == icao_code].copy()
    filtered_dep['hour'] = filtered_dep['计划离港时间'].dt.floor('h')
    dep_count_per_hour = filtered_dep.groupby('hour').size().reset_index(name='planned_dep')
    df = df.merge(dep_count_per_hour, how='left', left_on='datetime', right_on='hour')
    df['planned_dep'] = df['planned_dep_y'].fillna(0).astype(int)
    df.drop(columns=['planned_dep_y', 'hour'], inplace=True)

    filtered_dep = flow_df[flow_df['实际起飞站四字码'] == icao_code].copy()
    filtered_dep['hour'] = filtered_dep['实际离港时间'].dt.floor('h')
    dep_count_per_hour = filtered_dep.groupby('hour').size().reset_index(name='actual_dep')
    df = df.merge(dep_count_per_hour, how='left', left_on='datetime', right_on='hour')
    df['actual_dep'] = df['actual_dep_y'].fillna(0).astype(int)
    df.drop(columns=['actual_dep_y', 'hour'], inplace=True)

    filtered_dep = flow_df[flow_df['计划到达站四字码'] == icao_code].copy()
    filtered_dep['hour'] = filtered_dep['计划到港时间'].dt.floor('h')
    dep_count_per_hour = filtered_dep.groupby('hour').size().reset_index(name='planned_arr')
    df = df.merge(dep_count_per_hour, how='left', left_on='datetime', right_on='hour')
    df['planned_arr'] = df['planned_arr_y'].fillna(0).astype(int)
    df.drop(columns=['planned_arr_y', 'hour'], inplace=True)

    filtered_dep = flow_df[flow_df['实际到达站四字码'] == icao_code].copy()
    filtered_dep['hour'] = filtered_dep['实际到港时间'].dt.floor('h')
    dep_count_per_hour = filtered_dep.groupby('hour').size().reset_index(name='actual_arr')
    df = df.merge(dep_count_per_hour, how='left', left_on='datetime', right_on='hour')
    df['actual_arr'] = df['actual_arr_y'].fillna(0).astype(int)
    df.drop(columns=['actual_arr_y', 'hour'], inplace=True)

    df.drop(columns=['actual_arr_x', 'planned_dep_x', 'planned_arr_x', 'actual_dep_x'], inplace=True)

    df['planned_traffic_count'] = df['planned_dep'] + df['planned_arr']
    df['actual_traffic_count'] = df['actual_dep'] + df['actual_arr']

    return df


def merge_flow_to_samples(samples_df, flow_df):
    # 合并样本表与航班流量表
    merged_df = pd.merge(samples_df, flow_df, on='datetime', how='left')

    # 若某些时段无航班数据，填充为0
    merged_df[['planned_traffic_count', 'planned_dep', 'planned_arr', 'actual_traffic_count', 'actual_dep', 'actual_arr']] = (
        merged_df[['planned_traffic_count', 'planned_dep', 'planned_arr', 'actual_traffic_count', 'actual_dep', 'actual_arr']].fillna(0).astype(int))

    return merged_df


if __name__ == '__main__':
    # 首先裁剪雷达图
    # cropper = CenterCropper(radar_input_folder, radar_output_folder, scale)
    # cropper.process_all_images()

    # 合并雷达图与天气报文数据
    sample_df = build_sample_table(load_metar_by_hour())
    sample_df[['rain_Phenomenon', 'sight_Phenomenon']] = sample_df['Weather_Phenomena'].apply(
        lambda x: pd.Series(quantify_phenomena(x))
    )
    sample_df = sample_df.drop(columns=['Weather_Phenomena'])

    print("get sample data success")

    # 统计机场流量数据
    flow_df = extract_hourly_flow_with_prefix(get_Feature_folder)
    print("get flow data success")

    merge_df = merge_flow_to_samples(sample_df, flow_df)
    merge_df.to_csv(save_data_process_csv, index=False)
    print("Success saved to", save_data_process_csv)

