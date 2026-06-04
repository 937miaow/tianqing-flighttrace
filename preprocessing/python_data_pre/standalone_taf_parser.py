# flightforecast/standalone_taf_parser.py

import os
import pandas as pd
from datetime import datetime
from taf_parser_utils import parse_taf_report # Import the parsing utility


def process_single_csv_file(input_filepath, output_filename, output_base_dir):
    """
    处理单个 CSV 文件，解析 TAF 报文并保存结果。
    """
    print(f"Processing {input_filepath}...")
    try:
        # Use usecols to only read the required columns (0 for Report_ID, 7 for Raw_Report_Message)
        # And specify dtype for these columns to prevent warnings for them.
        df_input = pd.read_csv(input_filepath, usecols=[0, 7], dtype={0: str, 7: str}, header=None)
    except Exception as e:
        print(f"Error reading {input_filepath}: {e}")
        return

    # Rename columns for clarity, assuming Report_ID is 0-indexed column 0 and message is 0-indexed column 7
    df_input.rename(columns={0: 'Report_ID', 7: 'Raw_Report_Message'}, inplace=True)

    parsed_records = []
    total_rows = len(df_input)
    taf_parsed_count = 0

    for index, row in df_input.iterrows():
        report_id = row['Report_ID']
        raw_message = str(row['Raw_Report_Message']).strip() # Ensure message is string

        if raw_message.startswith('TAF'):
            parsed_data = parse_taf_report(raw_message)
            if parsed_data:
                parsed_data['Report_ID'] = report_id # Add Report_ID to parsed data
                parsed_records.append(parsed_data)
                taf_parsed_count += 1
        
        # Print progress
        if (index + 1) % 10000 == 0 or (index + 1) == total_rows:
            print(f"  Processed {index + 1}/{total_rows} rows. TAFs parsed: {taf_parsed_count}")

    if not parsed_records:
        print(f"No TAF reports found or parsed successfully in {input_filepath}. Skipping output.")
        return

    # Create DataFrame from parsed records
    df_output = pd.DataFrame(parsed_records)

    # Reorder columns to ensure Report_ID is first
    cols = ['Report_ID'] + [col for col in df_output.columns if col != 'Report_ID']
    df_output = df_output[cols]

    output_filepath = os.path.join(output_base_dir, output_filename)
    df_output.to_csv(output_filepath, index=False, encoding='utf-8-sig') # Use utf-8-sig for proper CSV BOM
    print(f"Successfully parsed {taf_parsed_count} TAF reports and saved to {output_filepath}")

def taf_processing(input_dir, output_taf_dir, month_str):
    """
    主函数，遍历指定日期范围内的文件并进行解析。
    
    参数:
    input_dir (str): 输入文件所在的目录。
    output_taf_dir (str): 输出文件所在的目录。
    month_str (str): 包含月份信息的字符串 (例如: '05', '06', '07')。
    """
    print("Starting TAF report parsing process...")
    
    # 确保输出目录存在
    os.makedirs(output_taf_dir, exist_ok=True)

    
    for day in range(1, 32): # 遍历 1 到 31 天
        # 使用传递进来的月份来构建日期字符串
        date_str = f"2025{month_str}{day:02d}"
        
        # Standard file
        input_filename = f"weather_caac_report_{date_str}.csv"
        input_filepath = os.path.join(input_dir, input_filename)
        output_filename = f"{date_str}.csv"

        if os.path.exists(input_filepath):
            process_single_csv_file(input_filepath, output_filename, output_taf_dir)
        else:
            print(f"Input file not found: {input_filepath}")

        # Check for _2.csv for 12th and 13th
        if day in [12, 13]:
            input_filename_2 = f"weather_caac_report_{date_str}_2.csv"
            input_filepath_2 = os.path.join(input_dir, input_filename_2)
            output_filename_2 = f"{date_str}_2.csv"

            if os.path.exists(input_filepath_2):
                process_single_csv_file(input_filepath_2, output_filename_2, output_taf_dir)
            else:
                print(f"Input file not found: {input_filepath_2}")
    
    print("\nTAF report parsing process completed.")
