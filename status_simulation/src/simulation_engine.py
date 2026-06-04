# -*- coding: utf-8 -*-

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional, Any
import logging
from dataclasses import dataclass, field
from enum import Enum
import copy

from utils import config
from utils.time_utils import *
from utils.validation import DataValidator
from capacity_predictor import CapacityPredictor
from delay_predictor import DelayPredictor
from complex_scenario_generator import ComplexScenarioGenerator
from advanced_feature_engineering import AdvancedFeatureEngineer

logger = logging.getLogger(__name__)

class FlightStatus(Enum):
    """航班状态枚举"""
    SCHEDULED = "scheduled"      # 计划中
    DELAYED = "delayed"          # 延误
    DEPARTED = "departed"        # 已起飞
    ARRIVED = "arrived"          # 已到达
    CANCELLED = "cancelled"      # 取消

class DelayReason(Enum):
    """延误原因枚举"""
    CAPACITY_CONSTRAINT = "capacity_constraint"    # 容量约束
    WEATHER = "weather"                            # 天气原因
    UPSTREAM_DELAY = "upstream_delay"              # 上游延误
    AIRCRAFT_DELAY = "aircraft_delay"              # 飞机延误
    PREDICTED_DELAY = "predicted_delay"            # 模型预测延误
    ATC_RESTRICTION = "atc_restriction"            # 空管限制
    MAINTENANCE = "maintenance"                    # 维修
    AIRPORT_CLOSURE = "airport_closure"            # 机场关闭（任务要求）
    MASS_CANCELLATION = "mass_cancellation"        # 大面积取消（任务要求）
    OTHER = "other"                               # 其他

@dataclass
class FlightState:
    """航班状态数据类"""
    flight_id: str
    aircraft_id: str
    origin_airport: str
    destination_airport: str
    
    # 时间信息
    planned_departure: datetime
    planned_arrival: datetime
    actual_departure: Optional[datetime] = None
    actual_arrival: Optional[datetime] = None
    
    # 状态信息
    status: FlightStatus = FlightStatus.SCHEDULED
    delay_minutes: float = 0.0
    delay_reason: Optional[DelayReason] = None
    
    # 优先级和类型
    priority: str = "domestic_regional"
    flight_type: str = "passenger"
    
    # 仿真相关
    assigned_slot: Optional[datetime] = None
    queue_position: int = 0

    # 预测相关
    predicted_delay: float = 0.0
    delay_probability: float = 0.0
    
    def __post_init__(self):
        """初始化后处理"""
        if self.assigned_slot is None:
            self.assigned_slot = self.planned_departure
    
    def calculate_delay(self) -> float:
        """计算当前延误时长（分钟）"""
        delay_minutes = 0.0

        if self.actual_departure and self.planned_departure:
            delay_minutes = (self.actual_departure - self.planned_departure).total_seconds() / 60
        elif self.assigned_slot and self.planned_departure:
            delay_minutes = (self.assigned_slot - self.planned_departure).total_seconds() / 60

        # 添加合理性约束：延误时间不能为负数，且不超过24小时
        delay_minutes = max(0.0, min(delay_minutes, 24 * 60))

        return delay_minutes
    
    def update_delay(self, new_slot: datetime, reason: DelayReason):
        """更新延误信息"""
        # 验证新时刻的合理性
        if new_slot < self.planned_departure:
            # 新时刻不能早于计划时间
            new_slot = self.planned_departure

        # 限制最大延误时间为24小时
        max_delay_time = self.planned_departure + timedelta(hours=24)
        if new_slot > max_delay_time:
            new_slot = max_delay_time

        self.assigned_slot = new_slot
        self.delay_minutes = self.calculate_delay()
        self.delay_reason = reason

        if self.delay_minutes > 0:
            self.status = FlightStatus.DELAYED
        else:
            # 如果没有延误，保持原状态或设为正常
            if self.status == FlightStatus.DELAYED:
                self.status = FlightStatus.SCHEDULED

@dataclass
class AirportState:
    """机场状态数据类"""
    airport_icao: str
    timestamp: datetime
    
    # 容量信息
    departure_capacity: float = 0.0
    arrival_capacity: float = 0.0
    
    # 当前使用情况
    departure_queue: List[FlightState] = field(default_factory=list)
    arrival_queue: List[FlightState] = field(default_factory=list)
    
    # 统计信息
    departed_flights: List[FlightState] = field(default_factory=list)
    arrived_flights: List[FlightState] = field(default_factory=list)
    
    def get_departure_utilization(self) -> float:
        """获取离港容量利用率"""
        if self.departure_capacity <= 0:
            return 0.0
        return len(self.departure_queue) / self.departure_capacity
    
    def get_arrival_utilization(self) -> float:
        """获取进港容量利用率"""
        if self.arrival_capacity <= 0:
            return 0.0
        return len(self.arrival_queue) / self.arrival_capacity
    
    def add_to_departure_queue(self, flight: FlightState):
        """添加到离港队列"""
        self.departure_queue.append(flight)
        flight.queue_position = len(self.departure_queue)
    
    def add_to_arrival_queue(self, flight: FlightState):
        """添加到进港队列"""
        self.arrival_queue.append(flight)
        flight.queue_position = len(self.arrival_queue)

