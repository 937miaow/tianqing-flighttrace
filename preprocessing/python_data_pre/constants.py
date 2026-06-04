# python_data_pre/constants.py

# CSV文件编码
CSV_ENCODING = 'utf-8'

# CSV文件列索引（从0开始）
LIVE_BROADCAST_ICAO_COLUMN = 4  # Station_ICAO 是第5列
PREDICT_ICAO_COLUMN = 2         # Airport_ICAO_Code 是第3列

# 输出文件名
LIVE_BROADCAST_OUTPUT_FILENAME = 'live_broadcast.csv'
PREDICT_OUTPUT_FILENAME = 'predict.csv'
# 新的输出文件名
LIVE_BROADCAST_DATA_OUTPUT_FILENAME = 'live_broadcast_data.csv'

# CSV文件名模式
CSV_FILE_PATTERN = '202505*.csv'