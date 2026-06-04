#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
基准模型实现
实现各种基准对比方法，用于性能对比验证
"""

import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Any
from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
import joblib
import os
from pathlib import Path

class HistoricalAverageModel:
    """历史平均法基准模型"""
    
    def __init__(self):
        self.historical_patterns = {}
        self.name = "历史平均法"
    
    def fit(self, historical_data: pd.DataFrame):
        """训练历史平均模型"""
        print(f"训练{self.name}模型...")
        
        # 按机场、小时、星期几计算历史平均值
        for airport in historical_data['airport_icao'].unique():
            airport_data = historical_data[historical_data['airport_icao'] == airport]
            
            # 添加时间特征
            airport_data = airport_data.copy()
            airport_data['hour'] = pd.to_datetime(airport_data['timestamp']).dt.hour
            airport_data['day_of_week'] = pd.to_datetime(airport_data['timestamp']).dt.dayofweek
            
            # 计算平均值
            patterns = airport_data.groupby(['hour', 'day_of_week']).agg({
                'departure_capacity': 'mean',
                'arrival_capacity': 'mean'
            }).reset_index()
            
            self.historical_patterns[airport] = patterns
        
        print(f"✓ {self.name}模型训练完成")
    
    def predict(self, test_data: pd.DataFrame) -> Dict[str, np.ndarray]:
        """预测容量"""
        predictions = {
            'departure_capacity': [],
            'arrival_capacity': []
        }
        
        for _, row in test_data.iterrows():
            airport = row['airport_icao']
            timestamp = pd.to_datetime(row['timestamp'])
            hour = timestamp.hour
            day_of_week = timestamp.dayofweek
            
            if airport in self.historical_patterns:
                pattern = self.historical_patterns[airport]
                match = pattern[
                    (pattern['hour'] == hour) & 
                    (pattern['day_of_week'] == day_of_week)
                ]
                
                if not match.empty:
                    predictions['departure_capacity'].append(match['departure_capacity'].iloc[0])
                    predictions['arrival_capacity'].append(match['arrival_capacity'].iloc[0])
                else:
                    # 使用该机场的总体平均值
                    avg_dep = pattern['departure_capacity'].mean()
                    avg_arr = pattern['arrival_capacity'].mean()
                    predictions['departure_capacity'].append(avg_dep)
                    predictions['arrival_capacity'].append(avg_arr)
            else:
                # 使用全局平均值（基于真实数据的合理默认值）
                predictions['departure_capacity'].append(0.5)
                predictions['arrival_capacity'].append(0.5)
        
        return {
            'departure_capacity': np.array(predictions['departure_capacity']),
            'arrival_capacity': np.array(predictions['arrival_capacity'])
        }

class LinearRegressionModel:
    """线性回归基准模型"""
    
    def __init__(self):
        self.dep_model = LinearRegression()
        self.arr_model = LinearRegression()
        self.feature_columns = None
        self.name = "线性回归"
    
    def fit(self, X: pd.DataFrame, y: pd.DataFrame):
        """训练线性回归模型"""
        print(f"训练{self.name}模型...")
        
        # 选择数值特征
        numeric_features = X.select_dtypes(include=[np.number]).columns.tolist()
        self.feature_columns = numeric_features
        
        X_numeric = X[numeric_features].fillna(0)
        
        # 训练离港和进港模型
        self.dep_model.fit(X_numeric, y['departure_capacity'])
        self.arr_model.fit(X_numeric, y['arrival_capacity'])
        
        print(f"✓ {self.name}模型训练完成")
    
    def predict(self, X: pd.DataFrame) -> Dict[str, np.ndarray]:
        """预测容量"""
        X_numeric = X[self.feature_columns].fillna(0)
        
        dep_pred = self.dep_model.predict(X_numeric)
        arr_pred = self.arr_model.predict(X_numeric)
        
        # 确保预测值为正数
        dep_pred = np.maximum(dep_pred, 0)
        arr_pred = np.maximum(arr_pred, 0)
        
        return {
            'departure_capacity': dep_pred,
            'arrival_capacity': arr_pred
        }

class RandomForestModel:
    """随机森林基准模型"""
    
    def __init__(self):
        self.dep_model = RandomForestRegressor(
            n_estimators=100,
            max_depth=10,
            random_state=42,
            n_jobs=-1
        )
        self.arr_model = RandomForestRegressor(
            n_estimators=100,
            max_depth=10,
            random_state=42,
            n_jobs=-1
        )
        self.feature_columns = None
        self.name = "随机森林"
    
    def fit(self, X: pd.DataFrame, y: pd.DataFrame):
        """训练随机森林模型"""
        print(f"训练{self.name}模型...")
        
        # 选择数值特征
        numeric_features = X.select_dtypes(include=[np.number]).columns.tolist()
        self.feature_columns = numeric_features
        
        X_numeric = X[numeric_features].fillna(0)
        
        # 训练离港和进港模型
        self.dep_model.fit(X_numeric, y['departure_capacity'])
        self.arr_model.fit(X_numeric, y['arrival_capacity'])
        
        print(f"✓ {self.name}模型训练完成")
    
    def predict(self, X: pd.DataFrame) -> Dict[str, np.ndarray]:
        """预测容量"""
        X_numeric = X[self.feature_columns].fillna(0)
        
        dep_pred = self.dep_model.predict(X_numeric)
        arr_pred = self.arr_model.predict(X_numeric)
        
        # 确保预测值为正数
        dep_pred = np.maximum(dep_pred, 0)
        arr_pred = np.maximum(arr_pred, 0)
        
        return {
            'departure_capacity': dep_pred,
            'arrival_capacity': arr_pred
        }

class TraditionalSimulationModel:
    """传统仿真基准模型（简化版）"""
    
    def __init__(self):
        self.base_capacity = {}
        self.name = "传统仿真"
    
    def fit(self, historical_data: pd.DataFrame):
        """训练传统仿真模型"""
        print(f"训练{self.name}模型...")
        
        # 计算各机场的基础容量
        for airport in historical_data['airport_icao'].unique():
            airport_data = historical_data[historical_data['airport_icao'] == airport]
            self.base_capacity[airport] = {
                'departure': airport_data['departure_capacity'].mean(),
                'arrival': airport_data['arrival_capacity'].mean()
            }
        
        print(f"✓ {self.name}模型训练完成")
    
    def predict(self, test_data: pd.DataFrame) -> Dict[str, np.ndarray]:
        """预测容量（简化的传统仿真逻辑）"""
        predictions = {
            'departure_capacity': [],
            'arrival_capacity': []
        }
        
        for _, row in test_data.iterrows():
            airport = row['airport_icao']
            
            if airport in self.base_capacity:
                base_dep = self.base_capacity[airport]['departure']
                base_arr = self.base_capacity[airport]['arrival']
                
                # 简化的天气影响模拟
                weather_factor = 1.0
                if 'weather_condition' in row:
                    if row['weather_condition'] in ['thunderstorm', 'fog']:
                        weather_factor = 0.7
                    elif row['weather_condition'] in ['rain', 'snow']:
                        weather_factor = 0.85
                
                # 简化的时间影响
                hour = pd.to_datetime(row['timestamp']).hour
                time_factor = 1.0
                if 6 <= hour <= 22:  # 白天
                    time_factor = 1.0
                else:  # 夜间
                    time_factor = 0.8
                
                dep_pred = base_dep * weather_factor * time_factor
                arr_pred = base_arr * weather_factor * time_factor
                
                predictions['departure_capacity'].append(dep_pred)
                predictions['arrival_capacity'].append(arr_pred)
            else:
                predictions['departure_capacity'].append(0.5)
                predictions['arrival_capacity'].append(0.5)
        
        return {
            'departure_capacity': np.array(predictions['departure_capacity']),
            'arrival_capacity': np.array(predictions['arrival_capacity'])
        }

def calculate_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> Dict[str, float]:
    """计算评估指标"""
    mae = mean_absolute_error(y_true, y_pred)
    mse = mean_squared_error(y_true, y_pred)
    rmse = np.sqrt(mse)

    # 改进的准确率计算 - 适合小值预测
    # 方法1：基于绝对误差阈值（适合小值）
    absolute_accuracy = np.mean(np.abs(y_true - y_pred) <= 0.5) * 100  # 绝对误差<=0.5认为准确

    # 方法2：分层准确率（根据真实值大小使用不同标准）
    mask_zero = (y_true == 0)
    mask_small = (y_true > 0) & (y_true <= 5)
    mask_large = (y_true > 5)

    # 零值：预测值<=0.5认为准确
    acc_zero = np.mean(np.abs(y_pred[mask_zero]) <= 0.5) * 100 if mask_zero.sum() > 0 else 100

    # 小值：相对误差<=30%认为准确
    if mask_small.sum() > 0:
        rel_err_small = np.abs(y_true[mask_small] - y_pred[mask_small]) / (y_true[mask_small] + 1e-8)
        acc_small = np.mean(rel_err_small <= 0.30) * 100
    else:
        acc_small = 100

    # 大值：相对误差<=15%认为准确
    if mask_large.sum() > 0:
        rel_err_large = np.abs(y_true[mask_large] - y_pred[mask_large]) / (y_true[mask_large] + 1e-8)
        acc_large = np.mean(rel_err_large <= 0.15) * 100
    else:
        acc_large = 100

    # 加权平均准确率
    total_samples = len(y_true)
    weighted_accuracy = (
        acc_zero * mask_zero.sum() +
        acc_small * mask_small.sum() +
        acc_large * mask_large.sum()
    ) / total_samples

    return {
        'MAE': mae,
        'RMSE': rmse,
        'Accuracy': weighted_accuracy,
        'Absolute_Accuracy': absolute_accuracy,
        'Zero_Accuracy': acc_zero,
        'Small_Accuracy': acc_small,
        'Large_Accuracy': acc_large
    }

def save_model(model, model_name: str, output_dir: str = "models/baseline"):
    """保存模型"""
    os.makedirs(output_dir, exist_ok=True)
    model_path = os.path.join(output_dir, f"{model_name.replace(' ', '_')}.pkl")
    joblib.dump(model, model_path)
    print(f"✓ {model_name}模型已保存到: {model_path}")

def load_model(model_name: str, output_dir: str = "models/baseline"):
    """加载模型"""
    model_path = os.path.join(output_dir, f"{model_name.replace(' ', '_')}.pkl")
    if os.path.exists(model_path):
        return joblib.load(model_path)
    else:
        raise FileNotFoundError(f"模型文件不存在: {model_path}")
