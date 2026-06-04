# python_data_pre/radar_utils.py

"""
雷达图处理通用工具函数模块

此文件包含雷达图处理过程中常用的函数，如图像的加载、保存和分割。
"""
import cv2
import os
import numpy as np

def load_image(image_path):
    """
    加载图像，并检查文件是否存在。

    参数:
        image_path (str): 图像文件的完整路径。

    返回:
        np.array: 图像的NumPy数组，如果加载失败则返回None。
    """
    if not os.path.exists(image_path):
        print(f"错误：文件不存在 {image_path}")
        return None
    image = cv2.imread(image_path, cv2.IMREAD_COLOR)
    if image is None:
        print(f"错误：无法读取图像 {image_path}")
    return image

def save_image(image, save_path):
    """
    保存处理后的图像。

    参数:
        image (np.array): 待保存的图像数组。
        save_path (str): 保存文件的完整路径。
    """
    if image is None:
        return
        
    # 确保保存路径的文件夹存在
    save_dir = os.path.dirname(save_path)
    if not os.path.exists(save_dir):
        os.makedirs(save_dir)
        
    cv2.imwrite(save_path, image)
    print(f"已保存处理后的图像: {save_path}")
    
def split_radar_image(image):
    """
    将雷达图分割为回波区域和信息说明区域。

    参数:
        image (np.array): 完整的雷达图图像数组。

    返回:
        tuple: 包含雷达回波区域和信息说明区域的两个图像数组。
                如果输入图像无效，则返回 (None, None)。
    """
    if image is None or image.size == 0:
        return None, None
        
    height, width, _ = image.shape
    # 定义雷达回波区域的固定宽度
    radar_width = 600
    
    radar_area = image[:, :radar_width]
    info_area = image[:, radar_width:]
    
    return radar_area, info_area