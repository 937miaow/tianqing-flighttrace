# python_data_pre/data_extractor.py

import os
import csv
import glob
from typing import Set, List, Tuple

from constants import CSV_ENCODING, LIVE_BROADCAST_ICAO_COLUMN, \
                      PREDICT_ICAO_COLUMN, CSV_FILE_PATTERN

def _read_csv_file(filepath: str) -> Tuple[List[str], List[List[str]]]:
    """
    读取单个CSV文件，返回标题行和所有数据行。
    """
    header = []
    data_rows = []
    try:
        with open(filepath, 'r', encoding=CSV_ENCODING, newline='') as f:
            reader = csv.reader(f)
            header = next(reader)
            for row in reader:
                data_rows.append(row)
    except FileNotFoundError:
        print(f"错误: 文件未找到 - {filepath}")
    except Exception as e:
        print(f"读取文件 {filepath} 时发生错误: {e}")
    return header, data_rows

def get_all_icao_codes(live_broadcast_dir: str, predict_dir: str) -> Set[str]:
    """
    遍历所有live_broadcast和predict CSV文件，收集所有不重复的ICAO码。
    """
    all_icao_codes = set()

    # 收集live_broadcast文件夹中的ICAO码
    live_broadcast_files = glob.glob(os.path.join(live_broadcast_dir, CSV_FILE_PATTERN))
    for filepath in live_broadcast_files:
        _, data_rows = _read_csv_file(filepath)
        for row in data_rows:
            if len(row) > LIVE_BROADCAST_ICAO_COLUMN:
                all_icao_codes.add(row[LIVE_BROADCAST_ICAO_COLUMN].strip())

    # 收集predict文件夹中的ICAO码
    predict_files = glob.glob(os.path.join(predict_dir, CSV_FILE_PATTERN))
    for filepath in predict_files:
        _, data_rows = _read_csv_file(filepath)
        for row in data_rows:
            if len(row) > PREDICT_ICAO_COLUMN:
                all_icao_codes.add(row[PREDICT_ICAO_COLUMN].strip())

    all_icao_codes.discard('')
    return all_icao_codes

def get_csv_headers(live_broadcast_dir: str, predict_dir: str) -> Tuple[List[str], List[str]]:
    """
    获取live_broadcast和predict文件的标题行。
    """
    live_header = []
    predict_header = []

    # 尝试从live_broadcast文件夹中获取一个文件的标题
    live_broadcast_files = glob.glob(os.path.join(live_broadcast_dir, CSV_FILE_PATTERN))
    if live_broadcast_files:
        live_header, _ = _read_csv_file(live_broadcast_files[0])
    else:
        print(f"警告: 未在 '{live_broadcast_dir}' 找到任何live_broadcast文件，无法获取标题。")

    # 尝试从predict文件夹中获取一个文件的标题
    predict_files = glob.glob(os.path.join(predict_dir, CSV_FILE_PATTERN))
    if predict_files:
        predict_header, _ = _read_csv_file(predict_files[0])
    else:
        print(f"警告: 未在 '{predict_dir}' 找到任何predict文件，无法获取标题。")

    return live_header, predict_header

def get_all_data_rows(live_broadcast_dir: str, predict_dir: str) -> Tuple[List[Tuple[str, List[str]]], List[Tuple[str, List[str]]]]:
    """
    遍历所有CSV文件，并收集所有数据行及其对应的ICAO码。
    返回live_broadcast数据和predict数据，每项为(ICAO码, 原始行数据)。
    """
    live_broadcast_data = []
    predict_data = []

    # 处理 live_broadcast 文件
    live_broadcast_files = glob.glob(os.path.join(live_broadcast_dir, CSV_FILE_PATTERN))
    for filepath in live_broadcast_files:
        _, data_rows = _read_csv_file(filepath)
        for row in data_rows:
            if len(row) > LIVE_BROADCAST_ICAO_COLUMN:
                icao = row[LIVE_BROADCAST_ICAO_COLUMN].strip()
                if icao:
                    live_broadcast_data.append((icao, row))

    # 处理 predict 文件
    predict_files = glob.glob(os.path.join(predict_dir, CSV_FILE_PATTERN))
    for filepath in predict_files:
        _, data_rows = _read_csv_file(filepath)
        for row in data_rows:
            if len(row) > PREDICT_ICAO_COLUMN:
                icao = row[PREDICT_ICAO_COLUMN].strip()
                if icao:
                    predict_data.append((icao, row))

    return live_broadcast_data, predict_data