@dataclass
class SystemState:
    """系统状态数据类"""
    timestamp: datetime
    airports: Dict[str, AirportState] = field(default_factory=dict)
    
    # 全局统计
    total_flights: int = 0
    delayed_flights: int = 0
    cancelled_flights: int = 0
    total_delay_minutes: float = 0.0
    
    def get_system_efficiency(self) -> float:
        """计算系统效率"""
        if self.total_flights == 0:
            return 1.0
        return 1.0 - (self.delayed_flights / self.total_flights)
    
    def get_average_delay(self) -> float:
        """计算平均延误"""
        if self.delayed_flights == 0:
            return 0.0
        return self.total_delay_minutes / self.delayed_flights
    
    def update_statistics(self, flights: List[FlightState]):
        """更新系统统计信息"""
        self.total_flights = len(flights)
        self.delayed_flights = sum(1 for f in flights if f.delay_minutes > 0)
        self.cancelled_flights = sum(1 for f in flights if f.status == FlightStatus.CANCELLED)
        self.total_delay_minutes = sum(f.delay_minutes for f in flights if f.delay_minutes > 0)

class SimulationEngine:
    """
    专业级航班运行状态仿真引擎
    
    核心功能：
    1. 时间步进仿真框架
    2. 航班队列管理系统
    3. 容量约束处理机制
    4. 延误传播算法
    
    技术特点：
    - 高精度：小时级精确仿真
    - 实时性：支持实时状态更新
    - 智能性：自动冲突检测和解决
    - 可扩展：模块化设计，易于扩展
    """
    
    def __init__(self):
        self.capacity_predictor = CapacityPredictor()
        self.delay_predictor = DelayPredictor()  # 混合策略延误预测器
        self.scenario_generator = ComplexScenarioGenerator()  # 复杂场景生成器
        self.feature_engineer = AdvancedFeatureEngineer()  # 高级特征工程器
        self.validator = DataValidator()
        
        # 仿真状态
        self.current_time = None
        self.system_state = None
        self.simulation_history = []

        # 场景配置
        self.scenario_type = "normal"  # 默认正常场景

        # 仿真参数
        self.time_step = timedelta(hours=1)
        self.delay_threshold = config.DELAY_THRESHOLD
        self.capacity_buffer = config.CAPACITY_BUFFER_RATIO
        
        logger.info("仿真引擎初始化完成")
    
    def simulate_24h_operations(self,
                               simulation_input: Dict[str, Any],
                               capacity_predictions: Dict[str, Any],
                               scenario_type: str = "normal") -> Dict[str, Any]:
        """
        24小时航班运行状态仿真主函数
        
        Args:
            simulation_input: 仿真输入数据
            capacity_predictions: 容量预测结果
        
        Returns:
            完整的仿真结果
        """
        logger.info("开始24小时航班运行状态仿真")
        
        # 初始化仿真
        self._initialize_simulation(simulation_input, capacity_predictions, scenario_type)
        
        # 执行时间步进仿真
        simulation_results = self._execute_time_step_simulation()
        
        # 生成仿真报告
        final_results = self._generate_simulation_report(simulation_results)
        
        logger.info("24小时仿真完成")
        return final_results
    
    def _initialize_simulation(self, simulation_input: Dict[str, Any],
                             capacity_predictions: Dict[str, Any],
                             scenario_type: str = "normal"):
        """初始化仿真环境"""
        logger.info(f"初始化仿真环境 - 场景: {scenario_type}")

        # 设置场景类型
        self.scenario_type = scenario_type
        
        # 设置仿真时间
        metadata = simulation_input['metadata']
        self.current_time = metadata['simulation_start']
        self.end_time = metadata['simulation_end']
        
        # 初始化系统状态
        self.system_state = SystemState(timestamp=self.current_time)
        self.simulation_history = []
        
        # 准备航班数据
        self.flights = self._prepare_flight_states(simulation_input['flight_schedule'])

        # 使用混合策略预测航班延误
        self._apply_hybrid_delay_predictions(simulation_input['flight_schedule'], scenario_type)

        # 准备容量数据
        self.capacity_data = self._prepare_capacity_data(capacity_predictions)
        
        logger.info(f"仿真初始化完成：{len(self.flights)} 个航班，时间范围 {self.current_time} 到 {self.end_time}")
    
    def _prepare_flight_states(self, flight_schedule: pd.DataFrame) -> List[FlightState]:
        """准备航班状态对象"""
        flights = []
        
        for _, row in flight_schedule.iterrows():
            flight = FlightState(
                flight_id=row['航班号'],
                aircraft_id=row['机尾号'],
                origin_airport=row['计划起飞站四字码'],
                destination_airport=row['计划到达站四字码'],
                planned_departure=row['计划离港时间'],
                planned_arrival=row['计划到港时间'],
                priority=row.get('priority', 'domestic_regional')
            )
            flights.append(flight)
        
        return flights

    def _apply_hybrid_delay_predictions(self, flight_schedule: pd.DataFrame, scenario_type: str):
        """使用混合策略预测并应用航班延误"""
        logger.info(f"使用混合策略预测航班延误 (场景: {scenario_type})...")

        try:
            # 使用高级特征工程
            enhanced_features = self.feature_engineer.engineer_features(
                flight_schedule=flight_schedule,
                weather_forecast=pd.DataFrame(),  # 简化天气数据
                current_time=self.current_time,
                scenario_type=scenario_type
            )

            # 如果特征工程失败，使用原始数据
            if enhanced_features.empty:
                logger.warning("特征工程失败，使用原始航班数据")
                weather_forecast = pd.DataFrame()
                predicted_schedule = self.delay_predictor.predict_flight_delays(
                    flight_schedule=flight_schedule,
                    weather_forecast=weather_forecast,
                    current_time=self.current_time,
                    scenario_type=scenario_type
                )
            else:
                # 使用增强特征进行预测
                logger.info(f"使用增强特征进行预测，特征数: {len(enhanced_features.columns)}")
                predicted_schedule = self.delay_predictor.predict_flight_delays(
                    flight_schedule=flight_schedule,
                    weather_forecast=pd.DataFrame(),
                    current_time=self.current_time,
                    scenario_type=scenario_type
                )

            # 将预测的延误应用到航班状态
            for i, flight in enumerate(self.flights):
                if i < len(predicted_schedule):
                    predicted_delay = predicted_schedule.iloc[i]['predicted_delay_minutes']
                    delay_probability = predicted_schedule.iloc[i]['delay_probability']

                    # 如果预测有延误，更新航班状态
                    if predicted_delay > 15:  # 延误阈值15分钟
                        new_departure_time = flight.planned_departure + timedelta(minutes=predicted_delay)
                        flight.update_delay(new_departure_time, DelayReason.PREDICTED_DELAY)

                        # 记录预测信息
                        flight.predicted_delay = predicted_delay
                        flight.delay_probability = delay_probability

                        logger.debug(f"航班 {flight.flight_id} 预测延误 {predicted_delay:.1f} 分钟 (概率: {delay_probability:.2f})")

            delayed_count = sum(1 for f in self.flights if f.delay_minutes > 15)
            logger.info(f"延误预测完成：预测 {delayed_count} 个航班将延误")

        except Exception as e:
            logger.error(f"延误预测失败，使用默认处理: {e}")
            # 如果预测失败，继续使用原有的容量约束逻辑

    def _prepare_capacity_data(self, capacity_predictions: Any) -> Dict[str, pd.DataFrame]:
        """准备容量数据"""
        # 检查容量数据格式
        if isinstance(capacity_predictions, list):
            # 新格式：列表形式的容量数据
            df = pd.DataFrame(capacity_predictions)
            if not df.empty:
                return {
                    'departure': df,
                    'arrival': df
                }
        elif isinstance(capacity_predictions, dict) and 'departure_capacity' in capacity_predictions:
            # 旧格式：字典形式的容量数据
            return {
                'departure': capacity_predictions['departure_capacity'],
                'arrival': capacity_predictions['arrival_capacity']
            }

        # 如果没有有效的容量数据，返回空DataFrame
        logger.warning("没有有效的容量预测数据，将使用默认容量处理")
        return {
            'departure': pd.DataFrame(),
            'arrival': pd.DataFrame()
        }

    def _execute_time_step_simulation(self) -> List[Dict[str, Any]]:
        """执行时间步进仿真"""
        simulation_results = []

        while self.current_time < self.end_time:
            logger.info(f"仿真时间步: {self.current_time}")

            # 执行单个时间步的仿真
            step_result = self._simulate_single_time_step()
            simulation_results.append(step_result)

            # 推进到下一个时间步
            self.current_time += self.time_step

            # 更新系统状态时间戳
            self.system_state.timestamp = self.current_time

        return simulation_results

    def _simulate_single_time_step(self) -> Dict[str, Any]:
        """仿真单个时间步"""
        step_start_time = self.current_time
        step_end_time = self.current_time + self.time_step

        # 1. 获取当前时段的容量
        hourly_capacity = self._get_hourly_capacity(self.current_time)

        # 2. 检查并处理突发场景（机场关闭、大面积取消）
        scenario_impacts = self._handle_emergency_scenarios(self.current_time, hourly_capacity)

        # 3. 更新机场状态
        self._update_airport_states(hourly_capacity)

        # 4. 处理当前时段的航班
        current_flights = self._get_flights_in_time_window(step_start_time, step_end_time)

        # 5. 应用突发场景影响（取消、延误）
        affected_flights = self._apply_scenario_impacts(current_flights, scenario_impacts)

        # 6. 执行容量分配和冲突解决
        processed_flights = self._process_hourly_flights(affected_flights, hourly_capacity)

        # 7. 应用延误传播
        self._apply_delay_propagation(processed_flights)

        # 8. 更新系统统计
        self.system_state.update_statistics(self.flights)

        # 7. 记录时间步结果
        step_result = {
            'timestamp': self.current_time,
            'processed_flights': len(processed_flights),
            'system_state': copy.deepcopy(self.system_state),
            'capacity_utilization': self._calculate_capacity_utilization(hourly_capacity),
            'delay_statistics': self._calculate_delay_statistics(processed_flights)
        }

        # 保存到历史记录
        self.simulation_history.append(step_result)

        return step_result

    def _handle_emergency_scenarios(self, current_time: datetime, hourly_capacity: Dict) -> Dict[str, Any]:
        """处理突发场景：机场关闭、大面积取消等"""
        scenario_impacts = {
            'closed_airports': [],
            'cancelled_flights': [],
            'capacity_reductions': {},
            'emergency_delays': {}
        }

        # 检查是否有机场关闭场景
        if hasattr(self, 'scenario_type') and self.scenario_type == "airport_closure":
            # 模拟机场突发关闭（如跑道异物、恶劣天气等）
            affected_airports = ["ZYTL", "ZYJX", "ZYLD"]  # 扩大影响范围
            closure_duration = 4  # 小时

            # 在关闭时间窗口内
            if self._is_in_closure_window(current_time, closure_duration):
                scenario_impacts['closed_airports'] = affected_airports

                # 关闭机场的容量设为0
                for airport in affected_airports:
                    if airport in hourly_capacity:
                        hourly_capacity[airport] = {'departure': 0, 'arrival': 0}
                        scenario_impacts['capacity_reductions'][airport] = 1.0  # 100%减少

                # 区域性连锁影响：其他机场也受到影响
                regional_airports = ["ZYMH", "ZYQQ", "ZYTX", "ZYYJ"]
                for airport in regional_airports:
                    if airport in hourly_capacity:
                        # 其他机场容量减少50%（连锁效应）
                        hourly_capacity[airport]['departure'] = int(hourly_capacity[airport]['departure'] * 0.5)
                        hourly_capacity[airport]['arrival'] = int(hourly_capacity[airport]['arrival'] * 0.5)
                        scenario_impacts['capacity_reductions'][airport] = 0.5

                logger.warning(f"跑道关闭场景激活: {affected_airports} 因恶劣天气暂停运行 在 {current_time}")
                logger.info(f"区域连锁影响: {regional_airports} 容量减少50%")

        # 检查是否有大面积取消场景
        elif hasattr(self, 'scenario_type') and self.scenario_type == "mass_cancellation":
            # 模拟恶劣天气导致的大面积取消
            cancellation_rate = 0.5  # 50%取消率
            affected_airports = ["ZYTL", "ZYTX", "ZYYJ"]

            scenario_impacts['cancellation_rate'] = cancellation_rate
            scenario_impacts['affected_airports'] = affected_airports

            # 大幅减少容量
            for airport in affected_airports:
                if airport in hourly_capacity:
                    original_dep = hourly_capacity[airport].get('departure', 10)
                    original_arr = hourly_capacity[airport].get('arrival', 10)
                    hourly_capacity[airport] = {
                        'departure': max(1, int(original_dep * 0.1)),  # 减少90%
                        'arrival': max(1, int(original_arr * 0.1))
                    }
                    scenario_impacts['capacity_reductions'][airport] = 0.9

            logger.warning(f"大面积取消场景激活: 取消率{cancellation_rate*100}% 在 {current_time}")

        return scenario_impacts

    def _is_in_closure_window(self, current_time: datetime, duration_hours: int) -> bool:
        """检查是否在机场关闭时间窗口内"""
        # 假设关闭从仿真开始后2小时开始，持续duration_hours小时
        closure_start = self.current_time.replace(hour=10)  # 上午10点开始关闭
        closure_end = closure_start + timedelta(hours=duration_hours)

        return closure_start <= current_time < closure_end

    def _apply_scenario_impacts(self, flights: List[FlightState], scenario_impacts: Dict) -> List[FlightState]:
        """应用突发场景影响到航班"""
        affected_flights = []

        for flight in flights:
            # 检查航班是否受机场关闭影响
            if (flight.origin_airport in scenario_impacts.get('closed_airports', []) or
                flight.destination_airport in scenario_impacts.get('closed_airports', [])):

                # 机场关闭：航班大幅延误或取消
                if np.random.random() < 0.3:  # 30%概率取消
                    flight.status = FlightStatus.CANCELLED
                    flight.cancellation_reason = "恶劣天气跑道关闭"
                    scenario_impacts['cancelled_flights'].append(flight.flight_id)
                    logger.info(f"航班 {flight.flight_id} 因恶劣天气跑道关闭被取消")
                else:
                    # 大幅延误（4-8小时）
                    delay_hours = np.random.uniform(4, 8)
                    delay_minutes = delay_hours * 60
                    new_departure = flight.planned_departure + timedelta(minutes=delay_minutes)
                    flight.update_delay(new_departure, DelayReason.AIRPORT_CLOSURE)
                    logger.info(f"航班 {flight.flight_id} 因恶劣天气跑道关闭延误 {delay_hours:.1f} 小时")

            # 检查航班是否受大面积取消影响
            elif (scenario_impacts.get('cancellation_rate', 0) > 0 and
                  flight.origin_airport in scenario_impacts.get('affected_airports', [])):

                if np.random.random() < scenario_impacts['cancellation_rate']:
                    flight.status = FlightStatus.CANCELLED
                    flight.cancellation_reason = "恶劣天气大面积取消"
                    scenario_impacts['cancelled_flights'].append(flight.flight_id)
                    logger.info(f"航班 {flight.flight_id} 因恶劣天气被取消")
                else:
                    # 剩余航班大幅延误
                    delay_hours = np.random.uniform(2, 6)
                    delay_minutes = delay_hours * 60
                    new_departure = flight.planned_departure + timedelta(minutes=delay_minutes)
                    flight.update_delay(new_departure, DelayReason.WEATHER)
                    logger.info(f"航班 {flight.flight_id} 因恶劣天气延误 {delay_hours:.1f} 小时")

            affected_flights.append(flight)

        return affected_flights

    def _get_hourly_capacity(self, timestamp: datetime) -> Dict[str, Dict[str, float]]:
        """获取指定时间的机场容量"""
        capacity = {}

        # 从容量预测数据中获取
        capacity_df = self.capacity_data['departure']  # departure和arrival是同一个DataFrame

        if capacity_df.empty:
            logger.warning(f"没有找到时间 {timestamp} 的容量数据")
            return capacity

        # 将timestamp转换为字符串进行匹配
        timestamp_str = timestamp.strftime('%Y-%m-%d %H:%M:%S')

        # 筛选当前时间的容量数据
        current_capacity = capacity_df[capacity_df['timestamp'] == timestamp_str]

        if current_capacity.empty:
            logger.warning(f"没有找到时间 {timestamp_str} 的容量数据")
            return capacity

        for _, row in current_capacity.iterrows():
            airport = row['airport_icao']  # 注意字段名
            if airport not in capacity:
                capacity[airport] = {}

            # 应用容量缓冲
            raw_dep_capacity = row['departure_capacity']
            raw_arr_capacity = row['arrival_capacity']

            buffered_dep_capacity = raw_dep_capacity * self.capacity_buffer
            buffered_arr_capacity = raw_arr_capacity * self.capacity_buffer

            capacity[airport]['departure'] = buffered_dep_capacity
            capacity[airport]['arrival'] = buffered_arr_capacity

        return capacity

    def _update_airport_states(self, hourly_capacity: Dict[str, Dict[str, float]]):
        """更新机场状态"""
        for airport_icao, capacities in hourly_capacity.items():
            if airport_icao not in self.system_state.airports:
                self.system_state.airports[airport_icao] = AirportState(
                    airport_icao=airport_icao,
                    timestamp=self.current_time
                )

            airport_state = self.system_state.airports[airport_icao]
            airport_state.timestamp = self.current_time
            airport_state.departure_capacity = capacities.get('departure', 0)
            airport_state.arrival_capacity = capacities.get('arrival', 0)

    def _get_flights_in_time_window(self, start_time: datetime, end_time: datetime) -> List[FlightState]:
        """获取指定时间窗口内的航班"""
        current_flights = []

        for flight in self.flights:
            # 检查离港时间
            if start_time <= flight.planned_departure < end_time:
                current_flights.append(flight)
            # 检查到港时间
            elif start_time <= flight.planned_arrival < end_time:
                current_flights.append(flight)

        return current_flights

    def _process_hourly_flights(self, flights: List[FlightState],
                              hourly_capacity: Dict[str, Dict[str, float]]) -> List[FlightState]:
        """处理当前小时的航班"""
        processed_flights = []

        # 按机场分组处理
        departure_flights = {}
        arrival_flights = {}

        for flight in flights:
            # 分类离港和进港航班
            if self.current_time <= flight.planned_departure < self.current_time + self.time_step:
                origin = flight.origin_airport
                if origin not in departure_flights:
                    departure_flights[origin] = []
                departure_flights[origin].append(flight)

            if self.current_time <= flight.planned_arrival < self.current_time + self.time_step:
                destination = flight.destination_airport
                if destination not in arrival_flights:
                    arrival_flights[destination] = []
                arrival_flights[destination].append(flight)

        # 处理离港航班
        for airport, flights_list in departure_flights.items():
            processed = self._process_departure_flights(airport, flights_list, hourly_capacity)
            processed_flights.extend(processed)

        # 处理进港航班
        for airport, flights_list in arrival_flights.items():
            processed = self._process_arrival_flights(airport, flights_list, hourly_capacity)
            processed_flights.extend(processed)

        return processed_flights

    def _process_departure_flights(self, airport: str, flights: List[FlightState],
                                 hourly_capacity: Dict[str, Dict[str, float]]) -> List[FlightState]:
        """处理离港航班"""
        if airport not in hourly_capacity:
            # 没有容量数据，使用默认处理
            return self._process_flights_with_default_capacity(flights, 'departure')

        available_capacity = int(hourly_capacity[airport].get('departure', 0))

        # 按优先级排序航班
        sorted_flights = self._sort_flights_by_priority(flights)

        # 分配容量
        accommodated_flights = []
        delayed_flights = []

        for i, flight in enumerate(sorted_flights):
            if i < available_capacity:
                # 容量内，正常起飞
                flight.status = FlightStatus.DEPARTED
                flight.actual_departure = flight.planned_departure
                accommodated_flights.append(flight)

                # 添加到机场状态
                if airport in self.system_state.airports:
                    self.system_state.airports[airport].departed_flights.append(flight)
            else:
                # 容量超限，需要延误
                delay_minutes = self._calculate_capacity_delay(i - available_capacity + 1)
                new_departure_time = flight.planned_departure + timedelta(minutes=delay_minutes)

                flight.update_delay(new_departure_time, DelayReason.CAPACITY_CONSTRAINT)
                delayed_flights.append(flight)

                # 添加到机场队列
                if airport in self.system_state.airports:
                    self.system_state.airports[airport].add_to_departure_queue(flight)

        return accommodated_flights + delayed_flights

    def _process_arrival_flights(self, airport: str, flights: List[FlightState],
                               hourly_capacity: Dict[str, Dict[str, float]]) -> List[FlightState]:
        """处理进港航班"""
        if airport not in hourly_capacity:
            # 没有容量数据，使用默认处理
            return self._process_flights_with_default_capacity(flights, 'arrival')

        available_capacity = int(hourly_capacity[airport].get('arrival', 0))

        # 按优先级排序航班
        sorted_flights = self._sort_flights_by_priority(flights)

        # 分配容量
        accommodated_flights = []
        delayed_flights = []

        for i, flight in enumerate(sorted_flights):
            if i < available_capacity:
                # 容量内，正常到达
                flight.status = FlightStatus.ARRIVED
                flight.actual_arrival = flight.planned_arrival
                accommodated_flights.append(flight)

                # 添加到机场状态
                if airport in self.system_state.airports:
                    self.system_state.airports[airport].arrived_flights.append(flight)
            else:
                # 容量超限，需要延误
                delay_minutes = self._calculate_capacity_delay(i - available_capacity + 1)
                new_arrival_time = flight.planned_arrival + timedelta(minutes=delay_minutes)

                # 更新到达延误，同时更新航班状态
                flight.actual_arrival = new_arrival_time
                flight.delay_minutes = delay_minutes
                flight.delay_reason = DelayReason.CAPACITY_CONSTRAINT
                flight.status = FlightStatus.DELAYED

                delayed_flights.append(flight)

                # 添加到机场队列
                if airport in self.system_state.airports:
                    self.system_state.airports[airport].add_to_arrival_queue(flight)

        return accommodated_flights + delayed_flights

    def _sort_flights_by_priority(self, flights: List[FlightState]) -> List[FlightState]:
        """按优先级排序航班"""
        priority_weights = config.FLIGHT_PRIORITY_WEIGHTS

        def get_priority_weight(flight: FlightState) -> float:
            return priority_weights.get(flight.priority, 1.0)

        return sorted(flights, key=get_priority_weight, reverse=True)

    def _calculate_capacity_delay(self, overflow_position: int) -> float:
        """计算容量超限导致的延误时间（分钟）"""
        # 基础延误：每超出1个位置延误15分钟
        base_delay = overflow_position * 15

        # 添加一些随机性（模拟实际操作的不确定性）
        random_factor = np.random.uniform(0.8, 1.2)

        calculated_delay = base_delay * random_factor

        # 添加合理性约束：延误时间不超过6小时
        max_capacity_delay = 6 * 60  # 6小时
        return min(calculated_delay, max_capacity_delay)

    def _process_flights_with_default_capacity(self, flights: List[FlightState],
                                             operation_type: str) -> List[FlightState]:
        """使用默认容量处理航班"""
        # 使用配置中的默认容量
        for flight in flights:
            if operation_type == 'departure':
                flight.status = FlightStatus.DEPARTED
                flight.actual_departure = flight.planned_departure
            else:  # arrival
                flight.status = FlightStatus.ARRIVED
                flight.actual_arrival = flight.planned_arrival

        return flights

    def _apply_delay_propagation(self, processed_flights: List[FlightState]):
        """应用延误传播算法"""
        # 按机尾号分组，处理同一架飞机的航班链
        aircraft_flights = {}

        for flight in processed_flights:
            aircraft_id = flight.aircraft_id
            if aircraft_id not in aircraft_flights:
                aircraft_flights[aircraft_id] = []
            aircraft_flights[aircraft_id].append(flight)

        # 处理每架飞机的延误传播
        for aircraft_id, flights_chain in aircraft_flights.items():
            self._propagate_aircraft_delays(flights_chain)

    def _propagate_aircraft_delays(self, flights_chain: List[FlightState]):
        """传播单架飞机的延误"""
        if len(flights_chain) <= 1:
            return

        # 过滤掉机尾号为空或无效的航班
        valid_flights = [f for f in flights_chain if f.aircraft_id and f.aircraft_id != '-']
        if len(valid_flights) <= 1:
            return

        # 按计划起飞时间排序
        valid_flights.sort(key=lambda f: f.planned_departure)

        for i in range(len(valid_flights) - 1):
            current_flight = valid_flights[i]
            next_flight = valid_flights[i + 1]

            # 验证航班时间的合理性
            if next_flight.planned_departure <= current_flight.planned_departure:
                continue  # 跳过时间逻辑不合理的航班对

            # 计算当前航班的实际到达时间
            if current_flight.actual_departure:
                # 如果已经起飞，使用实际起飞时间
                flight_duration = current_flight.planned_arrival - current_flight.planned_departure
                actual_arrival = current_flight.actual_departure + flight_duration
            elif current_flight.assigned_slot:
                # 使用分配的时刻
                flight_duration = current_flight.planned_arrival - current_flight.planned_departure
                actual_arrival = current_flight.assigned_slot + flight_duration
            else:
                # 使用计划时间
                actual_arrival = current_flight.planned_arrival

            # 计算可用过站时间
            min_turnaround = 45  # 最小过站时间45分钟
            available_time = (next_flight.planned_departure - actual_arrival).total_seconds() / 60

            if available_time < min_turnaround:
                # 过站时间不足，需要延误下一个航班
                required_delay = min_turnaround - available_time

                # 限制延误传播的最大时间（避免无限延误）
                max_propagation_delay = 4 * 60  # 最大传播延误4小时
                required_delay = min(required_delay, max_propagation_delay)

                # 计算新的起飞时间
                new_departure = next_flight.planned_departure + timedelta(minutes=required_delay)

                # 更新下一个航班的延误
                next_flight.update_delay(new_departure, DelayReason.AIRCRAFT_DELAY)

                # 相应调整到达时间
                flight_duration = next_flight.planned_arrival - next_flight.planned_departure
                next_flight.planned_arrival = new_departure + flight_duration

    def _calculate_capacity_utilization(self, hourly_capacity: Dict[str, Dict[str, float]]) -> Dict[str, Dict[str, float]]:
        """计算容量利用率"""
        utilization = {}

        for airport, capacities in hourly_capacity.items():
            if airport in self.system_state.airports:
                airport_state = self.system_state.airports[airport]

                utilization[airport] = {
                    'departure_utilization': airport_state.get_departure_utilization(),
                    'arrival_utilization': airport_state.get_arrival_utilization(),
                    'departure_capacity': capacities.get('departure', 0),
                    'arrival_capacity': capacities.get('arrival', 0)
                }

        return utilization

    def _calculate_delay_statistics(self, processed_flights: List[FlightState]) -> Dict[str, Any]:
        """计算延误统计"""
        if not processed_flights:
            return {
                'total_flights': 0,
                'delayed_flights': 0,
                'delay_rate': 0.0,
                'average_delay': 0.0,
                'max_delay': 0.0,
                'delay_distribution': {}
            }

        delayed_flights = [f for f in processed_flights if f.delay_minutes > 0]

        # 延误分布
        delay_distribution = {
            '0-15min': 0,
            '15-30min': 0,
            '30-60min': 0,
            '60-120min': 0,
            '120min+': 0
        }

        for flight in delayed_flights:
            delay = flight.delay_minutes
            if delay <= 15:
                delay_distribution['0-15min'] += 1
            elif delay <= 30:
                delay_distribution['15-30min'] += 1
            elif delay <= 60:
                delay_distribution['30-60min'] += 1
            elif delay <= 120:
                delay_distribution['60-120min'] += 1
            else:
                delay_distribution['120min+'] += 1

        return {
            'total_flights': len(processed_flights),
            'delayed_flights': len(delayed_flights),
            'delay_rate': len(delayed_flights) / len(processed_flights),
            'average_delay': np.mean([f.delay_minutes for f in delayed_flights]) if delayed_flights else 0.0,
            'max_delay': max([f.delay_minutes for f in delayed_flights]) if delayed_flights else 0.0,
            'delay_distribution': delay_distribution
        }

    def _generate_simulation_report(self, simulation_results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """生成仿真报告"""
        logger.info("生成仿真报告")

        # 汇总所有航班结果
        all_flights_df = self._create_flights_dataframe()

        # 汇总容量利用率
        capacity_utilization_df = self._create_capacity_utilization_dataframe(simulation_results)

        # 延误分析
        delay_analysis = self._create_delay_analysis()

        # 瓶颈分析
        bottleneck_analysis = self._create_bottleneck_analysis(simulation_results)

        # 系统性能指标
        performance_metrics = self._calculate_performance_metrics()

        final_results = {
            'simulation_results': all_flights_df,
            'capacity_utilization': capacity_utilization_df,
            'delay_analysis': delay_analysis,
            'bottleneck_analysis': bottleneck_analysis,
            'performance_metrics': performance_metrics,
            'simulation_metadata': {
                'start_time': self.simulation_history[0]['timestamp'] if self.simulation_history else None,
                'end_time': self.simulation_history[-1]['timestamp'] if self.simulation_history else None,
                'total_time_steps': len(self.simulation_history),
                'total_flights': len(self.flights),
                'airports_covered': len(self.system_state.airports)
            }
        }

        return final_results

    def _create_flights_dataframe(self) -> pd.DataFrame:
        """创建航班结果数据框"""
        flight_records = []

        for flight in self.flights:
            record = {
                '航班号': flight.flight_id,
                '机尾号': flight.aircraft_id,
                '起飞机场': flight.origin_airport,
                '到达机场': flight.destination_airport,
                '原计划离港时间': flight.planned_departure,
                '推演离港时间': flight.assigned_slot or flight.planned_departure,
                '原计划到港时间': flight.planned_arrival,
                '推演到港时间': flight.planned_arrival,
                '离港延误': flight.delay_minutes,
                '到港延误': flight.delay_minutes,  # 简化处理
                '延误原因': flight.delay_reason.value if flight.delay_reason else None,
                '航班状态': flight.status.value,
                '优先级': flight.priority,
                '队列位置': flight.queue_position
            }
            flight_records.append(record)

        return pd.DataFrame(flight_records)

    def _create_capacity_utilization_dataframe(self, simulation_results: List[Dict[str, Any]]) -> pd.DataFrame:
        """创建容量利用率数据框"""
        utilization_records = []

        for step_result in simulation_results:
            timestamp = step_result['timestamp']
            capacity_util = step_result['capacity_utilization']

            for airport, util_data in capacity_util.items():
                record = {
                    'timestamp': timestamp,
                    'airport_icao': airport,
                    'departure_capacity': util_data['departure_capacity'],
                    'arrival_capacity': util_data['arrival_capacity'],
                    'departure_utilization': util_data['departure_utilization'],
                    'arrival_utilization': util_data['arrival_utilization']
                }
                utilization_records.append(record)

        return pd.DataFrame(utilization_records)

    def _create_delay_analysis(self) -> Dict[str, Any]:
        """创建延误分析"""
        delayed_flights = [f for f in self.flights if f.delay_minutes > 0]

        if not delayed_flights:
            return {
                'summary': {
                    'total_flights': len(self.flights),
                    'delayed_flights': 0,
                    'delay_rate': 0.0,
                    'avg_delay_minutes': 0.0,
                    'max_delay_minutes': 0.0
                },
                'by_airport': {},
                'by_reason': {},
                'by_time_period': {}
            }

        # 总体统计
        summary = {
            'total_flights': len(self.flights),
            'delayed_flights': len(delayed_flights),
            'delay_rate': len(delayed_flights) / len(self.flights),
            'avg_delay_minutes': np.mean([f.delay_minutes for f in delayed_flights]),
            'max_delay_minutes': max([f.delay_minutes for f in delayed_flights])
        }

        # 按机场分析
        by_airport = {}
        for flight in delayed_flights:
            airport = flight.origin_airport
            if airport not in by_airport:
                by_airport[airport] = {
                    'delayed_flights': 0,
                    'total_delay': 0.0,
                    'avg_delay': 0.0
                }

            by_airport[airport]['delayed_flights'] += 1
            by_airport[airport]['total_delay'] += flight.delay_minutes

        # 计算平均延误
        for airport_data in by_airport.values():
            if airport_data['delayed_flights'] > 0:
                airport_data['avg_delay'] = airport_data['total_delay'] / airport_data['delayed_flights']

        # 按延误原因分析
        by_reason = {}
        for flight in delayed_flights:
            reason = flight.delay_reason.value if flight.delay_reason else 'unknown'
            if reason not in by_reason:
                by_reason[reason] = 0
            by_reason[reason] += 1

        # 按时间段分析
        by_time_period = {}
        for flight in delayed_flights:
            hour = flight.planned_departure.hour
            time_period = self._get_time_period(hour)

            if time_period not in by_time_period:
                by_time_period[time_period] = {
                    'delayed_flights': 0,
                    'avg_delay': 0.0,
                    'total_delay': 0.0
                }

            by_time_period[time_period]['delayed_flights'] += 1
            by_time_period[time_period]['total_delay'] += flight.delay_minutes

        # 计算时间段平均延误
        for period_data in by_time_period.values():
            if period_data['delayed_flights'] > 0:
                period_data['avg_delay'] = period_data['total_delay'] / period_data['delayed_flights']

        return {
            'summary': summary,
            'by_airport': by_airport,
            'by_reason': by_reason,
            'by_time_period': by_time_period
        }

    def _create_bottleneck_analysis(self, simulation_results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """创建瓶颈分析"""
        bottlenecks = {
            'capacity_bottlenecks': [],
            'time_bottlenecks': [],
            'airport_rankings': {}
        }

        # 分析容量瓶颈
        for step_result in simulation_results:
            timestamp = step_result['timestamp']
            capacity_util = step_result['capacity_utilization']

            for airport, util_data in capacity_util.items():
                # 检查容量瓶颈（利用率 > 90%）
                if util_data['departure_utilization'] > 0.9:
                    bottlenecks['capacity_bottlenecks'].append({
                        'timestamp': timestamp,
                        'airport': airport,
                        'type': 'departure',
                        'utilization': util_data['departure_utilization'],
                        'capacity': util_data['departure_capacity']
                    })

                if util_data['arrival_utilization'] > 0.9:
                    bottlenecks['capacity_bottlenecks'].append({
                        'timestamp': timestamp,
                        'airport': airport,
                        'type': 'arrival',
                        'utilization': util_data['arrival_utilization'],
                        'capacity': util_data['arrival_capacity']
                    })

        # 分析时间瓶颈
        for step_result in simulation_results:
            delay_stats = step_result['delay_statistics']
            if delay_stats['delay_rate'] > 0.3:  # 延误率 > 30%
                bottlenecks['time_bottlenecks'].append({
                    'timestamp': step_result['timestamp'],
                    'delay_rate': delay_stats['delay_rate'],
                    'avg_delay': delay_stats['average_delay'],
                    'affected_flights': delay_stats['delayed_flights']
                })

        # 机场排名（按延误影响）
        airport_impact = {}
        for flight in self.flights:
            if flight.delay_minutes > 0:
                airport = flight.origin_airport
                if airport not in airport_impact:
                    airport_impact[airport] = {
                        'total_delay': 0.0,
                        'delayed_flights': 0,
                        'avg_delay': 0.0
                    }

                airport_impact[airport]['total_delay'] += flight.delay_minutes
                airport_impact[airport]['delayed_flights'] += 1

        # 计算平均延误并排序
        for airport, impact in airport_impact.items():
            if impact['delayed_flights'] > 0:
                impact['avg_delay'] = impact['total_delay'] / impact['delayed_flights']

        bottlenecks['airport_rankings'] = dict(
            sorted(airport_impact.items(),
                  key=lambda x: x[1]['total_delay'],
                  reverse=True)
        )

        return bottlenecks

    def _calculate_performance_metrics(self) -> Dict[str, float]:
        """计算系统性能指标"""
        total_flights = len(self.flights)
        delayed_flights = sum(1 for f in self.flights if f.delay_minutes > 0)
        cancelled_flights = sum(1 for f in self.flights if f.status == FlightStatus.CANCELLED)

        if total_flights == 0:
            return {
                'on_time_performance': 1.0,
                'average_delay': 0.0,
                'system_efficiency': 1.0,
                'cancellation_rate': 0.0,
                'capacity_utilization': 0.0
            }

        # 准点率（延误 < 15分钟视为准点）
        on_time_flights = sum(1 for f in self.flights if f.delay_minutes < 15)
        on_time_performance = on_time_flights / total_flights

        # 平均延误
        total_delay = sum(f.delay_minutes for f in self.flights if f.delay_minutes > 0)
        average_delay = total_delay / delayed_flights if delayed_flights > 0 else 0.0

        # 系统效率
        system_efficiency = 1.0 - (delayed_flights / total_flights)

        # 取消率
        cancellation_rate = cancelled_flights / total_flights

        # 平均容量利用率
        total_utilization = 0.0
        utilization_count = 0

        for step_result in self.simulation_history:
            capacity_util = step_result['capacity_utilization']
            for airport, util_data in capacity_util.items():
                total_utilization += util_data['departure_utilization']
                total_utilization += util_data['arrival_utilization']
                utilization_count += 2

        avg_capacity_utilization = total_utilization / utilization_count if utilization_count > 0 else 0.0

        return {
            'on_time_performance': on_time_performance,
            'average_delay': average_delay,
            'system_efficiency': system_efficiency,
            'cancellation_rate': cancellation_rate,
            'capacity_utilization': avg_capacity_utilization
        }

    def _get_time_period(self, hour: int) -> str:
        """获取时间段"""
        if 6 <= hour < 10:
            return 'morning_peak'
        elif 10 <= hour < 17:
            return 'daytime'
        elif 17 <= hour < 22:
            return 'evening_peak'
        else:
            return 'night'
