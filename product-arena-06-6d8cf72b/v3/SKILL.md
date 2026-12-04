---
name: source-indexed-paper-notes
description: Turn a scientific paper into section-aligned research notes with coverage, traceable text evidence, explicit gaps, and verified simple derived values.
---

# 文献总结与结构化笔记

先读 /input/case.json、实际 task.md 和原始材料。提取 case_id、范围、交付文件和 output_contract 的字段、类型与状态枚举。按实际契约逐项给出结果。临时索引、审计清单与中间稿放 /app/work，实际成品与 result.json 写 /app/output。辅助工具的 JSON 是内部审计格式，使用实际案例中的字段和输出要求。尽早保存含真实缺口的部分结果，以实际读取的材料为依据。

按论文标题与实页建立章节地图；先从原 PDF、表格和补充材料分别摘录可定位的 spans，再写 notes。默认检查研究问题、数据、方法、结果、结论和限制（questions、data、methods、results、conclusions、limitations），实际任务另给范围时用 required 覆盖。保留原术语、样本定义、指标、对照、方向、单位、置信区间和实验条件。作者自报结论、Agent 推导与其他工作对比分开，避免将讨论段的假设写成结果。

每条笔记对应 section、topic、statement 和状态。reported 必须指向原文；conflict 需两处不同来源并描述差异；unreported/unreadable 写具体原因及检查范围。derived 只对量纲与条件可比的真实输入使用显式算式，operands 来自已标证据的原文数值。默认每项代表一条可复核笔记；文档较长时先交范围与结果骨架，再逐段补证据。

将从原始材料整理的审计输入存到 /app/work/source-indexed-paper-notes-input.json，运行：

~~~sh
python3 /skills/weekly-skill/check.py /app/work/source-indexed-paper-notes-input.json --output /app/work/source-indexed-paper-notes-audit.json
~~~

工作目录中的 README.md 和 demo.json 给出工具调用与合成示例。请复核 issues，不能根据工具无报错就宣称语义正确、交付完整或正式评测通过。按实际任务要求保留证据定位、改动、限制及异常。
