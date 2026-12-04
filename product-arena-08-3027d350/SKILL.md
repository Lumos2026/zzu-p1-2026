---
name: pdf-structure-map
description: Recover page-level reading order, section hierarchy, table cell coordinates, and formula/figure anchors from a scientific PDF, and emit a verifiable result.json with page-level evidence. Use when a case supplies a PDF (born-digital or scanned) and asks for text extraction, multi-column reading order, table structure, section structure, formula/symbol fidelity, or figure/caption location, especially when every claim must point back to a page and block.
---

# 文献文档解析 — PDF 结构化解析 Skill

把一个真实科研 PDF 解析成**可继续处理的结构化结果**：页级阅读顺序、章节层级、表格单元格、公式编号、图表题注、参考文献，并且每条结果都能指回原页与区块。

核心立场：**宁可标"读不出"，也不靠猜补齐。** 解析结果的价值在于可复核，不在于看起来完整。

## 0. 何时使用

满足任一条即适用：

- 案例给了 PDF（可能是双栏/多栏、跨页表格、扫描件、公式密集），要求提取正文、表格、章节、公式或图表位置；
- 要求"回答问题并给出依据"，且依据必须是页码/段落/表号/公式号；
- 要求核验某段文字或某个数值是否与原文一致。

不适用：只需要对全文做语义摘要、不需要定位证据的任务（那不需要本 Skill 的结构化流程）。

## 1. 运行时契约（先读，再动手）

1. 读 `/input/case.json`。它决定一切：`case_id`、材料文件清单、`output_contract`（必交字段名）、允许的证据范围。**不要**用题目标签、文件名或本 Skill 的示例替你判断输入是什么。
2. 读随附 `task.md`，确认本案例到底问什么（提取？核验？定位？），以及评分要的证据粒度。
3. 最终产物写到 `/app/output/result.json`：
   - `case_id` 原样取自 `case.json`；
   - **`output_contract` 里的每个字段名原样保留**，值来自实际解析，不用本 Skill 的可选结构替换契约字段（契约字段优先，可选字段只在契约未覆盖时补充）；
   - 补充 `status`、`sources`、`uncertainty`、`gaps`、`change_log`。
4. 预算：64 次模型请求 / 900 秒 / 单次回复 16384 token。**先落盘一版诚实的结果，再逐条改进**；不要把预算烧在反复重解析大文件上。
5. 中间件放 `/app/work`，产物放 `/app/output`，不要把中间件混进交付目录。

## 2. 解析流程

### 第 1 步：盘点，不解析

```bash
pdfinfo input.pdf                      # 页数、是否加密、页面尺寸
pdftotext -f 1 -l 1 -layout input.pdf - | head -40
```

判断三件事并写进 `page_map[].notes`：

- **有没有文字层**：`pdftotext` 输出为空或成片乱码 → 走第 6 步 OCR 分支；
- **是不是多栏**：同一行文本里左右两栏被拼在一起（句子中断后接另一段开头）→ 双栏/多栏；
- **页眉页脚与页码**：每页顶部/底部重复的字符串、期刊名、水印、页码，**记录但不计入正文**。

加密 PDF（`pdfinfo` 报 `Encrypted: yes`）：先试 `qpdf --decrypt` 或 `pdftotext` 直读；仍不行则 `status: "blocked"` 并在 `gaps` 写明，不要伪造内容。

### 第 2 步：页级阅读顺序（多栏必做）

`pdftotext -layout` 的列顺序在多栏页面上**不可信**，它只是把字符按坐标插空格。判定方法：

1. 用 `pdftoppm -r 150 -png -f P -l P` 渲染可疑页，或读 `pdftotext -bbox` 的字符坐标；
2. 找**跨栏元素**（通栏标题、通栏表格、跨栏图注、脚注横线）——它们把页面横向切成若干区域（band）；
3. 区域内按"先左栏自上而下、再右栏自上而下"遍历；区域之间按纵向顺序；
4. 用**句子连续性**验证：若某段结尾语义上必须接下段开头，而布局给出的下一段接不上，说明顺序错了，回到坐标重判；
5. 跨页续接：上一页末尾段落与下一页首段常是同一句被截断，按句法判断是否续接，续接时标 `continues_from`。

