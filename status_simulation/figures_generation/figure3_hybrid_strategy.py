#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
图3：混合预测策略组成
仅展示策略组成的饼图部分，聚焦核心信息。
"""

import matplotlib.pyplot as plt
import os
from pathlib import Path
from matplotlib.patches import Circle

# 设置中文字体，确保中文正常显示
plt.rcParams["font.family"] = ["SimHei"]
plt.rcParams['axes.unicode_minus'] = False  # 解决负号显示问题

def create_strategy_composition_chart():
    """创建仅包含A部分的混合预测策略组成饼图"""
    
    # 创建一个子图，调整尺寸以适应单个饼图
    fig, ax = plt.subplots(figsize=(8, 8))
    
    # 设置一个简洁的居中主标题
    fig.suptitle('图3：混合预测策略组成', 
                 fontsize=16, fontweight='bold', y=0.98)
    
    # --- 混合预测策略组成饼图 ---
    
    # 饼图数据
    sizes = [50, 30, 20]
    labels = ['基于模型的\n预测\n(50%)', '容量\n约束\n(30%)', '历史\n模式\n(20%)']
    colors = ['#FF6B6B', '#4ECDC4', '#45B7D1']
    explode = (0.05, 0.05, 0.05)
    
    # 创建饼图
    wedges, texts, autotexts = ax.pie(sizes, explode=explode, labels=labels, colors=colors,
                                      autopct='%1.0f%%', shadow=True, startangle=90,
                                      textprops={'fontsize': 12, 'fontweight': 'bold'})
    
    # 优化饼图内部文字样式
    for autotext in autotexts:
        autotext.set_color('white')
        autotext.set_fontweight('bold')
        autotext.set_fontsize(12)
    
    # 添加中心圆环，形成Donut Chart效果
    centre_circle = Circle((0, 0), 0.40, fc='white', linewidth=2, edgecolor='black')
    ax.add_patch(centre_circle)
    ax.text(0, 0, '混合\n策略', ha='center', va='center', 
             fontsize=14, fontweight='bold')
    
    # 确保饼图是正圆形
    ax.axis('equal')
    
    # 调整布局以确保标题不会被裁剪
    plt.tight_layout(rect=[0, 0, 1, 0.95])
    
    return fig

if __name__ == "__main__":
    # 创建输出目录
    output_dir = Path(__file__).resolve().parents[2] / 'paper' / 'figures'
    os.makedirs(output_dir, exist_ok=True)
    
    # 生成图表
    fig = create_strategy_composition_chart()
    
    # 定义新的文件名
    file_path_png = os.path.join(output_dir, 'figure3_strategy_composition.png')
    file_path_pdf = os.path.join(output_dir, 'figure3_strategy_composition.pdf')
    
    # 保存为多种格式
    fig.savefig(file_path_png, dpi=300, bbox_inches='tight', facecolor='white')
    fig.savefig(file_path_pdf, bbox_inches='tight', facecolor='white')
    
    # 显示图表
    plt.show()
    
    print(f"✅ 最终版图3 (仅A部分) 已成功生成并保存至 '{output_dir}' 目录！")
