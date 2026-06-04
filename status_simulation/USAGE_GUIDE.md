# 24小时航班运行状态仿真推演系统 - 详细使用指南

## 📋 概述

本系统是**24小时航班运行状态仿真推演系统**的完整解决方案，实现了一个**混合预测策略**的大规模航班仿真模型。系统深度集成LightGBM容量预测功能，支持多场景、5000架次的大规模验证，处理速度达35+架次/秒。

## 🚀 快速上手

### 1. 环境准备

确保您的系统已安装Python 3.8+，然后安装依赖：

```bash
# 进入项目目录
cd status_simulation

# 安装依赖
pip install -r requirements.txt

# 如果使用conda环境（推荐）
conda activate tiaozhan
```

### 2. 验证任务1模型文件（必须）

确保以下任务1模型文件存在：
```bash
# 检查模型文件
ls ../traffic_prediction/Part2/models/lgbm_departure_global_hybrid.pkl
ls ../traffic_prediction/Part2/models/lgbm_arrival_global_hybrid.pkl
ls ../traffic_prediction/Part2/data/processed/feature_table_global_hybrid.csv
```

### 3. 统一启动入口（强烈推荐）

```bash
# 正常运行场景（300架次，延误率~18%）
python run.py --mode simulation --scenario normal

# 突发停止起降场景（5000架次，延误率~92%）
python run.py --mode simulation --scenario airport_closure

# 大面积取消场景（5000架次，延误率~91%）
python run.py --mode simulation --scenario mass_cancellation

# 完整验证（11种场景）
python run.py --mode validation

# 准确率评估
python run.py --mode accuracy
```

预期输出：
```
🛫 24小时航班运行状态仿真推演系统
📊 基于5000条真实数据构建航班计划
🚀 启动24小时航班状态仿真
⚙️ 执行24小时仿真...
✅ 仿真完成！延误率: 18.0%, 平均延误: 51.6分钟
📊 处理速度: 35+ 架次/秒
```

### 4. 完整演示系统

```bash
# 自动化完整演示 
python complete_demo.py

# 技术特色演示
python full_system_demo.py
```

这将执行完整的多场景演示，包含所有核心功能验证。

## 🏗️ 系统架构详解

### 核心组件

1. **SimulationEngine** (`src/simulation_engine.py`)
   - 24小时时间步进仿真引擎
   - 混合预测策略集成（50%模型+30%容量+20%历史）
   - 延误传播建模与计算
   - 支持150-5,000架次规模，处理速度35+架次/秒

2. **CapacityPredictor** (`src/capacity_predictor.py`)
   - 深度集成LightGBM模型
   - 实时容量预测（离港/进港）
   - 支持229个机场类别，23个特征维度
   - MAE精度0.24架次/小时

3. **HybridDelayPredictor** (`src/delay_predictor.py`)
   - 混合策略延误预测器
   - 动态权重调整：模型预测50%，容量约束30%，历史模式20%
   - 多场景自适应调整
   - 概率校准和置信度评估

4. **ScenarioGenerator** (`src/complex_scenario_generator.py`)
   - 多种复杂运行场景
   - 动态场景参数调整
   - 支持正常运行、突发停止起降、大面积取消等场景
   - 延误率覆盖18%-92%全谱

## 📊 数据集详解

### 真实数据集（LightGBM集成）
- **真实航班数据**: `feature_table_global_hybrid.csv` (111,706条记录)
  - 包含历史航班的实际运行记录
  - 起降时间、延误情况、机场信息等
  - 用于构建真实的24小时航班计划
- **预训练模型**:
  - `lgbm_departure_global_hybrid.pkl` - 离港容量预测模型
  - `lgbm_arrival_global_hybrid.pkl` - 进港容量预测模型
  - 基于111,706条真实数据训练的LightGBM模型

### 配置数据集
- **机场配置**: `data/raw/airport_capacity_config.json`
  - 229个机场类别的容量配置
  - 正常/恶劣天气容量参数
  - 跑道、航站楼配置
- **基准模型**: `models/baseline/`
  - 历史平均法、线性回归、随机森林、传统仿真模型

## 🎮 详细使用说明

### 统一启动入口 (run.py) - 推荐

#### 基础仿真模式
```bash
# 正常运行场景（150架次，延误率约18%）
python run.py --mode simulation --scenario normal

# 突发停止起降场景（5000架次，延误率约92%）
python run.py --mode simulation --scenario airport_closure

# 大面积取消场景（5000架次，延误率约91%）
python run.py --mode simulation --scenario mass_cancellation
```

#### 验证模式
```bash
# 完整验证（多场景）
python run.py --mode validation

# 准确率评估
python run.py --mode accuracy

# 基准对比
python run.py --mode baseline
```

