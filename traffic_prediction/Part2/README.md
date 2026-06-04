# 航空公司流量预测模型

项目评估指标：

- **繁忙时段**: 07:00 - 23:00
- **平均偏差率**: 控制在10%以内
- **高偏差时段**: 每日最多允许2个时段偏差率超过15%

## 项目结构

```
flight_traffic_prediction/
│
├── data/
│   ├── raw/flightforecast_1/
│   │   ├── merge_data.csv
│   │   └── 5月航班运行数据（脱敏）.xlsx
│   └── processed/
│       └── feature_table_global_hybrid.csv
├── src/
│   ├── feature_engineering_global_hybrid.py
│   ├── train_lgbm_global_hybrid.py
│   ├── evaluate_lgbm_global_hybrid.py
│   └── utils/
│       └── config.py
├── models/
│   ├── lgbm_departure_global_hybrid.pkl
│   └── lgbm_arrival_global_hybrid.pkl
├── output/
│   ├── predictions/
│   ├── evaluation/
│   └── figures/
├── requirements.txt
└── README.md
```

## 核心数据说明

1.  最终特征数据集 (`feature_table_global_hybrid.csv`)

	该文件是输入最终预测模型的、经过完全处理的特征数据集。它由 `src/feature_engineering_global_hybrid.py` 脚本生成，整合了全局机场数据、网络流特征和历史状态特征。其数据结构（列名）说明如下：

	| 字段名                     | 含义与计算说明                                               |
	| :------------------------- | :----------------------------------------------------------- |
	| timestamp                  | 时间戳（索引），精确到小时                                   |
	| airport_ICAO               | 机场四字码，作为分类特征                                     |
	| Wind_..., Temp_..., etc.   | 基础天气特征，来源于 merge_data.csv                          |
	| planned_dep, planned_arr   | 该小时的计划离港/进港数量                                    |
	| actual_dep, actual_arr     | 预测目标：该小时的实际离港/进港数量                          |
	| upstream_avg_dep_delay     | 网络特征：所有计划在本小时到达该机场的航班，在始发机场的平均出港延误（分钟） |
	| upstream_cancellation_rate | 网络特征：所有计划在本小时到达该机场的航班中，被取消的比例   |
	| downstream_avg_arr_delay   | 网络特征：所有计划在本小时从该机场出发的航班，其目的地机场在前一小时的平均到港延误（分钟） |
	| hour, day_of_week, etc.    | 基础时间特征                                                 |
	| lag_1hr_actual_dep         | 历史特征：该机场前一小时的实际离港数量                       |
	| lag_1hr_actual_arr         | 历史特征：该机场前一小时的实际进港数量                       |
	| lag_1hr_planned_dep        | 历史特征：该机场前一小时的计划离港数量                       |
	| lag_1hr_planned_arr        | 历史特征：该机场前一小时的计划进港数量                       |

2. 核心代码脚本说明

	1. ` src/utils/config.py`

		**配置文件**，用于统一管理所有文件路径。

	2.  `src/feature_engineering_global_hybrid.py`

		**特征工程脚本**

		**输入**: `merge_data.csv` 和 `5月航班运行数据（脱敏）.xlsx` 。

		**功能**: 为 `merge_data.csv` 中的每一个机场、每一个小时，计算其上游和下游网络特征。为每一个机场独立计算历史（Lag）特征。将基础特征、网络特征、时间特征和历史特征整合在一起。

		**输出**: `feature_table_global_hybrid.csv`，即最终用于模型训练的特征表。

	3.  `src/train_lgbm_global_hybrid.py`

		**模型训练脚本**

		**输出**:

		- `lgbm_departure_global_hybrid.pkl`: 训练好的全局离港预测模型。

		- `lgbm_arrival_global_hybrid.pkl`: 训练好的全局进港预测模型。

	4.  `src/evaluate_lgbm_global_hybrid.py`

		**模型评估脚本**

		**输入**: `feature_table_global_hybrid.csv` 和已保存的两个 `.pkl` 模型文件。

		**输出**:

		- `evaluation_report_lgbm_global_hybrid.txt`: 详细的评估结果文本报告。
		- `predictions_lgbm_global_hybrid.csv`: 包含实际值和预测值的对比表格。
		- `prediction_vs_actual_lgbm_global_hybrid.png`: 预测效果的可视化图表。