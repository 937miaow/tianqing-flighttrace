import pandas as pd
import os
from pulp import *
import datetime
import hashlib
from itertools import combinations



script_dir = os.path.dirname(os.path.abspath(__file__))
# 从 'src' 目录返回到项目根目录，然后进入数据文件夹
DATA_DIR = os.path.join(script_dir, '..', 'data', 'input', 'task2_outputs')
# 定义一个输出目录，用于存放结果
OUTPUT_DIR = os.path.join(script_dir, '..', 'data', 'output', 'task3_outputs')


TIME_LIMIT_SECONDS = 600  # 例如，设置为 600 秒（10 分钟）

def load_data(file_path):
    """加载数据并进行预处理"""
    try:
        df = pd.read_csv(file_path)
        # 转换时间列为 datetime 对象
        time_cols = ['原计划离港时间', '推演离港时间', '原计划到港时间', '推演到港时间']
        for col in time_cols:
            if col in df.columns:
                try:
                    df[col] = pd.to_datetime(df[col])
                except (ValueError, TypeError):
                    pass
        
        df['优化前离港时间'] = df['原计划离港时间']
        df['优化前延误'] = (df['推演离港时间'] - df['原计划离港时间']).dt.total_seconds().apply(lambda x: max(0, x)) / 60
        
        return df
    except FileNotFoundError:
        print(f"文件未找到: {file_path}")
        return None

def solve_flight_scheduling_model(df, min_separation_minutes=1):
    """
    构建并求解航班起降队列优化模型。
    该模型旨在最小化所有航班的总延误时间。
    
    Args:
        df (pd.DataFrame): 包含航班数据的 DataFrame。
        min_separation_minutes (int): 航班起飞之间的最小安全间隔（分钟）。
    
    Returns:
        pd.DataFrame: 包含优化后起飞顺序和时间的 DataFrame。
    """
    if df is None or df.empty:
        print("数据为空，无法运行模型。")
        return None

    flights = df['航班号'].tolist()
    
    model = LpProblem("Flight_Scheduling_Optimization", LpMinimize)
    
    start_time = LpVariable.dicts("start_time", flights, lowBound=0, cat='Continuous')
    x = LpVariable.dicts("x", (flights, flights), cat=LpBinary)
    
    objective_terms = []
    
    initial_start_time = df.set_index('航班号')['推演离港时间'].apply(
        lambda x: (x - df['推演离港时间'].min()).total_seconds()
    ).to_dict()

    for f in flights:
        hash_value = int(hashlib.sha256(f.encode('utf-8')).hexdigest(), 16) % 10000
        perturbation = hash_value * 1e-9

        objective_terms.append(start_time[f] - initial_start_time[f] + perturbation)
    model += lpSum(objective_terms), "Minimize_Total_Delay_with_Perturbation"
    
    for f in flights:
        model += start_time[f] >= initial_start_time[f]
    
    df_sorted = df.sort_values(by='推演离港时间').set_index('航班号')
    min_separation_seconds = min_separation_minutes * 60
    
    for f1, f2 in combinations(flights, 2):
        # 计算两个航班推演离港时间的差值
        time_diff = abs(df_sorted.loc[f1, '推演离港时间'].timestamp() - df_sorted.loc[f2, '推演离港时间'].timestamp())
        
        # 如果两个航班的推演时间差值小于最小安全间隔，则认为它们存在潜在冲突
        if time_diff < min_separation_seconds:
            # === 关键修改：使用动态 M 值 ===
            # M = 最大可能时间差 + 最小安全间隔
            M = (df_sorted['推演离港时间'].max() - df_sorted['推演离港时间'].min()).total_seconds() + min_separation_seconds
            
            # 添加排序约束
            model += start_time[f2] - start_time[f1] - min_separation_seconds + M * x[f1][f2] >= 0
            model += x[f1][f2] + x[f2][f1] == 1
    

    model.solve(PULP_CBC_CMD(msg=0, timeLimit=TIME_LIMIT_SECONDS)) 

    if LpStatus[model.status] == 'Optimal':
        results = []
        base_time = df['推演离港时间'].min()
        for f in flights:
            optimized_start_time_seconds = start_time[f].varValue
            optimized_start_time = base_time + pd.to_timedelta(optimized_start_time_seconds, unit='s')
            
            results.append({
                '航班号': f,
                '优化后离港时间': optimized_start_time
            })
            
        reordered_df = pd.DataFrame(results).sort_values(by='优化后离港时间').reset_index(drop=True)
        reordered_df['优化后队列位置'] = reordered_df.index
        
        final_df = reordered_df.merge(df, on='航班号', how='left')
        
        final_df['优化后延误'] = (final_df['优化后离港时间'] - final_df['推演离港时间']).dt.total_seconds().apply(lambda x: max(0, x)) / 60
        
        return final_df
    elif LpStatus[model.status] == 'TimeLimit':
        print(f"模型求解超时（超过 {TIME_LIMIT_SECONDS} 秒），已找到一个可行解。")
        results = []
        base_time = df['推演离港时间'].min()
        for f in flights:
            if start_time[f].varValue is not None:
                optimized_start_time_seconds = start_time[f].varValue
                optimized_start_time = base_time + pd.to_timedelta(optimized_start_time_seconds, unit='s')
                
                results.append({
                    '航班号': f,
                    '优化后离港时间': optimized_start_time
                })
        
        if results:
            reordered_df = pd.DataFrame(results).sort_values(by='优化后离港时间').reset_index(drop=True)
            reordered_df['优化后队列位置'] = reordered_df.index
            final_df = reordered_df.merge(df, on='航班号', how='left')
            final_df['优化后延误'] = (final_df['优化后离港时间'] - final_df['推演离港时间']).dt.total_seconds().apply(lambda x: max(0, x)) / 60
            return final_df
        else:
            print("模型求解超时，但未找到任何可行解。")
            return None
    else:
        print("模型求解失败，状态：", LpStatus[model.status])
        return None

