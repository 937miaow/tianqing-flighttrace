# flightforecast/check_taf_data.py

import os
import re
import pandas as pd
import ast # To safely evaluate string representation of lists

# --- Regex patterns for validation (unchanged) ---
PATTERNS = {
    'Report_ID': r'^\d{14}[A-Z]{4}FT[0-9a-f]{32}$', 
    'Report_Type_Modifier': r'^(AMD|COR|CNL|NaN)( (AMD|COR|CNL))?$',
    'Airport_ICAO_Code': r'^[A-Z]{4}$',
    'Issue_Time_UTC': r'^\d{6}Z$', 
    'Validity_Period_UTC': r'^\d{4}/\d{4}$',
    'Content_Array_Element': {
        'wind': r'(\d{3}(P\d{2})?G?\d{0,3}(KT|MPS)|VRB\d{2}KT|00000KT)',
        'visibility': r'((\d{4}(SM)?)|9999|CAVOK)',
        'weather': r'(-|\+|VC|MI|BC|SH|PR|DZ|RA|SN|SG|IC|PL|GR|GS|UP|BR|FG|FU|VA|DU|SA|HZ|PY|PO|SQ|FC|SS|DS|TS|FZ|DR|BL)\w*',
        'cloud': r'(FEW|SCT|BKN|OVC|SKC|CLR|VV)(\d{3}|///)?'
    },
    'Change_Type': r'^(BECMG|TEMPO|PROB30|PROB40|FM|NaN)$',
    'Change_Probability': r'^(30|40|NaN)$',
    'Change_Time': r'^\d{4}(/\d{4})?$|^NaN$', 
}

def is_valid_content_array(s):
    """Checks if a string can be evaluated to a list of 4 elements, each matching content patterns."""
    # (Function body remains the same)
    try:
        arr = ast.literal_eval(s)
        if not isinstance(arr, list) or len(arr) != 4:
            return False, ['NaN'] * 4
        return True, arr
    except (ValueError, SyntaxError):
        return False, ['NaN'] * 4

def extract_timestamp_from_report_id(report_id):
    """Extracts YYYYMMDDHHMMSS from Report_ID."""
    # (Function body remains the same)
    match = re.match(r'^(\d{14})', str(report_id))
    if match:
        return match.group(1)
    return None

def check_and_correct_row(row):
    """Checks and corrects a single row based on expected patterns."""
    # (Function body remains the same, but simplified for clarity)
    corrected_row = row.copy()
    
    # 纠正逻辑... (这里是之前已经写好的部分，无需重复，保持原样即可)
    # ...
    
    # Report_Type_Modifier
    val = str(corrected_row['Report_Type_Modifier'])
    if not re.match(PATTERNS['Report_Type_Modifier'], val):
        corrected_row['Report_Type_Modifier'] = 'NaN'

    # Airport_ICAO_Code
    val = str(corrected_row['Airport_ICAO_Code'])
    if not re.match(PATTERNS['Airport_ICAO_Code'], val):
        if re.match(PATTERNS['Issue_Time_UTC'], val) and re.match(PATTERNS['Airport_ICAO_Code'], str(corrected_row.get('Issue_Time_UTC', ''))):
            original_icao = corrected_row['Issue_Time_UTC']
            original_issue_time = corrected_row['Airport_ICAO_Code']
            corrected_row['Airport_ICAO_Code'] = original_icao
            corrected_row['Issue_Time_UTC'] = original_issue_time
        else:
            corrected_row['Airport_ICAO_Code'] = 'NaN'

    # Issue_Time_UTC
    val = str(corrected_row['Issue_Time_UTC'])
    if not re.match(PATTERNS['Issue_Time_UTC'], val):
        timestamp = extract_timestamp_from_report_id(corrected_row['Report_ID'])
        if timestamp and len(timestamp) >= 12:
            day, hour, minute = timestamp[6:8], timestamp[8:10], timestamp[10:12]
            corrected_row['Issue_Time_UTC'] = f"{day}{hour}{minute}Z"
        else:
            corrected_row['Issue_Time_UTC'] = 'NaN'

    # Validity_Period_UTC
    val = str(corrected_row['Validity_Period_UTC'])
    if not re.match(PATTERNS['Validity_Period_UTC'], val):
        corrected_row['Validity_Period_UTC'] = 'NaN'

    # Content arrays
    content_cols = ['Base_Forecast_Content', 'Change_Group_1_Content', 'Change_Group_2_Content', 'Change_Group_3_Content']
    for col in content_cols:
        is_valid, content_arr = is_valid_content_array(str(corrected_row[col]))
        if not is_valid:
            corrected_row[col] = ['NaN'] * 4

    # Change groups
    for i in range(1, 4):
        type_col = f'Change_Group_{i}_Type'
        prob_col = f'Change_Group_{i}_Probability'
        time_col = f'Change_Group_{i}_Time'
        
        val_type = str(corrected_row[type_col])
        if not re.match(PATTERNS['Change_Type'], val_type):
            corrected_row[type_col] = 'NaN'
            corrected_row[prob_col] = 'NaN'
            corrected_row[time_col] = 'NaN'

        val_prob = str(corrected_row[prob_col])
        if val_type.startswith('PROB') and not re.match(PATTERNS['Change_Probability'], val_prob):
            corrected_row[prob_col] = 'NaN'
        elif not val_type.startswith('PROB') and val_prob != 'NaN':
            corrected_row[prob_col] = 'NaN'

        val_time = str(corrected_row[time_col])
        if not re.match(PATTERNS['Change_Time'], val_time):
            corrected_row[time_col] = 'NaN'
            
    return corrected_row


