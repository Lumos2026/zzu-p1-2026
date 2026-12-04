---
name: evidence-linked-citation-sync
description: Reconcile references in an editable manuscript, build a first-use numbering plan from verified citation spans, and map duplicate DOI records or unresolved metadata for review.
---

# 参考文献与引用管理

先读 /input/case.json、实际 task.md 和原始材料。提取 case_id、范围、交付文件和 output_contract 的字段、类型与状态枚举。按实际契约逐项给出结果。临时索引、审计清单与中间稿放 /app/work，实际成品与 result.json 写 /app/output。辅助工具的 JSON 是内部审计格式，使用实际案例中的字段和输出要求。尽早保存含真实缺口的部分结果，以实际读取的材料为依据。

解析目标格式和引用规范，建立原始文献库稳定 ID、作者/年份、出版类型及 DOI。只凭不同 DOI、相似题名或同一作者不足以合并。预印本和正式版默认分别保留，输入要求合并时记录其明确版本关系。命中 DOI 仍须核对标题、年份及版本；冲突先列待审查。

对顺序编码制，先读完整稿件，排除文末旧文献表，列出确实是引用的字符区间，按原文字符记录 0 起点的 start/end（end 不含），并提供原稿精确字面 text 与支持该位置的 ref_ids。Python 使用 Unicode 字符索引，不用字节偏移。正文、图注和附录均按目标规范的排序纳入。先核对论断与文献定位，再运行脚本生成稿件正文和有序书目 ID。用实际样式渲染书目后核对全文，保留原始字段和匹配依据。作者年份、脚注和 Word 引用域按指定体例处理；本脚本只重排已人工确认的顺序编码区间，避免误改图号、年份和公式。

将从原始材料整理的审计输入存到 /app/work/evidence-linked-citation-sync-input.json，运行：

~~~sh
python3 /skills/weekly-skill/check.py /app/work/evidence-linked-citation-sync-input.json --output /app/work/evidence-linked-citation-sync-audit.json
~~~

工作目录中的 README.md 和 demo.json 给出工具调用与合成示例。请复核 issues，不能根据工具无报错就宣称语义正确、交付完整或正式评测通过。按实际任务要求保留证据定位、改动、限制及异常。
