# python_data_pre/radar_diff.py

"""
雷达图背景差分处理模块

该文件包含将雷达图与背景模板图进行精确像素比对和差分的逻辑。
它独立于其他处理模块，只负责去除图像中的静态背景。
"""
import cv2
import numpy as np
import os
import shutil

# 导入同级目录下的配置和工具模块
from radar_config import (
    OUTPUT_IMAGE_FORMAT,
    RADAR_TYPE_0_SUFFIX, RADAR_TYPE_4_SUFFIX,
    TEMPLATE_PATH_TYPE0_FULL, TEMPLATE_PATH_TYPE4_FULL,
    RADAR_AREA_WIDTH
)
from radar_utils import load_image, save_image, split_radar_image

def process_radar_background_removal(input_path, output_path):
    """
    执行雷达图的背景差分，移除背景并保留回波区域。

    此函数通过精确的像素级比对来识别和去除静态背景。

    参数:
        input_path (str): 原始雷达图的输入文件夹路径，包含子文件夹。
        output_path (str): 处理后图片的输出文件夹路径。
    """
    # 加载背景模板图
    template_image_type0 = load_image(TEMPLATE_PATH_TYPE0_FULL)
    template_image_type4 = load_image(TEMPLATE_PATH_TYPE4_FULL)

    if template_image_type0 is None or template_image_type4 is None:
        print("错误：无法加载背景模板图，请检查文件路径。")
        return
    
    # 将背景模板图裁剪至雷达区域
    template_radar_area0, _ = split_radar_image(template_image_type0)
    template_radar_area4, _ = split_radar_image(template_image_type4)

    # 移除旧的输出目录并创建新的
    if os.path.exists(output_path):
        shutil.rmtree(output_path)
    os.makedirs(output_path)
    
    # 背景颜色，用于替换匹配的像素
    background_color = (178, 178, 178)

    # 递归遍历所有子文件夹和文件
    for root, dirs, files in os.walk(input_path):
        for filename in sorted(files):
            if filename.endswith(OUTPUT_IMAGE_FORMAT):
                image_path = os.path.join(root, filename)
                current_image = load_image(image_path)
                
                if current_image is None:
                    continue

                radar_area, info_area = split_radar_image(current_image)
                
                # 根据文件名后缀选择对应的模板图和处理逻辑
                template_radar_area = None
                if filename.endswith(RADAR_TYPE_0_SUFFIX):
                    template_radar_area = template_radar_area0
                elif filename.endswith(RADAR_TYPE_4_SUFFIX):
                    template_radar_area = template_radar_area4
                
                if template_radar_area is None:
                    print(f"警告：找不到文件 {filename} 对应的模板，跳过。")
                    continue
                
                # 创建一个与雷达区域大小相同的副本
                processed_radar_area = radar_area.copy()
                
                # 【核心逻辑】执行精确的像素级比对
                # np.all(processed_radar_area == template_radar_area, axis=-1)
                # 这会生成一个布尔掩模，标记出所有像素完全相同的区域
                match_mask = np.all(processed_radar_area == template_radar_area, axis=-1)
                
                # 使用掩模将匹配的像素替换为背景色
                processed_radar_area[match_mask] = background_color
                
                # 将处理后的雷达区域与右侧的信息区域拼接
                final_image = np.hstack((processed_radar_area, info_area))

                # 定义裁剪区域：从左上角 (0, 0) 开始，裁剪 600x600 像素
                x, y, w, h = 0, 0, 600, 600
                cropped_image = final_image[y:y+h, x:x+w]

                # 构建输出路径，保留原始的子文件夹结构
                relative_path = os.path.relpath(root, input_path)
                output_folder_path = os.path.join(output_path, relative_path)
                if not os.path.exists(output_folder_path):
                    os.makedirs(output_folder_path)

                save_path = os.path.join(output_folder_path, filename)
                save_image(cropped_image, save_path)