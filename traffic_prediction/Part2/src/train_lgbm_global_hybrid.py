# -*- coding: utf-8 -*-

import pandas as pd
import lightgbm as lgb
import joblib
import optuna
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error
import os
from src.utils import config


def objective(trial, X_train, y_train, X_val, y_val, categorical_feature):
    """
    Optuna的目标函数，用于寻找最佳超参数。
    它在训练集的一个子集上训练，并在验证集上评估，以指导搜索。
    """
    params = {
        'objective': 'regression_l1',
        'metric': 'mae',
        'n_estimators': 1000,  # 设置一个较大的值，由早停控制
        'verbosity': -1,
        'n_jobs': -1,
        'seed': 42,
        'boosting_type': 'gbdt',
        # --- Optuna 调优的参数 ---
        'learning_rate': trial.suggest_float('learning_rate', 1e-3, 0.2, log=True),
        'num_leaves': trial.suggest_int('num_leaves', 20, 300),
        'max_depth': trial.suggest_int('max_depth', 4, 16),
        'subsample': trial.suggest_float('subsample', 0.6, 1.0),
        'colsample_bytree': trial.suggest_float('colsample_bytree', 0.6, 1.0),
        'min_child_samples': trial.suggest_int('min_child_samples', 5, 100),
    }

    model = lgb.LGBMRegressor(**params)
    model.fit(X_train, y_train,
              eval_set=[(X_val, y_val)],
              eval_metric='mae',
              categorical_feature=categorical_feature,
              callbacks=[lgb.early_stopping(50, verbose=False)])

    preds = model.predict(X_val)
    mae = mean_absolute_error(y_val, preds)
    return mae


def train_lgbm_global_hybrid_models():
    """
    主函数，使用Optuna调优并独立训练离港和进港的LightGBM模型。
    """
    print("====== 开始训练全局混合策略LightGBM模型 (使用Optuna调优) ======")

    try:
        df = pd.read_csv(config.FINAL_FEATURE_TABLE_PATH, index_col='timestamp', parse_dates=True)
        df['airport_ICAO'] = df['airport_ICAO'].astype('category')
    except FileNotFoundError:
        print(f"[错误] 特征文件未找到: {config.FINAL_FEATURE_TABLE_PATH}")
        return

    X = df.drop(columns=['datetime', 'actual_dep', 'actual_arr', 'actual_traffic_count'])
    y_dep = df['actual_dep']
    y_arr = df['actual_arr']

    # 划分主训练集和最终测试集
    split_date = '2025-05-26'
    X_train_main = X[X.index < split_date]
    X_test = X[X.index >= split_date]  # 用于最终评估

    y_dep_train_main = y_dep[y_dep.index < split_date]
    y_arr_train_main = y_arr[y_arr.index < split_date]

    # 从主训练集中分出用于Optuna的训练集和验证集
    X_train_opt, X_val_opt, y_dep_train_opt, y_dep_val_opt = train_test_split(
        X_train_main, y_dep_train_main, test_size=0.2, shuffle=False
    )
    _, _, y_arr_train_opt, y_arr_val_opt = train_test_split(
        X_train_main, y_arr_train_main, test_size=0.2, shuffle=False
    )

    categorical_feature = ['airport_ICAO']

    # --- 训练离港模型 ---
    print("\n--- 正在使用 Optuna 调优全局离港预测模型 ---")
    study_dep = optuna.create_study(direction='minimize')
    study_dep.optimize(
        lambda trial: objective(trial, X_train_opt, y_dep_train_opt, X_val_opt, y_dep_val_opt, categorical_feature),
        n_trials=50)

    print(f"离港模型最佳MAE (验证集): {study_dep.best_value}")
    print(f"离港模型最佳参数: {study_dep.best_params}")

    # 使用最佳参数在全部训练数据上训练最终模型
    print("--- 正在训练最终的离港模型 ---")
    final_params_dep = study_dep.best_params
    final_params_dep.update({'objective': 'regression_l1', 'metric': 'mae', 'n_estimators': 2000, 'seed': 42})

    model_dep = lgb.LGBMRegressor(**final_params_dep)
    model_dep.fit(X_train_main, y_dep_train_main,
                  eval_set=[(X_test, y_dep[y_dep.index >= split_date])],
                  categorical_feature=categorical_feature,
                  callbacks=[lgb.early_stopping(100, verbose=False)])

    # --- 训练进港模型 ---
    print("\n--- 正在使用 Optuna 调优全局进港预测模型 ---")
    study_arr = optuna.create_study(direction='minimize')
    study_arr.optimize(
        lambda trial: objective(trial, X_train_opt, y_arr_train_opt, X_val_opt, y_arr_val_opt, categorical_feature),
        n_trials=50)

    print(f"进港模型最佳MAE (验证集): {study_arr.best_value}")
    print(f"进港模型最佳参数: {study_arr.best_params}")

    print("--- 正在训练最终的进港模型 ---")
    final_params_arr = study_arr.best_params
    final_params_arr.update({'objective': 'regression_l1', 'metric': 'mae', 'n_estimators': 2000, 'seed': 42})

    model_arr = lgb.LGBMRegressor(**final_params_arr)
    model_arr.fit(X_train_main, y_arr_train_main,
                  eval_set=[(X_test, y_arr[y_arr.index >= split_date])],
                  categorical_feature=categorical_feature,
                  callbacks=[lgb.early_stopping(100, verbose=False)])

    # --- 保存模型 ---
    models_dir = config.BASE_PATH / "models"
    os.makedirs(models_dir, exist_ok=True)

    joblib.dump(model_dep, models_dir / "lgbm_departure_global_hybrid.pkl")
    print(f"\n全局离港模型已保存至: {models_dir / 'lgbm_departure_global_hybrid.pkl'}")

    joblib.dump(model_arr, models_dir / "lgbm_arrival_global_hybrid.pkl")
    print(f"全局进港模型已保存至: {models_dir / 'lgbm_arrival_global_hybrid.pkl'}")

    print("\n====== 模型训练流程结束 ======")


if __name__ == '__main__':
    train_lgbm_global_hybrid_models()
