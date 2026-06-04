# -*- coding: utf-8 -*-

import pandas as pd
import numpy as np
import joblib
import matplotlib.pyplot as plt
import seaborn as sns
import os
from src.utils import config


def calculate_metrics(df_results):
    """分别评估离港、进港和总流量"""
    evaluation_pairs = {
        'departure_flow': ('actual_dep', 'pred_dep'),
        'arrival_flow': ('actual_arr', 'pred_arr'),
        'total_flow': ('actual_traffic_count', 'pred_total_flow')
    }
    report_lines = []

    for model_name, (target_col, pred_col) in evaluation_pairs.items():
        df_busy = df_results[(df_results.index.hour >= 7) & (df_results.index.hour <= 23)].copy()
        df_eval_subset = df_busy[df_busy[target_col] > 0].copy()

        if df_eval_subset.empty: continue

        df_eval_subset[f'deviation_rate'] = np.abs(df_eval_subset[pred_col] - df_eval_subset[target_col]) / \
                                            df_eval_subset[target_col]
        mean_deviation_rate = df_eval_subset[f'deviation_rate'].mean()
        is_pass_rate = mean_deviation_rate <= 0.10

        df_eval_subset['date'] = df_eval_subset.index.date
        df_eval_subset[f'is_over_15'] = df_eval_subset[f'deviation_rate'] > 0.15

        daily_over_limit_counts = df_eval_subset.groupby('date')[f'is_over_15'].sum()
        days_exceeding_limit = daily_over_limit_counts[daily_over_limit_counts > 2]
        is_pass_count = len(days_exceeding_limit) == 0

        report_lines.append(f"--- 评估类型: {model_name} ---")
        report_lines.append(f"平均偏差率: {mean_deviation_rate:.2%}")
        report_lines.append(f"  - 是否达标 (<= 10%): {'是' if is_pass_rate else '否'}")
        report_lines.append(f"每日高偏差时段 (偏差率>15%) 统计:")
        for date, count in daily_over_limit_counts.items():
            report_lines.append(f"  - {date}: {count} 个时段")
        if is_pass_count:
            report_lines.append("高偏差时段数考核: 通过\n")
        else:
            report_lines.append(f"高偏差时段数考核: 不通过\n")

    return "\n".join(report_lines), df_results


