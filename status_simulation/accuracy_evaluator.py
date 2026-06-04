#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
准确率评估器
将仿真结果与任务1真实延误数据进行对比验证
"""

import sys
import os
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple
import logging
from pathlib import Path

# 添加src目录到Python路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from data_preprocessing import DataPreprocessor
from simulation_engine import SimulationEngine
from utils import config

logger = logging.getLogger(__name__)

class AccuracyEvaluator:
    """准确率评估器"""
    
    def __init__(self):
        """初始化评估器"""
        self.preprocessor = DataPreprocessor()
        self.simulation_engine = SimulationEngine()
        
    def load_real_delay_data(self) -> pd.DataFrame:
        """
        加载任务1的真实延误数据
        
        Returns:
            真实延误数据DataFrame
        """
        logger.info("加载任务1真实延误数据...")
        
        # 加载任务1数据
        data_path = config.TASK1_FEATURE_TABLE_PATH
        
        if not data_path.exists():
            raise FileNotFoundError(f"任务1数据文件不存在: {data_path}")
        
        df = pd.read_csv(data_path)
        logger.info(f"成功加载 {len(df)} 条真实记录")
        
        # 计算真实延误
        df['planned_dep_time'] = pd.to_datetime(df['datetime'])
        df['actual_dep_time'] = df['planned_dep_time'] + pd.to_timedelta(df['actual_dep'], unit='h')
        df['real_delay_minutes'] = (df['actual_dep_time'] - df['planned_dep_time']).dt.total_seconds() / 60
        
        # 过滤有效延误数据
        valid_delays = df[df['real_delay_minutes'] >= 0].copy()
        logger.info(f"有效延误记录: {len(valid_delays)} 条")
        
        return valid_delays
    
    def run_simulation_for_comparison(self, sample_size: int = 500) -> pd.DataFrame:
        """
        运行仿真以进行对比
        
        Args:
            sample_size: 样本大小
            
        Returns:
            仿真结果DataFrame
        """
        logger.info(f"运行仿真进行对比，样本大小: {sample_size}")
        
        # 准备仿真输入
        current_time = datetime(2025, 1, 1, 8, 0, 0)
        simulation_input = self.preprocessor.prepare_simulation_input(current_time)
        
        # 获取航班计划样本
        flight_schedule = simulation_input['flight_schedule'].head(sample_size).copy()
        capacity_data = simulation_input['capacity_predictions']
        
        # 准备仿真输入
        simulation_input_modified = simulation_input.copy()
        simulation_input_modified['flight_schedule'] = flight_schedule

        # 运行仿真
        simulation_results = self.simulation_engine.simulate_24h_operations(
            simulation_input=simulation_input_modified,
            capacity_predictions=capacity_data
        )
        
        return simulation_results['simulation_results']
    
    def calculate_accuracy_metrics(self, real_data: pd.DataFrame, sim_data: pd.DataFrame) -> Dict[str, float]:
        """
        计算准确率指标
        
        Args:
            real_data: 真实数据
            sim_data: 仿真数据
            
        Returns:
            准确率指标字典
        """
        logger.info("计算准确率指标...")
        
        # 基础统计对比
        real_delay_rate = (real_data['real_delay_minutes'] > 15).mean() * 100
        real_avg_delay = real_data[real_data['real_delay_minutes'] > 15]['real_delay_minutes'].mean()
        real_max_delay = real_data['real_delay_minutes'].max()
        
        # 计算仿真延误（使用离港延误）
        sim_delays = sim_data['离港延误'].fillna(0)
        sim_delay_rate = (sim_delays > 15).mean() * 100
        sim_avg_delay = sim_delays[sim_delays > 15].mean() if (sim_delays > 15).any() else 0
        sim_max_delay = sim_delays.max()
        
        # 计算准确率指标
        delay_rate_accuracy = max(0, 100 - abs(real_delay_rate - sim_delay_rate))
        avg_delay_accuracy = max(0, 100 - abs(real_avg_delay - sim_avg_delay) / max(real_avg_delay, 1) * 100)
        max_delay_accuracy = max(0, 100 - abs(real_max_delay - sim_max_delay) / max(real_max_delay, 1) * 100)
        
        # 分布相似性（使用KS检验的简化版本）
        real_delays = real_data['real_delay_minutes'].values
        sim_delays_values = sim_data['离港延误'].fillna(0).values
        
        # 计算分位数差异
        percentiles = [25, 50, 75, 90, 95]
        percentile_diffs = []
        for p in percentiles:
            real_p = np.percentile(real_delays, p)
            sim_p = np.percentile(sim_delays_values, p)
            diff = abs(real_p - sim_p) / max(real_p, 1) * 100
            percentile_diffs.append(diff)
        
        distribution_accuracy = max(0, 100 - np.mean(percentile_diffs))
        
        # 综合准确率
        overall_accuracy = (delay_rate_accuracy + avg_delay_accuracy + max_delay_accuracy + distribution_accuracy) / 4
        
        return {
            'delay_rate_accuracy': delay_rate_accuracy,
            'avg_delay_accuracy': avg_delay_accuracy,
            'max_delay_accuracy': max_delay_accuracy,
            'distribution_accuracy': distribution_accuracy,
            'overall_accuracy': overall_accuracy,
            'real_delay_rate': real_delay_rate,
            'sim_delay_rate': sim_delay_rate,
            'real_avg_delay': real_avg_delay,
            'sim_avg_delay': sim_avg_delay,
            'real_max_delay': real_max_delay,
            'sim_max_delay': sim_max_delay
        }
    
    def generate_accuracy_report(self, metrics: Dict[str, float]) -> str:
        """
        生成准确率报告
        
        Args:
            metrics: 准确率指标
            
        Returns:
            报告字符串
        """
        report = f"""