### 主入口使用 (main.py) - 高级用户

#### 基础仿真模式
```bash
# 正常运行场景
python main.py --mode simulation --scenario normal

# 突发停止起降场景
python main.py --mode simulation --scenario airport_closure

# 大面积取消场景
python main.py --mode simulation --scenario mass_cancellation
```

### 完整演示系统

#### 自动化演示（推荐）
```bash
# 完整系统演示
python complete_demo.py

# 技术特色演示
python full_system_demo.py
```

输出结果：
- 验证场景: 3个核心场景
- 总航班数: 5,000+架次
- 延误率覆盖: 18% - 92%
- 处理速度: 35+架次/秒

### 核心API使用

#### 1. 数据预处理

```python
from src.data_preprocessing import DataPreprocessor
from datetime import datetime

preprocessor = DataPreprocessor()
current_time = datetime.now()

# 准备仿真输入数据
simulation_input = preprocessor.prepare_simulation_input(current_time)
```

#### 2. 容量预测

```python
from src.capacity_predictor import CapacityPredictor

predictor = CapacityPredictor()

# 预测未来24小时容量
capacity_predictions = predictor.predict_capacity(
    weather_data=simulation_input['weather_forecast'],
    flight_schedule=simulation_input['flight_schedule'],
    start_time=current_time,
    end_time=current_time + timedelta(hours=24)
)
```

#### 3. 仿真执行

```python
from src.simulation_engine import SimulationEngine

engine = SimulationEngine()

# 执行仿真
results = engine.simulate_24h_operations(
    simulation_input,
    capacity_predictions
)

print(f"仿真完成，处理了 {len(results['flights'])} 架次航班")
```

#### 4. 结果输出

```python
from src.output_formatter import OutputFormatter, OutputFormat

formatter = OutputFormatter(output_dir="my_simulation_output")

# 保存仿真结果
formatter.save_simulation_results(
    results,
    format=OutputFormat.CSV,
    filename="my_simulation_results"
)
```

## 📊 输入输出格式详解

### 输入数据格式

#### 航班计划数据 (flight_schedule)
```python
{
    "flight_id": "CZ3101",           # 航班号
    "departure_airport": "ZGGG",     # 起飞机场ICAO代码
    "arrival_airport": "ZBAA",       # 到达机场ICAO代码
    "scheduled_departure": "2025-05-01 08:00:00",  # 计划起飞时间
    "scheduled_arrival": "2025-05-01 11:30:00",    # 计划到达时间
    "aircraft_type": "A320",         # 机型
    "flight_type": "domestic",       # 航班类型（domestic/international）
    "priority": 1.2                  # 优先级权重
}
```

#### 天气预报数据 (weather_forecast)
```python
{
    "timestamp": "2025-05-01 08:00:00",  # 预报时间
    "airport_icao": "ZGGG",              # 机场ICAO代码
    "temperature": 25.0,                 # 温度(℃)
    "wind_speed": 10.0,                  # 风速(节)
    "wind_direction": 180.0,             # 风向(度)
    "visibility": 9999.0,                # 能见度(米)
    "weather_condition": "normal",       # 天气状况
    "precipitation_probability": 0.1     # 降水概率
}
```

#### 机场容量配置 (airport_capacity_config)
```python
{
    "ZGGG": {
        "name": "广州白云国际机场",
        "normal_capacity": {
            "departure": 60,             # 正常离港容量(架次/小时)
            "arrival": 60                # 正常进港容量(架次/小时)
        },
        "weather_capacity": {
            "thunderstorm": {"departure": 18, "arrival": 18},
            "heavy_rain": {"departure": 36, "arrival": 36},
            "fog": {"departure": 24, "arrival": 24}
        },
        "runway_config": {
            "total_runways": 3,
            "active_runways": 3,
            "runway_closure_impact": 0.5
        }
    }
}
```

### 输出数据格式

#### 仿真结果 (simulation_results)
```python
{
    "flight_id": "CZ3101",
    "departure_airport": "ZGGG",
    "arrival_airport": "ZBAA",
    "scheduled_departure": "2025-05-01 08:00:00",
    "scheduled_arrival": "2025-05-01 11:30:00",
    "actual_departure": "2025-05-01 08:15:00",    # 实际起飞时间
    "actual_arrival": "2025-05-01 11:45:00",      # 实际到达时间
    "departure_delay": 15,                        # 起飞延误(分钟)
    "arrival_delay": 15,                          # 到达延误(分钟)
    "delay_reason": "capacity_constraint",        # 延误原因
    "delay_category": "minor",                    # 延误等级
    "capacity_utilization": 0.85                  # 容量利用率
}
```