def evaluate_lgbm_global_hybrid_models():
    """主函数，评估全局混合策略LightGBM模型在特定机场上的表现。"""
    print(f"====== 开始评估全局混合策略LightGBM模型在 {config.TARGET_AIRPORT_ICAO} 上的表现 ======")

    try:
        df = pd.read_csv(config.FINAL_FEATURE_TABLE_PATH, index_col='timestamp', parse_dates=True)
        df['airport_ICAO'] = df['airport_ICAO'].astype('category')
    except FileNotFoundError:
        print(f"[错误] 特征文件未找到: {config.FINAL_FEATURE_TABLE_PATH}")
        return

    # --- 1. 准备测试集 ---
    split_date = '2025-05-26'
    df_test = df[df.index >= split_date]
    df_test_target = df_test[df_test['airport_ICAO'] == config.TARGET_AIRPORT_ICAO].copy()

    if df_test_target.empty:
        print(f"[错误] 在测试集中未找到目标机场 {config.TARGET_AIRPORT_ICAO} 的数据。")
        return

    X_test = df_test_target.drop(columns=['datetime', 'actual_dep', 'actual_arr', 'actual_traffic_count'])
    y_test = df_test_target[['actual_dep', 'actual_arr', 'actual_traffic_count']]

    # --- 2. 加载模型并预测 ---
    models_dir = config.BASE_PATH / "models"
    model_dep = joblib.load(models_dir / "lgbm_departure_global_hybrid.pkl")
    model_arr = joblib.load(models_dir / "lgbm_arrival_global_hybrid.pkl")

    pred_dep = model_dep.predict(X_test)
    pred_arr = model_arr.predict(X_test)

    # --- 3. 整理结果 ---
    results_df = y_test.copy()
    results_df['pred_dep'] = pred_dep
    results_df['pred_arr'] = pred_arr
    results_df['pred_total_flow'] = results_df['pred_dep'] + results_df['pred_arr']

    # --- 4. 保存并报告结果 ---
    output_dir = config.BASE_PATH / "output"
    pred_dir = output_dir / "predictions"
    os.makedirs(pred_dir, exist_ok=True)
    results_path = pred_dir / "predictions_lgbm_global_hybrid.csv"
    results_df.to_csv(results_path)
    print(f"\n详细预测对比已保存至: {results_path}")

    report_str, eval_df = calculate_metrics(results_df)

    eval_dir = output_dir / "evaluation"
    os.makedirs(eval_dir, exist_ok=True)
    report_path = eval_dir / "evaluation_report_lgbm_global_hybrid.txt"
    with open(report_path, 'w', encoding='utf-8') as f:
        f.write(f"====== 全局混合策略LightGBM模型在 {config.TARGET_AIRPORT_ICAO} 上的评估报告 ======\n\n")
        f.write(report_str)
    print(f"评估报告已保存至: {report_path}")

    # --- 5. 可视化 ---
    plt.style.use('seaborn-v0_8-whitegrid')
    plt.rcParams['font.sans-serif'] = ['SimHei']
    plt.rcParams['axes.unicode_minus'] = False

    output_fig_dir = output_dir / "figures"
    os.makedirs(output_fig_dir, exist_ok=True)

    # 图1: 总流量对比
    plt.figure(figsize=(20, 6))
    plt.plot(eval_df.index, eval_df['actual_traffic_count'], 'bo-', label='实际总流量')
    plt.plot(eval_df.index, eval_df['pred_total_flow'], 'r^--', label='预测总流量')
    plt.title(f'总流量对比 - {config.TARGET_AIRPORT_ICAO}', fontsize=16)
    plt.xlabel('时间')
    plt.ylabel('流量')
    plt.legend()
    plt.grid(True)
    total_flow_fig_path = output_fig_dir / "total_flow_prediction_vs_actual_lgbm_global_hybrid.png"
    plt.savefig(total_flow_fig_path, dpi=300, bbox_inches='tight')
    plt.close()
    print(f"总流量预测图已保存至: {total_flow_fig_path}")

    # 图2: 离港流量对比
    plt.figure(figsize=(20, 6))
    plt.plot(eval_df.index, eval_df['actual_dep'], 'go-', label='实际离港')
    plt.plot(eval_df.index, eval_df['pred_dep'], 'm^--', label='预测离港')
    plt.title(f'离港流量对比 - {config.TARGET_AIRPORT_ICAO}', fontsize=16)
    plt.xlabel('时间')
    plt.ylabel('流量')
    plt.legend()
    plt.grid(True)
    dep_flow_fig_path = output_fig_dir / "departure_flow_prediction_vs_actual_lgbm_global_hybrid.png"
    plt.savefig(dep_flow_fig_path, dpi=300, bbox_inches='tight')
    plt.close()
    print(f"离港流量预测图已保存至: {dep_flow_fig_path}")

    # 图3: 进港流量对比
    plt.figure(figsize=(20, 6))
    plt.plot(eval_df.index, eval_df['actual_arr'], 'co-', label='实际进港')
    plt.plot(eval_df.index, eval_df['pred_arr'], 'y^--', label='预测进港')
    plt.title(f'进港流量对比 - {config.TARGET_AIRPORT_ICAO}', fontsize=16)
    plt.xlabel('时间')
    plt.ylabel('流量')
    plt.legend()
    plt.grid(True)
    arr_flow_fig_path = output_fig_dir / "arrival_flow_prediction_vs_actual_lgbm_global_hybrid.png"
    plt.savefig(arr_flow_fig_path, dpi=300, bbox_inches='tight')
    plt.close()
    print(f"进港流量预测图已保存至: {arr_flow_fig_path}")

    print("\n====== 模型评估流程结束 ======")


if __name__ == '__main__':
    evaluate_lgbm_global_hybrid_models()
