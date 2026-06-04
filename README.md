# 天擎·航迹：气象融合驱动的航班态势智能推演与恢复优化

本仓库是挑战杯南航课题“基于多源数据的航班态势推演与智能恢复”的作品集展示版。项目围绕航空公司运行控制场景，构建了从多源气象/航班数据预处理，到机场流量预测、未来 24 小时航班态势推演，再到跑道离港队列优化的端到端原型。

## Project Map

```text
.
├── preprocessing/          # METAR/SPECI、TAF、雷达图等多源数据预处理
├── traffic_prediction/     # LightGBM 小时级机场流量预测
├── status_simulation/      # 24 小时航班运行态势推演
├── recovery_optimization/  # PuLP/CBC 跑道离港队列优化原型
├── paper/                  # ACL 风格中文 TeX 论文源码
├── examples/               # 轻量样例数据
├── results/                # 关键实验摘要
└── docs/                   # 原始论文 PDF 归档与补充说明
```

## Highlights

- 基于 111,706 条小时级机场运行记录构建全局混合特征表，覆盖 229 个机场。
- 设计上游/下游网络流特征，刻画延误和取消在航空网络中的传播影响。
- 使用 LightGBM 双模型分别预测离港与进港流量，ZGGG 总流量平均偏差率为 8.71%。
- 构建 24 小时时间步进仿真引擎，支持正常运行、天气影响、拥堵、突发停止起降和大面积取消等场景。
- 使用 PuLP/CBC 建立 MILP 离港队列优化原型，以最小化相对推演时间的新增延误。

## My Role

我在团队中主要负责整理各模块代码和文档，统一任务 1/2/3 的数据接口与实验结果表达，并最终汇总形成论文 `paperV1.1.pdf`。本仓库进一步将原始团队交付整理为 GitHub 作品集结构，补充了模块说明、依赖清单、结果摘要和 ACL 风格 TeX 论文源码。

## Reproducibility

本仓库默认不上传原始 Excel、大体积 CSV、模型权重和完整中间输出。原因是这些文件体积较大，且涉及竞赛数据合规与脱敏边界。轻量样例位于 `examples/`，关键结果摘要位于 `results/`。

典型入口：

```bash
# 流量预测模型评估
cd traffic_prediction/Part2
python src/evaluate_lgbm_global_hybrid.py

# 24 小时态势推演
cd ../../status_simulation
python run.py --mode simulation --scenario normal

# 跑道离港队列优化
cd ../recovery_optimization
python src/optimize_queue.py
```

完整复现需要补充被 `.gitignore` 排除的数据和模型文件。依赖清单按模块拆分在 `requirements/`。

## Known Limitations

- 离港和进港单项偏差率分别为 13.90% 和 13.37%，未完全达到 10% 目标；总流量偏差率 8.71% 达标。
- 恢复优化模块当前是跑道/离港队列优化原型，不是完整飞机-机组-旅客协同恢复系统。
- 现有优化输出仍存在部分同机场离港间隔小于 60 秒的情况，严格运行约束需要进一步使用全对约束、鲁棒冲突集或迭代惰性约束补强。
- 本地环境未安装 XeLaTeX/latexmk；`paper/main.tex` 已准备好，可在安装 TeX Live/MiKTeX 后编译。

## Paper

论文源码位于 `paper/main.tex`，采用 ACL LaTeX 风格并加入中文支持。官方 ACL 样式文件来自 [acl-org/acl-style-files](https://github.com/acl-org/acl-style-files)。

```bash
cd paper
latexmk -xelatex main.tex
```