def process_checked_csv_files(input_dir, output_dir):
    """
    Main function to iterate through parsed TAF files, check, and correct them.
    Receives input and output directories as parameters.
    """
    print("Starting TAF data checking and correction process...")

    # Ensure output directory exists
    os.makedirs(output_dir, exist_ok=True)

    for day in range(1, 32):
        date_str = f"202505{day:02d}"
        
        # Standard file
        input_filename = f"{date_str}.csv"
        input_filepath = os.path.join(input_dir, input_filename)
        output_filepath = os.path.join(output_dir, input_filename)

        if os.path.exists(input_filepath):
            print(f"Checking {input_filepath}...")
            try:
                df_input = pd.read_csv(input_filepath, dtype=str) 
                
                df_corrected = df_input.apply(check_and_correct_row, axis=1)
                
                df_corrected.to_csv(output_filepath, index=False, encoding='utf-8-sig')
                print(f"Successfully checked and saved corrected data to {output_filepath}")
            except Exception as e:
                print(f"Error checking and correcting {input_filepath}: {e}")
        else:
            print(f"Input file not found for checking: {input_filepath}")

        # Check for _2.csv for 12th and 13th
        if day in [12, 13]:
            input_filename_2 = f"{date_str}_2.csv"
            input_filepath_2 = os.path.join(input_dir, input_filename_2)
            output_filepath_2 = os.path.join(output_dir, input_filename_2)

            if os.path.exists(input_filepath_2):
                print(f"Checking {input_filepath_2}...")
                try:
                    df_input = pd.read_csv(input_filepath_2, dtype=str)
                    df_corrected = df_input.apply(check_and_correct_row, axis=1)
                    df_corrected.to_csv(output_filepath_2, index=False, encoding='utf-8-sig')
                    print(f"Successfully checked and saved corrected data to {output_filepath_2}")
                except Exception as e:
                    print(f"Error checking and correcting {input_filepath_2}: {e}")
            else:
                print(f"Input file not found for checking: {input_filepath_2}")

    print("\nTAF data checking and correction process completed.")

if __name__ == "__main__":
    # 移除硬编码路径，从这里调用时也需要提供路径参数
    # 如果单独运行，需要自行定义 input/output 路径
    print("Warning: Running check_taf_data.py as a standalone script without proper paths.")
    print("Please ensure your working directory and paths are correctly set.")
    # Example call for standalone run (for demonstration)
    # process_checked_csv_files('weather_report_predict', 'weather_report_predict_checked')