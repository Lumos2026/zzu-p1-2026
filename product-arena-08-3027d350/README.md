# pdf-structure-map — 使用与方法说明

> 本题交付物是一个**可被 Agent 调用的 Skill**，不是预先算好的解析结果。平台用自己的 3 个固定案例运行本 Skill，本文档说明如何调用、输出什么、怎么自查、失败怎么办。

## 1. 这是什么

把一份科研 PDF 解析成结构化、可回溯到页码的 JSON：页级阅读顺序、章节层级、表格单元格、公式编号、图表题注、参考文献。针对四类高频失败点设计：多栏串栏、表格结构丢失、页眉页脚混入正文、结论无法回溯。

## 2. 目录与依赖

```
SKILL.md          Skill 本体（Agent 读这个文件就知道怎么做）
README.md         本文档：调用步骤、输入输出、方法、限制、自查
audit.py          零依赖结构检查器（Python 3.8+ 标准库，不联网）
examples/demo.json 最小示例输入（合成材料，非正式案例结果）
```

运行时工具（由平台镜像提供，缺任一项时按第 6 节降级）：

| 用途 | 命令 | 缺失时 |
| --- | --- | --- |
| 页数/加密状态 | `pdfinfo` | 用 `pdftotext -f 1 -l 1` 试探；仍不可判则 `status: blocked` |
| 文字提取 | `pdftotext -layout` | 转 `pdftoppm` + `tesseract` OCR |
| 页面渲染 | `pdftoppm` | 无法目视核对，`uncertainty` 里声明"未做渲染核对" |
| OCR | `tesseract` | 扫描件案例降级为 `status: partial` 并列出未识别页 |

`audit.py` 只需要 Python 3.8+ 标准库，**不需要安装任何东西**：

```bash
python3 audit.py examples/demo.json    # 返回 0 通过 / 1 需复核 / 2 输入异常
```

## 3. 调用步骤（一次完整解析）

1. **装上 Skill**：把本目录放到 Agent 的 skills 路径（平台为 `/skills/weekly-skill`），确认 `SKILL.md` 的 frontmatter 有合法 `name` 与 `description`。
2. **读输入**：Agent 读 `/input/case.json` 取 `case_id`、材料清单、`output_contract`；读随附 `task.md` 取任务要求。
3. **按 SKILL.md 第 2 节走六步**：盘点 → 阅读顺序 → 表格 → 章节 → 公式 → 扫描件分支；每步只做到案例要求的粒度，不做无谓的全篇深挖。
4. **落盘**：`/app/output/result.json`，契约字段原样保留，附加 `status/sources/uncertainty/gaps/change_log`。
5. **自查**：`python3 audit.py /app/output/result.json`，返回 1 就按 `flags` 修，返回 2 先修 JSON 结构。
6. **交付**：`/app/output` 下只放最终产物，中间件留在 `/app/work`。

## 4. 输入与输出

**输入**：`/input/case.json`。最少可用的形状：

```json
{"case_id": "case-1",
 "materials": [{"path": "input.pdf", "kind": "pdf"}],
 "output_contract": {"answer": "string", "evidence": "array"}}
```

真实案例的字段可能更多；`output_contract` 里出现什么字段，`result.json` 就必须有什么字段，且键名不得改写。

**输出**：`/app/output/result.json`，字段定义见 `SKILL.md` 第 3 节。最小可校验骨架：

```json
{"case_id": "case-1", "status": "success",
 "page_map": [{"page": 1, "kind": "text", "columns": 2}],
 "target_elements": [{"kind": "table_cell", "page": 1, "locator": "p1.t2.r1.c2",
                      "table": "Table 2", "row": "1", "column": "SE",
                      "value": "0.42", "unit": "BLEU", "source_kind": "table_text"}],
 "gaps": [], "uncertainty": [], "sources": [{"file": "input.pdf", "pages": "1"}]}
```

## 5. 关键方法（为什么比不装 Skill 更准）

| 方法 | 解决的问题 | 具体做法 |
| --- | --- | --- |
| 跨栏元素切带 + 句法连续性校验 | `pdftotext -layout` 在多栏页上把左右栏拼成一句 | 先按通栏元素切带，再栏内纵向遍历，最后用句子接续语义反查顺序，接不上就回坐标重判 |
| 单元格坐标绑定 | 表格变一张 Markdown 后无法定位、跨页续表被拆成两张 | 每个数值绑定 `table/row/column/row_path/column_path/unit/footnote_ref` + 页码 + locator |
| 元字符区分 | 空、`—`、`0`、`<0.01`、`n.d.` 被归一化成空 | 五个值原样保留，禁止自动清洗 |
| 证据分层 | 结论无法复核 | 每条结论挂 `target_elements` 条目；图上读数单独标 `figure_estimate` 并进 `uncertainty` |
| 诚实降级 | 读不出时靠猜补齐 | `status: partial/blocked` + `gaps` 写明页与原因 |

## 6. 失败处理

| 触发 | 表现 | 处置 |
| --- | --- | --- |
| 加密 PDF | `pdfinfo` 报 `Encrypted: yes`，`pdftotext` 报错 | 试 `qpdf --decrypt`；失败则写 `status: blocked` 并给人工接管说明 |
| 无文字层 | `pdftotext` 输出空 | 300 dpi 渲染 + `tesseract`，结果标 `source_kind: "ocr"` |
| 字体乱码 | 文本出现 `(cid:12)` 之类 | 换 `-enc UTF-8` / `-raw`；仍乱码则该页走 OCR 并在 `uncertainty` 标注 |
| 表格为图片 | 文本层里没有表格内容 | 渲染该区域，OCR 或人工转录，标 `table_image`，数值置信度降级 |
| 页码错乱 | 印刷页码 ≠ 物理页 | 双记 `physical_page` / `printed_page`，证据以物理页为准 |
| 输入缺失 | 文件不存在或为空 | 立即产出 `status: blocked` 的 result.json，不要空跑 |
| 契约字段不认识 | `output_contract` 出现未见过字段名 | 原样保留该键，按字面语义尽力填，并在 `uncertainty` 说明取值依据 |

## 7. 自查清单（提交/使用前逐条过）

- [ ] `audit.py` 返回 0；
- [ ] `output_contract` 每个键都在，值非占位符；
- [ ] 每个 `target_elements` 的 `page` 都在 `page_map` 里，`locator` 可复现；
- [ ] 表格数值都带 `unit` 与 `source_kind`；
- [ ] `status` 与 `gaps` 自洽（partial 必有 gaps）；
- [ ] 没有把页眉页脚写进正文块；
- [ ] 没有出现"从图里读数却标成表格值"的条目。

## 8. 适用范围与限制

适用：带文字层或可 OCR 的科研 PDF；双栏/多栏、含表格与公式的正文页；需要页级证据的问答、提取、核验任务。

不适用/有局限：图表科学含义、公式推导正确性不评判（按结构元素处理）；纯图片表格数值置信度低；极端版式（三栏混排、文字环绕图）需人工核对，会在 `gaps` 指明页码；不做跨文档合并与联网补全。

## 9. 变更记录

- v1：初版原型，单文件 `SKILL.md` + 窄检查脚本（本地 20 条正反例通过）。
- v2（本次提交）：重写 `SKILL.md`，补齐运行时契约（`case.json` / `output_contract` / 预算 / 落盘路径）、六步流程、字段纪律、异常处置表与写盘前自检；新增本文档与 `examples/demo.json`；明确"契约字段优先、可选字段不替换"。
