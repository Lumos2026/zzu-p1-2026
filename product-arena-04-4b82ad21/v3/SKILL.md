---
name: grounded-related-work-draft
description: Draft an introduction and related work with a source ledger, auditable literature comparisons, scoped gaps, and contribution claims checked against manuscript artifacts.
---

# 引言与相关工作写作

先读 /input/case.json、实际 task.md 和原始材料。提取 case_id、范围、交付文件和 output_contract 的字段、类型与状态枚举。按实际契约逐项给出结果。临时索引、审计清单与中间稿放 /app/work，实际成品与 result.json 写 /app/output。辅助工具的 JSON 是内部审计格式，使用实际案例中的字段和输出要求。尽早保存含真实缺口的部分结果，以实际读取的材料为依据。

先提取文献原文、出版信息与适用条件，以及本工作的方法和实际结果。每条可核查断言建 claims 记录，对应 spans 中从真实来源提取的原文片段，按独立观察拆分。span.kind 用 literature、own_method 或 own_result。背景与相关工作区分研究共识和有争议的主张。把相关工作按方法机制及适用条件比较，保留条件和例外，不用摘要串联。

研究空白列出至少一条明确出处、缺口边界和推论，不能从几篇论文的有限检索推断整个领域从未有人做过。贡献区分 proposed、executed、planned。已完成贡献需本研究证据，量化提升需自己的真实结果。检查通过之后按任务规定的体裁、篇幅和引用体例写流畅成稿，核对每句是否保留来源。脚本检查证据定位与结构，语义蕴含及稿件整体连贯性由 Agent 逐条审读。

将从原始材料整理的审计输入存到 /app/work/grounded-related-work-draft-input.json，运行：

~~~sh
python3 /skills/weekly-skill/check.py /app/work/grounded-related-work-draft-input.json --output /app/work/grounded-related-work-draft-audit.json
~~~

工作目录中的 README.md 和 demo.json 给出工具调用与合成示例。请复核 issues，不能根据工具无报错就宣称语义正确、交付完整或正式评测通过。按实际任务要求保留证据定位、改动、限制及异常。
