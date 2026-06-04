# -*- coding: utf-8 -*-

import pandas as pd
import os
from tqdm import tqdm
from src.utils import config


def create_global_hybrid_feature_table(trial_run=False):
    """
    主函数，结合全局数据和网络流思想，创建最终的特征表。

    Args:
        trial_run (bool): 是否为实验运行模式。如果为True，将只处理少量数据以快速验证代码。
    """
    if trial_run:
        print("====== 开始混合策略特征工程 (实验模式) ======")
    else:
        print("====== 开始混合策略特征工程 ======")

    # --- 1. 加载所需数据 ---
    try:
        # 在实验模式下只读取前1000行以加速
        nrows = 1000 if trial_run else None
        df_base = pd.read_csv(config.GLOBAL_DATA_SOURCE_PATH, nrows=nrows)
        print(f"成功加载 merge_data.csv，共 {len(df_base)} 条记录。")

        df_flights = pd.read_excel(config.FLIGHT_DETAIL_PATH)
        print(f"成功加载 5月航班运行数据（脱敏）.xlsx，共 {len(df_flights)} 条记录。")
    except FileNotFoundError as e:
        print(f"[错误] 数据文件未找到: {e}")
        return

    # --- 2. 预处理数据 ---
    print("正在预处理数据...")
    df_base['timestamp'] = pd.to_datetime(df_base['datetime'])

    time_cols = ['计划离港时间', '计划到港时间', '实际离港时间', '实际到港时间']
    for col in time_cols:
        df_flights[col] = pd.to_datetime(df_flights[col], errors='coerce')

    df_flights['departure_delay_mins'] = (df_flights['实际离港时间'] - df_flights[
        '计划离港时间']).dt.total_seconds() / 60
    df_flights['arrival_delay_mins'] = (df_flights['实际到港时间'] - df_flights['计划到港时间']).dt.total_seconds() / 60
    df_flights['is_cancelled'] = df_flights['实际离港时间'].isna() | df_flights['实际到港时间'].isna()

    # --- 3. 计算网络特征 ---
    print("正在计算网络特征...")
    network_features_list = []

    # 直接在df_base上迭代，而不是分组后迭代，以保持原始顺序
    for index, row in tqdm(df_base.iterrows(), total=len(df_base), desc="计算网络特征中"):
        t = row['timestamp']
        airport_icao = row['airport_ICAO']

        features = {'index': index}  # 使用原始索引来确保能正确合并
        start_hour, end_hour = t, t + pd.Timedelta(hours=1)

        # 上游特征
        inbound = df_flights[
            (df_flights['计划到港时间'] >= start_hour) & (df_flights['计划到港时间'] < end_hour) &
            (df_flights['计划到达站四字码'] == airport_icao)
            ]
        features['upstream_avg_dep_delay'] = inbound['departure_delay_mins'].mean()
        features['upstream_cancellation_rate'] = inbound['is_cancelled'].mean()

        # 下游特征
        outbound = df_flights[
            (df_flights['计划离港时间'] >= start_hour) & (df_flights['计划离港时间'] < end_hour) &
            (df_flights['计划起飞站四字码'] == airport_icao)
            ]
        if not outbound.empty:
            dest_airports = outbound['计划到达站四字码'].unique()
            prev_hour_arrivals = df_flights[
                (df_flights['实际到港时间'] >= start_hour - pd.Timedelta(hours=1)) &
                (df_flights['实际到港时间'] < start_hour) &
                (df_flights['实际到达站四字码'].isin(dest_airports))
                ]
            features['downstream_avg_arr_delay'] = prev_hour_arrivals['arrival_delay_mins'].mean()
        else:
            features['downstream_avg_arr_delay'] = None  # 使用None代替0，以便后续正确填充

        network_features_list.append(features)

    df_network_features = pd.DataFrame(network_features_list).set_index('index')

    # --- 4. 合并所有特征 ---
    # 使用join直接在原始索引上合并，避免索引混乱
    df_hybrid = df_base.join(df_network_features)

    # --- 5. 创建时间特征和历史特征 ---
    df_hybrid = df_hybrid.set_index('timestamp')
    df_hybrid['hour'] = df_hybrid.index.hour
    df_hybrid['day_of_week'] = df_hybrid.index.dayofweek
    df_hybrid['is_weekend'] = (df_hybrid.index.dayofweek >= 5).astype(int)

    lag_cols = ['actual_dep', 'actual_arr', 'planned_dep', 'planned_arr']
    # 确保在计算lag特征前，数据是按机场和时间排序的
    df_hybrid = df_hybrid.sort_values(by=['airport_ICAO', 'timestamp'])
    df_hybrid[[f'lag_1hr_{c}' for c in lag_cols]] = df_hybrid.groupby('airport_ICAO')[lag_cols].shift(1)

    # --- 6. 清理并保存 ---
    df_hybrid.fillna(0, inplace=True)
    df_hybrid.to_csv(config.FINAL_FEATURE_TABLE_PATH)

    print(f"\n====== 全局混合策略特征工程完毕 ======")
    print(f"最终混合特征表已保存至: {config.FINAL_FEATURE_TABLE_PATH}")
    print("特征表示例:")
    print(df_hybrid[df_hybrid['airport_ICAO'] == 'ZGGG'].head())


if __name__ == '__main__':
    # 设置为 True 进行快速实验运行，设置为 False 进行完整运行
    # create_global_hybrid_feature_table(trial_run=True)
    create_global_hybrid_feature_table(trial_run=False)
