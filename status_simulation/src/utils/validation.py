# -*- coding: utf-8 -*-

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import List, Dict, Tuple, Optional, Any
import logging

# 设置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DataValidator:
    """数据验证器类"""
    
    def __init__(self):
        self.validation_results = {}
    
    def validate_flight_schedule(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        验证航班计划数据
        
        Args:
            df: 航班计划数据框
        
        Returns:
            验证结果字典
        """
        results = {
            'is_valid': True,
            'errors': [],
            'warnings': [],
            'statistics': {}
        }
        
        # 必需字段检查
        required_columns = [
            '航班号', '机尾号', '计划起飞站四字码', '计划到达站四字码',
            '计划离港时间', '计划到港时间'
        ]
        
        missing_columns = [col for col in required_columns if col not in df.columns]
        if missing_columns:
            results['errors'].append(f"缺少必需字段: {missing_columns}")
            results['is_valid'] = False
        
        # 数据类型检查
        if '计划离港时间' in df.columns:
            try:
                df['计划离港时间'] = pd.to_datetime(df['计划离港时间'])
            except Exception as e:
                results['errors'].append(f"计划离港时间格式错误: {e}")
                results['is_valid'] = False
        
        if '计划到港时间' in df.columns:
            try:
                df['计划到港时间'] = pd.to_datetime(df['计划到港时间'])
            except Exception as e:
                results['errors'].append(f"计划到港时间格式错误: {e}")
                results['is_valid'] = False
        
        # 逻辑一致性检查
        if '计划离港时间' in df.columns and '计划到港时间' in df.columns:
            invalid_times = df['计划离港时间'] >= df['计划到港时间']
            if invalid_times.any():
                results['warnings'].append(f"发现{invalid_times.sum()}条记录的到港时间早于或等于离港时间")
        
        # 数据完整性检查
        for col in required_columns:
            if col in df.columns:
                null_count = df[col].isnull().sum()
                if null_count > 0:
                    results['warnings'].append(f"字段{col}有{null_count}个空值")

        # 机尾号数据质量检查
        if '机尾号' in df.columns:
            invalid_aircraft_ids = df[df['机尾号'].isin(['-', '', 'N/A', 'NULL'])]
            if len(invalid_aircraft_ids) > 0:
                results['warnings'].append(f"发现{len(invalid_aircraft_ids)}条记录的机尾号无效")

        # 机场代码格式检查
        for airport_col in ['计划起飞站四字码', '计划到达站四字码']:
            if airport_col in df.columns:
                # 检查机场代码长度（应该是4位ICAO代码）
                invalid_codes = df[df[airport_col].str.len() != 4]
                if len(invalid_codes) > 0:
                    results['warnings'].append(f"发现{len(invalid_codes)}条记录的{airport_col}格式不正确")

        # 航班号格式检查
        if '航班号' in df.columns:
            # 检查航班号是否为空或格式异常
            invalid_flight_numbers = df[df['航班号'].str.len() < 3]
            if len(invalid_flight_numbers) > 0:
                results['warnings'].append(f"发现{len(invalid_flight_numbers)}条记录的航班号格式异常")

        # 时间合理性检查
        if '计划离港时间' in df.columns and '计划到港时间' in df.columns:
            # 检查飞行时间是否合理（不超过24小时）
            flight_duration = (df['计划到港时间'] - df['计划离港时间']).dt.total_seconds() / 3600
            unreasonable_duration = (flight_duration > 24) | (flight_duration < 0.5)
            if unreasonable_duration.any():
                results['warnings'].append(f"发现{unreasonable_duration.sum()}条记录的飞行时间不合理")
        
        # 统计信息
        results['statistics'] = {
            'total_flights': len(df),
            'unique_aircraft': df['机尾号'].nunique() if '机尾号' in df.columns else 0,
            'unique_airports': len(set(df['计划起飞站四字码'].unique()) | 
                                 set(df['计划到达站四字码'].unique())) if all(col in df.columns for col in ['计划起飞站四字码', '计划到达站四字码']) else 0,
            'time_range': self._get_time_range(df) if '计划离港时间' in df.columns else None
        }
        
        return results
    
    def validate_capacity_predictions(self, predictions: Dict[str, Any]) -> Dict[str, Any]:
        """
        验证容量预测数据
        
        Args:
            predictions: 容量预测结果
        
        Returns:
            验证结果字典
        """
        results = {
            'is_valid': True,
            'errors': [],
            'warnings': [],
            'statistics': {}
        }
        
        # 检查必需字段
        required_keys = ['airport_icao', 'timestamp', 'departure_capacity', 'arrival_capacity']
        
        if isinstance(predictions, dict):
            for key in required_keys:
                if key not in predictions:
                    results['errors'].append(f"缺少必需字段: {key}")
                    results['is_valid'] = False
        
        # 检查容量值的合理性
        if 'departure_capacity' in predictions:
            dep_cap = predictions['departure_capacity']
            if not isinstance(dep_cap, (int, float)) or dep_cap < 0:
                results['errors'].append("离港容量必须为非负数值")
                results['is_valid'] = False
            elif dep_cap > 200:  # 假设单小时最大容量不超过200架次
                results['warnings'].append(f"离港容量异常高: {dep_cap}")
        
        if 'arrival_capacity' in predictions:
            arr_cap = predictions['arrival_capacity']
            if not isinstance(arr_cap, (int, float)) or arr_cap < 0:
                results['errors'].append("进港容量必须为非负数值")
                results['is_valid'] = False
            elif arr_cap > 200:
                results['warnings'].append(f"进港容量异常高: {arr_cap}")
        
        return results
    
    def validate_simulation_input(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        验证仿真输入数据
        
        Args:
            input_data: 仿真输入数据
        
        Returns:
            验证结果字典
        """
        results = {
            'is_valid': True,
            'errors': [],
            'warnings': [],
            'statistics': {}
        }
        
        # 检查必需组件
        required_components = ['flight_schedule', 'scenario_config']
        
        for component in required_components:
            if component not in input_data:
                results['errors'].append(f"缺少必需组件: {component}")
                results['is_valid'] = False
        
        # 验证各组件
        if 'flight_schedule' in input_data:
            flight_validation = self.validate_flight_schedule(input_data['flight_schedule'])
            if not flight_validation['is_valid']:
                results['errors'].extend([f"航班计划验证失败: {err}" for err in flight_validation['errors']])
                results['is_valid'] = False
            results['warnings'].extend([f"航班计划警告: {warn}" for warn in flight_validation['warnings']])
        
        if 'capacity_predictions' in input_data:
            cap_validation = self.validate_capacity_predictions(input_data['capacity_predictions'])
            if not cap_validation['is_valid']:
                results['errors'].extend([f"容量预测验证失败: {err}" for err in cap_validation['errors']])
                results['is_valid'] = False
            results['warnings'].extend([f"容量预测警告: {warn}" for warn in cap_validation['warnings']])
        
        return results
    
    def _get_time_range(self, df: pd.DataFrame) -> Dict[str, str]:
        """获取时间范围"""
        if '计划离港时间' in df.columns:
            min_time = df['计划离港时间'].min()
            max_time = df['计划离港时间'].max()
            return {
                'start': min_time.strftime('%Y-%m-%d %H:%M:%S'),
                'end': max_time.strftime('%Y-%m-%d %H:%M:%S'),
                'duration_hours': (max_time - min_time).total_seconds() / 3600
            }
        return {}
    
    def check_data_consistency(self, flight_df: pd.DataFrame, 
                             capacity_df: pd.DataFrame) -> Dict[str, Any]:
        """
        检查航班数据和容量数据的一致性
        
        Args:
            flight_df: 航班数据
            capacity_df: 容量数据
        
        Returns:
            一致性检查结果
        """
        results = {
            'is_consistent': True,
            'issues': [],
            'recommendations': []
        }
        
        # 检查时间范围一致性
        if '计划离港时间' in flight_df.columns and 'timestamp' in capacity_df.columns:
            flight_time_range = (flight_df['计划离港时间'].min(), flight_df['计划离港时间'].max())
            capacity_time_range = (capacity_df['timestamp'].min(), capacity_df['timestamp'].max())
            
            if flight_time_range[0] < capacity_time_range[0] or flight_time_range[1] > capacity_time_range[1]:
                results['issues'].append("航班时间范围超出容量预测范围")
                results['is_consistent'] = False
                results['recommendations'].append("扩展容量预测的时间范围")
        
        # 检查机场覆盖一致性
        if '计划起飞站四字码' in flight_df.columns and 'airport_icao' in capacity_df.columns:
            flight_airports = set(flight_df['计划起飞站四字码'].unique()) | set(flight_df['计划到达站四字码'].unique())
            capacity_airports = set(capacity_df['airport_icao'].unique())
            
            missing_airports = flight_airports - capacity_airports
            if missing_airports:
                results['issues'].append(f"以下机场缺少容量预测: {missing_airports}")
                results['is_consistent'] = False
                results['recommendations'].append("为缺失机场添加容量预测")
        
        return results

def validate_file_exists(file_path: str) -> bool:
    """检查文件是否存在"""
    from pathlib import Path
    return Path(file_path).exists()

def validate_model_files(model_paths: List[str]) -> Dict[str, bool]:
    """验证模型文件是否存在"""
    return {path: validate_file_exists(path) for path in model_paths}

def clean_flight_data(df: pd.DataFrame) -> pd.DataFrame:
    """
    清洗航班数据

    Args:
        df: 原始航班数据

    Returns:
        清洗后的航班数据
    """
    cleaned_df = df.copy()

    # 处理机尾号缺失值
    if '机尾号' in cleaned_df.columns:
        # 将无效的机尾号替换为生成的ID
        invalid_mask = cleaned_df['机尾号'].isin(['-', '', 'N/A', 'NULL']) | cleaned_df['机尾号'].isnull()
        if invalid_mask.any():
            logger.warning(f"发现{invalid_mask.sum()}条记录的机尾号无效，将生成临时ID")
            # 生成临时机尾号
            for idx in cleaned_df[invalid_mask].index:
                cleaned_df.loc[idx, '机尾号'] = f"TEMP_{idx:06d}"

    # 处理时间数据
    time_columns = ['计划离港时间', '计划到港时间']
    for col in time_columns:
        if col in cleaned_df.columns:
            # 确保时间格式正确
            cleaned_df[col] = pd.to_datetime(cleaned_df[col], errors='coerce')

            # 移除时间无效的记录
            invalid_time_mask = cleaned_df[col].isnull()
            if invalid_time_mask.any():
                logger.warning(f"移除{invalid_time_mask.sum()}条{col}无效的记录")
                cleaned_df = cleaned_df[~invalid_time_mask]

    # 修正不合理的飞行时间
    if '计划离港时间' in cleaned_df.columns and '计划到港时间' in cleaned_df.columns:
        # 移除到港时间早于离港时间的记录
        invalid_logic = cleaned_df['计划离港时间'] >= cleaned_df['计划到港时间']
        if invalid_logic.any():
            logger.warning(f"移除{invalid_logic.sum()}条时间逻辑错误的记录")
            cleaned_df = cleaned_df[~invalid_logic]

        # 修正异常长的飞行时间（超过24小时的设为24小时）
        flight_duration = (cleaned_df['计划到港时间'] - cleaned_df['计划离港时间']).dt.total_seconds() / 3600
        long_flight_mask = flight_duration > 24
        if long_flight_mask.any():
            logger.warning(f"修正{long_flight_mask.sum()}条异常长飞行时间的记录")
            cleaned_df.loc[long_flight_mask, '计划到港时间'] = (
                cleaned_df.loc[long_flight_mask, '计划离港时间'] + timedelta(hours=24)
            )

    # 标准化机场代码
    for airport_col in ['计划起飞站四字码', '计划到达站四字码']:
        if airport_col in cleaned_df.columns:
            # 转换为大写
            cleaned_df[airport_col] = cleaned_df[airport_col].str.upper()

            # 移除长度不是4的机场代码记录
            invalid_airport = cleaned_df[airport_col].str.len() != 4
            if invalid_airport.any():
                logger.warning(f"移除{invalid_airport.sum()}条{airport_col}格式错误的记录")
                cleaned_df = cleaned_df[~invalid_airport]

    # 重置索引
    cleaned_df = cleaned_df.reset_index(drop=True)

    logger.info(f"数据清洗完成：原始{len(df)}条记录，清洗后{len(cleaned_df)}条记录")

    return cleaned_df

def validate_and_clean_data(df: pd.DataFrame, data_type: str = "flight") -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """
    验证并清洗数据

    Args:
        df: 输入数据
        data_type: 数据类型 ("flight", "weather", "capacity")

    Returns:
        清洗后的数据和验证结果
    """
    validator = DataValidator()

    if data_type == "flight":
        # 验证航班数据
        validation_results = validator.validate_flight_schedule(df)

        # 如果验证通过或只有警告，进行数据清洗
        if validation_results['is_valid']:
            cleaned_df = clean_flight_data(df)
            return cleaned_df, validation_results
        else:
            logger.error("数据验证失败，无法进行清洗")
            return df, validation_results

    else:
        # 其他类型数据的基本验证
        validation_results = {
            'is_valid': True,
            'errors': [],
            'warnings': [],
            'statistics': {'total_records': len(df)}
        }
        return df, validation_results

def log_validation_results(results: Dict[str, Any], component_name: str):
    """记录验证结果"""
    if results['is_valid']:
        logger.info(f"{component_name} 验证通过")
    else:
        logger.error(f"{component_name} 验证失败:")
        for error in results['errors']:
            logger.error(f"  - {error}")

    if results['warnings']:
        logger.warning(f"{component_name} 警告:")
        for warning in results['warnings']:
            logger.warning(f"  - {warning}")
