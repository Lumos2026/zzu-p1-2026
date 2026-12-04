---
name: experiment-evidence-ledger
description: Reconstruct methods and experiments from actual configuration, execution logs and artifacts, checking run-specific settings, splits, controls and reproducibility details.
---

# 方法与实验章节写作

先读 /input/case.json、实际 task.md 和原始材料。提取 case_id、范围、交付文件和 output_contract 的字段、类型与状态枚举。按实际契约逐项给出结果。临时索引、审计清单与中间稿放 /app/work，实际成品与 result.json 写 /app/output。辅助工具的 JSON 是内部审计格式，使用实际案例中的字段和输出要求。尽早保存含真实缺口的部分结果，以实际读取的材料为依据。

先定 run ID，指明实验组、对照组、数据集版本与运行日期/阶段。以日志、已保存配置和源码分别抽取证据，phase 区分训练、验证和测试；kind 区分 observed（运行记录）、configured（显式配置）和 default（代码默认）。记录 value 的原类型、unit、出处和准确字面量，例如学习率为字符串时保留源精度；不同单位先核查再对比。条件发生有记录的覆盖也说明原值、覆盖来源及生效机制。

工具按 run / phase / field 对照同层冲突和实际值覆盖，对每个任务要求检查所在阶段和执行记录。不要把其他 run 的参数填到缺项。完稿分步骤、数据与划分、设置、对照、评测与复现限制，写明未运行的计划和缺少的材料。数据划分、指标定义、随机种子、软件版本、环境、命令与证据以实际案例要求优先；若材料中没有则显式缺口。实验文本需回查每个数字及引用。

将从原始材料整理的审计输入存到 /app/work/experiment-evidence-ledger-input.json，运行：

~~~sh
python3 /skills/weekly-skill/check.py /app/work/experiment-evidence-ledger-input.json --output /app/work/experiment-evidence-ledger-audit.json
~~~

工作目录中的 README.md 和 demo.json 给出工具调用与合成示例。请复核 issues，不能根据工具无报错就宣称语义正确、交付完整或正式评测通过。按实际任务要求保留证据定位、改动、限制及异常。
