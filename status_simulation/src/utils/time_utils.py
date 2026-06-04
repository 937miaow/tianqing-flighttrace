# -*- coding: utf-8 -*-

import pandas as pd
from datetime import datetime, timedelta
from typing import List, Tuple, Optional
import pytz

def parse_datetime(dt_str: str, format_str: str = None) -> datetime:
    """
    解析日期时间字符串
    
    Args:
        dt_str: 日期时间字符串
        format_str: 格式字符串，如果为None则自动推断
    
    Returns:
        datetime对象
    """
    if format_str:
        return datetime.strptime(dt_str, format_str)
    else:
        return pd.to_datetime(dt_str)

def generate_time_range(start_time: datetime, end_time: datetime, 
                       step_minutes: int = 60) -> List[datetime]:
    """
    生成时间范围列表
    
    Args:
        start_time: 开始时间
        end_time: 结束时间
        step_minutes: 时间步长（分钟）
    
    Returns:
        时间点列表
    """
    time_points = []
    current_time = start_time
    
    while current_time <= end_time:
        time_points.append(current_time)
        current_time += timedelta(minutes=step_minutes)
    
    return time_points

def get_hour_range(base_time: datetime, hours_ahead: int = 24) -> Tuple[datetime, datetime]:
    """
    获取指定时间范围
    
    Args:
        base_time: 基准时间
        hours_ahead: 向前推进的小时数
    
    Returns:
        (开始时间, 结束时间)
    """
    start_time = base_time.replace(minute=0, second=0, microsecond=0)
    end_time = start_time + timedelta(hours=hours_ahead)
    return start_time, end_time

def calculate_delay_minutes(actual_time: datetime, planned_time: datetime) -> float:
    """
    计算延误时长（分钟）
    
    Args:
        actual_time: 实际时间
        planned_time: 计划时间
    
    Returns:
        延误时长（分钟），负数表示提前
    """
    if pd.isna(actual_time) or pd.isna(planned_time):
        return float('nan')
    
    delay_delta = actual_time - planned_time
    return delay_delta.total_seconds() / 60

def is_within_time_window(target_time: datetime, window_start: datetime, 
                         window_end: datetime) -> bool:
    """
    判断目标时间是否在指定时间窗口内
    
    Args:
        target_time: 目标时间
        window_start: 窗口开始时间
        window_end: 窗口结束时间
    
    Returns:
        是否在窗口内
    """
    return window_start <= target_time <= window_end

def round_to_hour(dt: datetime) -> datetime:
    """
    将时间四舍五入到最近的小时
    
    Args:
        dt: 输入时间
    
    Returns:
        四舍五入后的时间
    """
    if dt.minute >= 30:
        return dt.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)
    else:
        return dt.replace(minute=0, second=0, microsecond=0)

def get_time_slot(dt: datetime, slot_minutes: int = 60) -> datetime:
    """
    获取时间所属的时间槽
    
    Args:
        dt: 输入时间
        slot_minutes: 时间槽长度（分钟）
    
    Returns:
        时间槽的开始时间
    """
    minutes_since_midnight = dt.hour * 60 + dt.minute
    slot_number = minutes_since_midnight // slot_minutes
    slot_start_minutes = slot_number * slot_minutes
    
    slot_hour = slot_start_minutes // 60
    slot_minute = slot_start_minutes % 60
    
    return dt.replace(hour=slot_hour, minute=slot_minute, second=0, microsecond=0)

def format_duration(minutes: float) -> str:
    """
    格式化时长显示
    
    Args:
        minutes: 时长（分钟）
    
    Returns:
        格式化的时长字符串
    """
    if pd.isna(minutes):
        return "N/A"
    
    if minutes < 0:
        return f"提前{abs(minutes):.0f}分钟"
    elif minutes == 0:
        return "准点"
    else:
        hours = int(minutes // 60)
        mins = int(minutes % 60)
        if hours > 0:
            return f"延误{hours}小时{mins}分钟"
        else:
            return f"延误{mins}分钟"

def convert_timezone(dt: datetime, from_tz: str = 'UTC', to_tz: str = 'Asia/Shanghai') -> datetime:
    """
    时区转换
    
    Args:
        dt: 输入时间
        from_tz: 源时区
        to_tz: 目标时区
    
    Returns:
        转换后的时间
    """
    if dt.tzinfo is None:
        dt = pytz.timezone(from_tz).localize(dt)
    
    target_tz = pytz.timezone(to_tz)
    return dt.astimezone(target_tz)

def get_business_hours_mask(time_series: pd.Series, 
                           start_hour: int = 6, end_hour: int = 23) -> pd.Series:
    """
    获取营业时间掩码
    
    Args:
        time_series: 时间序列
        start_hour: 营业开始小时
        end_hour: 营业结束小时
    
    Returns:
        布尔掩码序列
    """
    return (time_series.dt.hour >= start_hour) & (time_series.dt.hour <= end_hour)

def calculate_time_features(dt: datetime) -> dict:
    """
    计算时间特征
    
    Args:
        dt: 输入时间
    
    Returns:
        时间特征字典
    """
    import numpy as np
    
    features = {
        'hour': dt.hour,
        'day_of_week': dt.weekday(),
        'day_of_month': dt.day,
        'month': dt.month,
        'quarter': (dt.month - 1) // 3 + 1,
        'is_weekend': dt.weekday() >= 5,
        'is_holiday': False,  # 需要根据实际假期日历设置
        
        # 周期性编码
        'hour_sin': np.sin(2 * np.pi * dt.hour / 24),
        'hour_cos': np.cos(2 * np.pi * dt.hour / 24),
        'dow_sin': np.sin(2 * np.pi * dt.weekday() / 7),
        'dow_cos': np.cos(2 * np.pi * dt.weekday() / 7),
        'month_sin': np.sin(2 * np.pi * dt.month / 12),
        'month_cos': np.cos(2 * np.pi * dt.month / 12),
    }
    
    return features