#### 性能统计 (performance_summary)
```python
{
    "summary": {
        "total_flights": 1500,                    # 总航班数
        "delayed_flights": 300,                   # 延误航班数
        "delay_rate": 0.2,                        # 延误率
        "avg_delay_minutes": 25.5,                # 平均延误时间(分钟)
        "max_delay_minutes": 180.0,               # 最大延误时间(分钟)
        "computation_time": 0.42                  # 计算时间(秒)
    },
    "by_airport": {
        "ZGGG": {
            "total_flights": 500,
            "delayed_flights": 100,
            "avg_delay": 20.0,
            "capacity_utilization": 0.78
        }
    },
    "by_hour": {
        "08": {"delay_rate": 0.1, "avg_delay": 15.0},
        "09": {"delay_rate": 0.15, "avg_delay": 22.0}
    }
}
```

## 🎯 评估模型详解

### 基准模型对比

本系统包含4种基准模型用于性能对比：

#### 1. 历史平均法 (`models/baseline/历史平均法.pkl`)
- **原理**: 基于历史数据的简单平均
- **MAE**: 44.2架次/小时
- **适用场景**: 稳定环境下的粗略估计
- **优缺点**: 简单快速，但无法适应动态变化

#### 2. 线性回归 (`models/baseline/线性回归.pkl`)
- **原理**: 基于线性关系的回归预测
- **MAE**: 0.7架次/小时
- **适用场景**: 特征间存在线性关系的情况
- **优缺点**: 可解释性强，但对非线性关系建模能力有限

#### 3. 随机森林 (`models/baseline/随机森林.pkl`)
- **原理**: 基于决策树集成的机器学习方法
- **MAE**: 3.0架次/小时
- **适用场景**: 复杂非线性关系建模
- **优缺点**: 鲁棒性好，但计算复杂度较高

#### 4. 传统仿真 (`models/baseline/传统仿真.pkl`)
- **原理**: 基于规则的传统仿真方法
- **MAE**: 44.3架次/小时
- **适用场景**: 规则明确的确定性环境
- **优缺点**: 逻辑清晰，但缺乏学习能力

#### 5. 本系统 (预测-仿真一体化)
- **原理**: 深度集成LightGBM的预测-仿真一体化架构
- **MAE**: 0.24架次/小时 ✨
- **改进幅度**: 相比基准方法改进53%-92%
- **优缺点**: 精度最高，计算高效，适应性强

### 评估指标体系

#### 核心指标
1. **MAE (Mean Absolute Error)**: 平均绝对误差
   - 计算公式: `MAE = Σ|y_pred - y_true| / n`
   - 单位: 架次/小时
   - 越小越好

2. **延误预测准确率**: 实际延误与预测延误的匹配度
   - 计算公式: `Accuracy = (正确预测数 / 总预测数) × 100%`
   - 范围: 0-100%
   - 越高越好

3. **计算效率**: 单位时间处理的航班数量
   - 单位: 架次/秒
   - 越高越好

4. **鲁棒性得分**: 不同场景下的稳定性评估
   - 范围: 0-100分
   - 越高越好

#### 场景评估标准
- **A+级别**: 延误率偏差 ≤ 5%
- **A级别**: 延误率偏差 ≤ 15%
- **B级别**: 延误率偏差 ≤ 25%
- **C级别**: 延误率偏差 > 25%

### 生成论文图表

```bash
# 生成核心论文图表
cd figures_generation
python figure1_system_architecture.py
python figure2_scenario_comparison.py
python figure3_hybrid_strategy.py
```

生成的图表保存在 `../paper/figures/` 目录：
- `figure1_system_architecture.png` - 系统架构图
- `figure2_scenario_comparison.png` - 场景对比分析
- `figure3_hybrid_strategy.png` - 混合策略与技术创新

## ⚙️ 配置说明

### 系统配置

编辑 `src/utils/config.py` 修改系统配置：

```python
# 任务1模型路径配置
TASK1_BASE_PATH = BASE_PATH.parent / "traffic_prediction" / "Part2"
DEPARTURE_MODEL_PATH = TASK1_MODELS_DIR / "lgbm_departure_global_hybrid.pkl"
ARRIVAL_MODEL_PATH = TASK1_MODELS_DIR / "lgbm_arrival_global_hybrid.pkl"

# 仿真参数
SIMULATION_TIME_STEP_HOURS = 1
MAX_SIMULATION_HOURS = 24
TARGET_AIRPORT_ICAO = 'ZGGG'  # 主要分析机场

# 延误控制参数
MAX_DELAY_HOURS = 24
MAX_CAPACITY_DELAY_HOURS = 6
MAX_PROPAGATION_DELAY_HOURS = 4
```

