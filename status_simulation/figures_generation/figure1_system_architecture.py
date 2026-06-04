#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
图1：系统架构概览
为学术论文设计的简洁、专业的系统架构图。
"""

import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.patches import FancyBboxPatch, ConnectionPatch
import numpy as np
import os
from pathlib import Path

def create_system_architecture_chinese():
    """创建一张系统架构图"""
    
    # --- 全局设置 ---
    # 设置中文字体，确保中文能够正确显示
    plt.rcParams["font.family"] = ["SimHei"]
    plt.rcParams['axes.unicode_minus'] = False  # 解决负号显示问题
    
    # 设置图形和坐标轴
    fig, ax = plt.subplots(1, 1, figsize=(16, 9)) 
    ax.set_xlim(0, 16)
    ax.set_ylim(0, 11)
    ax.axis('off')
    
    # 定义颜色方案 - 专业学术风格
    colors = {
        'input': '#E3F2FD',      # 输入层: 淡蓝色
        'prediction': '#F3E5F5',  # 预测层: 淡紫色  
        'simulation': '#E8F5E8',  # 模拟层: 淡绿色
        'output': '#FFF3E0',      # 输出层: 淡橙色
        'border': '#424242'       # 边框: 深灰色
    }
    
    # --- 绘制各个层级的模块 ---
    
    # 1. 输入层
    input_boxes = [
        {'name': '航班\n计划', 'pos': (1, 8), 'size': (2, 1.2)},
        {'name': '天气\n预报', 'pos': (1, 6.5), 'size': (2, 1.2)},
        {'name': '机场\n容量', 'pos': (1, 5), 'size': (2, 1.2)},
        {'name': '当前\n状态', 'pos': (1, 3.5), 'size': (2, 1.2)}
    ]
    
    # 2. 预测层
    pred_boxes = [
        {'name': 'LightGBM\n容量预测器', 'pos': (4.5, 7), 'size': (2.5, 2)},
        {'name': '特征\n工程', 'pos': (4.5, 4.5), 'size': (2.5, 2)}
    ]
    
    # 3. 模拟层
    sim_boxes = [
        {'name': '24小时\n时步模拟', 'pos': (8.5, 7.5), 'size': (3, 1.8)},
        {'name': '延误\n传播引擎', 'pos': (8.5, 5.5), 'size': (3, 1.8)},
        {'name': '情景\n生成器', 'pos': (8.5, 3.5), 'size': (3, 1.8)}
    ]
    
    # 4. 输出层
    output_boxes = [
        {'name': '航班状态\n预测', 'pos': (13, 8), 'size': (2.5, 1.2)},
        {'name': '延误分析\n与指标', 'pos': (13, 6.5), 'size': (2.5, 1.2)},
        {'name': '性能\n报告', 'pos': (13, 5), 'size': (2.5, 1.2)},
        {'name': '决策\n支持', 'pos': (13, 3.5), 'size': (2.5, 1.2)}
    ]
    
    # 循环绘制所有方块
    all_boxes = [
        (input_boxes, colors['input']),
        (pred_boxes, colors['prediction']),
        (sim_boxes, colors['simulation']),
        (output_boxes, colors['output'])
    ]
    
    for box_list, color in all_boxes:
        for box in box_list:
            rect = FancyBboxPatch(
                box['pos'], box['size'][0], box['size'][1],
                boxstyle="round,pad=0.1",
                facecolor=color,
                edgecolor=colors['border'],
                linewidth=1.5
            )
            ax.add_patch(rect)
            ax.text(box['pos'][0] + box['size'][0]/2, box['pos'][1] + box['size'][1]/2,
                    box['name'], ha='center', va='center', fontsize=10, fontweight='bold')

    # --- 绘制数据流箭头 ---
    arrows = [
        # 输入 -> 预测
        ((3, 8.6), (4.5, 8)),
        ((3, 7.1), (4.5, 8)),
        ((3, 5.6), (4.5, 5.5)),
        ((3, 4.1), (4.5, 5.5)),
        
        # 预测 -> 模拟
        ((7, 8), (8.5, 8.4)),
        ((7, 5.5), (8.5, 6.4)),
        ((7, 5.5), (8.5, 4.4)),
        
        # 模拟 -> 输出
        ((11.5, 8.4), (13, 8.6)),
        ((11.5, 6.4), (13, 7.1)),
        ((11.5, 4.4), (13, 5.6)),
        ((11.5, 4.4), (13, 4.1))
    ]
    
    for start, end in arrows:
        arrow = ConnectionPatch(start, end, "data", "data",
                              arrowstyle="->", shrinkA=5, shrinkB=5,
                              mutation_scale=20, fc=colors['border'], 
                              ec=colors['border'], linewidth=1.5)
        ax.add_patch(arrow)
    
    # --- 添加层级标题 ---
    layer_y_pos = 10.5 # 标题的Y轴位置
    ax.text(2, layer_y_pos, '输入层', ha='center', va='center', 
            fontsize=12, fontweight='bold', color=colors['border'])
    ax.text(5.75, layer_y_pos, '预测层', ha='center', va='center', 
            fontsize=12, fontweight='bold', color=colors['border'])
    ax.text(10, layer_y_pos, '模拟层', ha='center', va='center', 
            fontsize=12, fontweight='bold', color=colors['border'])
    ax.text(14.25, layer_y_pos, '输出层', ha='center', va='center', 
            fontsize=12, fontweight='bold', color=colors['border'])
    
    plt.tight_layout(pad=0.5)
    return fig

if __name__ == "__main__":
    fig = create_system_architecture_chinese()
    
    # 定义输出目录和文件名
    output_dir = Path(__file__).resolve().parents[2] / 'paper' / 'figures'
    os.makedirs(output_dir, exist_ok=True)
    output_filename_base = os.path.join(output_dir, 'figure1_system_architecture')
    
    # 保存为PNG和PDF格式
    fig.savefig(f'{output_filename_base}.png', 
                dpi=300, bbox_inches='tight', facecolor='white')
    fig.savefig(f'{output_filename_base}.pdf', 
                bbox_inches='tight', facecolor='white')
    
     
    print(f"✅ 系统架构图已成功保存至 '{output_dir}' 目录！")