产出 `reading_order`：每页一个有序块列表，块含 `block_id`、`kind`（title/section/paragraph/caption/footnote/table/formula/reference）、`page`、`locator`（如 `p3.c1.r2`）、首尾若干词作为指纹、以及 `order`。

### 第 3 步：表格（题目要数值时最关键）

表格一律按"单元格"绑定，禁止只给一张 Markdown 表格就完事：

- 记 `table`（印刷表号，如 `Table 2`）、`page`、`caption`（题注原文）、`rows`/`cols`、多层表头（`header_path` 如 `["Treatment","10 mg"]`）；
- 每个要提取的单元格记：`row_path`、`column_path`、`value`、`unit`、`footnote_ref`；
- 跨页续表：同一 `table` 号在两页出现时，用 `continued: true` + `continued_from` 连接，不要当成两张表；
- 空、`—`、`0`、`<0.01`、`n.d.` 是**五个不同的值**，原样保留，不要归一化；
- 数值只从表格文本取。**不许从图里读数**回答表格题；图上读数须标 `source_kind: "figure_estimate"` 并列入 `uncertainty`。

### 第 4 步：章节层级与编号

识别 title / authors / affiliations / abstract / 1..n sections / subsections / acknowledgements / references，保留原始编号与层级深度（`level`）。参考文献逐条保留编号与原始字符串，不要重排、不要补全缺失字段。

### 第 5 步：公式与特殊字符

- 保留公式**显示编号**（如 `(3)`）与所在页，给出 LaTeX 或纯文本转录，并标注转录置信度；
- 上下标、希腊字母、`±`、`≈`、`≤`、`×`、`°`、`Å` 等逐一核对，用渲染图比对易混字符（`0/O`、`1/l`、`µ/u`、`ν/v`）；
- 无法辨认时记 `"unreadable"` + 页码 + 区域，**不要生成一个看起来合理的公式**。

### 第 6 步：扫描件 / 无文字层

```bash
pdftoppm -r 300 -png -f P -l P input.pdf page     # 300 dpi 起步，低质量原件可 400
tesseract page-03.png out -l eng+chi_sim --psm 6  # 版式复杂时改 --psm 4/3
```

后处理必须做：连字符断行合并、页眉页脚剔除、列顺序重排、数字与单位规则校验（OCR 常把 `1` 认成 `l`、`5` 认成 `S`）。OCR 得到的可疑字符在 `uncertainty` 里逐条列出页码与原文片段。

## 3. result.json 结构

契约字段（`output_contract` 里出现什么就填什么）之外，本 Skill 固定产出以下字段，`audit.py` 会检查 `page_map` 与 `target_elements`：

```json
{
  "case_id": "<原样来自 case.json>",
  "status": "success | partial | blocked",
  "page_map": [
    {"page": 1, "kind": "text|scanned|mixed", "columns": 2,
     "has_running_header": true, "has_page_number": true,
     "notes": "双栏，Table 1 通栏"}
  ],
  "reading_order": [
    {"page": 1, "order": 1, "block_id": "p1.b1", "kind": "title",
     "locator": "p1.top", "text_fingerprint": "Attention Is All You Need",
     "continues_from": null}
  ],
  "sections": [
    {"level": 1, "number": "3", "title": "Model Architecture", "page": 2, "locator": "p2.c1.h1"}
  ],
  "target_elements": [
    {"kind": "table_cell|text_span|formula|figure|caption|reference",
     "page": 2, "locator": "p2.t1.r3.c2",
     "table": "Table 2", "row": "3", "column": "SE",
     "row_path": ["Method", "Ours"], "column_path": ["Metric", "SE"],
     "value": "0.42", "unit": "BLEU", "footnote_ref": "a",
     "source_kind": "table_text|body_text|figure_estimate|ocr"}
  ],
  "formulas": [
    {"label": "(3)", "page": 4, "latex": "\\alpha_{t} = ...",
     "locator": "p4.eq3", "confidence": "high|low|unreadable"}
  ],
  "figures": [
    {"label": "Figure 2", "page": 5, "locator": "p5.f2",
     "caption_text": "...", "kind": "chart|diagram|photo|table_image"}
  ],
  "gaps": [
    {"page": 7, "locator": "p7.t3", "reason": "扫描件表格线缺失，列边界不可判"}
  ],
  "uncertainty": [
    {"claim": "0.42", "why": "OCR 把 4 认成 9，渲染图核对后取 4", "page": 2}
  ],
  "sources": [
    {"file": "input.pdf", "pages": "1-9", "method": "pdftotext -layout + pdftoppm 目视核对"}
  ],
  "change_log": [
    {"step": 1, "action": "初版 page_map 落盘"},
    {"step": 2, "action": "补 Table 2 单元格并核对脚注 a"}
  ]
}
```

