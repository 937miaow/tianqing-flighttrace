#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
航班状态仿真系统 - 统一启动入口
Flight Status Simulation System - Unified Entry Point

这是唯一推荐的启动入口，提供清晰的功能选择界面。
"""

import sys
import os
import argparse
from pathlib import Path

def show_welcome():
    """显示欢迎界面"""
    print("🛫 航班状态仿真系统")
    print("📅 任务2 - 24小时仿真推演模型")
    print("="*60)
    print()

def show_usage_guide():
    """显示使用指南"""
    print("📚 使用指南:")
    print()
    print("🎯 主要功能:")
    print("  1. 24小时航班运行状态仿真推演")
    print("  2. 支持正常运行、突发停止起降、大面积取消三种核心场景")
    print("  3. 基于任务1真实数据和LightGBM模型")
    print("  4. 混合策略延误预测（模型+容量+历史）")
    print()
    print("🚀 快速开始:")
    print("  # 正常场景仿真")
    print("  python run.py --mode simulation --scenario normal")
    print()
    print("  # 突发停止起降场景")
    print("  python run.py --mode simulation --scenario airport_closure")
    print()
    print("  # 大面积取消场景")
    print("  python run.py --mode simulation --scenario mass_cancellation")
    print()
    print("  # 查看所有可用场景")
    print("  python run.py --list-scenarios")
    print()
    print("🔬 验证和评估:")
    print("  # 完整验证（11种场景）")
    print("  python run.py --mode validation")
    print()
    print("  # 准确率评估")
    print("  python run.py --mode accuracy")
    print()
    print("📊 图表生成:")
    print("  # 生成所有论文图表")
    print("  python run.py --mode figures")
    print()

def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description='航班状态仿真系统 - 统一启动入口',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例:
  python run.py --mode simulation --scenario normal     # 正常场景仿真
  python run.py --mode simulation --scenario airport_closure  # 突发停止起降
  python run.py --mode validation                       # 完整验证
  python run.py --mode accuracy                         # 准确率评估
  python run.py --list-scenarios                        # 列出所有场景
        """
    )
    
    parser.add_argument('--mode', 
                       choices=['simulation', 'validation', 'accuracy', 'figures'],
                       default='simulation',
                       help='运行模式')
    
    parser.add_argument('--scenario',
                       choices=['normal', 'weather_severe', 'weather_moderate',
                               'congestion_high', 'equipment_failure', 'atc_restriction',
                               'mixed_crisis', 'holiday_rush', 'night_operations',
                               'airport_closure', 'mass_cancellation'],
                       default='normal',
                       help='仿真场景（仅在simulation模式下有效）')
    
    parser.add_argument('--list-scenarios', action='store_true',
                       help='列出所有可用场景')
    
    parser.add_argument('--help-usage', action='store_true',
                       help='显示详细使用指南')
    
    args = parser.parse_args()
    
    show_welcome()
    
    # 显示使用指南
    if args.help_usage:
        show_usage_guide()
        return
    
    # 列出场景
    if args.list_scenarios:
        print("🎭 调用主程序列出场景...")
        os.system("python main.py --list-scenarios")
        return
    
    # 根据模式调用相应程序
    if args.mode == 'simulation':
        print(f"🚀 启动24小时仿真推演 - 场景: {args.scenario}")
        print("📞 调用主仿真程序...")
        os.system(f"python main.py --mode simulation --scenario {args.scenario}")
        
    elif args.mode == 'validation':
        print("🏆 完整验证系统依赖未随作品集仓库公开。")
        print("📁 请查看 output/final_comprehensive_report/ 中已保存的验证结果摘要。")
        
    elif args.mode == 'accuracy':
        print("📊 启动准确率评估...")
        print("📞 调用评估程序...")
        os.system("python accuracy_evaluator.py")
        
    elif args.mode == 'figures':
        print("📈 论文图表已随仓库整理到 ../paper/figures/。")
        print("📁 如需重新生成，请分别运行 figures_generation/ 下的 figure*.py 脚本。")
    
    print("\n🎉 程序执行完成！")
    print("📁 结果保存在 output/ 目录下")

if __name__ == "__main__":
    main()
