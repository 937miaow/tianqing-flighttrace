# Recovery Optimization

跑道离港队列优化原型。该模块读取任务 2 的推演结果，使用 PuLP/CBC 构建混合整数规划模型，优化航班离港顺序与离港时间。

## Entry Point

```bash
python src/optimize_queue.py
```

## Model Scope

当前模型聚焦离港队列和最小安全间隔约束，是恢复优化原型，不是完整飞机-机组-旅客协同恢复系统。严格运行可行性还需要补充更完整的安全间隔约束生成策略。

