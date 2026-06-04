# Status Simulation

24 小时航班运行态势推演模块。该模块基于任务 1 的特征表和 LightGBM 模型，结合容量约束和历史模式，推演不同场景下航班延误与运行状态。

## Entry Points

```bash
python run.py --mode simulation --scenario normal
python run.py --mode simulation --scenario airport_closure
python run.py --mode simulation --scenario mass_cancellation
```

## Implementation Notes

- 主入口：`main.py`
- 仿真引擎：`src/simulation_engine.py`
- 容量预测：`src/capacity_predictor.py`
- 混合延误预测：`src/delay_predictor.py`
- 场景生成：`src/complex_scenario_generator.py`

`src/utils/config.py` 默认从 `../traffic_prediction/Part2` 读取任务 1 的模型和特征表。