def solve_in_batches(df, batch_size=50, min_separation_minutes=1):
    """
    分批次求解航班调度优化模型。
    """
    all_results = pd.DataFrame()
    total_flights = len(df)
    
    df_sorted = df.sort_values(by='推演离港时间').reset_index(drop=True)

    num_batches = (total_flights + batch_size - 1) // batch_size
    print(f"\n✈️ 总航班数：{total_flights}")
    print(f"📦 每批次处理数量：{batch_size}")
    print(f"📊 总批次数量：{num_batches}\n")
    
    for i in range(0, total_flights, batch_size):
        batch_df = df_sorted.iloc[i:i + batch_size]
        print(f"--- 正在处理第 {i // batch_size + 1}/{num_batches} 批次 (航班 {i+1} 至 {min(i+batch_size, total_flights)}) ---")
        
        batch_optimized_df = solve_flight_scheduling_model(batch_df, min_separation_minutes)
        
        if batch_optimized_df is not None:
            if not all_results.empty:
                last_optimized_time = all_results['优化后离港时间'].iloc[-1]
                current_first_optimized_time = batch_optimized_df['优化后离港时间'].iloc[0]
                time_diff = last_optimized_time + pd.Timedelta(minutes=min_separation_minutes) - current_first_optimized_time
                if time_diff > pd.Timedelta(seconds=0):
                    batch_optimized_df['优化后离港时间'] += time_diff
                    batch_optimized_df['优化后延误'] = (batch_optimized_df['优化后离港时间'] - batch_optimized_df['推演离港时间']).dt.total_seconds().apply(lambda x: max(0, x)) / 60
            
            all_results = pd.concat([all_results, batch_optimized_df], ignore_index=True)
            print(f" 第 {i // batch_size + 1}/{num_batches} 批次处理完成。")
        else:
            print(f" 第 {i // batch_size + 1}/{num_batches} 批次求解失败，已跳过。")
            
    if not all_results.empty:
        all_results['优化后队列位置'] = all_results.index
        
    return all_results

if __name__ == "__main__":
    if not os.path.isdir(DATA_DIR):
        print(f"错误：数据目录 '{DATA_DIR}' 不存在。请检查你的文件路径。")
    else:
        available_files = [f for f in os.listdir(DATA_DIR) if f.endswith('.csv')]
        
        if not available_files:
            print("在指定目录中没有找到任何 CSV 文件。")
        else:
            print("请选择一个要分析的场景文件：")
            for i, file in enumerate(available_files):
                print(f"[{i+1}] {file}")
            
            while True:
                try:
                    choice = int(input("请输入数字选择文件 (例如, 1): "))
                    if 1 <= choice <= len(available_files):
                        SCENARIO_FILE = available_files[choice - 1]
                        break
                    else:
                        print("无效的选择，请输入列表中的数字。")
                except ValueError:
                    print("无效的输入，请输入一个数字。")

            file_path = os.path.join(DATA_DIR, SCENARIO_FILE)
            df_scenario = load_data(file_path)
            
            if df_scenario is not None:
                print("\n开始分批次求解航班调度优化模型...")
                optimized_df = solve_in_batches(df_scenario, batch_size=50, min_separation_minutes=1)
                
                if optimized_df is not None and not optimized_df.empty:
                    os.makedirs(OUTPUT_DIR, exist_ok=True)
                    
                    output_file_name = os.path.splitext(SCENARIO_FILE)[0] + "_optimized_final.csv"
                    output_path = os.path.join(OUTPUT_DIR, output_file_name)
                    
                    final_columns = [
                        '航班号', '优化后队列位置', '机尾号', '起飞机场',
                        '到达机场', '优化前离港时间', '优化前延误',
                        '优化后离港时间', '优化后延误'
                    ]
                    
                    final_df = optimized_df[final_columns]
                    
                    final_df.to_csv(output_path, index=False, encoding='utf-8-sig')
                    print(f"\n优化结果已成功保存到：\n{output_path}")
                else:
                    print("\n分批次求解失败，未生成有效结果。")