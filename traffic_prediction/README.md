# Traffic Prediction

机场小时级流量预测模块，目标是基于气象、计划流量、历史 lag 和网络流特征预测未来小时级进出港流量。

## Core Flow

1. `Part2/src/feature_engineering_global_hybrid.py` 生成 `feature_table_global_hybrid.csv`。
2. `Part2/src/train_lgbm_global_hybrid.py` 使用 Optuna 调参并训练 LightGBM 离港/进港双模型。
3. `Part2/src/evaluate_lgbm_global_hybrid.py` 在 ZGGG 测试集上评估偏差率并生成图表。

## Public Results

评估摘要见 `../results/traffic_prediction_evaluation.md`。完整特征表和模型权重默认不纳入 Git 版本管理。

