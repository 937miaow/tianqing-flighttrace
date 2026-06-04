#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
图2：多场景性能对比
精简并美化后的核心性能指标对比图。
"""

import matplotlib.pyplot as plt
import numpy as np
import os
from pathlib import Path

# 设置中文字体，确保图表中的中文能够正常显示
plt.rcParams["font.family"] = ["SimHei"]
plt.rcParams['axes.unicode_minus'] = False  # 解决负号显示问题

def create_performance_comparison_chart():
    """创建仅包含前两个核心指标的性能对比图"""
    
    # --- 数据准备 ---
    # 场景名称
    scenarios = ['正常运营', '机场关闭', '大规模取消']
    
    # 核心性能指标数据
    delay_rates = [18.0, 92.04, 91.78]  # 延误率 (%)
    avg_delays = [51.6, 168.4, 139.5]   # 平均延误时间 (分钟)
    
    # --- 图表设置 ---
    # 使用与饼图一致的颜色方案
    colors = ['#FF6B6B', '#4ECDC4', '#45B7D1']
    
    # 创建一个1行2列的子图布局，并调整画布大小
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 6))
    
    # 设置一个统一的主标题
    fig.suptitle('图2：多场景核心性能对比', fontsize=18, fontweight='bold')
    
    # --- 辅助函数：在柱状图上添加数据标签 ---
    def add_labels(ax, bars, values, unit, offset):
        """在每个柱子上方添加带单位的数值标签"""
        for bar, value in zip(bars, values):
            height = bar.get_height()
            label_text = f'{value:.1f}{unit}' # 格式化标签文本
            ax.text(
                bar.get_x() + bar.get_width() / 2.0, 
                height + offset, 
                label_text, 
                ha='center', 
                va='bottom', 
                fontsize=10, 
                fontweight='bold',
                color='#333'
            )

    # --- 图表A: 延误率对比 ---
    bars1 = ax1.bar(scenarios, delay_rates, color=colors)
    ax1.set_title('A) 延误率对比', fontsize=14, fontweight='bold')
    ax1.set_ylabel('延误率 (%)', fontsize=12)
    ax1.set_ylim(0, 110)  # 设置Y轴范围，留出顶部空间
    ax1.grid(axis='y', linestyle='--', alpha=0.7) # 添加水平网格线
    ax1.set_facecolor('#F8F9FA') # 设置淡淡的背景色
    add_labels(ax1, bars1, delay_rates, '%', 2)

    # --- 图表B: 平均延误时间对比 ---
    bars2 = ax2.bar(scenarios, avg_delays, color=colors)
    ax2.set_title('B) 平均延误时间对比', fontsize=14, fontweight='bold')
    ax2.set_ylabel('平均延误 (分钟)', fontsize=12)
    ax2.set_ylim(0, 200) # 设置Y轴范围
    ax2.grid(axis='y', linestyle='--', alpha=0.7)
    ax2.set_facecolor('#F8F9FA')
    add_labels(ax2, bars2, avg_delays, ' min', 4)

    # 自动调整布局，防止标签重叠
    plt.tight_layout(rect=[0, 0, 1, 0.95])
    
    return fig

if __name__ == "__main__":
    # 创建输出目录
    output_dir = Path(__file__).resolve().parents[2] / 'paper' / 'figures'
    os.makedirs(output_dir, exist_ok=True)
    
    # 生成图表
    fig = create_performance_comparison_chart()
    
    # 定义新的文件名
    file_path_png = os.path.join(output_dir, 'figure2_scenario_comparison.png')
    file_path_pdf = os.path.join(output_dir, 'figure2_scenario_comparison.pdf')
    
    # 保存为多种格式
    fig.savefig(file_path_png, dpi=300, bbox_inches='tight', facecolor='white')
    fig.savefig(file_path_pdf, bbox_inches='tight', facecolor='white')
    
    # 显示图表
    plt.show()
    
    print(f"✅ 美化版图2已成功生成并保存至 '{output_dir}' 目录！")
