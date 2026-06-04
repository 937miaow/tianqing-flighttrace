# python_data_pre/radar_config.py

"""
雷达图处理配置模块

此文件集中管理雷达图处理过程所需的所有配置参数。
所有路径都基于主配置文件 config.py 中的 ROOT_DIR 构建，
以适应新的项目文件结构。
"""
import os
from config import ROOT_DIR, OUTPUT_ROOT_DIR

# --- 文件路径配置 ---

# 雷达图处理的输入根目录
# 假设雷达图文件夹（如 '05_radar'）与 python_data_pre 文件夹同级
RADAR_INPUT_ROOT = os.path.join(ROOT_DIR)

# 存放背景模板图的文件夹，与 python_data_pre 文件夹同级
TEMPLATE_FOLDER_PATH = ROOT_DIR

# 背景模板文件的完整路径
# 修复时将使用这两个模板来创建修复掩模
TEMPLATE_PATH_TYPE0_FULL = os.path.join(TEMPLATE_FOLDER_PATH, 'example_10.png')
TEMPLATE_PATH_TYPE4_FULL = os.path.join(TEMPLATE_FOLDER_PATH, 'example_04.png')

# 图像分割像素
RADAR_AREA_WIDTH = 600
# 两类雷达图的文件名后缀
RADAR_TYPE_0_SUFFIX = '0.png'
RADAR_TYPE_4_SUFFIX = '4.png'

# --- 图像处理配置 ---

# 纯白色像素的RGB值，用于标记被遮挡部分
WHITE_COLOR = (255, 255, 255)

# dBZ 值的最小和最大范围
DBZ_MIN = 5.0
DBZ_MAX = 75.0

# RGB 到 dBZ 的映射表
# 注意：OpenCV使用BGR格式，所以这里的颜色值已进行转换
# 为了后续计算方便，这里将dBZ范围的中间值作为代表
RGB_TO_DBZ_MAP = {
    (255, 255, 0): 7.5,   # RGB (0, 255, 255) -> dBZ (5~10)
    (255, 150, 0): 12.5,  # RGB (0, 150, 255) -> dBZ (10~15)
    (255, 0, 0): 17.5,    # RGB (0, 0, 255)   -> dBZ (15~20)
    (0, 255, 0): 22.5,    # RGB (0, 255, 0)   -> dBZ (20~25)
    (0, 200, 0): 27.5,    # RGB (0, 200, 0)   -> dBZ (25~30)
    (0, 150, 0): 32.5,    # RGB (0, 150, 0)   -> dBZ (30~35)
    (0, 255, 255): 37.5,  # RGB (255, 255, 0) -> dBZ (35~40)
    (0, 200, 255): 42.5,  # RGB (255, 200, 0) -> dBZ (40~45)
    (0, 120, 255): 47.5,  # RGB (255, 120, 0) -> dBZ (45~50)
    (0, 0, 255): 52.5,    # RGB (255, 0, 0)   -> dBZ (50~55)
    (0, 0, 200): 57.5,    # RGB (200, 0, 0)   -> dBZ (55~60)
    (0, 0, 150): 62.5,    # RGB (150, 0, 0)   -> dBZ (60~65)
    (255, 0, 255): 67.5,  # RGB (255, 0, 255) -> dBZ (65~70)
    (250, 0, 150): 72.5,  # RGB (150, 0, 250) -> dBZ (70~75)
}

# 中值滤波的窗口大小
MEDIAN_FILTER_KERNEL_SIZE = 7

# 高斯滤波的窗口大小和标准差
GAUSSIAN_FILTER_KERNEL_SIZE = (5, 5)
GAUSSIAN_SIGMA = 0

# 处理后的图片保存格式
OUTPUT_IMAGE_FORMAT = '.png'

# --- 输出目录名称 ---
# 存放背景去除后图片的目录名
BG_REMOVED_FOLDER = 'bg_removed'
# 存放最终灰度图的目录名
GRAY_IMAGES_FOLDER = 'gray_images'