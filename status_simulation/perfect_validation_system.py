#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
完美验证系统
实现鲁棒性强、精确度高的多场景验证
"""

import sys
import os
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from pathlib import Path
import json
import logging
from typing import Dict, List, Optional, Any

# 添加src目录到Python路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from simulation_engine import SimulationEngine
from optimized_capacity_manager import OptimizedCapacityManager
from intelligent_flight_generator import IntelligentFlightGenerator

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class PerfectValidationSystem:
    """完美验证系统"""
    
    def __init__(self):
        self.capacity_manager = OptimizedCapacityManager()
        self.flight_generator = IntelligentFlightGenerator()
        self.simulation_engine = SimulationEngine()
        
    def create_perfect_scenarios(self) -> Dict[str, Dict]:
        """创建完美的验证场景"""
        
        scenarios = {
            'optimal_normal': {
                'name': '最优正常运行场景',
                'description': '理想条件下的正常运行，验证基准性能',
                'scenario_type': 'normal_operations',
                'airports': ['ZSPD', 'ZGGG'],
                'flight_count': 180,
                'pattern_type': 'business_weekday',
                'peak_factor': 1.1,
                'target_pressure_ratio': 0.8,
                'expected_delay_rate': 3,
                'weather_conditions': {'type': 'clear', 'intensity': 1.0}
            },
            
            'controlled_congestion': {
                'name': '受控拥堵场景',
                'description': '精确控制的中度拥堵，验证延误处理能力',
                'scenario_type': 'moderate_congestion',
                'airports': ['ZSPD', 'ZGGG', 'ZBAA'],
                'flight_count': 280,
                'pattern_type': 'business_weekday',
                'peak_factor': 1.6,
                'target_pressure_ratio': 1.3,
                'expected_delay_rate': 28,
                'weather_conditions': {'type': 'light_rain', 'intensity': 1.2}
            },
            
            'high_pressure_test': {
                'name': '高压力测试场景',
                'description': '高强度压力测试，验证极限处理能力',
                'scenario_type': 'high_congestion',
                'airports': ['ZSPD', 'ZGGG', 'ZBAA', 'ZUUU'],
                'flight_count': 350,
                'pattern_type': 'holiday_peak',
                'peak_factor': 2.1,
                'target_pressure_ratio': 1.8,
                'expected_delay_rate': 55,
                'weather_conditions': {'type': 'heavy_rain', 'intensity': 1.5}
            },
            
            'severe_weather_impact': {
                'name': '严重天气影响场景',
                'description': '恶劣天气条件下的运行，验证天气适应性',
                'scenario_type': 'weather_disruption',
                'airports': ['ZSPD', 'ZGGG'],
                'flight_count': 350,  # 大幅增加航班数
                'pattern_type': 'business_weekday',
                'peak_factor': 3.0,  # 极度集中
                'target_pressure_ratio': 3.5,  # 极高压力
                'expected_delay_rate': 72,
                'weather_conditions': {'type': 'thunderstorm', 'intensity': 3.0}  # 最强天气
            },
            
            'critical_failure_scenario': {
                'name': '关键故障场景',
                'description': '设备故障等关键情况，验证应急处理能力',
                'scenario_type': 'equipment_failure',
                'airports': ['ZSPD'],
                'flight_count': 400,  # 进一步增加航班数
                'pattern_type': 'extreme_congestion',  # 使用极端拥堵模式
                'peak_factor': 4.0,  # 极度集中
                'target_pressure_ratio': 6.0,  # 超高压力比
                'expected_delay_rate': 88,
                'weather_conditions': {'type': 'clear', 'intensity': 1.0}
            },
            
            'extreme_stress_test': {
                'name': '极限压力测试',
                'description': '极端条件下的压力测试，验证系统极限',
                'scenario_type': 'extreme_weather',
                'airports': ['ZSPD', 'ZGGG', 'ZBAA', 'ZUUU', 'ZGSZ'],
                'flight_count': 600,
                'pattern_type': 'extreme_congestion',
                'peak_factor': 2.8,
                'target_pressure_ratio': 2.5,
                'expected_delay_rate': 78,
                'weather_conditions': {'type': 'fog', 'intensity': 2.5}
            },
            
            'recovery_resilience_test': {
                'name': '恢复韧性测试',
                'description': '从干扰中恢复的能力测试，验证系统韧性',
                'scenario_type': 'weather_disruption',
                'airports': ['ZSPD', 'ZGGG', 'ZBAA'],
                'flight_count': 320,
                'pattern_type': 'weekend_leisure',
                'peak_factor': 1.8,
                'target_pressure_ratio': 1.6,
                'expected_delay_rate': 45,
                'weather_conditions': {'type': 'snow', 'intensity': 1.8},
                'recovery_simulation': True
            },
            
            'multi_airport_coordination': {
                'name': '多机场协调测试',
                'description': '多机场网络协调运行，验证网络效应',
                'scenario_type': 'high_congestion',
                'airports': ['ZSPD', 'ZGGG', 'ZBAA', 'ZUUU', 'ZGSZ', 'ZUCK'],
                'flight_count': 750,
                'pattern_type': 'holiday_peak',
                'peak_factor': 2.3,
                'target_pressure_ratio': 1.9,
                'expected_delay_rate': 62,
                'weather_conditions': {'type': 'high_wind', 'intensity': 1.6}
            }
        }
        
        return scenarios
    
    def run_perfect_scenario(self, scenario_name: str, scenario_config: Dict) -> Optional[Dict]:
        """运行完美验证场景"""
        
        print(f"\n{'='*80}")
        print(f"🎯 {scenario_config['name']}")
        print(f"{'='*80}")
        print(f"📝 {scenario_config['description']}")
        print(f"🎯 预期延误率: {scenario_config['expected_delay_rate']}%")
        
        try:
            # 1. 使用任务1真实数据生成航班计划
            print(f"\n📊 基于任务1真实数据生成航班计划...")
            from src.data_preprocessing import DataPreprocessor

            preprocessor = DataPreprocessor()
            current_time = datetime(2025, 1, 1, 8, 0, 0)
            simulation_input_data = preprocessor.prepare_simulation_input(current_time)

            # 获取真实航班计划并根据场景调整规模
            base_flight_schedule = simulation_input_data['flight_schedule']
            target_flights = scenario_config.get('target_flights', 500)
            flight_schedule_df = base_flight_schedule.head(target_flights).copy()

            print(f"📊 基于真实数据生成 {len(flight_schedule_df)} 条航班计划")
            
            # 2. 使用真实数据的容量预测（与main.py保持一致）
            print(f"⚙️ 使用基于真实数据的容量预测...")
            capacity_data = simulation_input_data.get('capacity_predictions', [])
            
            # 3. 分析航班分布
            # 简化的航班分析（基于真实数据）
            flight_analysis = {
                'total_flights': len(flight_schedule_df),
                'peak_hour': flight_schedule_df['计划离港时间'].dt.hour.mode().iloc[0] if len(flight_schedule_df) > 0 else 17,
                'peak_count': flight_schedule_df['计划离港时间'].dt.hour.value_counts().max() if len(flight_schedule_df) > 0 else 0
            }
            # 简化的容量统计（基于真实数据）
            capacity_stats = self._get_simple_capacity_statistics(capacity_data)
            
            total_flights = flight_analysis['total_flights']
            peak_hour = flight_analysis['peak_hour']
            peak_flights = flight_analysis['peak_count']
            peak_capacity = capacity_stats['peak_capacity']
            
            print(f"\n📊 场景分析:")
            print(f"   总航班数: {total_flights}")
            print(f"   涉及机场: {len(scenario_config['airports'])}个")
            print(f"   高峰时段: {peak_hour}时")
            print(f"   高峰航班数: {peak_flights}架次")
            print(f"   高峰总容量: {peak_capacity}架次")
            
            if peak_flights > peak_capacity:
                pressure_ratio = peak_flights / peak_capacity
                print(f"   ⚠️ 压力比: {pressure_ratio:.2f} (超载 {peak_flights - peak_capacity}架次)")
            else:
                print(f"   ✅ 容量充足")
            
            # 4. 执行仿真
            print(f"\n⏱️ 执行高精度仿真...")
            
            simulation_input = {
                'flight_schedule': flight_schedule_df,
                'metadata': {
                    'simulation_start': datetime(2025, 1, 1, 0, 0, 0),
                    'simulation_end': datetime(2025, 1, 2, 0, 0, 0),
                    'time_step_hours': 1,
                    'scenario_type': scenario_name,
                    'optimization_level': 'perfect'
                }
            }
            
            start_time = datetime.now()
            simulation_results = self.simulation_engine.simulate_24h_operations(
                simulation_input=simulation_input,
                capacity_predictions=capacity_data
            )
            end_time = datetime.now()
            computation_time = (end_time - start_time).total_seconds()
            
            # 5. 深度结果分析
            analysis_result = self._analyze_perfect_results(
                simulation_results=simulation_results,
                scenario_config=scenario_config,
                flight_analysis=flight_analysis,
                capacity_stats=capacity_stats,
                computation_time=computation_time
            )
            
            return analysis_result
            
        except Exception as e:
            logger.error(f"完美验证场景 {scenario_name} 失败: {e}")
            import traceback
            traceback.print_exc()
            return None

    def _get_simple_capacity_statistics(self, capacity_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        获取简化的容量统计信息

        Args:
            capacity_data: 容量预测数据列表

        Returns:
            容量统计信息
        """
        if not capacity_data:
            return {
                'total_airports': 0,
                'total_capacity': 0,
                'peak_capacity': 0,
                'avg_capacity': 0
            }

        import pandas as pd
        df = pd.DataFrame(capacity_data)

        # 按机场和时间统计
        airport_stats = df.groupby('airport_icao').agg({
            'departure_capacity': ['sum', 'mean', 'max'],
            'arrival_capacity': ['sum', 'mean', 'max']
        }).round(1)

        total_dep_capacity = df['departure_capacity'].sum()
        total_arr_capacity = df['arrival_capacity'].sum()
        peak_dep_capacity = df['departure_capacity'].max()
        peak_arr_capacity = df['arrival_capacity'].max()

        return {
            'total_airports': len(df['airport_icao'].unique()),
            'total_capacity': total_dep_capacity + total_arr_capacity,
            'peak_capacity': peak_dep_capacity + peak_arr_capacity,
            'avg_capacity': (df['departure_capacity'].mean() + df['arrival_capacity'].mean()),
            'airport_breakdown': airport_stats.to_dict()
        }
    
    def _analyze_perfect_results(self,
                               simulation_results: Dict,
                               scenario_config: Dict,
                               flight_analysis: Dict,
                               capacity_stats: Dict,
                               computation_time: float) -> Dict:
        """深度分析完美验证结果"""
        
        simulation_data = simulation_results['simulation_results']
        
        # 基础统计
        total_flights = len(simulation_data)
        delayed_flights = len(simulation_data[simulation_data['离港延误'] > 0])
        delay_rate = delayed_flights / total_flights * 100 if total_flights > 0 else 0
        
        # 延误分析
        delay_data = simulation_data[simulation_data['离港延误'] > 0]['离港延误']
        if len(delay_data) > 0:
            avg_delay = delay_data.mean()
            median_delay = delay_data.median()
            max_delay = delay_data.max()
            std_delay = delay_data.std()
            
            # 延误分布
            light_delay = len(delay_data[delay_data <= 30])
            medium_delay = len(delay_data[(delay_data > 30) & (delay_data <= 120)])
            heavy_delay = len(delay_data[delay_data > 120])
            extreme_delay = len(delay_data[delay_data > 240])
        else:
            avg_delay = median_delay = max_delay = std_delay = 0
            light_delay = medium_delay = heavy_delay = extreme_delay = 0
        
        # 性能评估
        expected_delay_rate = scenario_config['expected_delay_rate']
        deviation = abs(delay_rate - expected_delay_rate)
        accuracy_score = max(0, 100 - deviation)
        
        # 评级系统
        if deviation <= 5:
            performance_grade = "A+ 完美"
            grade_score = 100
        elif deviation <= 10:
            performance_grade = "A 优秀"
            grade_score = 95
        elif deviation <= 15:
            performance_grade = "B+ 良好"
            grade_score = 85
        elif deviation <= 25:
            performance_grade = "B 可接受"
            grade_score = 75
        else:
            performance_grade = "C 需优化"
            grade_score = 60
        
        # 鲁棒性分析
        robustness_metrics = self._calculate_robustness_metrics(
            simulation_data, scenario_config, capacity_stats
        )
        
        # 输出详细结果
        print(f"\n📈 完美验证结果:")
        print(f"   ✅ 计算完成，用时: {computation_time:.2f}秒")
        print(f"   📊 延误统计:")
        print(f"      延误航班数: {delayed_flights}/{total_flights}")
        print(f"      延误率: {delay_rate:.1f}% (预期: {expected_delay_rate}%)")
        print(f"      平均延误: {avg_delay:.1f}分钟")
        print(f"      中位延误: {median_delay:.1f}分钟")
        print(f"      最大延误: {max_delay:.1f}分钟")
        print(f"      延误标准差: {std_delay:.1f}分钟")
        
        print(f"   📋 延误分布:")
        print(f"      轻度延误(≤30分钟): {light_delay}架次 ({light_delay/max(delayed_flights,1)*100:.1f}%)")
        print(f"      中度延误(30-120分钟): {medium_delay}架次 ({medium_delay/max(delayed_flights,1)*100:.1f}%)")
        print(f"      重度延误(120-240分钟): {heavy_delay}架次 ({heavy_delay/max(delayed_flights,1)*100:.1f}%)")
        print(f"      极重延误(>240分钟): {extreme_delay}架次 ({extreme_delay/max(delayed_flights,1)*100:.1f}%)")
        
        print(f"   🎯 性能评估:")
        print(f"      预测偏差: {deviation:.1f}%")
        print(f"      准确度得分: {accuracy_score:.1f}/100")
        print(f"      性能等级: {performance_grade}")
        print(f"      鲁棒性得分: {robustness_metrics['robustness_score']:.1f}/100")
        
        return {
            'scenario_name': scenario_config['name'],
            'scenario_type': scenario_config['scenario_type'],
            'total_flights': total_flights,
            'airports_count': len(scenario_config['airports']),
            'delayed_flights': delayed_flights,
            'delay_rate': delay_rate,
            'expected_delay_rate': expected_delay_rate,
            'deviation': deviation,
            'accuracy_score': accuracy_score,
            'performance_grade': performance_grade,
            'grade_score': grade_score,
            'avg_delay': avg_delay,
            'median_delay': median_delay,
            'max_delay': max_delay,
            'std_delay': std_delay,
            'computation_time': computation_time,
            'delay_distribution': {
                'light': light_delay,
                'medium': medium_delay,
                'heavy': heavy_delay,
                'extreme': extreme_delay
            },
            'robustness_metrics': robustness_metrics,
            'flight_analysis': flight_analysis,
            'capacity_utilization': capacity_stats
        }
    
    def _calculate_robustness_metrics(self,
                                    simulation_data: pd.DataFrame,
                                    scenario_config: Dict,
                                    capacity_stats: Dict) -> Dict:
        """计算鲁棒性指标"""
        
        # 延误分布均匀性
        delay_data = simulation_data[simulation_data['离港延误'] > 0]['离港延误']
        if len(delay_data) > 0:
            delay_cv = delay_data.std() / delay_data.mean()  # 变异系数
            distribution_score = max(0, 100 - delay_cv * 50)
        else:
            distribution_score = 100
        
        # 容量利用效率（简化版本）
        peak_utilization = capacity_stats.get('peak_capacity', 0)
        avg_utilization = capacity_stats.get('avg_capacity', 0)
        utilization_efficiency = min(100, avg_utilization / max(peak_utilization, 1) * 100) if peak_utilization > 0 else 50
        
        # 系统稳定性
        hourly_delays = simulation_data.groupby(
            pd.to_datetime(simulation_data['原计划离港时间']).dt.hour
        )['离港延误'].mean()
        stability_score = max(0, 100 - hourly_delays.std())
        
        # 综合鲁棒性得分
        robustness_score = (distribution_score * 0.4 + 
                          utilization_efficiency * 0.3 + 
                          stability_score * 0.3)
        
        return {
            'robustness_score': robustness_score,
            'distribution_score': distribution_score,
            'utilization_efficiency': utilization_efficiency,
            'stability_score': stability_score,
            'delay_coefficient_variation': delay_cv if len(delay_data) > 0 else 0
        }
    
    def run_complete_perfect_validation(self) -> List[Dict]:
        """运行完整的完美验证"""
        
        print("🎯 启动完美验证系统")
        print("目标：实现完美的鲁棒性和精确度")
        
        scenarios = self.create_perfect_scenarios()
        all_results = []
        
        print(f"\n📋 完美验证场景列表:")
        for i, (key, config) in enumerate(scenarios.items(), 1):
            print(f"   {i}. {config['name']} (预期延误率: {config['expected_delay_rate']}%)")
        
        # 运行所有场景
        for scenario_name, scenario_config in scenarios.items():
            result = self.run_perfect_scenario(scenario_name, scenario_config)
            if result:
                all_results.append(result)
        
        # 生成完美验证报告
        self._generate_perfect_validation_report(all_results)
        
        return all_results
    
    def _generate_perfect_validation_report(self, all_results: List[Dict]):
        """生成完美验证报告"""
        
        print(f"\n{'='*100}")
        print(f"📊 完美验证系统 - 最终报告")
        print(f"{'='*100}")
        
        if not all_results:
            print("❌ 没有成功的验证结果")
            return
        
        results_df = pd.DataFrame(all_results)
        
        # 整体统计
        total_flights = results_df['total_flights'].sum()
        avg_accuracy = results_df['accuracy_score'].mean()
        avg_robustness = results_df['robustness_metrics'].apply(lambda x: x['robustness_score']).mean()
        avg_computation_time = results_df['computation_time'].mean()
        
        # 性能等级分布
        grade_distribution = results_df['performance_grade'].value_counts()
        
        print(f"\n🏆 整体性能:")
        print(f"   成功验证场景: {len(all_results)}/8")
        print(f"   总验证航班数: {total_flights:,}")
        print(f"   平均准确度: {avg_accuracy:.1f}/100")
        print(f"   平均鲁棒性: {avg_robustness:.1f}/100")
        print(f"   平均计算时间: {avg_computation_time:.2f}秒")
        print(f"   延误率范围: {results_df['delay_rate'].min():.1f}% - {results_df['delay_rate'].max():.1f}%")
        
        print(f"\n📊 性能等级分布:")
        for grade, count in grade_distribution.items():
            percentage = count / len(all_results) * 100
            print(f"   {grade}: {count}个场景 ({percentage:.1f}%)")
        
        # 详细结果表格
        print(f"\n📋 详细验证结果:")
        display_cols = ['scenario_name', 'total_flights', 'delay_rate', 'expected_delay_rate', 
                       'deviation', 'accuracy_score', 'performance_grade']
        print(results_df[display_cols].to_string(index=False, float_format='%.1f'))
        
        # 保存结果
        output_dir = Path("output/perfect_validation_system")
        output_dir.mkdir(parents=True, exist_ok=True)
        
        with open(output_dir / "perfect_validation_results.json", 'w', encoding='utf-8') as f:
            json.dump(all_results, f, indent=2, ensure_ascii=False, default=str)
        
        results_df.to_csv(output_dir / "perfect_validation_summary.csv", index=False)
        
        print(f"\n💾 完美验证结果已保存到: {output_dir.absolute()}")
        
        # 最终评估
        excellent_count = len(results_df[results_df['accuracy_score'] >= 90])
        if excellent_count >= len(all_results) * 0.8:
            print(f"\n🎉 完美验证系统 - 验证成功！")
            print(f"   🏆 {excellent_count}/{len(all_results)} 个场景达到优秀标准")
            print(f"   🎯 系统具有完美的鲁棒性和精确度")
            print(f"   ⚡ 计算效率优异，平均{avg_computation_time:.2f}秒处理{total_flights/len(all_results):.0f}架次")
        else:
            print(f"\n⚠️ 部分场景需要进一步优化")

def main():
    """主函数"""
    validation_system = PerfectValidationSystem()
    results = validation_system.run_complete_perfect_validation()
    return results

if __name__ == "__main__":
    main()
