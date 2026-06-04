#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
航班状态仿真系统 - 主入口
Flight Status Simulation System - Main Entry Point

这是任务2的主要运行入口，提供统一的接口来运行各种仿真场景。
"""

import sys
import os
import argparse
import json
from pathlib import Path
from datetime import datetime
import pandas as pd

# 添加src目录到Python路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from simulation_engine import SimulationEngine
from complex_scenario_generator import ComplexScenarioGenerator

# 导入高级组件
try:
    from advanced_feature_engineering import AdvancedFeatureEngineer
    from delay_predictor import DelayPredictor
    ADVANCED_FEATURES = True
except ImportError:
    ADVANCED_FEATURES = False
    print("⚠️ 高级功能模块未找到，将使用基础功能")

class FlightSimulationSystem:
    """航班仿真系统主类"""
    
    def __init__(self):
        self.simulation_engine = SimulationEngine()
        self.scenario_generator = ComplexScenarioGenerator()

        if ADVANCED_FEATURES:
            self.feature_engineer = AdvancedFeatureEngineer()
            self.delay_predictor = DelayPredictor()
    
    def run_24h_simulation(self, config_file: str = None, scenario_type: str = "normal"):
        """运行24小时仿真"""
        print("🚀 启动24小时航班状态仿真")
        print("="*60)
        
        # 加载配置
        if config_file and Path(config_file).exists():
            with open(config_file, 'r', encoding='utf-8') as f:
                config = json.load(f)
        else:
            config = self._get_default_config(scenario_type)
        
        print(f"📊 仿真配置:")
        print(f"   场景类型: {config['scenario_type']}")
        print(f"   航班数量: {config['flight_count']}")
        print(f"   涉及机场: {len(config['airports'])}个")
        
        try:
            # 使用任务1真实数据生成航班计划
            print("📊 使用任务1真实数据...")
            from src.data_preprocessing import DataPreprocessor

            preprocessor = DataPreprocessor()
            current_time = datetime(2025, 1, 1, 8, 0, 0)
            simulation_input_data = preprocessor.prepare_simulation_input(current_time)

            # 获取真实航班计划
            flight_schedule_df = simulation_input_data['flight_schedule']

            # 根据场景类型调整航班数量
            if config['scenario_type'] == 'normal':
                flight_schedule_df = flight_schedule_df.head(150)
            elif config['scenario_type'] == 'congestion':
                flight_schedule_df = flight_schedule_df.head(300)
            elif config['scenario_type'] == 'weather':
                flight_schedule_df = flight_schedule_df.head(200)

            print(f"📊 基于真实数据生成 {len(flight_schedule_df)} 条航班计划")

            # 使用真实数据的容量预测
            print("⚙️ 使用基于真实数据的容量预测...")
            capacity_data = simulation_input_data.get('capacity_predictions', [])
            
            # 准备仿真输入
            simulation_input = {
                'flight_schedule': flight_schedule_df,
                'metadata': {
                    'simulation_start': datetime(2025, 1, 1, 0, 0, 0),
                    'simulation_end': datetime(2025, 1, 2, 0, 0, 0),
                    'time_step_hours': 1,
                    'scenario_type': config['scenario_type']
                }
            }
            
            # 执行仿真
            print("⏱️ 执行仿真计算...")
            start_time = datetime.now()
            
            results = self.simulation_engine.simulate_24h_operations(
                simulation_input=simulation_input,
                capacity_predictions=capacity_data,
                scenario_type=config.get('scenario_type', 'normal')
            )
            
            end_time = datetime.now()
            computation_time = (end_time - start_time).total_seconds()
            
            # 分析结果
            self._analyze_and_save_results(results, config, computation_time)
            
            return results
            
        except Exception as e:
            print(f"❌ 仿真执行失败: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    def run_baseline_comparison(self):
        """运行基准模型对比"""
        print("📊 启动基准模型对比")
        print("="*60)

        try:
            # 简化的基准对比 - 运行不同场景进行对比
            scenarios = ["normal", "congestion", "weather"]
            results = []

            for scenario in scenarios:
                print(f"\n🔄 运行基准场景: {scenario}")
                result = self.run_24h_simulation(scenario_type=scenario)
                if result:
                    results.append({
                        'scenario': scenario,
                        'result': result
                    })

            print("✅ 基准对比完成")
            return results

        except Exception as e:
            print(f"❌ 基准对比失败: {e}")
            return None
    
    def run_multi_scenario_validation(self):
        """运行多场景验证"""
        print("🎯 启动多场景验证")
        print("="*60)
        
        scenarios = [
            {"scenario_type": "normal", "flight_count": 150, "airports": ["ZSPD", "ZGGG"]},
            {"scenario_type": "congestion", "flight_count": 250, "airports": ["ZSPD", "ZGGG", "ZBAA"]},
            {"scenario_type": "weather", "flight_count": 200, "airports": ["ZSPD", "ZGGG"]},
        ]
        
        all_results = []
        
        for i, scenario_config in enumerate(scenarios, 1):
            print(f"\n🔄 运行场景 {i}/{len(scenarios)}: {scenario_config['scenario_type']}")
            
            result = self.run_24h_simulation(scenario_type=scenario_config['scenario_type'])
            if result:
                all_results.append({
                    'scenario': scenario_config['scenario_type'],
                    'result': result
                })
        
        # 保存多场景结果
        output_dir = Path("output/multi_scenario_validation")
        output_dir.mkdir(parents=True, exist_ok=True)
        
        with open(output_dir / "multi_scenario_results.json", 'w', encoding='utf-8') as f:
            json.dump(all_results, f, indent=2, ensure_ascii=False, default=str)
        
        print(f"\n✅ 多场景验证完成，结果保存到: {output_dir}")
        return all_results

    def list_available_scenarios(self):
        """列出所有可用的场景"""
        scenarios = [
            "normal", "weather_severe", "weather_moderate",
            "congestion_high", "equipment_failure", "atc_restriction",
            "mixed_crisis", "holiday_rush", "night_operations",
            "airport_closure", "mass_cancellation"  # 新增任务要求的核心场景
        ]

        print("🎭 可用场景列表:")
        for i, scenario in enumerate(scenarios, 1):
            description = self._get_scenario_description(scenario)
            print(f"  {i:2d}. {scenario:<20} - {description}")

        return scenarios

    def _get_scenario_description(self, scenario: str) -> str:
        """获取场景描述"""
        descriptions = {
            "normal": "正常运行场景",
            "weather_severe": "恶劣天气场景",
            "weather_moderate": "中等天气影响",
            "congestion_high": "高流量拥堵场景",
            "equipment_failure": "关键设备故障",
            "atc_restriction": "空管流量限制",
            "mixed_crisis": "混合危机场景",
            "holiday_rush": "节假日高峰",
            "night_operations": "夜间运行限制",
            "airport_closure": "突发停止起降场景 ⭐",  # 任务要求
            "mass_cancellation": "大面积取消场景 ⭐"   # 任务要求
        }
        return descriptions.get(scenario, "未知场景")

    def _get_default_config(self, scenario_type: str) -> dict:
        """获取默认配置"""
        base_config = {
            "scenario_type": scenario_type,
            "airports": ["ZSPD", "ZGGG"],
            "flight_count": 200,
            "use_advanced_features": ADVANCED_FEATURES
        }
        
        # 根据场景类型调整配置
        if scenario_type == "normal":
            base_config.update({
                "flight_count": 300,      # 提升正常场景航班数
                "peak_factor": 1.2,
                "capacity_reduction": 0.0,
                "data_sample_size": 5000  # 提升数据样本规模
            })
        elif scenario_type in ["airport_closure", "mass_cancellation"]:
            base_config.update({
                "flight_count": 400,      # 提升突发场景航班数
                "peak_factor": 1.5,
                "capacity_reduction": 0.8,
                "data_sample_size": 5000  # 提升数据样本规模
            })
        elif scenario_type == "congestion":
            base_config.update({
                "flight_count": 300,
                "airports": ["ZSPD", "ZGGG", "ZBAA"],
                "peak_factor": 1.8,
                "capacity_reduction": 0.3
            })
        elif scenario_type == "weather":
            base_config.update({
                "flight_count": 200,
                "peak_factor": 1.4,
                "capacity_reduction": 0.6,
                "weather_conditions": {"type": "heavy_rain", "intensity": 1.5}
            })
        
        return base_config
    
    def _analyze_and_save_results(self, results: dict, config: dict, computation_time: float):
        """分析并保存结果"""
        simulation_data = results['simulation_results']
        
        # 基础统计
        total_flights = len(simulation_data)
        delayed_flights = len(simulation_data[simulation_data['离港延误'] > 0])
        delay_rate = delayed_flights / total_flights * 100 if total_flights > 0 else 0
        
        if delayed_flights > 0:
            avg_delay = simulation_data[simulation_data['离港延误'] > 0]['离港延误'].mean()
            max_delay = simulation_data['离港延误'].max()
        else:
            avg_delay = max_delay = 0
        
        # 输出结果
        print(f"\n📈 仿真结果:")
        print(f"   ✅ 计算完成，用时: {computation_time:.2f}秒")
        print(f"   📊 航班统计:")
        print(f"      总航班数: {total_flights}")
        print(f"      延误航班数: {delayed_flights}")
        print(f"      延误率: {delay_rate:.1f}%")
        print(f"      平均延误: {avg_delay:.1f}分钟")
        print(f"      最大延误: {max_delay:.1f}分钟")
        
        # 保存结果
        output_dir = Path("output/main_simulation_results")
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # 保存详细结果
        simulation_data.to_csv(output_dir / f"simulation_results_{config['scenario_type']}.csv", index=False)
        
        # 保存汇总信息
        summary = {
            'timestamp': datetime.now().isoformat(),
            'config': config,
            'results': {
                'total_flights': total_flights,
                'delayed_flights': delayed_flights,
                'delay_rate': delay_rate,
                'avg_delay': avg_delay,
                'max_delay': max_delay,
                'computation_time': computation_time
            }
        }
        
        with open(output_dir / f"summary_{config['scenario_type']}.json", 'w', encoding='utf-8') as f:
            json.dump(summary, f, indent=2, ensure_ascii=False)
        
        print(f"   💾 结果已保存到: {output_dir}")

def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='航班状态仿真系统 - 混合策略与复杂场景')
    parser.add_argument('--mode', choices=['simulation', 'baseline', 'validation'],
                       default='simulation', help='运行模式')
    parser.add_argument('--scenario',
                       choices=['normal', 'weather_severe', 'weather_moderate',
                               'congestion_high', 'congestion_moderate', 'equipment_failure',
                               'atc_restriction', 'mixed_crisis', 'holiday_rush', 'night_operations',
                               'airport_closure', 'mass_cancellation'],  # 新增任务要求的核心场景
                       default='normal', help='复杂仿真场景')
    parser.add_argument('--config', type=str, help='配置文件路径')
    parser.add_argument('--list-scenarios', action='store_true', help='列出所有可用场景')

    args = parser.parse_args()

    # 如果请求列出场景，显示场景信息并退出
    if args.list_scenarios:
        from src.complex_scenario_generator import ComplexScenarioGenerator
        generator = ComplexScenarioGenerator()
        scenarios = generator.get_available_scenarios()

        print("🎭 可用的复杂仿真场景:")
        print("="*60)
        for scenario in scenarios:
            print(f"📋 {scenario['type']:<20} | {scenario['name']}")
            print(f"   ⏱️ 持续时间: {scenario['duration']:<10} | 严重程度: {scenario['severity']}")
            print()
        return
    
    # 创建仿真系统
    system = FlightSimulationSystem()
    
    print("🛫 航班状态仿真系统")
    print("📅 任务2 - 24小时仿真推演模型")
    print(f"🔧 高级功能: {'启用' if ADVANCED_FEATURES else '禁用'}")
    
    # 根据模式运行
    if args.mode == 'simulation':
        system.run_24h_simulation(config_file=args.config, scenario_type=args.scenario)
    elif args.mode == 'baseline':
        system.run_baseline_comparison()
    elif args.mode == 'validation':
        system.run_multi_scenario_validation()
    
    print("\n🎉 运行完成！")

if __name__ == "__main__":
    main()
