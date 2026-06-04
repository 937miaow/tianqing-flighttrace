# -*- coding: utf-8 -*-

import pandas as pd
import numpy as np
import joblib
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional, Any
import logging
from pathlib import Path

from utils import config
from utils.time_utils import calculate_time_features
from utils.validation import DataValidator

logger = logging.getLogger(__name__)

class CapacityPredictor:
    """
    专业级机场容量预测器

    核心功能：
    1. 集成任务1的LightGBM模型进行基础容量预测
    2. 基于天气和场景进行动态容量调整
    3. 提供预测置信度和容量预警
    4. 支持多机场并行预测

    技术特点：
    - 高精度：基于历史数据训练的LightGBM模型
    - 实时性：支持实时特征计算和预测
    - 鲁棒性：多层次容错和异常处理
    - 可扩展：模块化设计，易于扩展新功能
    """

    def __init__(self):
        self.departure_model = None
        self.arrival_model = None
        self.feature_columns = None
        self.validator = DataValidator()
        self.prediction_cache = {}  # 预测结果缓存
        self.confidence_threshold = 0.7  # 置信度阈值
        self._load_models()
        self._initialize_feature_engineering()

    def _initialize_feature_engineering(self):
        """初始化特征工程组件"""
        self.weather_processor = WeatherFeatureProcessor()
        self.time_processor = TimeFeatureProcessor()
        self.flight_processor = FlightFeatureProcessor()
        logger.info("特征工程组件初始化完成")
    
    def _load_models(self):
        """加载训练好的模型"""
        try:
            # 加载离港模型
            if config.DEPARTURE_MODEL_PATH.exists():
                self.departure_model = joblib.load(config.DEPARTURE_MODEL_PATH)
                logger.info(f"成功加载离港预测模型: {config.DEPARTURE_MODEL_PATH}")
            else:
                logger.warning(f"离港模型文件不存在: {config.DEPARTURE_MODEL_PATH}")
            
            # 加载进港模型
            if config.ARRIVAL_MODEL_PATH.exists():
                self.arrival_model = joblib.load(config.ARRIVAL_MODEL_PATH)
                logger.info(f"成功加载进港预测模型: {config.ARRIVAL_MODEL_PATH}")
            else:
                logger.warning(f"进港模型文件不存在: {config.ARRIVAL_MODEL_PATH}")
            
            # 加载特征列信息
            self._load_feature_columns()
            
        except Exception as e:
            logger.error(f"加载模型失败: {e}")
            raise
    
    def _load_feature_columns(self):
        """加载特征列信息"""
        try:
            # 从任务1的特征表中获取列信息
            if config.TASK1_FEATURE_TABLE_PATH.exists():
                # 先加载少量数据获取特征列
                sample_df = pd.read_csv(config.TASK1_FEATURE_TABLE_PATH,
                                      index_col='timestamp', parse_dates=True, nrows=100)

                # 排除目标变量和其他非特征列（与训练时保持一致）
                exclude_columns = ['datetime', 'actual_dep', 'actual_arr', 'actual_traffic_count']

                self.feature_columns = [col for col in sample_df.columns
                                      if col not in exclude_columns]

                # 加载所有机场类别（需要读取完整数据）
                logger.info("正在加载所有机场类别...")
                full_df = pd.read_csv(config.TASK1_FEATURE_TABLE_PATH, usecols=['airport_ICAO'])
                self.all_airport_categories = sorted(full_df['airport_ICAO'].unique())

                logger.info(f"加载了 {len(self.feature_columns)} 个特征列")
                logger.info(f"加载了 {len(self.all_airport_categories)} 个机场类别")
            else:
                logger.warning("无法找到特征表文件，使用默认特征列")
                self._set_default_feature_columns()

        except Exception as e:
            logger.error(f"加载特征列失败: {e}")
            self._set_default_feature_columns()
    
    def _set_default_feature_columns(self):
        """设置默认特征列"""
        self.feature_columns = [
            'airport_ICAO', 'Wind_Direction_Degrees', 'Wind_Speed_Knots',
            'Visibility_Meters', 'Temperature_Celsius', 'Dewpoint_Celsius',
            'Pressure_hPa', 'rain_Phenomenon', 'sight_Phenomenon',
            'planned_dep', 'planned_arr', 'upstream_avg_dep_delay',
            'upstream_cancellation_rate', 'downstream_avg_arr_delay',
            'hour', 'day_of_week', 'is_weekend',
            'lag_1hr_actual_dep', 'lag_1hr_actual_arr',
            'lag_1hr_planned_dep', 'lag_1hr_planned_arr'
        ]

        # 设置默认机场类别（主要中国机场）
        self.all_airport_categories = [
            'ZGGG', 'ZBAA', 'ZSPD', 'ZGSZ', 'ZUCK', 'ZUUU'
        ]
    
    def predict_capacity(self,
                        weather_forecast: pd.DataFrame,
                        flight_schedule: pd.DataFrame,
                        start_time: datetime,
                        end_time: datetime,
                        scenario: str = 'normal') -> Dict[str, Any]:
        """
        预测指定时间范围内各机场的容量

        Args:
            weather_forecast: 天气预报数据
            flight_schedule: 航班计划数据
            start_time: 开始时间
            end_time: 结束时间
            scenario: 仿真场景类型

        Returns:
            容量预测结果字典，包含：
            - departure_capacity: 离港容量预测
            - arrival_capacity: 进港容量预测
            - confidence_scores: 预测置信度
            - capacity_alerts: 容量预警信息
            - weather_impact: 天气影响评估
        """
        logger.info(f"开始预测 {start_time} 到 {end_time} 的机场容量 (场景: {scenario})")

        # 准备预测特征
        feature_df = self._prepare_prediction_features(
            weather_forecast, flight_schedule, start_time, end_time
        )

        if feature_df.empty:
            logger.warning("特征数据为空，返回默认容量")
            return self._get_default_capacity_with_metadata(start_time, end_time, scenario)

        # 执行基础预测
        base_predictions = self._execute_base_predictions(feature_df)

        # 应用场景调整
        adjusted_predictions = self._apply_scenario_adjustments(
            base_predictions, weather_forecast, scenario
        )

        # 计算置信度
        confidence_scores = self._calculate_confidence_scores(
            adjusted_predictions, weather_forecast
        )

        # 生成容量预警
        capacity_alerts = self._generate_capacity_alerts(
            adjusted_predictions, flight_schedule
        )

        # 评估天气影响
        weather_impact = self._assess_weather_impact(weather_forecast)

        result = {
            'departure_capacity': adjusted_predictions['departure'],
            'arrival_capacity': adjusted_predictions['arrival'],
            'confidence_scores': confidence_scores,
            'capacity_alerts': capacity_alerts,
            'weather_impact': weather_impact,
            'scenario': scenario,
            'prediction_metadata': {
                'prediction_time': datetime.now(),
                'time_range': (start_time, end_time),
                'airports_covered': self._get_covered_airports(feature_df),
                'feature_count': len(self.feature_columns)
            }
        }

        logger.info("容量预测完成")
        return result
    
    def _prepare_prediction_features(self, 
                                   weather_forecast: pd.DataFrame,
                                   flight_schedule: pd.DataFrame,
                                   start_time: datetime,
                                   end_time: datetime) -> pd.DataFrame:
        """
        准备预测特征数据
        
        Args:
            weather_forecast: 天气预报数据
            flight_schedule: 航班计划数据
            start_time: 开始时间
            end_time: 结束时间
        
        Returns:
            特征数据框
        """
        # 生成时间网格
        time_range = pd.date_range(start=start_time, end=end_time, freq='h')
        
        # 获取涉及的机场
        airports = set()
        if '计划起飞站四字码' in flight_schedule.columns:
            airports.update(flight_schedule['计划起飞站四字码'].unique())
        if '计划到达站四字码' in flight_schedule.columns:
            airports.update(flight_schedule['计划到达站四字码'].unique())
        
        # 如果没有航班数据，使用默认机场
        if not airports:
            airports = ['ZGGG', 'ZBAA', 'ZSPD', 'ZGSZ']
        
        # 创建时间-机场网格
        feature_records = []
        
        for timestamp in time_range:
            for airport in airports:
                record = self._create_feature_record(
                    timestamp, airport, weather_forecast, flight_schedule
                )
                feature_records.append(record)
        
        feature_df = pd.DataFrame(feature_records)
        
        # 确保所有特征列都存在
        for col in self.feature_columns:
            if col not in feature_df.columns:
                feature_df[col] = 0  # 默认值

        # 确保airport_ICAO是分类类型（与训练时一致）
        if 'airport_ICAO' in feature_df.columns:
            # 使用训练时的所有机场类别，确保分类特征一致性
            feature_df.loc[:, 'airport_ICAO'] = pd.Categorical(
                feature_df['airport_ICAO'],
                categories=self.all_airport_categories
            )

        # 只保留训练时使用的特征列，并按正确顺序排列
        # 注意：保留完整的feature_df用于后续结果构建
        feature_df_clean = feature_df[self.feature_columns].copy()

        # 确保清理后的数据框中airport_ICAO也是正确的分类类型
        if 'airport_ICAO' in feature_df_clean.columns:
            feature_df_clean['airport_ICAO'] = pd.Categorical(
                feature_df_clean['airport_ICAO'],
                categories=self.all_airport_categories
            )

        return feature_df
    
    def _create_feature_record(self, 
                             timestamp: datetime,
                             airport: str,
                             weather_forecast: pd.DataFrame,
                             flight_schedule: pd.DataFrame) -> Dict[str, Any]:
        """
        创建单个时间点-机场的特征记录
        
        Args:
            timestamp: 时间戳
            airport: 机场代码
            weather_forecast: 天气预报数据
            flight_schedule: 航班计划数据
        
        Returns:
            特征记录字典
        """
        record = {
            'timestamp': timestamp,
            'airport_ICAO': airport
        }
        
        # 添加时间特征
        time_features = calculate_time_features(timestamp)
        record.update(time_features)
        
        # 添加天气特征
        weather_features = self._get_weather_features(timestamp, airport, weather_forecast)
        record.update(weather_features)
        
        # 添加航班计划特征
        flight_features = self._get_flight_features(timestamp, airport, flight_schedule)
        record.update(flight_features)
        
        # 添加历史特征（这里使用默认值，实际应用中需要从历史数据获取）
        lag_features = self._get_lag_features(timestamp, airport)
        record.update(lag_features)
        
        return record
    
    def _get_weather_features(self,
                            timestamp: datetime,
                            airport: str,
                            weather_forecast: pd.DataFrame) -> Dict[str, float]:
        """获取真实天气特征"""
        default_weather = {
            'Wind_Direction_Degrees': 180.0,
            'Wind_Speed_Knots': 10.0,
            'Wind_Gust_Knots': -1.0,
            'Visibility_Meters': 9999.0,
            'Temperature_Celsius': 25.0,
            'Dewpoint_Celsius': 20.0,
            'Pressure_hPa': 1013.0,
            'rain_Phenomenon': 0.0,
            'sight_Phenomenon': 0.0
        }

        if weather_forecast.empty:
            logger.debug(f"天气预报数据为空，使用默认天气特征 - {airport} @ {timestamp}")
            return default_weather

        # 查找匹配的天气记录
        # 兼容不同的列名格式
        airport_col = 'airport_ICAO' if 'airport_ICAO' in weather_forecast.columns else 'airport_icao'

        # 精确匹配时间和机场
        matching_weather = weather_forecast[
            (weather_forecast['timestamp'] == timestamp) &
            (weather_forecast[airport_col] == airport)
        ]

        if matching_weather.empty:
            # 尝试找最近时间的天气数据
            airport_weather = weather_forecast[weather_forecast[airport_col] == airport]
            if not airport_weather.empty:
                # 找到最接近的时间
                time_diffs = abs((airport_weather['timestamp'] - timestamp).dt.total_seconds())
                closest_idx = time_diffs.idxmin()
                matching_weather = airport_weather.loc[[closest_idx]]
                logger.debug(f"使用最近时间的天气数据 - {airport} @ {timestamp}")
            else:
                logger.debug(f"未找到机场天气数据，使用默认值 - {airport} @ {timestamp}")
                return default_weather
        
        weather_record = matching_weather.iloc[0]

        # 直接使用任务1的真实天气特征（列名已经匹配）
        weather_features = default_weather.copy()

        # 任务1的天气特征列名直接匹配
        for feature_name in default_weather.keys():
            if feature_name in weather_record and pd.notna(weather_record[feature_name]):
                weather_features[feature_name] = float(weather_record[feature_name])

        # 兼容旧的列名映射（如果存在）
        column_mapping = {
            'wind_direction': 'Wind_Direction_Degrees',
            'wind_speed': 'Wind_Speed_Knots',
            'visibility': 'Visibility_Meters',
            'temperature': 'Temperature_Celsius'
        }

        for old_col, new_col in column_mapping.items():
            if old_col in weather_record and pd.notna(weather_record[old_col]):
                weather_features[new_col] = float(weather_record[old_col])

        # 天气现象编码（兼容旧格式）
        if 'weather_condition' in weather_record:
            condition = weather_record['weather_condition']
            weather_features['rain_Phenomenon'] = 1.0 if condition == 'rain' else 0.0
            weather_features['sight_Phenomenon'] = 1.0 if condition == 'fog' else 0.0

        # 记录真实数据使用情况
        real_features_count = sum(1 for k in default_weather.keys()
                                if k in weather_record and pd.notna(weather_record[k]))
        if real_features_count > 0:
            logger.debug(f"使用真实天气数据 - {airport} @ {timestamp}: {real_features_count}/{len(default_weather)} 个特征")

        return weather_features
    
    def _get_flight_features(self, 
                           timestamp: datetime,
                           airport: str,
                           flight_schedule: pd.DataFrame) -> Dict[str, float]:
        """获取航班特征"""
        features = {
            'planned_dep': 0.0,
            'planned_arr': 0.0,
            'upstream_avg_dep_delay': 0.0,
            'upstream_cancellation_rate': 0.0,
            'downstream_avg_arr_delay': 0.0
        }
        
        if flight_schedule.empty:
            return features
        
        # 计算该小时的计划离港和进港数量
        hour_start = timestamp
        hour_end = timestamp + timedelta(hours=1)
        
        # 离港航班
        if '计划起飞站四字码' in flight_schedule.columns and '计划离港时间' in flight_schedule.columns:
            dep_flights = flight_schedule[
                (flight_schedule['计划起飞站四字码'] == airport) &
                (flight_schedule['计划离港时间'] >= hour_start) &
                (flight_schedule['计划离港时间'] < hour_end)
            ]
            features['planned_dep'] = len(dep_flights)
        
        # 进港航班
        if '计划到达站四字码' in flight_schedule.columns and '计划到港时间' in flight_schedule.columns:
            arr_flights = flight_schedule[
                (flight_schedule['计划到达站四字码'] == airport) &
                (flight_schedule['计划到港时间'] >= hour_start) &
                (flight_schedule['计划到港时间'] < hour_end)
            ]
            features['planned_arr'] = len(arr_flights)
        
        return features
    
    def _get_lag_features(self, timestamp: datetime, airport: str) -> Dict[str, float]:
        """获取滞后特征（历史特征）"""
        # 这里应该从历史数据库获取前一小时的实际数据
        # 现在使用默认值
        return {
            'lag_1hr_actual_dep': 0.0,
            'lag_1hr_actual_arr': 0.0,
            'lag_1hr_planned_dep': 0.0,
            'lag_1hr_planned_arr': 0.0
        }
    
    def _predict_departure_capacity(self, feature_df: pd.DataFrame) -> pd.DataFrame:
        """预测离港容量"""
        try:
            # 提取特征数据进行预测，确保分类特征正确处理
            feature_data = feature_df[self.feature_columns].copy()

            # 确保airport_ICAO是分类类型，并且使用训练时的所有类别
            if 'airport_ICAO' in feature_data.columns:
                feature_data['airport_ICAO'] = pd.Categorical(
                    feature_data['airport_ICAO'],
                    categories=self.all_airport_categories
                )

            # 执行预测
            predictions = self.departure_model.predict(feature_data)

            # 构建结果数据框
            result_df = pd.DataFrame({
                'timestamp': feature_df['timestamp'],
                'airport_ICAO': feature_df['airport_ICAO'],
                'predicted_capacity': np.maximum(0, predictions),  # 确保非负
                'capacity_type': 'departure'
            })

            return result_df

        except Exception as e:
            logger.error(f"离港容量预测失败: {e}")
            return self._get_default_departure_capacity(feature_df)
    
    def _predict_arrival_capacity(self, feature_df: pd.DataFrame) -> pd.DataFrame:
        """预测进港容量"""
        try:
            # 提取特征数据进行预测，确保分类特征正确处理
            feature_data = feature_df[self.feature_columns].copy()

            # 确保airport_ICAO是分类类型，并且使用训练时的所有类别
            if 'airport_ICAO' in feature_data.columns:
                feature_data['airport_ICAO'] = pd.Categorical(
                    feature_data['airport_ICAO'],
                    categories=self.all_airport_categories
                )

            # 执行预测
            predictions = self.arrival_model.predict(feature_data)

            # 构建结果数据框
            result_df = pd.DataFrame({
                'timestamp': feature_df['timestamp'],
                'airport_ICAO': feature_df['airport_ICAO'],
                'predicted_capacity': np.maximum(0, predictions),  # 确保非负
                'capacity_type': 'arrival'
            })

            return result_df

        except Exception as e:
            logger.error(f"进港容量预测失败: {e}")
            return self._get_default_arrival_capacity(feature_df)
    
    def _get_default_capacity(self, start_time: datetime, end_time: datetime) -> Dict[str, pd.DataFrame]:
        """获取默认容量"""
        time_range = pd.date_range(start=start_time, end=end_time, freq='h')
        airports = ['ZGGG', 'ZBAA', 'ZSPD', 'ZGSZ']
        
        records = []
        for timestamp in time_range:
            for airport in airports:
                default_cap = config.DEFAULT_AIRPORT_CAPACITY.get(airport, {'departure': 30, 'arrival': 30})
                
                records.append({
                    'timestamp': timestamp,
                    'airport_ICAO': airport,
                    'predicted_capacity': default_cap['departure'],
                    'capacity_type': 'departure'
                })
                
                records.append({
                    'timestamp': timestamp,
                    'airport_ICAO': airport,
                    'predicted_capacity': default_cap['arrival'],
                    'capacity_type': 'arrival'
                })
        
        df = pd.DataFrame(records)
        
        return {
            'departure': df[df['capacity_type'] == 'departure'].copy(),
            'arrival': df[df['capacity_type'] == 'arrival'].copy()
        }
    
    def _get_default_departure_capacity(self, feature_df: pd.DataFrame) -> pd.DataFrame:
        """获取默认离港容量"""
        result_df = feature_df[['timestamp', 'airport_ICAO']].copy()
        result_df['predicted_capacity'] = result_df['airport_ICAO'].map(
            lambda x: config.DEFAULT_AIRPORT_CAPACITY.get(x, {'departure': 30})['departure']
        )
        result_df['capacity_type'] = 'departure'
        return result_df
    
    def _get_default_arrival_capacity(self, feature_df: pd.DataFrame) -> pd.DataFrame:
        """获取默认进港容量"""
        result_df = feature_df[['timestamp', 'airport_ICAO']].copy()
        result_df['predicted_capacity'] = result_df['airport_ICAO'].map(
            lambda x: config.DEFAULT_AIRPORT_CAPACITY.get(x, {'arrival': 30})['arrival']
        )
        result_df['capacity_type'] = 'arrival'
        return result_df

    def _execute_base_predictions(self, feature_df: pd.DataFrame) -> Dict[str, pd.DataFrame]:
        """执行基础容量预测"""
        predictions = {}

        if self.departure_model is not None:
            predictions['departure'] = self._predict_departure_capacity(feature_df)
        else:
            logger.warning("离港模型未加载，使用默认容量")
            predictions['departure'] = self._get_default_departure_capacity(feature_df)

        if self.arrival_model is not None:
            predictions['arrival'] = self._predict_arrival_capacity(feature_df)
        else:
            logger.warning("进港模型未加载，使用默认容量")
            predictions['arrival'] = self._get_default_arrival_capacity(feature_df)

        return predictions

    def _apply_scenario_adjustments(self, base_predictions: Dict[str, pd.DataFrame],
                                  weather_forecast: pd.DataFrame,
                                  scenario: str) -> Dict[str, pd.DataFrame]:
        """应用场景调整"""
        adjusted_predictions = {}

        # 获取场景配置
        scenario_config = config.SIMULATION_SCENARIOS.get(scenario, {})
        capacity_reduction = scenario_config.get('capacity_reduction', 1.0)

        for capacity_type, df in base_predictions.items():
            adjusted_df = df.copy()

            # 应用场景容量折减
            adjusted_df['predicted_capacity'] *= capacity_reduction

            # 应用天气影响
            if not weather_forecast.empty:
                adjusted_df = self._apply_weather_adjustments(adjusted_df, weather_forecast)

            # 应用时间段调整
            adjusted_df = self._apply_time_adjustments(adjusted_df)

            # 确保容量非负
            adjusted_df['predicted_capacity'] = np.maximum(
                adjusted_df['predicted_capacity'], 0
            )

            adjusted_predictions[capacity_type] = adjusted_df

        return adjusted_predictions

    def _apply_weather_adjustments(self, capacity_df: pd.DataFrame,
                                 weather_forecast: pd.DataFrame) -> pd.DataFrame:
        """应用天气影响调整"""
        adjusted_df = capacity_df.copy()

        for idx, row in adjusted_df.iterrows():
            timestamp = row['timestamp']
            airport = row['airport_ICAO']

            # 获取对应的天气数据
            weather_features = self.weather_processor.process_weather_features(
                weather_forecast, timestamp, airport
            )

            # 计算天气影响评分
            weather_impact = self.weather_processor.calculate_weather_impact_score(
                weather_features
            )

            # 应用天气影响（影响评分越高，容量折减越大）
            weather_reduction = 1.0 - (weather_impact * 0.5)  # 最大减少50%
            adjusted_df.loc[idx, 'predicted_capacity'] *= weather_reduction
            adjusted_df.loc[idx, 'weather_impact_score'] = weather_impact

        return adjusted_df

    def _apply_time_adjustments(self, capacity_df: pd.DataFrame) -> pd.DataFrame:
        """应用时间段调整"""
        adjusted_df = capacity_df.copy()

        for idx, row in adjusted_df.iterrows():
            timestamp = row['timestamp']

            # 获取时间特征
            time_features = self.time_processor.process_time_features(timestamp)

            # 应用时间段调整
            time_adjustment = 1.0

            if time_features['is_peak_hour']:
                time_adjustment *= config.CAPACITY_ADJUSTMENT_FACTORS.get('peak_hour_reduction', 0.85)

            if time_features['is_night_hour']:
                time_adjustment *= config.CAPACITY_ADJUSTMENT_FACTORS.get('night_hour_reduction', 0.7)

            if time_features['is_weekend']:
                time_adjustment *= config.CAPACITY_ADJUSTMENT_FACTORS.get('weekend_adjustment', 1.1)

            adjusted_df.loc[idx, 'predicted_capacity'] *= time_adjustment
            adjusted_df.loc[idx, 'time_adjustment_factor'] = time_adjustment

        return adjusted_df

    def _calculate_confidence_scores(self, predictions: Dict[str, pd.DataFrame],
                                   weather_forecast: pd.DataFrame) -> pd.DataFrame:
        """计算预测置信度"""
        confidence_records = []

        for capacity_type, df in predictions.items():
            for _, row in df.iterrows():
                timestamp = row['timestamp']
                airport = row['airport_ICAO']

                # 基础置信度（基于模型性能）
                base_confidence = 0.85 if self.departure_model is not None else 0.6

                # 天气不确定性影响
                weather_uncertainty = self._calculate_weather_uncertainty(
                    weather_forecast, timestamp, airport
                )

                # 时间距离影响（预测时间越远，置信度越低）
                time_distance_hours = (timestamp - datetime.now()).total_seconds() / 3600
                time_penalty = max(0, min(0.3, time_distance_hours * 0.01))

                # 综合置信度
                confidence_score = base_confidence - weather_uncertainty - time_penalty
                confidence_score = max(0.1, min(1.0, confidence_score))

                confidence_records.append({
                    'timestamp': timestamp,
                    'airport_ICAO': airport,
                    'capacity_type': capacity_type,
                    'confidence_score': confidence_score,
                    'base_confidence': base_confidence,
                    'weather_uncertainty': weather_uncertainty,
                    'time_penalty': time_penalty
                })

        return pd.DataFrame(confidence_records)

    def _calculate_weather_uncertainty(self, weather_forecast: pd.DataFrame,
                                     timestamp: datetime, airport: str) -> float:
        """计算天气不确定性"""
        # 查找天气数据
        # 兼容不同的列名格式
        airport_col = 'airport_ICAO' if 'airport_ICAO' in weather_forecast.columns else 'airport_icao'
        matching_weather = weather_forecast[
            (weather_forecast['timestamp'] == timestamp) &
            (weather_forecast[airport_col] == airport)
        ]

        if matching_weather.empty:
            return 0.2  # 缺少天气数据时的默认不确定性

        weather_record = matching_weather.iloc[0]

        # 基于天气条件计算不确定性
        uncertainty = 0.0

        condition = weather_record.get('weather_condition', 'normal')
        if condition in ['thunderstorm', 'fog']:
            uncertainty += 0.3
        elif condition in ['heavy_rain', 'strong_wind']:
            uncertainty += 0.2
        elif condition == 'rain':
            uncertainty += 0.1

        # 基于降水概率
        precip_prob = weather_record.get('precipitation_probability', 0)
        if precip_prob > 0.7:
            uncertainty += 0.2
        elif precip_prob > 0.4:
            uncertainty += 0.1

        return min(uncertainty, 0.5)  # 最大不确定性50%

    def _generate_capacity_alerts(self, predictions: Dict[str, pd.DataFrame],
                                flight_schedule: pd.DataFrame) -> List[Dict[str, Any]]:
        """生成容量预警"""
        alerts = []

        for capacity_type, df in predictions.items():
            for _, row in df.iterrows():
                timestamp = row['timestamp']
                airport = row['airport_ICAO']
                predicted_capacity = row['predicted_capacity']

                # 计算该时段的航班需求
                demand = self._calculate_flight_demand(
                    flight_schedule, timestamp, airport, capacity_type
                )

                # 检查容量超限
                if demand > predicted_capacity:
                    overflow = demand - predicted_capacity
                    utilization_rate = demand / predicted_capacity if predicted_capacity > 0 else float('inf')

                    severity = self._calculate_alert_severity(utilization_rate, overflow)

                    alert = {
                        'timestamp': timestamp,
                        'airport_ICAO': airport,
                        'capacity_type': capacity_type,
                        'predicted_capacity': predicted_capacity,
                        'demand': demand,
                        'overflow': overflow,
                        'utilization_rate': utilization_rate,
                        'severity': severity,
                        'alert_type': 'capacity_overflow',
                        'message': f"{airport} {capacity_type} 容量超限: 需求{demand:.0f} > 容量{predicted_capacity:.0f}"
                    }
                    alerts.append(alert)

                # 检查低置信度预警
                confidence_score = self._get_confidence_for_prediction(
                    timestamp, airport, capacity_type
                )

                if confidence_score < self.confidence_threshold:
                    alert = {
                        'timestamp': timestamp,
                        'airport_ICAO': airport,
                        'capacity_type': capacity_type,
                        'confidence_score': confidence_score,
                        'severity': 'medium',
                        'alert_type': 'low_confidence',
                        'message': f"{airport} {capacity_type} 预测置信度较低: {confidence_score:.2f}"
                    }
                    alerts.append(alert)

        return alerts

    def _calculate_flight_demand(self, flight_schedule: pd.DataFrame,
                               timestamp: datetime, airport: str,
                               capacity_type: str) -> int:
        """计算航班需求"""
        if flight_schedule.empty:
            return 0

        hour_start = timestamp
        hour_end = timestamp + timedelta(hours=1)

        if capacity_type == 'departure':
            if '计划起飞站四字码' in flight_schedule.columns and '计划离港时间' in flight_schedule.columns:
                flights = flight_schedule[
                    (flight_schedule['计划起飞站四字码'] == airport) &
                    (flight_schedule['计划离港时间'] >= hour_start) &
                    (flight_schedule['计划离港时间'] < hour_end)
                ]
                return len(flights)
        else:  # arrival
            if '计划到达站四字码' in flight_schedule.columns and '计划到港时间' in flight_schedule.columns:
                flights = flight_schedule[
                    (flight_schedule['计划到达站四字码'] == airport) &
                    (flight_schedule['计划到港时间'] >= hour_start) &
                    (flight_schedule['计划到港时间'] < hour_end)
                ]
                return len(flights)

        return 0

    def _calculate_alert_severity(self, utilization_rate: float, overflow: float) -> str:
        """计算预警严重程度"""
        if utilization_rate >= 1.5 or overflow >= 20:
            return 'high'
        elif utilization_rate >= 1.2 or overflow >= 10:
            return 'medium'
        else:
            return 'low'

    def _get_confidence_for_prediction(self, timestamp: datetime,
                                     airport: str, capacity_type: str) -> float:
        """获取特定预测的置信度"""
        # 这里应该从置信度计算结果中查找
        # 简化实现，返回默认值
        return 0.8

    def _assess_weather_impact(self, weather_forecast: pd.DataFrame) -> Dict[str, Any]:
        """评估天气影响"""
        if weather_forecast.empty:
            return {'overall_impact': 'low', 'details': {}}

        impact_summary = {
            'overall_impact': 'low',
            'affected_airports': [],
            'high_impact_periods': [],
            'weather_conditions': {},
            'recommendations': []
        }

        # 分析各机场的天气影响
        # 兼容不同的列名格式
        airport_col = 'airport_ICAO' if 'airport_ICAO' in weather_forecast.columns else 'airport_icao'
        for airport in weather_forecast[airport_col].unique():
            airport_weather = weather_forecast[
                weather_forecast[airport_col] == airport
            ]

            # 计算该机场的平均天气影响
            total_impact = 0
            severe_periods = 0

            for _, weather_record in airport_weather.iterrows():
                weather_features = self.weather_processor.process_weather_features(
                    weather_forecast, weather_record['timestamp'], airport
                )
                impact_score = self.weather_processor.calculate_weather_impact_score(
                    weather_features
                )

                total_impact += impact_score

                if impact_score > 0.6:  # 高影响阈值
                    severe_periods += 1
                    impact_summary['high_impact_periods'].append({
                        'timestamp': weather_record['timestamp'],
                        'airport': airport,
                        'impact_score': impact_score,
                        'condition': weather_record.get('weather_condition', 'unknown')
                    })

            avg_impact = total_impact / len(airport_weather) if len(airport_weather) > 0 else 0

            if avg_impact > 0.4:
                impact_summary['affected_airports'].append({
                    'airport': airport,
                    'avg_impact': avg_impact,
                    'severe_periods': severe_periods
                })

        # 确定总体影响等级
        if impact_summary['affected_airports']:
            max_impact = max(ap['avg_impact'] for ap in impact_summary['affected_airports'])
            if max_impact > 0.6:
                impact_summary['overall_impact'] = 'high'
            elif max_impact > 0.3:
                impact_summary['overall_impact'] = 'medium'

        # 生成建议
        if impact_summary['overall_impact'] == 'high':
            impact_summary['recommendations'].append("建议启动恶劣天气应急预案")
            impact_summary['recommendations'].append("考虑预防性航班调整")
        elif impact_summary['overall_impact'] == 'medium':
            impact_summary['recommendations'].append("密切关注天气变化")
            impact_summary['recommendations'].append("准备应急调度方案")

        return impact_summary

    def _get_covered_airports(self, feature_df: pd.DataFrame) -> List[str]:
        """获取覆盖的机场列表"""
        if 'airport_ICAO' in feature_df.columns:
            return feature_df['airport_ICAO'].unique().tolist()
        return []

    def _get_default_capacity_with_metadata(self, start_time: datetime,
                                          end_time: datetime,
                                          scenario: str) -> Dict[str, Any]:
        """获取带元数据的默认容量"""
        default_capacity = self._get_default_capacity(start_time, end_time)

        return {
            'departure_capacity': default_capacity['departure'],
            'arrival_capacity': default_capacity['arrival'],
            'confidence_scores': pd.DataFrame(),
            'capacity_alerts': [],
            'weather_impact': {'overall_impact': 'unknown', 'details': {}},
            'scenario': scenario,
            'prediction_metadata': {
                'prediction_time': datetime.now(),
                'time_range': (start_time, end_time),
                'airports_covered': [],
                'feature_count': 0,
                'note': 'Using default capacity due to missing data'
            }
        }


