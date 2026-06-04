# Preprocessing

多源数据预处理模块，负责将航空气象报文、TAF 预报、实况报文和雷达图像处理为后续流量预测可用的结构化数据。

## Core Scripts

- `python_data_pre/main.py`: 预处理流程总入口，通过 `python_data_pre/config.py` 控制执行模块。
- `metar_parser_core.py`: METAR/SPECI 报文解析。
- `taf_parser_logic.py`: TAF 报文解析并展开变化段。
- `radar_diff.py`: 雷达图背景移除。
- `radar_processor.py`: 雷达回波灰度量化。

## Notes

原始天气报文和雷达图数据不随作品集仓库公开。运行该模块需要将原始月份数据目录放到 `preprocessing/` 同级或按 `config.py` 配置路径组织。

