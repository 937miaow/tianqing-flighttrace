# python_data_pre/data_writer.py

import os
import csv
from typing import List, Tuple
from tqdm import tqdm

from constants import CSV_ENCODING, LIVE_BROADCAST_OUTPUT_FILENAME, \
                      PREDICT_OUTPUT_FILENAME

def write_categorized_data(live_broadcast_data: List[Tuple[str, List[str]]],
                           predict_data: List[Tuple[str, List[str]]],
                           icao_output_dir: str):
    """
    将 live_broadcast 和 predict 数据根据ICAO码分类写入到对应的CSV文件中。
    """
    print("\n开始写入live_broadcast数据...")
    for icao, row in tqdm(live_broadcast_data, desc="写入live_broadcast数据"):
        file_path = os.path.join(icao_output_dir, icao, LIVE_BROADCAST_OUTPUT_FILENAME)
        try:
            with open(file_path, 'a', encoding=CSV_ENCODING, newline='') as f:
                writer = csv.writer(f)
                writer.writerow(row)
        except Exception as e:
            print(f"\n写入文件 {file_path} 时发生错误: {e}")
    print("live_broadcast数据写入完成。")

    print("\n开始写入predict数据...")
    for icao, row in tqdm(predict_data, desc="写入predict数据"):
        file_path = os.path.join(icao_output_dir, icao, PREDICT_OUTPUT_FILENAME)
        try:
            with open(file_path, 'a', encoding=CSV_ENCODING, newline='') as f:
                writer = csv.writer(f)
                writer.writerow(row)
        except Exception as e:
            print(f"\n写入文件 {file_path} 时发生错误: {e}")
    print("predict数据写入完成。")