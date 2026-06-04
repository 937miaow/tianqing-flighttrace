# python_data_pre/radar_processor.py

"""
雷达图后处理模块

该文件包含将背景去除后的雷达图转换为灰度图，并进行滤波等后处理的逻辑。
"""
import cv2
import numpy as np
import os
import shutil

# 导入同级目录下的配置和工具模块
from radar_config import (
    DBZ_MIN, RGB_TO_DBZ_MAP,
    MEDIAN_FILTER_KERNEL_SIZE,
    GAUSSIAN_FILTER_KERNEL_SIZE, GAUSSIAN_SIGMA,
    OUTPUT_IMAGE_FORMAT,
    WHITE_COLOR,
    RADAR_AREA_WIDTH
)
from radar_utils import load_image, save_image, split_radar_image

def process_radar_to_grayscale(input_path, output_path):
    """
    将已移除背景的雷达图转换为灰度图，并进行修复和高斯滤波。

    参数:
        input_path (str): 已移除背景的雷达图的输入文件夹路径，可能包含子文件夹。
        output_path (str): 最终灰度图的输出文件夹路径。
    """
    # 移除旧的输出目录并创建新的
    if os.path.exists(output_path):
        shutil.rmtree(output_path)
    os.makedirs(output_path)
    
    # 定义背景颜色和白色，用于后续处理
    background_color = (178, 178, 178)
    
    # 递归遍历所有子文件夹和文件
    for root, dirs, files in os.walk(input_path):
        for filename in sorted(files):
            if filename.endswith(OUTPUT_IMAGE_FORMAT):
                image_path = os.path.join(root, filename)
                current_image = load_image(image_path)

                if current_image is None:
                    continue

                # 提取雷达区域和信息区域
                radar_area, info_area = split_radar_image(current_image)
                
                # 创建一个初始的纯白色灰度图画布
                processed_radar_area = np.full(radar_area.shape[:2], 255, dtype=np.uint8)
                
                # 【核心逻辑】根据你的要求，将背景色替换为白色 (255)
                # 因为在`radar_diff.py`中，背景已经被替换为 (178, 178, 178)
                background_mask = np.all(radar_area == background_color, axis=-1)
                processed_radar_area[background_mask] = 255
                
                # 遍历RGB到dBZ的映射表，进行灰度转换
                for color_tuple, dbz_value in RGB_TO_DBZ_MAP.items():
                    # 找到当前回波颜色对应的像素
                    color_mask = np.all(radar_area == color_tuple, axis=-1)
                    
                    # 按照新规则进行dBZ到灰度值的转换
                    # dBZ < 5 的部分在初始化时就是白色(255)，所以无需单独处理
                    if dbz_value >= DBZ_MIN:
                        # 转换公式: 灰度值 = 140 - (dBZ - 5) * 2
                        gray_value = 140 - (dbz_value - DBZ_MIN) * 2
                        processed_radar_area[color_mask] = gray_value

                # 转换为三通道图像，以便与右侧信息区域拼接
                final_radar_area_3_channel = cv2.cvtColor(processed_radar_area, cv2.COLOR_GRAY2BGR)
                
                # 如果存在右侧信息区域，则转换为灰度并拼接
                if info_area is not None and info_area.size > 0:
                    final_info_area = cv2.cvtColor(info_area, cv2.COLOR_BGR2GRAY)
                    final_info_area_3_channel = cv2.cvtColor(final_info_area, cv2.COLOR_GRAY2BGR)
                    full_image = np.hstack((final_radar_area_3_channel, final_info_area_3_channel))
                else:
                    full_image = final_radar_area_3_channel

                # 高斯滤波
                final_image_filtered = cv2.GaussianBlur(full_image, GAUSSIAN_FILTER_KERNEL_SIZE, GAUSSIAN_SIGMA)
                
                # 构建输出路径，保留原始的子文件夹结构
                relative_path = os.path.relpath(root, input_path)
                output_folder_path = os.path.join(output_path, relative_path)
                if not os.path.exists(output_folder_path):
                    os.makedirs(output_folder_path)
                    
                save_path = os.path.join(output_folder_path, filename)
                save_image(final_image_filtered, save_path)