### 机场容量配置

编辑 `data/raw/airport_capacity_config.json` 配置机场参数：

```json
{
  "ZGGG": {
    "name": "广州白云国际机场",
    "normal_capacity": {
      "departure": 60,
      "arrival": 60
    },
    "weather_capacity": {
      "thunderstorm": {"departure": 18, "arrival": 18},
      "heavy_rain": {"departure": 36, "arrival": 36},
      "fog": {"departure": 24, "arrival": 24}
    },
    "runway_config": {
      "total_runways": 3,
      "active_runways": 3,
      "runway_closure_impact": 0.5
    }
  }
}
```

### 场景配置

**核心场景** (run.py/main.py)：
1. **normal** - 正常运行场景（150架次，延误率约18%）
2. **airport_closure** - 突发停止起降场景（5000架次，延误率约92%）
3. **mass_cancellation** - 大面积取消场景（5000架次，延误率约91%）

**演示场景** (complete_demo.py)：
1. **正常运行演示** - 延误率18.0%，平均延误51.6分钟
2. **突发停止起降演示** - 延误率92.04%，平均延误168.4分钟
3. **大面积取消演示** - 延误率91.78%，平均延误139.5分钟

## 🔧 故障排除

### 常见问题

#### Q1: 模型文件未找到
```
错误：FileNotFoundError: 找不到任务1模型文件
解决方案：
1. 确保任务1项目在正确路径：../traffic_prediction/Part2/
2. 检查模型文件是否存在：
   - lgbm_departure_global_hybrid.pkl
   - lgbm_arrival_global_hybrid.pkl
   - feature_table_global_hybrid.csv
3. 修改config.py中的TASK1_BASE_PATH路径
```

#### Q2: 内存不足
```
错误：MemoryError 或 系统内存不足
解决方案：
1. 减少仿真规模（--scenario normal 而不是运行完整验证）
2. 增加系统内存（建议4GB+）
3. 关闭其他占用内存的程序
```

#### Q3: 依赖包版本冲突
```
错误：ImportError 或 版本不兼容
解决方案：
1. 使用虚拟环境：python -m venv venv
2. 严格按照requirements.txt安装：pip install -r requirements.txt
3. 检查Python版本（需要3.8+）
```

#### Q4: 数据格式错误
```
错误：数据验证失败 或 格式不匹配
解决方案：
1. 检查输入数据格式是否符合API文档
2. 运行数据清洗功能
3. 查看详细错误日志
```

### 调试模式

启用详细日志输出：

```python
import logging
logging.basicConfig(level=logging.DEBUG)

# 或在运行时设置环境变量
export PYTHONPATH="${PYTHONPATH}:./src"
export LOG_LEVEL=DEBUG
```

### 性能优化建议

1. **减少仿真规模**：
   - 使用 `--scenario normal` 而不是完整验证
   - 限制航班数量或时间范围

2. **并行处理**：
   - 系统自动使用多进程处理大规模数据
   - 可通过配置调整并行度

3. **内存优化**：
   - 及时清理不需要的数据
   - 使用生成器而不是列表存储大量数据

## 🚀 扩展开发

### 添加新场景类型

1. 在 `src/complex_scenario_generator.py` 中添加新的场景类型
2. 在场景配置中添加新的场景定义
3. 更新场景应用逻辑和参数调整

### 自定义输出格式

1. 在 `src/output_formatter.py` 中添加新的输出格式
2. 实现对应的格式化函数
3. 更新保存逻辑

### 集成新的预测模型

1. 修改 `src/capacity_predictor.py`
2. 更新特征工程逻辑
3. 确保数据接口兼容性

## 📚 相关文档

- **README.md** - 项目概述和快速开始
- **SIMPLE_USAGE_GUIDE.md** - 简化使用指南
- **Task2_Paper.md** - 完整技术论文
- **docs/DATA_INTERFACE_DESIGN.md** - 数据接口设计文档
- **figures_generation/README.md** - 图表生成说明

## 🎯 最佳实践

1. **首次使用**：先运行 `python run.py --mode simulation --scenario normal`
2. **完整演示**：使用 `python complete_demo.py`
3. **性能对比**：使用 `python run.py --mode baseline`
4. **论文图表**：运行 `figures_generation/` 目录下的图表生成脚本
5. **结果分析**：查看 `output/` 目录下的详细结果

## 📞 技术支持

如遇到问题，请：
1. 查看本使用指南的故障排除部分
2. 检查 `output/` 目录下的日志文件
3. 参考相关技术文档
4. 确保环境配置正确