# ==================== 特征处理器类 ====================

class WeatherFeatureProcessor:
    """天气特征处理器"""

    def __init__(self):
        self.weather_impact_weights = {
            'thunderstorm': {'visibility': 0.3, 'wind': 0.4, 'precipitation': 0.8},
            'fog': {'visibility': 0.9, 'wind': 0.1, 'precipitation': 0.2},
            'heavy_rain': {'visibility': 0.6, 'wind': 0.3, 'precipitation': 0.7},
            'strong_wind': {'visibility': 0.2, 'wind': 0.9, 'precipitation': 0.1}
        }

    def process_weather_features(self, weather_data: pd.DataFrame,
                               timestamp: datetime, airport: str) -> Dict[str, float]:
        """处理天气特征"""
        # 查找匹配的天气记录
        # 兼容不同的列名格式
        airport_col = 'airport_ICAO' if 'airport_ICAO' in weather_data.columns else 'airport_icao'
        matching_weather = weather_data[
            (weather_data['timestamp'] == timestamp) &
            (weather_data[airport_col] == airport)
        ]

        if matching_weather.empty:
            return self._get_default_weather_features()

        weather_record = matching_weather.iloc[0]

        # 基础天气特征
        features = {
            'Wind_Direction_Degrees': weather_record.get('wind_direction', 180.0),
            'Wind_Speed_Knots': weather_record.get('wind_speed', 10.0),
            'Wind_Gust_Knots': -1.0,  # 默认无阵风
            'Visibility_Meters': weather_record.get('visibility', 9999.0),
            'Temperature_Celsius': weather_record.get('temperature', 25.0),
            'Dewpoint_Celsius': weather_record.get('temperature', 25.0) - 5.0,  # 估算露点
            'Pressure_hPa': 1013.0,  # 标准大气压
            'rain_Phenomenon': 0.0,
            'sight_Phenomenon': 0.0
        }

        # 天气现象编码
        condition = weather_record.get('weather_condition', 'normal')
        if condition == 'rain':
            features['rain_Phenomenon'] = 1.0
        elif condition == 'fog':
            features['sight_Phenomenon'] = 1.0
        elif condition == 'thunderstorm':
            features['rain_Phenomenon'] = 1.0
            features['sight_Phenomenon'] = 0.5  # 雷暴通常伴随能见度下降

        return features

    def _get_default_weather_features(self) -> Dict[str, float]:
        """获取默认天气特征"""
        return {
            'Wind_Direction_Degrees': 180.0,
            'Wind_Speed_Knots': 10.0,
            'Wind_Gust_Knots': -1.0,
            'Visibility_Meters': 9999.0,
            'Temperature_Celsius': 25.0,
            'Dewpoint_Celsius': 20.0,
            'Pressure_hPa': 1013.0,
            'rain_Phenomenon': 0.0,
            'sight_Phenomenon': 0.0
        }

    def calculate_weather_impact_score(self, weather_features: Dict[str, float]) -> float:
        """计算天气影响评分 (0-1, 1表示最大影响)"""
        impact_score = 0.0

        # 风速影响
        wind_speed = weather_features.get('Wind_Speed_Knots', 0)
        if wind_speed > 25:  # 强风
            impact_score += 0.3
        elif wind_speed > 15:  # 中等风速
            impact_score += 0.1

        # 能见度影响
        visibility = weather_features.get('Visibility_Meters', 9999)
        if visibility < 1000:  # 低能见度
            impact_score += 0.4
        elif visibility < 3000:  # 中等能见度
            impact_score += 0.2

        # 降水影响
        if weather_features.get('rain_Phenomenon', 0) > 0:
            impact_score += 0.2

        # 能见度现象影响
        if weather_features.get('sight_Phenomenon', 0) > 0:
            impact_score += 0.3

        return min(impact_score, 1.0)


