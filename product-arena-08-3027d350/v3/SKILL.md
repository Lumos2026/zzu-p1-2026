---
name: pdf-structure-map
description: Extract or verify scientific PDF reading order, sections, table cells, captions and formulas using physical page coordinates and original evidence. Use when the user needs traceable extraction or recovery from multi-column, scanned or mixed PDFs.
---

# 文献文档解析

读取 /input/case.json、task.md 和实际原始文件。列出每一项要交付的内容、页或章节范围，以及 result.json 的 output_contract、枚举和产物。逐项填写实际契约及 case_id。几何索引、OCR 和中间稿存 /app/work，真实成品写 /app/output。先保存带明确缺口的部分结果，优先核对任务要求的页面和数据。

## 从 PDF 建立可复核索引

先确认实际页数和物理页码。题目若给印刷页码，先建立对应表。针对目标页运行：

~~~sh
python3 /skills/weekly-skill/pdf_evidence.py index /input/paper.pdf /app/work/paper-index.json --pages 1,3-6
~~~

工具优先用 Poppler 的 pdftotext 文字层坐标，没有该命令时尝试 pdfplumber。索引按真实物理页编号，列出每条行片段的 bbox（左上原点、PDF 点数）、ID 与原文字面量。y 坐标排序只是找证据的索引；双栏正文、题注或跨栏表须按下面流程确定阅读顺序。从任务涉及的页取需要的索引段，不把全文塞进上下文。

- **双栏**：看坐标或渲染图找贯穿多行的实际栏缝，先划出跨栏标题/表格/图注/脚注形成的区段，再按区段内左栏从上到下、右栏从上到下读取。核对跨页续段、跳行与栏目开头，区分段落延续和新节。全宽段和脚注单列；页眉页脚只在确认为重复页标后排除。
- **目标表格**：用行头和连续的列标题建立表头路径，结合单元格坐标与渲染图，按表号、物理页、行路径、列路径、单位、脚注和字面值记录。保留多级标题、续页、空白、0、破折号和检测下限的差异。不从相邻列、图线或外部资料补表值。表格线缺失时只收可确定交点，标出待复核单元格。
- **正文、公式与题注**：保留原始节号、公式编号和版面位置。公式变量、上下标、希腊字母、负号、乘号须对照渲染；OCR 与文字层不一致时记录差异和原页。图和表分开，以证据来源标明引用。
- **扫描件或混合页**：无可用文字层或索引错乱时，渲染对应页或裁片，按可用语言做 OCR，记录是否转正、页码和裁片坐标。对可疑字符、低清表格和公式逐项列原因。混合页原文字层和 OCR 可能重叠，同区文字不要重复写。没有足够依据时保留未读取区块。

## 检查证据与交付

重要主张记录物理页、行片段或可验证的区域和字面证据。针对文字层提取项，可以把准备核对的证据写到 /app/work/evidence.json，运行：

~~~sh
python3 /skills/weekly-skill/pdf_evidence.py check /app/work/paper-index.json /app/work/evidence.json
~~~

证据文件格式为 {"evidence":[{"page":3,"line_ids":["p3.l2"],"quote":"原文短句"}]}。工具核对页、片段和短句一致。跨片段按真实顺序提供 ID；OCR、公式图像与多行表格仍要核对原始页面。测试失败时先确认页码、原文字形和断行，不把译文或改写当原文证据。

交付前确认每条要求的值、定位、文件路径和产物真实存在；保留材料缺失、可读性不足或工具不可用的具体页、区域和影响。README.md 包含合成调用示例和依赖说明。