字段纪律：

- 每个 `target_elements[]` 必须同时有 `page`（整数，≥1，且出现在 `page_map`）与 `locator`；`kind: table_cell` 必须有 `table`、`row`、`column`——缺一项就会被 `audit.py` 标 `review`。
- `locator` 用"页 + 区域"约定：`p{page}.c{栏}.{元素}`，无栏文档用 `p{page}.{元素}`。
- `status: partial` 时 `gaps` 不能为空；`status: success` 时也允许 `gaps` 为空数组，但不能用空数组掩盖没做的检查。

## 4. 异常处置

| 情况 | 处置 |
| --- | --- |
| 加密、无法解密 | `status: blocked`，写明页码与原因，附 1 条可人工接管的说明 |
| 无文字层（扫描件） | 走第 6 步 OCR；`page_map[].kind = "scanned"`；OCR 结果全部标 `source_kind: "ocr"` |
| 字体乱码（`(cid:xx)`） | 换 `pdftotext -enc UTF-8` 或 `-raw`；仍乱码则该页转渲染 + OCR，并在 `uncertainty` 标注 |
| 表格是图片 | 渲染该区域高分辨率图，OCR 或人工转录；标 `kind: "table_image"`，数值置信度降级 |
| 页码与 PDF 物理页不一致 | 同时记 `physical_page` 与 `printed_page`，证据一律以 `physical_page` 为准 |
| 输入文件缺失/损坏 | 立即写 `status: blocked` 的 result.json，不要空跑完再报错 |
| 材料与案例标签冲突 | 以材料为准，冲突写进 `uncertainty` |

## 5. 写盘前自检（30 秒，必做）

```bash
python3 audit.py /app/output/result.json
```

返回 0 = 窄检查通过（页与定位可解、表坐标完整）；返回 1 = 有需复核项，按 `flags` 逐条修；返回 2 = JSON 或字段结构不对。

再人工确认三件事：

1. `result.json` 里 `output_contract` 的每个键都在，且值不是占位符；
2. 每个关键结论都能在 `target_elements` 找到对应条目，条目的 `page` 与 `locator` 真实存在；
3. `status` 与 `gaps` 一致——没做到的检查不许写成功。

## 6. 最小示例（合成材料，非正式案例结果）

输入：一页双栏合成 PDF，通栏 `Table 2` 带脚注 `a`，问"右栏第 2 段的主题 + Table 2 中 SE 列的取值依据"。

```bash
pdfinfo input.pdf && pdftotext -layout -f 1 -l 1 input.pdf - && pdftoppm -r 150 -png -f 1 -l 1 input.pdf p
```

示意输出（节选）：

```json
{"case_id": "demo-synthetic",
 "status": "success",
 "page_map": [{"page": 1, "kind": "text", "columns": 2, "notes": "Table 2 通栏"}],
 "target_elements": [
   {"kind": "text_span", "page": 1, "locator": "p1.c2.p2",
    "value": "该段讨论训练稳定性", "source_kind": "body_text"},
   {"kind": "table_cell", "page": 1, "locator": "p1.t2.r1.c3",
    "table": "Table 2", "row": "1", "column": "SE",
    "column_path": ["Metric", "SE"], "value": "0.42", "unit": "BLEU",
    "footnote_ref": "a", "source_kind": "table_text"}],
 "gaps": [], "uncertainty": [], "sources": [{"file": "input.pdf", "pages": "1"}]}
```

## 7. 局限（写给使用者，也写给评分者）

- 不做语义理解：图表内容与公式含义按结构元素处理，不解释科学结论。
- 纯图片表格的数值只能靠 OCR/人工转录，置信度必然低于带文字层的表格，结果里会显式降级。
- 阅读顺序判定基于版面几何 + 句子连续性启发式，极端版式（三栏混排、环绕图）可能仍需人工核对，此时在 `gaps` 标注具体页。
- 不做跨文档合并，不做参考文献联网补全（避免引入原文没有的信息）。
