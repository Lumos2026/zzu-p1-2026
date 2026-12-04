---
name: atomic-nanopublication-builder
description: Extract atomic, scoped scientific assertions with exact source excerpts, then create separately named assertion, provenance, and publication graphs when RDF is requested.
---

# Nanopublication

先读 /input/case.json、实际 task.md 和原始材料。提取 case_id、范围、交付文件和 output_contract 的字段、类型与状态枚举。按实际契约逐项给出结果。临时索引、审计清单与中间稿放 /app/work，实际成品与 result.json 写 /app/output。辅助工具的 JSON 是内部审计格式，使用实际案例中的字段和输出要求。尽早保存含真实缺口的部分结果，以实际读取的材料为依据。

先读论文实际摘要、结果或指定段落，把并列结论拆成可分别核查的主张。记录 source span 的 document、locator 和原文 text。每条 assertions 写稳定 ID、subject、predicate、object、scope、confidence_basis 和一处精确 evidence。区分作者本研究、引用他人和提出推测；作用方向、否定、比较、单位和条件按原文。原文没有数值或出版元数据时标缺口，不能填假 DOI 或作者。

运行本工具得到断言与来源分开的机器可读结果。需要 TriG 时将结果的 trig 字符串写到案例指定文件，并确认语法及每个断言的三类命名图。若要求 JSON-LD、特定词汇、签名或 Trusty URI，按题目实际约定使用对应工具；本脚本的 URN 只是内容哈希标识，不是签名或 Trusty URI。将图里的主体和对象类型、限定条件及证据范围重新对照原文。

将从原始材料整理的审计输入存到 /app/work/atomic-nanopublication-builder-input.json，运行：

~~~sh
python3 /skills/weekly-skill/check.py /app/work/atomic-nanopublication-builder-input.json --output /app/work/atomic-nanopublication-builder-audit.json
~~~

工作目录中的 README.md 和 demo.json 给出工具调用与合成示例。请复核 issues，不能根据工具无报错就宣称语义正确、交付完整或正式评测通过。按实际任务要求保留证据定位、改动、限制及异常。
