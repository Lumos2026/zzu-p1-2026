---
name: meaning-preserving-paper-edit
description: Polish scientific prose sentence by sentence, delivering a complete editable revision and an exact, traceable change list while protecting empirical claims and qualifiers.
---

# 学术语言润色

先读 /input/case.json、实际 task.md 和原始材料。提取 case_id、范围、交付文件和 output_contract 的字段、类型与状态枚举。按实际契约逐项给出结果。临时索引、审计清单与中间稿放 /app/work，实际成品与 result.json 写 /app/output。辅助工具的 JSON 是内部审计格式，使用实际案例中的字段和输出要求。尽早保存含真实缺口的部分结果，以实际读取的材料为依据。

把稿件按原段落记录完整句子和稳定 ID，保持原 prose、脚注和标点，不从改文反推原稿。按指定目标受众和风格改动，把语言改动与需作者核实的科学问题分开。不要把全称重写为不明缩写，不删限定条件，不把关联改成因果。按同一术语表统一全文，涉及含义改动或来源冲突时保留原句并写人工确认事项。

运行护栏时，从原稿读 sentences，从实际改稿读 revisions。不要漏掉未改句，未改句照样列出。每项改动有独立理由与类型。输出的 changes 可作为逐句修改说明，confirmed=false 的项先复核再交付。PDF 输入先保留页、段和句位置。编辑源稿格式时对照原段落、脚注、图表链接和引用，按实际要求保留可编辑性。

将从原始材料整理的审计输入存到 /app/work/meaning-preserving-paper-edit-input.json，运行：

~~~sh
python3 /skills/weekly-skill/check.py /app/work/meaning-preserving-paper-edit-input.json --output /app/work/meaning-preserving-paper-edit-audit.json
~~~

工作目录中的 README.md 和 demo.json 给出工具调用与合成示例。请复核 issues，不能根据工具无报错就宣称语义正确、交付完整或正式评测通过。按实际任务要求保留证据定位、改动、限制及异常。
