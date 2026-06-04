# python_data_pre/file_organizer.py

import os
import csv
from typing import Set, List

from constants import CSV_ENCODING, LIVE_BROADCAST_OUTPUT_FILENAME, \
                      PREDICT_OUTPUT_FILENAME

def create_output_structure(icao_codes: Set[str], live_header: List[str],
                            predict_header: List[str], icao_output_dir: str):
    """
    根据给定的ICAO码列表，在指定的输出目录下创建对应的文件夹和空的CSV文件，并写入标题行。
    """
    if not os.path.exists(icao_output_dir):
        os.makedirs(icao_output_dir)
        print(f"创建主输出目录: {icao_output_dir}")

    for icao in icao_codes:
        icao_dir = os.path.join(icao_output_dir, icao)
        if not os.path.exists(icao_dir):
            os.makedirs(icao_dir)
            print(f"创建站点文件夹: {icao_dir}")

        # 创建 live_broadcast.csv 并写入标题
        live_file_path = os.path.join(icao_dir, LIVE_BROADCAST_OUTPUT_FILENAME)
        try:
            with open(live_file_path, 'w', encoding=CSV_ENCODING, newline='') as f:
                writer = csv.writer(f)
                if live_header:
                    writer.writerow(live_header)
        except Exception as e:
            print(f"创建或写入文件 {live_file_path} 时发生错误: {e}")

        # 创建 predict.csv 并写入标题
        predict_file_path = os.path.join(icao_dir, PREDICT_OUTPUT_FILENAME)
        try:
            with open(predict_file_path, 'w', encoding=CSV_ENCODING, newline='') as f:
                writer = csv.writer(f)
                if predict_header:
                    writer.writerow(predict_header)
        except Exception as e:
            print(f"创建或写入文件 {predict_file_path} 时发生错误: {e}")