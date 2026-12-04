---
name: evidence-queryable-literature-graph
description: Build a directed, evidence-backed graph from supplied scientific sources and answer reproducible graph queries with exact source excerpts and condition-specific conflicts.
---

# 文献知识图谱构建

先读 /input/case.json、实际 task.md 和原始材料。提取 case_id、范围、交付文件和 output_contract 的字段、类型与状态枚举。按实际契约逐项给出结果。临时索引、审计清单与中间稿放 /app/work，实际成品与 result.json 写 /app/output。辅助工具的 JSON 是内部审计格式，使用实际案例中的字段和输出要求。尽早保存含真实缺口的部分结果，以实际读取的材料为依据。

先从实际输入提取每篇文献的可定位 spans，按题目规定列出允许的实体类型、谓词、方向和需要回答的查询。节点记 id、label、type、evidence。别名只有同类型且能从材料证明同指时才合并，把旧词、判据、原文定位记进变更记录。边记 id、source、predicate、target、scope（实验条件或规范化的范围）、polarity（asserted/negated/uncertain）和 evidence；不能从共现推关系。原文将两个实体互换时按谓词语义对调；分开不同数据、条件和趋势。单位、定量值与限定保留于边的实际契约字段。

将图与真实问题对应的 queries 一起运行。查询 id、source、predicate、target、scope、polarity 按问题取必要过滤项；省略的项不限制。每个 edge / node 的证据精确字面通过后才可用于输出；任何问题如果无记录就说明未在已处理范围中找到，不自动补边或做传递推理。对相同连接条件下出现的肯定、否定和不确定保留成分开的记录并列示。交付契约要求的图文件（JSON/JSONL、CSV、RDF 等）、实际查询结果、来源定位、合并和冲突说明；不能只写说明文档或列一串概念。

将从原始材料整理的审计输入存到 /app/work/evidence-queryable-literature-graph-input.json，运行：

~~~sh
python3 /skills/weekly-skill/check.py /app/work/evidence-queryable-literature-graph-input.json --output /app/work/evidence-queryable-literature-graph-audit.json
~~~

工作目录中的 README.md 和 demo.json 给出工具调用与合成示例。请复核 issues，不能根据工具无报错就宣称语义正确、交付完整或正式评测通过。按实际任务要求保留证据定位、改动、限制及异常。
