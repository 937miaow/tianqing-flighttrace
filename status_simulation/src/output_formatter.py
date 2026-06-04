# -*- coding: utf-8 -*-

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional, Any
import logging
import json
import os
from pathlib import Path
from enum import Enum

from utils import config
from utils.time_utils import *

logger = logging.getLogger(__name__)

class OutputFormat(Enum):
    """输出格式枚举"""
    CSV = "csv"
    JSON = "json"
    EXCEL = "excel"
    HTML = "html"

class ReportType(Enum):
    """报告类型枚举"""
    SIMULATION_RESULTS = "simulation_results"      # 仿真结果
    DELAY_ANALYSIS = "delay_analysis"              # 延误分析
    CAPACITY_ANALYSIS = "capacity_analysis"        # 容量分析
    CONFLICT_ANALYSIS = "conflict_analysis"        # 冲突分析
    PERFORMANCE_SUMMARY = "performance_summary"    # 性能摘要
    EXECUTIVE_SUMMARY = "executive_summary"        # 执行摘要

class OutputFormatter:
    """
    专业级输出格式化器
    
    核心功能：
    1. 多格式输出支持（CSV、JSON、Excel、HTML）
    2. 标准化报告生成
    3. 数据可视化准备
    4. 结果验证和质量检查
    
    技术特点：
    - 多样性：支持多种输出格式
    - 标准化：统一的数据格式规范
    - 可读性：生成易于理解的报告
    - 可扩展：易于添加新的输出格式
    """
    
    def __init__(self, output_dir: str = "output"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # 创建子目录
        (self.output_dir / "simulations").mkdir(exist_ok=True)
        (self.output_dir / "reports").mkdir(exist_ok=True)
        (self.output_dir / "scenarios").mkdir(exist_ok=True)
        
        logger.info(f"输出格式化器初始化完成，输出目录: {self.output_dir}")
    
    def format_simulation_results(self,
                                simulation_results: Dict[str, Any],
                                output_format: OutputFormat = OutputFormat.CSV,
                                filename_prefix: str = "simulation") -> Dict[str, str]:
        """
        格式化仿真结果
        
        Args:
            simulation_results: 仿真结果字典
            output_format: 输出格式
            filename_prefix: 文件名前缀
        
        Returns:
            输出文件路径字典
        """
        logger.info(f"格式化仿真结果，格式: {output_format.value}")
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_files = {}
        
        # 格式化主要仿真结果
        if 'simulation_results' in simulation_results:
            flights_df = simulation_results['simulation_results']
            filename = f"{filename_prefix}_flights_{timestamp}"
            
            file_path = self._save_dataframe(
                flights_df, filename, output_format, "simulations"
            )
            output_files['flights'] = file_path
        
        # 格式化容量利用率
        if 'capacity_utilization' in simulation_results:
            capacity_df = simulation_results['capacity_utilization']
            filename = f"{filename_prefix}_capacity_{timestamp}"
            
            file_path = self._save_dataframe(
                capacity_df, filename, output_format, "simulations"
            )
            output_files['capacity'] = file_path
        
        # 格式化延误分析
        if 'delay_analysis' in simulation_results:
            delay_data = simulation_results['delay_analysis']
            filename = f"{filename_prefix}_delay_analysis_{timestamp}"
            
            file_path = self._save_analysis_data(
                delay_data, filename, output_format, "reports"
            )
            output_files['delay_analysis'] = file_path
        
        # 格式化性能指标
        if 'performance_metrics' in simulation_results:
            performance_data = simulation_results['performance_metrics']
            filename = f"{filename_prefix}_performance_{timestamp}"
            
            file_path = self._save_analysis_data(
                performance_data, filename, output_format, "reports"
            )
            output_files['performance'] = file_path
        
        logger.info(f"仿真结果格式化完成，生成 {len(output_files)} 个文件")
        return output_files
    
    def generate_report(self,
                       simulation_results: Dict[str, Any],
                       report_type: ReportType = ReportType.EXECUTIVE_SUMMARY,
                       output_format: OutputFormat = OutputFormat.HTML) -> str:
        """
        生成标准化报告
        
        Args:
            simulation_results: 仿真结果
            report_type: 报告类型
            output_format: 输出格式
        
        Returns:
            报告文件路径
        """
        logger.info(f"生成报告: {report_type.value}")
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        if report_type == ReportType.EXECUTIVE_SUMMARY:
            return self._generate_executive_summary(simulation_results, output_format, timestamp)
        elif report_type == ReportType.DELAY_ANALYSIS:
            return self._generate_delay_analysis_report(simulation_results, output_format, timestamp)
        elif report_type == ReportType.CAPACITY_ANALYSIS:
            return self._generate_capacity_analysis_report(simulation_results, output_format, timestamp)
        elif report_type == ReportType.PERFORMANCE_SUMMARY:
            return self._generate_performance_summary(simulation_results, output_format, timestamp)
        else:
            logger.warning(f"不支持的报告类型: {report_type.value}")
            return self._generate_executive_summary(simulation_results, output_format, timestamp)
    
    def _save_dataframe(self,
                       df: pd.DataFrame,
                       filename: str,
                       output_format: OutputFormat,
                       subdir: str) -> str:
        """保存数据框到文件"""
        file_path = self.output_dir / subdir / f"{filename}.{output_format.value}"
        
        if output_format == OutputFormat.CSV:
            df.to_csv(file_path, index=False, encoding='utf-8-sig')
        elif output_format == OutputFormat.JSON:
            df.to_json(file_path, orient='records', date_format='iso', force_ascii=False, indent=2)
        elif output_format == OutputFormat.EXCEL:
            df.to_excel(file_path, index=False, engine='openpyxl')
        else:
            # 默认使用CSV
            df.to_csv(file_path.with_suffix('.csv'), index=False, encoding='utf-8-sig')
        
        return str(file_path)
    
    def _save_analysis_data(self,
                           data: Dict[str, Any],
                           filename: str,
                           output_format: OutputFormat,
                           subdir: str) -> str:
        """保存分析数据到文件"""
        file_path = self.output_dir / subdir / f"{filename}.{output_format.value}"
        
        if output_format == OutputFormat.JSON:
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2, default=str)
        elif output_format == OutputFormat.CSV:
            # 将字典数据转换为DataFrame
            df = self._dict_to_dataframe(data)
            df.to_csv(file_path.with_suffix('.csv'), index=False, encoding='utf-8-sig')
        else:
            # 默认使用JSON
            with open(file_path.with_suffix('.json'), 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2, default=str)
        
        return str(file_path)
    
    def _dict_to_dataframe(self, data: Dict[str, Any]) -> pd.DataFrame:
        """将字典数据转换为DataFrame"""
        rows = []
        
        def flatten_dict(d, parent_key='', sep='_'):
            items = []
            for k, v in d.items():
                new_key = f"{parent_key}{sep}{k}" if parent_key else k
                if isinstance(v, dict):
                    items.extend(flatten_dict(v, new_key, sep=sep).items())
                else:
                    items.append((new_key, v))
            return dict(items)
        
        flattened = flatten_dict(data)
        rows.append(flattened)
        
        return pd.DataFrame(rows)
    
    def _generate_executive_summary(self,
                                  simulation_results: Dict[str, Any],
                                  output_format: OutputFormat,
                                  timestamp: str) -> str:
        """生成执行摘要报告"""
        summary_data = {
            'report_title': '航班运行状态仿真 - 执行摘要',
            'generation_time': datetime.now().isoformat(),
            'simulation_metadata': simulation_results.get('simulation_metadata', {}),
            'key_metrics': simulation_results.get('performance_metrics', {}),
            'delay_summary': simulation_results.get('delay_analysis', {}).get('summary', {}),
            'recommendations': self._generate_recommendations(simulation_results)
        }
        
        filename = f"executive_summary_{timestamp}"
        
        if output_format == OutputFormat.HTML:
            return self._generate_html_report(summary_data, filename)
        else:
            return self._save_analysis_data(summary_data, filename, output_format, "reports")
    
    def _generate_delay_analysis_report(self,
                                      simulation_results: Dict[str, Any],
                                      output_format: OutputFormat,
                                      timestamp: str) -> str:
        """生成延误分析报告"""
        delay_data = simulation_results.get('delay_analysis', {})
        
        report_data = {
            'report_title': '延误分析详细报告',
            'generation_time': datetime.now().isoformat(),
            'delay_analysis': delay_data,
            'bottleneck_analysis': simulation_results.get('bottleneck_analysis', {}),
            'recommendations': self._generate_delay_recommendations(delay_data)
        }
        
        filename = f"delay_analysis_report_{timestamp}"
        return self._save_analysis_data(report_data, filename, output_format, "reports")
    
    def _generate_capacity_analysis_report(self,
                                         simulation_results: Dict[str, Any],
                                         output_format: OutputFormat,
                                         timestamp: str) -> str:
        """生成容量分析报告"""
        capacity_df = simulation_results.get('capacity_utilization', pd.DataFrame())
        
        # 计算容量统计
        capacity_stats = {}
        if not capacity_df.empty:
            capacity_stats = {
                'avg_departure_utilization': capacity_df['departure_utilization'].mean(),
                'max_departure_utilization': capacity_df['departure_utilization'].max(),
                'avg_arrival_utilization': capacity_df['arrival_utilization'].mean(),
                'max_arrival_utilization': capacity_df['arrival_utilization'].max(),
                'peak_hours': capacity_df.groupby(capacity_df['timestamp'].dt.hour)['departure_utilization'].mean().to_dict()
            }
        
        report_data = {
            'report_title': '容量分析详细报告',
            'generation_time': datetime.now().isoformat(),
            'capacity_statistics': capacity_stats,
            'bottleneck_analysis': simulation_results.get('bottleneck_analysis', {}),
            'recommendations': self._generate_capacity_recommendations(capacity_stats)
        }
        
        filename = f"capacity_analysis_report_{timestamp}"
        return self._save_analysis_data(report_data, filename, output_format, "reports")
    
    def _generate_performance_summary(self,
                                    simulation_results: Dict[str, Any],
                                    output_format: OutputFormat,
                                    timestamp: str) -> str:
        """生成性能摘要报告"""
        performance_data = simulation_results.get('performance_metrics', {})
        
        report_data = {
            'report_title': '系统性能摘要报告',
            'generation_time': datetime.now().isoformat(),
            'performance_metrics': performance_data,
            'system_efficiency': performance_data.get('system_efficiency', 0),
            'on_time_performance': performance_data.get('on_time_performance', 0),
            'recommendations': self._generate_performance_recommendations(performance_data)
        }
        
        filename = f"performance_summary_{timestamp}"
        return self._save_analysis_data(report_data, filename, output_format, "reports")
    
    def _generate_html_report(self, data: Dict[str, Any], filename: str) -> str:
        """生成HTML格式报告"""
        html_content = f"""
        <!DOCTYPE html>
        <html lang="zh-CN">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>{data.get('report_title', '仿真报告')}</title>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 20px; }}
                .header {{ background-color: #f0f0f0; padding: 20px; border-radius: 5px; }}
                .section {{ margin: 20px 0; padding: 15px; border: 1px solid #ddd; border-radius: 5px; }}
                .metric {{ display: inline-block; margin: 10px; padding: 10px; background-color: #e9f4ff; border-radius: 3px; }}
                table {{ border-collapse: collapse; width: 100%; }}
                th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
                th {{ background-color: #f2f2f2; }}
            </style>
        </head>
        <body>
            <div class="header">
                <h1>{data.get('report_title', '仿真报告')}</h1>
                <p>生成时间: {data.get('generation_time', '')}</p>
            </div>
            
            <div class="section">
                <h2>关键指标</h2>
                {self._format_metrics_html(data.get('key_metrics', {}))}
            </div>
            
            <div class="section">
                <h2>延误摘要</h2>
                {self._format_delay_summary_html(data.get('delay_summary', {}))}
            </div>
            
            <div class="section">
                <h2>建议措施</h2>
                {self._format_recommendations_html(data.get('recommendations', []))}
            </div>
        </body>
        </html>
        """
        
        file_path = self.output_dir / "reports" / f"{filename}.html"
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        return str(file_path)
    
    def _format_metrics_html(self, metrics: Dict[str, Any]) -> str:
        """格式化指标为HTML"""
        html = ""
        for key, value in metrics.items():
            if isinstance(value, float):
                if 'rate' in key or 'performance' in key:
                    formatted_value = f"{value:.2%}"
                else:
                    formatted_value = f"{value:.2f}"
            else:
                formatted_value = str(value)
            
            html += f'<div class="metric"><strong>{key}:</strong> {formatted_value}</div>'
        
        return html
    
    def _format_delay_summary_html(self, delay_summary: Dict[str, Any]) -> str:
        """格式化延误摘要为HTML"""
        if not delay_summary:
            return "<p>无延误数据</p>"
        
        html = f"""
        <p>总航班数: {delay_summary.get('total_flights', 0)}</p>
        <p>延误航班数: {delay_summary.get('delayed_flights', 0)}</p>
        <p>延误率: {delay_summary.get('delay_rate', 0):.2%}</p>
        <p>平均延误: {delay_summary.get('avg_delay_minutes', 0):.1f} 分钟</p>
        """
        
        return html
    
    def _format_recommendations_html(self, recommendations: List[str]) -> str:
        """格式化建议为HTML"""
        if not recommendations:
            return "<p>无特殊建议</p>"
        
        html = "<ul>"
        for rec in recommendations:
            html += f"<li>{rec}</li>"
        html += "</ul>"
        
        return html
    
    def _generate_recommendations(self, simulation_results: Dict[str, Any]) -> List[str]:
        """生成建议措施"""
        recommendations = []
        
        performance = simulation_results.get('performance_metrics', {})
        delay_analysis = simulation_results.get('delay_analysis', {})
        
        # 基于准点率的建议
        otp = performance.get('on_time_performance', 1.0)
        if otp < 0.8:
            recommendations.append("准点率较低，建议优化航班调度和容量分配")
        
        # 基于延误情况的建议
        avg_delay = performance.get('average_delay', 0)
        if avg_delay > 30:
            recommendations.append("平均延误较高，建议加强延误预防和管理")
        
        # 基于容量利用率的建议
        capacity_util = performance.get('capacity_utilization', 0)
        if capacity_util > 0.9:
            recommendations.append("容量利用率过高，建议考虑扩容或优化流量分配")
        
        if not recommendations:
            recommendations.append("系统运行状况良好，继续保持当前运营策略")
        
        return recommendations
    
    def _generate_delay_recommendations(self, delay_data: Dict[str, Any]) -> List[str]:
        """生成延误相关建议"""
        recommendations = []
        
        summary = delay_data.get('summary', {})
        delay_rate = summary.get('delay_rate', 0)
        
        if delay_rate > 0.3:
            recommendations.append("延误率过高，需要重点关注延误原因分析")
        
        by_reason = delay_data.get('by_reason', {})
        if 'capacity_constraint' in by_reason and by_reason['capacity_constraint'] > 10:
            recommendations.append("容量约束是主要延误原因，建议优化容量配置")
        
        return recommendations
    
    def _generate_capacity_recommendations(self, capacity_stats: Dict[str, Any]) -> List[str]:
        """生成容量相关建议"""
        recommendations = []
        
        max_util = capacity_stats.get('max_departure_utilization', 0)
        if max_util > 0.95:
            recommendations.append("峰值容量利用率过高，建议增加备用容量")
        
        return recommendations
    
    def _generate_performance_recommendations(self, performance_data: Dict[str, Any]) -> List[str]:
        """生成性能相关建议"""
        recommendations = []
        
        efficiency = performance_data.get('system_efficiency', 1.0)
        if efficiency < 0.85:
            recommendations.append("系统效率偏低，建议全面优化运营流程")
        
        return recommendations