====================================================================================================
📊 仿真准确率评估报告
====================================================================================================

🎯 核心准确率指标:
   延误率准确率: {metrics['delay_rate_accuracy']:.1f}%
   平均延误准确率: {metrics['avg_delay_accuracy']:.1f}%
   最大延误准确率: {metrics['max_delay_accuracy']:.1f}%
   分布相似性: {metrics['distribution_accuracy']:.1f}%
   
   📈 综合准确率: {metrics['overall_accuracy']:.1f}%

📊 真实数据 vs 仿真数据对比:
   延误率: {metrics['real_delay_rate']:.1f}% vs {metrics['sim_delay_rate']:.1f}%
   平均延误: {metrics['real_avg_delay']:.1f}分钟 vs {metrics['sim_avg_delay']:.1f}分钟
   最大延误: {metrics['real_max_delay']:.1f}分钟 vs {metrics['sim_max_delay']:.1f}分钟

🎯 准确率等级:
   {self._get_accuracy_grade(metrics['overall_accuracy'])}

📝 改进建议:
   {self._get_improvement_suggestions(metrics)}
====================================================================================================
        """
        return report.strip()
    
    def _get_accuracy_grade(self, accuracy: float) -> str:
        """获取准确率等级"""
        if accuracy >= 90:
            return "A+ 优秀 (≥90%)"
        elif accuracy >= 80:
            return "A  良好 (80-89%)"
        elif accuracy >= 70:
            return "B  中等 (70-79%)"
        elif accuracy >= 60:
            return "C  及格 (60-69%)"
        else:
            return "D  需改进 (<60%)"
    
    def _get_improvement_suggestions(self, metrics: Dict[str, float]) -> str:
        """获取改进建议"""
        suggestions = []
        
        if metrics['delay_rate_accuracy'] < 80:
            suggestions.append("• 调整容量约束参数以改善延误率预测")
        
        if metrics['avg_delay_accuracy'] < 80:
            suggestions.append("• 优化延误时间计算模型")
        
        if metrics['distribution_accuracy'] < 80:
            suggestions.append("• 改进延误分布模拟算法")
        
        if not suggestions:
            suggestions.append("• 当前模型表现良好，可考虑进一步精细化调优")
        
        return "\n   ".join(suggestions)
    
    def run_full_evaluation(self, sample_size: int = 500) -> Dict[str, Any]:
        """
        运行完整的准确率评估
        
        Args:
            sample_size: 样本大小
            
        Returns:
            评估结果
        """
        print("🔍 启动仿真准确率评估...")
        print(f"📊 样本大小: {sample_size}")
        
        # 加载真实数据
        real_data = self.load_real_delay_data()
        
        # 运行仿真
        sim_data = self.run_simulation_for_comparison(sample_size)
        
        # 计算准确率
        metrics = self.calculate_accuracy_metrics(real_data, sim_data)
        
        # 生成报告
        report = self.generate_accuracy_report(metrics)
        print(report)
        
        return {
            'metrics': metrics,
            'report': report,
            'real_data_sample': real_data.head(100),
            'sim_data_sample': sim_data.head(100)
        }

def main():
    """主函数"""
    evaluator = AccuracyEvaluator()
    result = evaluator.run_full_evaluation(sample_size=300)
    
    # 保存结果
    output_dir = Path("output")
    output_dir.mkdir(exist_ok=True)
    
    with open(output_dir / "accuracy_evaluation_report.txt", 'w', encoding='utf-8') as f:
        f.write(result['report'])
    
    print(f"\n💾 详细报告已保存到: {output_dir / 'accuracy_evaluation_report.txt'}")

if __name__ == "__main__":
    main()
