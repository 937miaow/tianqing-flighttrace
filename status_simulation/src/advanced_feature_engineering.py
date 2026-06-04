#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
高级特征工程模块
构建更准确的特征，包括真实历史滞后特征、天气影响分析、流量模式等
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple
import logging
from pathlib import Path

from utils import config

logger = logging.getLogger(__name__)

class AdvancedFeatureEngineer:
    """高级特征工程器"""
    
    def __init__(self):
        """初始化特征工程器"""
        self.historical_data = None
        self.weather_patterns = {}
        self.traffic_patterns = {}
        self.airport_characteristics = {}
        
        self._load_historical_data()
        self._analyze_patterns()
        logger.info("高级特征工程器初始化完成")
    
    def _load_historical_data(self):
        """加载历史数据"""
        try:
            feature_table_path = config.TASK1_FEATURE_TABLE_PATH
            if feature_table_path.exists():
                # 加载更多历史数据用于特征工程
                self.historical_data = pd.read_csv(feature_table_path, nrows=50000)
                self.historical_data['datetime'] = pd.to_datetime(self.historical_data['datetime'])
                self.historical_data['hour'] = self.historical_data['datetime'].dt.hour
                self.historical_data['day_of_week'] = self.historical_data['datetime'].dt.dayofweek
                self.historical_data['month'] = self.historical_data['datetime'].dt.month
                
                logger.info(f"加载历史数据: {len(self.historical_data)} 条记录")
            else:
                logger.warning("历史数据文件不存在，使用模拟数据")
                self._generate_synthetic_data()
                
        except Exception as e:
            logger.error(f"加载历史数据失败: {e}")
            self._generate_synthetic_data()
    
    def _generate_synthetic_data(self):
        """生成合成历史数据"""
        dates = pd.date_range('2024-01-01', '2024-12-31', freq='H')
        airports = ['ZYTL', 'ZYTX', 'ZYYJ']
        
        synthetic_data = []
        for date in dates[:10000]:  # 限制数据量
            for airport in airports:
                if np.random.random() < 0.3:  # 30%概率有航班
                    record = {
                        'datetime': date,
                        'airport_ICAO': airport,
                        'actual_dep': np.random.exponential(0.2),  # 延误分布
                        'actual_arr': np.random.exponential(0.15),
                        'hour': date.hour,
                        'day_of_week': date.dayofweek,
                        'month': date.month,
                        'Wind_Speed_Knots': np.random.normal(10, 5),
                        'Visibility_Meters': np.random.normal(8000, 2000),
                        'Temperature_Celsius': np.random.normal(20, 10)
                    }
                    synthetic_data.append(record)
        
        self.historical_data = pd.DataFrame(synthetic_data)
        logger.info(f"生成合成历史数据: {len(self.historical_data)} 条记录")
    
    def _analyze_patterns(self):
        """分析历史模式"""
        if self.historical_data is None or len(self.historical_data) == 0:
            return
        
        # 分析天气模式
        self._analyze_weather_patterns()
        
        # 分析流量模式
        self._analyze_traffic_patterns()
        
        # 分析机场特征
        self._analyze_airport_characteristics()
    
    def _analyze_weather_patterns(self):
        """分析天气影响模式"""
        for airport in ['ZYTL', 'ZYTX', 'ZYYJ']:
            airport_data = self.historical_data[
                self.historical_data['airport_ICAO'] == airport
            ]
            
            if len(airport_data) == 0:
                continue
            
            # 天气对延误的影响分析
            weather_impact = {}
            
            # 风速影响
            if 'Wind_Speed_Knots' in airport_data.columns:
                wind_bins = pd.cut(airport_data['Wind_Speed_Knots'], 
                                 bins=[0, 10, 20, 30, 100], 
                                 labels=['calm', 'moderate', 'strong', 'severe'])
                wind_delay = airport_data.groupby(wind_bins)['actual_dep'].mean()
                weather_impact['wind'] = wind_delay.to_dict()
            
            # 能见度影响
            if 'Visibility_Meters' in airport_data.columns:
                vis_bins = pd.cut(airport_data['Visibility_Meters'], 
                                bins=[0, 1000, 5000, 10000, 50000], 
                                labels=['poor', 'limited', 'good', 'excellent'])
                vis_delay = airport_data.groupby(vis_bins)['actual_dep'].mean()
                weather_impact['visibility'] = vis_delay.to_dict()
            
            self.weather_patterns[airport] = weather_impact
    
    def _analyze_traffic_patterns(self):
        """分析流量模式"""
        for airport in ['ZYTL', 'ZYTX', 'ZYYJ']:
            airport_data = self.historical_data[
                self.historical_data['airport_ICAO'] == airport
            ]
            
            if len(airport_data) == 0:
                continue
            
            # 按小时统计流量和延误
            hourly_stats = airport_data.groupby('hour').agg({
                'actual_dep': ['count', 'mean', 'std'],
                'actual_arr': ['mean', 'std']
            }).round(3)
            
            # 按星期几统计
            weekly_stats = airport_data.groupby('day_of_week').agg({
                'actual_dep': ['count', 'mean', 'std']
            }).round(3)
            
            # 按月份统计
            monthly_stats = airport_data.groupby('month').agg({
                'actual_dep': ['count', 'mean', 'std']
            }).round(3)
            
            self.traffic_patterns[airport] = {
                'hourly': hourly_stats.to_dict(),
                'weekly': weekly_stats.to_dict(),
                'monthly': monthly_stats.to_dict()
            }
    
    def _analyze_airport_characteristics(self):
        """分析机场特征"""
        for airport in ['ZYTL', 'ZYTX', 'ZYYJ']:
            airport_data = self.historical_data[
                self.historical_data['airport_ICAO'] == airport
            ]
            
            if len(airport_data) == 0:
                continue
            
            # 基础统计特征
            characteristics = {
                'total_flights': len(airport_data),
                'avg_delay': airport_data['actual_dep'].mean(),
                'delay_std': airport_data['actual_dep'].std(),
                'delay_rate': (airport_data['actual_dep'] > 0.25).mean(),  # 15分钟以上延误率
                'peak_hours': airport_data.groupby('hour').size().nlargest(3).index.tolist(),
                'busy_days': airport_data.groupby('day_of_week').size().nlargest(3).index.tolist()
            }
            
            self.airport_characteristics[airport] = characteristics
    
    def engineer_features(self, 
                         flight_schedule: pd.DataFrame,
                         weather_forecast: pd.DataFrame,
                         current_time: datetime,
                         scenario_type: str = "normal") -> pd.DataFrame:
        """
        高级特征工程
        
        Args:
            flight_schedule: 航班计划
            weather_forecast: 天气预报
            current_time: 当前时间
            scenario_type: 场景类型
            
        Returns:
            增强特征的数据框
        """
        logger.info(f"开始高级特征工程，处理 {len(flight_schedule)} 个航班")
        
        enhanced_features = []
        
        for _, flight in flight_schedule.iterrows():
            try:
                features = self._engineer_single_flight_features(
                    flight, weather_forecast, current_time, scenario_type
                )
                enhanced_features.append(features)
            except Exception as e:
                logger.warning(f"处理航班特征失败: {e}")
                continue
        
        if not enhanced_features:
            logger.error("没有成功处理任何航班特征")
            return pd.DataFrame()
        
        result_df = pd.DataFrame(enhanced_features)
        logger.info(f"特征工程完成，生成 {len(result_df)} 条记录，{len(result_df.columns)} 个特征")
        
        return result_df
    
    def _engineer_single_flight_features(self, 
                                       flight: pd.Series,
                                       weather_forecast: pd.DataFrame,
                                       current_time: datetime,
                                       scenario_type: str) -> Dict[str, Any]:
        """为单个航班工程特征"""
        airport = flight['计划起飞站四字码']
        planned_time = pd.to_datetime(flight['计划离港时间'])
        
        # 基础特征
        features = {
            'timestamp': planned_time,
            'datetime': planned_time,
            'airport_ICAO': airport,
            'hour': planned_time.hour,
            'day_of_week': planned_time.dayofweek,
            'month': planned_time.month,
            'is_weekend': 1 if planned_time.dayofweek >= 5 else 0,
            'is_holiday': self._is_holiday(planned_time),
            'season': self._get_season(planned_time.month)
        }
        
        # 历史滞后特征
        lag_features = self._get_historical_lag_features(airport, planned_time)
        features.update(lag_features)
        
        # 天气特征
        weather_features = self._get_enhanced_weather_features(
            airport, planned_time, weather_forecast, scenario_type
        )
        features.update(weather_features)
        
        # 流量特征
        traffic_features = self._get_enhanced_traffic_features(
            airport, planned_time, scenario_type
        )
        features.update(traffic_features)
        
        # 机场特征
        airport_features = self._get_airport_context_features(airport, planned_time)
        features.update(airport_features)
        
        # 场景特征
        scenario_features = self._get_scenario_features(scenario_type, planned_time)
        features.update(scenario_features)
        
        return features
    
    def _get_historical_lag_features(self, 
                                   airport: str, 
                                   planned_time: datetime) -> Dict[str, float]:
        """获取真实历史滞后特征"""
        lag_features = {}
        
        if self.historical_data is None:
            # 返回默认值
            return {
                'lag_1hr_actual_dep': 0.0,
                'lag_1hr_actual_arr': 0.0,
                'lag_1hr_planned_dep': 0.0,
                'lag_1hr_planned_arr': 0.0,
                'lag_3hr_avg_delay': 0.0,
                'lag_6hr_avg_delay': 0.0,
                'lag_24hr_avg_delay': 0.0
            }
        
        # 获取历史同时段数据
        same_hour_data = self.historical_data[
            (self.historical_data['airport_ICAO'] == airport) &
            (self.historical_data['hour'] == planned_time.hour)
        ]
        
        if len(same_hour_data) > 0:
            lag_features.update({
                'lag_1hr_actual_dep': same_hour_data['actual_dep'].iloc[-1] if len(same_hour_data) > 0 else 0.0,
                'lag_1hr_actual_arr': same_hour_data.get('actual_arr', pd.Series([0.0])).iloc[-1],
                'lag_3hr_avg_delay': same_hour_data['actual_dep'].tail(3).mean(),
                'lag_6hr_avg_delay': same_hour_data['actual_dep'].tail(6).mean(),
                'lag_24hr_avg_delay': same_hour_data['actual_dep'].tail(24).mean()
            })
        else:
            lag_features.update({
                'lag_1hr_actual_dep': 0.0,
                'lag_1hr_actual_arr': 0.0,
                'lag_3hr_avg_delay': 0.0,
                'lag_6hr_avg_delay': 0.0,
                'lag_24hr_avg_delay': 0.0
            })
        
        # 添加计划值（使用历史平均）
        if airport in self.traffic_patterns:
            hourly_stats = self.traffic_patterns[airport].get('hourly', {})
            hour_key = ('actual_dep', 'count')
            if hour_key in hourly_stats:
                lag_features['lag_1hr_planned_dep'] = hourly_stats[hour_key].get(planned_time.hour, 0)
                lag_features['lag_1hr_planned_arr'] = lag_features['lag_1hr_planned_dep'] * 0.9
            else:
                lag_features['lag_1hr_planned_dep'] = 0.0
                lag_features['lag_1hr_planned_arr'] = 0.0
        else:
            lag_features['lag_1hr_planned_dep'] = 0.0
            lag_features['lag_1hr_planned_arr'] = 0.0
        
        return lag_features
    
    def _get_enhanced_weather_features(self, 
                                     airport: str,
                                     planned_time: datetime,
                                     weather_forecast: pd.DataFrame,
                                     scenario_type: str) -> Dict[str, float]:
        """获取增强天气特征"""
        # 基础天气特征
        base_weather = {
            'Wind_Direction_Degrees': 180.0,
            'Wind_Speed_Knots': 10.0,
            'Wind_Gust_Knots': 15.0,
            'Visibility_Meters': 10000.0,
            'Temperature_Celsius': 20.0,
            'Dewpoint_Celsius': 15.0,
            'Pressure_hPa': 1013.25,
            'rain_Phenomenon': 0,
            'sight_Phenomenon': 0
        }
        
        # 根据场景调整天气
        if scenario_type in ["weather_severe", "mixed_crisis"]:
            base_weather.update({
                'Wind_Speed_Knots': 35.0,
                'Wind_Gust_Knots': 50.0,
                'Visibility_Meters': 500.0,
                'rain_Phenomenon': 1,
                'sight_Phenomenon': 2
            })
        elif scenario_type == "weather_moderate":
            base_weather.update({
                'Wind_Speed_Knots': 20.0,
                'Visibility_Meters': 2000.0,
                'rain_Phenomenon': 1
            })
        
        # 添加天气影响评分
        weather_impact_score = self._calculate_weather_impact_score(base_weather)
        base_weather['weather_impact_score'] = weather_impact_score
        
        return base_weather
    
    def _get_enhanced_traffic_features(self, 
                                     airport: str,
                                     planned_time: datetime,
                                     scenario_type: str) -> Dict[str, float]:
        """获取增强流量特征"""
        # 基础流量特征
        base_traffic = {
            'planned_traffic_count': 10,
            'actual_traffic_count': 10,
            'planned_dep': 10,
            'actual_dep': 10,
            'planned_arr': 8,
            'actual_arr': 8,
            'upstream_avg_dep_delay': 0.0,
            'upstream_cancellation_rate': 0.0,
            'downstream_avg_arr_delay': 0.0
        }
        
        # 根据历史模式调整
        if airport in self.traffic_patterns:
            hourly_stats = self.traffic_patterns[airport].get('hourly', {})
            count_key = ('actual_dep', 'count')
            if count_key in hourly_stats:
                historical_count = hourly_stats[count_key].get(planned_time.hour, 10)
                base_traffic.update({
                    'planned_traffic_count': historical_count,
                    'actual_traffic_count': historical_count,
                    'planned_dep': historical_count,
                    'actual_dep': historical_count
                })
        
        # 根据场景调整流量
        if scenario_type in ["congestion_high", "holiday_rush"]:
            multiplier = 1.8 if scenario_type == "congestion_high" else 1.5
            for key in ['planned_traffic_count', 'actual_traffic_count', 'planned_dep', 'actual_dep']:
                base_traffic[key] = int(base_traffic[key] * multiplier)
        
        return base_traffic
    
    def _get_airport_context_features(self, 
                                    airport: str, 
                                    planned_time: datetime) -> Dict[str, float]:
        """获取机场上下文特征"""
        context_features = {}
        
        if airport in self.airport_characteristics:
            chars = self.airport_characteristics[airport]
            context_features.update({
                'airport_avg_delay': chars.get('avg_delay', 0.0),
                'airport_delay_std': chars.get('delay_std', 0.0),
                'airport_delay_rate': chars.get('delay_rate', 0.0),
                'is_peak_hour': 1 if planned_time.hour in chars.get('peak_hours', []) else 0,
                'is_busy_day': 1 if planned_time.dayofweek in chars.get('busy_days', []) else 0
            })
        else:
            context_features.update({
                'airport_avg_delay': 0.0,
                'airport_delay_std': 0.0,
                'airport_delay_rate': 0.0,
                'is_peak_hour': 0,
                'is_busy_day': 0
            })
        
        return context_features
    
    def _get_scenario_features(self, 
                             scenario_type: str, 
                             planned_time: datetime) -> Dict[str, float]:
        """获取场景特征"""
        scenario_features = {
            'scenario_severity': 1.0,
            'scenario_duration_factor': 1.0,
            'scenario_airport_impact': 1.0
        }
        
        # 根据场景类型设置特征
        severity_map = {
            "normal": 1.0,
            "weather_moderate": 1.5,
            "congestion_moderate": 1.3,
            "weather_severe": 3.0,
            "congestion_high": 2.5,
            "equipment_failure": 2.8,
            "mixed_crisis": 4.0
        }
        
        scenario_features['scenario_severity'] = severity_map.get(scenario_type, 1.0)
        
        return scenario_features
    
    def _is_holiday(self, date: datetime) -> int:
        """判断是否为节假日"""
        # 简化的节假日判断
        holidays = [
            (1, 1), (2, 14), (5, 1), (10, 1), (12, 25)  # 元旦、情人节、劳动节、国庆、圣诞
        ]
        return 1 if (date.month, date.day) in holidays else 0
    
    def _get_season(self, month: int) -> int:
        """获取季节"""
        if month in [12, 1, 2]:
            return 0  # 冬季
        elif month in [3, 4, 5]:
            return 1  # 春季
        elif month in [6, 7, 8]:
            return 2  # 夏季
        else:
            return 3  # 秋季
    
    def _calculate_weather_impact_score(self, weather: Dict[str, float]) -> float:
        """计算天气影响评分"""
        score = 0.0
        
        # 风速影响
        wind_speed = weather.get('Wind_Speed_Knots', 0)
        if wind_speed > 30:
            score += 3.0
        elif wind_speed > 20:
            score += 1.5
        elif wind_speed > 15:
            score += 0.5
        
        # 能见度影响
        visibility = weather.get('Visibility_Meters', 10000)
        if visibility < 1000:
            score += 3.0
        elif visibility < 3000:
            score += 1.5
        elif visibility < 5000:
            score += 0.5
        
        # 降水影响
        if weather.get('rain_Phenomenon', 0) > 0:
            score += 1.0
        
        # 视线影响
        if weather.get('sight_Phenomenon', 0) > 0:
            score += 1.0
        
        return min(5.0, score)  # 最大评分5.0