class TimeFeatureProcessor:
    """时间特征处理器"""

    def __init__(self):
        self.peak_hours = [7, 8, 9, 17, 18, 19, 20, 21]  # 高峰时段
        self.night_hours = [0, 1, 2, 3, 4, 5, 23]  # 夜间时段

    def process_time_features(self, timestamp: datetime) -> Dict[str, Any]:
        """处理时间特征"""
        features = calculate_time_features(timestamp)

        # 添加业务相关的时间特征
        features.update({
            'is_peak_hour': timestamp.hour in self.peak_hours,
            'is_night_hour': timestamp.hour in self.night_hours,
            'is_business_day': timestamp.weekday() < 5,
            'hour_category': self._categorize_hour(timestamp.hour)
        })

        return features

    def _categorize_hour(self, hour: int) -> str:
        """小时分类"""
        if hour in [6, 7, 8, 9]:
            return 'morning_peak'
        elif hour in [10, 11, 12, 13, 14, 15, 16]:
            return 'daytime'
        elif hour in [17, 18, 19, 20, 21]:
            return 'evening_peak'
        else:
            return 'night'


class FlightFeatureProcessor:
    """航班特征处理器"""

    def __init__(self):
        self.aircraft_capacity = {
            'A320': 180, 'A321': 220, 'A330': 300, 'A350': 350,
            'B737': 180, 'B738': 180, 'B777': 350, 'B787': 300
        }

    def process_flight_features(self, timestamp: datetime, airport: str,
                              flight_schedule: pd.DataFrame) -> Dict[str, float]:
        """处理航班特征"""
        hour_start = timestamp
        hour_end = timestamp + timedelta(hours=1)

        features = {
            'planned_dep': 0.0,
            'planned_arr': 0.0,
            'upstream_avg_dep_delay': 0.0,
            'upstream_cancellation_rate': 0.0,
            'downstream_avg_arr_delay': 0.0
        }

        if flight_schedule.empty:
            return features

        # 计算该小时的计划离港和进港数量
        if '计划起飞站四字码' in flight_schedule.columns and '计划离港时间' in flight_schedule.columns:
            dep_flights = flight_schedule[
                (flight_schedule['计划起飞站四字码'] == airport) &
                (flight_schedule['计划离港时间'] >= hour_start) &
                (flight_schedule['计划离港时间'] < hour_end)
            ]
            features['planned_dep'] = len(dep_flights)

        if '计划到达站四字码' in flight_schedule.columns and '计划到港时间' in flight_schedule.columns:
            arr_flights = flight_schedule[
                (flight_schedule['计划到达站四字码'] == airport) &
                (flight_schedule['计划到港时间'] >= hour_start) &
                (flight_schedule['计划到港时间'] < hour_end)
            ]
            features['planned_arr'] = len(arr_flights)

        # 计算网络特征（简化版本）
        features.update(self._calculate_network_features(airport, flight_schedule, timestamp))

        return features

    def _calculate_network_features(self, airport: str, flight_schedule: pd.DataFrame,
                                  timestamp: datetime) -> Dict[str, float]:
        """计算网络特征"""
        # 这里实现简化的网络特征计算
        # 实际应用中需要更复杂的网络分析
        return {
            'upstream_avg_dep_delay': 0.0,
            'upstream_cancellation_rate': 0.0,
            'downstream_avg_arr_delay': 0.0
        }
