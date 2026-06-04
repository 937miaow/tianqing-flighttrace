#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
复杂场景生成器
生成各种复杂的航班运行场景，包括恶劣天气、设备故障、流量管制等
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple
import logging
from enum import Enum
import random

logger = logging.getLogger(__name__)

class ScenarioType(Enum):
    """场景类型枚举"""
    NORMAL = "normal"                    # 正常场景
    WEATHER_SEVERE = "weather_severe"    # 恶劣天气
    WEATHER_MODERATE = "weather_moderate" # 中等天气影响
    CONGESTION_HIGH = "congestion_high"   # 高流量拥堵
    CONGESTION_MODERATE = "congestion_moderate" # 中等流量拥堵
    EQUIPMENT_FAILURE = "equipment_failure" # 设备故障
    ATC_RESTRICTION = "atc_restriction"   # 空管限制
    MIXED_CRISIS = "mixed_crisis"         # 混合危机场景
    HOLIDAY_RUSH = "holiday_rush"         # 节假日高峰
    NIGHT_OPERATIONS = "night_operations" # 夜间运行

class ComplexScenarioGenerator:
    """复杂场景生成器"""
    
    def __init__(self):
        """初始化场景生成器"""
        self.scenario_configs = self._initialize_scenario_configs()
        logger.info("复杂场景生成器初始化完成")
    
    def _initialize_scenario_configs(self) -> Dict[str, Dict]:
        """初始化场景配置"""
        return {
            ScenarioType.NORMAL.value: {
                "description": "正常运行场景",
                "weather_impact": 1.0,
                "capacity_reduction": 1.0,
                "delay_multiplier": 1.0,
                "affected_airports": [],
                "duration_hours": 24,
                "probability_weights": {"no_delay": 0.8, "minor_delay": 0.15, "major_delay": 0.05}
            },
            ScenarioType.WEATHER_SEVERE.value: {
                "description": "恶劣天气场景 - 雷暴/大雾/强风",
                "weather_impact": 3.5,
                "capacity_reduction": 0.3,  # 容量降至30%
                "delay_multiplier": 4.0,
                "affected_airports": ["ZYTL", "ZYTX"],  # 主要影响机场
                "duration_hours": 6,
                "probability_weights": {"no_delay": 0.1, "minor_delay": 0.3, "major_delay": 0.6},
                "weather_conditions": {
                    "visibility": 500,  # 米
                    "wind_speed": 35,   # 节
                    "precipitation": "heavy_rain",
                    "temperature": 5    # 摄氏度
                }
            },
            ScenarioType.WEATHER_MODERATE.value: {
                "description": "中等天气影响 - 小雨/轻雾",
                "weather_impact": 1.8,
                "capacity_reduction": 0.7,
                "delay_multiplier": 1.5,
                "affected_airports": ["ZYTL", "ZYTX", "ZYYJ"],
                "duration_hours": 12,
                "probability_weights": {"no_delay": 0.4, "minor_delay": 0.4, "major_delay": 0.2}
            },
            ScenarioType.CONGESTION_HIGH.value: {
                "description": "高流量拥堵场景",
                "weather_impact": 1.0,
                "capacity_reduction": 0.6,
                "delay_multiplier": 2.5,
                "affected_airports": ["ZYTX", "ZYYJ"],
                "duration_hours": 8,
                "probability_weights": {"no_delay": 0.2, "minor_delay": 0.5, "major_delay": 0.3},
                "peak_hours": [7, 8, 9, 17, 18, 19, 20]
            },
            ScenarioType.EQUIPMENT_FAILURE.value: {
                "description": "关键设备故障场景",
                "weather_impact": 1.0,
                "capacity_reduction": 0.4,
                "delay_multiplier": 3.0,
                "affected_airports": ["ZYTL"],  # 单个机场受影响
                "duration_hours": 4,
                "probability_weights": {"no_delay": 0.1, "minor_delay": 0.2, "major_delay": 0.7},
                "failure_types": ["runway_closure", "radar_failure", "communication_failure"]
            },
            ScenarioType.ATC_RESTRICTION.value: {
                "description": "空管流量限制场景",
                "weather_impact": 1.0,
                "capacity_reduction": 0.5,
                "delay_multiplier": 2.0,
                "affected_airports": ["ZYTL", "ZYTX", "ZYYJ"],
                "duration_hours": 6,
                "probability_weights": {"no_delay": 0.3, "minor_delay": 0.5, "major_delay": 0.2}
            },
            ScenarioType.MIXED_CRISIS.value: {
                "description": "混合危机场景 - 天气+设备故障",
                "weather_impact": 2.8,
                "capacity_reduction": 0.25,
                "delay_multiplier": 5.0,
                "affected_airports": ["ZYTL", "ZYTX"],
                "duration_hours": 8,
                "probability_weights": {"no_delay": 0.05, "minor_delay": 0.15, "major_delay": 0.8}
            },
            ScenarioType.HOLIDAY_RUSH.value: {
                "description": "节假日高峰场景",
                "weather_impact": 1.2,
                "capacity_reduction": 0.8,
                "delay_multiplier": 1.8,
                "affected_airports": ["ZYTL", "ZYTX", "ZYYJ"],
                "duration_hours": 16,
                "probability_weights": {"no_delay": 0.3, "minor_delay": 0.5, "major_delay": 0.2},
                "traffic_multiplier": 1.5
            },
            ScenarioType.NIGHT_OPERATIONS.value: {
                "description": "夜间运行限制场景",
                "weather_impact": 1.1,
                "capacity_reduction": 0.6,
                "delay_multiplier": 1.3,
                "affected_airports": ["ZYTL", "ZYTX", "ZYYJ"],
                "duration_hours": 8,
                "probability_weights": {"no_delay": 0.6, "minor_delay": 0.3, "major_delay": 0.1},
                "active_hours": [22, 23, 0, 1, 2, 3, 4, 5]
            },
            # 任务要求的核心场景
            "airport_closure": {
                "description": "突发停止起降场景 - 跑道临时关闭/恶劣天气暂停运行",
                "weather_impact": 5.0,  # 极恶劣天气导致（提高影响）
                "capacity_reduction": 1.0,  # 完全停止起降
                "delay_multiplier": 15.0,   # 极高延误倍数（提高倍数）
                "affected_airports": ["ZYTL", "ZYJX", "ZYLD"],  # 扩大影响范围
                "duration_hours": 4,
                "closure_probability": 1.0,  # 100%暂停概率
                "probability_weights": {"no_delay": 0.0, "minor_delay": 0.05, "major_delay": 0.95},  # 提高严重延误概率
                "closure_type": "weather_runway_closure",  # 天气导致跑道关闭
                "real_world_examples": ["台风暂停运行", "大雾跑道关闭", "雷暴临时停飞"],
                "regional_impact": True,  # 区域性影响
                "cascade_delay": True     # 连锁延误效应
            },
            "mass_cancellation": {
                "description": "大面积取消场景 - 恶劣天气导致大量航班取消",
                "weather_impact": 3.5,
                "capacity_reduction": 0.9,  # 几乎完全停止
                "delay_multiplier": 8.0,
                "affected_airports": ["ZYTL", "ZYTX", "ZYYJ"],
                "duration_hours": 12,
                "cancellation_rate": 0.5,  # 50%取消率
                "probability_weights": {"no_delay": 0.0, "minor_delay": 0.2, "major_delay": 0.8},
                "cancellation_type": "weather_mass_cancellation"
            }
        }
    
    def generate_scenario(self, 
                         scenario_type: str,
                         start_time: datetime,
                         flight_count: int = 300) -> Dict[str, Any]:
        """
        生成复杂场景
        
        Args:
            scenario_type: 场景类型
            start_time: 开始时间
            flight_count: 航班数量
            
        Returns:
            场景配置和数据
        """
        if scenario_type not in self.scenario_configs:
            logger.warning(f"未知场景类型: {scenario_type}，使用正常场景")
            scenario_type = ScenarioType.NORMAL.value
        
        config = self.scenario_configs[scenario_type]
        logger.info(f"生成场景: {config['description']}")
        
        # 生成场景数据
        scenario_data = {
            "type": scenario_type,
            "config": config,
            "start_time": start_time,
            "end_time": start_time + timedelta(hours=config["duration_hours"]),
            "flight_count": flight_count,
            "weather_conditions": self._generate_weather_conditions(config, start_time),
            "capacity_adjustments": self._generate_capacity_adjustments(config, start_time),
            "delay_patterns": self._generate_delay_patterns(config, start_time),
            "affected_flights": self._generate_affected_flights(config, flight_count),
            "event_timeline": self._generate_event_timeline(config, start_time)
        }
        
        return scenario_data
    
    def _generate_weather_conditions(self, 
                                   config: Dict[str, Any], 
                                   start_time: datetime) -> List[Dict]:
        """生成天气条件"""
        weather_conditions = []
        duration_hours = config["duration_hours"]
        weather_impact = config["weather_impact"]
        
        for hour in range(duration_hours):
            current_time = start_time + timedelta(hours=hour)
            
            # 基础天气条件
            base_condition = {
                "timestamp": current_time,
                "visibility": 10000,  # 米
                "wind_speed": 10,     # 节
                "wind_direction": 180, # 度
                "temperature": 20,    # 摄氏度
                "pressure": 1013.25,  # hPa
                "precipitation": "none"
            }
            
            # 根据场景调整天气
            if weather_impact > 2.0:  # 恶劣天气
                base_condition.update({
                    "visibility": max(500, 10000 / weather_impact),
                    "wind_speed": min(50, 10 * weather_impact),
                    "precipitation": "heavy_rain" if weather_impact > 3.0 else "light_rain"
                })
            elif weather_impact > 1.5:  # 中等天气影响
                base_condition.update({
                    "visibility": max(2000, 10000 / weather_impact),
                    "wind_speed": min(25, 10 * weather_impact),
                    "precipitation": "light_rain"
                })
            
            weather_conditions.append(base_condition)
        
        return weather_conditions
    
    def _generate_capacity_adjustments(self, 
                                     config: Dict[str, Any], 
                                     start_time: datetime) -> Dict[str, List]:
        """生成容量调整"""
        capacity_adjustments = {}
        affected_airports = config.get("affected_airports", [])
        capacity_reduction = config["capacity_reduction"]
        duration_hours = config["duration_hours"]
        
        for airport in ["ZYTL", "ZYTX", "ZYYJ"]:
            airport_adjustments = []
            
            for hour in range(duration_hours):
                current_time = start_time + timedelta(hours=hour)
                
                if airport in affected_airports:
                    # 受影响机场的容量调整
                    adjustment_factor = capacity_reduction
                    
                    # 特殊时段调整
                    if "peak_hours" in config and current_time.hour in config["peak_hours"]:
                        adjustment_factor *= 0.8  # 高峰时段进一步降低
                    
                    if "active_hours" in config and current_time.hour in config["active_hours"]:
                        adjustment_factor *= 0.7  # 特定时段降低
                
                else:
                    # 未受影响机场的轻微调整
                    adjustment_factor = max(0.9, capacity_reduction + 0.3)
                
                airport_adjustments.append({
                    "timestamp": current_time,
                    "departure_capacity_factor": adjustment_factor,
                    "arrival_capacity_factor": adjustment_factor,
                    "reason": config["description"]
                })
            
            capacity_adjustments[airport] = airport_adjustments
        
        return capacity_adjustments
    
    def _generate_delay_patterns(self, 
                               config: Dict[str, Any], 
                               start_time: datetime) -> Dict[str, Any]:
        """生成延误模式"""
        delay_multiplier = config["delay_multiplier"]
        prob_weights = config["probability_weights"]
        
        return {
            "base_delay_multiplier": delay_multiplier,
            "probability_distribution": prob_weights,
            "delay_ranges": {
                "no_delay": (0, 5),
                "minor_delay": (15, 60),
                "major_delay": (60, 300)
            },
            "escalation_pattern": self._generate_escalation_pattern(config, start_time)
        }
    
    def _generate_escalation_pattern(self, 
                                   config: Dict[str, Any], 
                                   start_time: datetime) -> List[Dict]:
        """生成延误升级模式"""
        duration_hours = config["duration_hours"]
        escalation = []
        
        for hour in range(duration_hours):
            current_time = start_time + timedelta(hours=hour)
            
            # 延误升级因子（随时间变化）
            if hour < duration_hours * 0.3:  # 初期
                escalation_factor = 1.0
            elif hour < duration_hours * 0.7:  # 中期
                escalation_factor = config["delay_multiplier"]
            else:  # 后期
                escalation_factor = max(1.0, config["delay_multiplier"] * 0.7)  # 逐渐恢复
            
            escalation.append({
                "timestamp": current_time,
                "escalation_factor": escalation_factor,
                "phase": "initial" if hour < duration_hours * 0.3 else 
                        "peak" if hour < duration_hours * 0.7 else "recovery"
            })
        
        return escalation
    
    def _generate_affected_flights(self, 
                                 config: Dict[str, Any], 
                                 flight_count: int) -> List[int]:
        """生成受影响航班列表"""
        affected_airports = config.get("affected_airports", [])
        
        if not affected_airports:
            # 所有机场都可能受影响
            affected_ratio = 0.3
        else:
            # 根据受影响机场比例计算
            total_airports = 3  # ZYTL, ZYTX, ZYYJ
            affected_ratio = len(affected_airports) / total_airports
        
        # 根据场景严重程度调整受影响比例
        severity_multiplier = min(2.0, config["delay_multiplier"] / 2.0)
        final_ratio = min(1.0, affected_ratio * severity_multiplier)
        
        affected_count = int(flight_count * final_ratio)
        affected_flights = random.sample(range(flight_count), affected_count)
        
        return affected_flights
    
    def _generate_event_timeline(self, 
                               config: Dict[str, Any], 
                               start_time: datetime) -> List[Dict]:
        """生成事件时间线"""
        timeline = []
        duration_hours = config["duration_hours"]
        
        # 场景开始事件
        timeline.append({
            "timestamp": start_time,
            "event_type": "scenario_start",
            "description": f"场景开始: {config['description']}",
            "severity": "info"
        })
        
        # 中间关键事件
        if config["delay_multiplier"] > 2.0:
            # 高影响场景的关键事件
            peak_time = start_time + timedelta(hours=duration_hours * 0.4)
            timeline.append({
                "timestamp": peak_time,
                "event_type": "peak_impact",
                "description": "影响达到峰值",
                "severity": "warning"
            })
        
        # 场景结束事件
        end_time = start_time + timedelta(hours=duration_hours)
        timeline.append({
            "timestamp": end_time,
            "event_type": "scenario_end",
            "description": "场景结束，运行逐渐恢复正常",
            "severity": "info"
        })
        
        return timeline
    
    def get_available_scenarios(self) -> List[Dict[str, str]]:
        """获取可用场景列表"""
        scenarios = []
        for scenario_type, config in self.scenario_configs.items():
            scenarios.append({
                "type": scenario_type,
                "name": config["description"],
                "duration": f"{config['duration_hours']}小时",
                "severity": "高" if config["delay_multiplier"] > 3.0 else 
                           "中" if config["delay_multiplier"] > 1.5 else "低"
            })
        return scenarios
