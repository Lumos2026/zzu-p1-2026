# termlocked-bilingual-translate — 使用与方法说明

> 交付物是**可被 Agent 调用的 Skill**，不是预制译文。平台用自己的 3 个固定案例运行本 Skill。本文档说明调用方式、输入输出、方法、限制与自查。

## 1. 用途

把科研文献翻成段落级双语对照，并保证三件事：段落不漏不重不错位、术语全篇统一、数字/单位/引用/公式编号原样保留。针对基础 Agent 的典型失败设计：整段改写丢限定词、术语前后漂移、漏段、把 `may` 译成"会"。

## 2. 文件与依赖

```
SKILL.md            Skill 本体（Agent 的作业指令）
README.md           本文档
audit.py            结构+字面量检查器（Python 3.8+ 标准库，零依赖）
examples/demo.json  最小示例（合成材料，非正式结果）
```

| 需要 | 命令 | 说明 |
| --- | --- | --- |
| 抽文本 | `pdftotext -layout` | 有文字层的 PDF |
| 渲染核对 | `pdftoppm -r 150 -png` | 多栏/公式页目视核对 |
| 扫描件 | `tesseract -l eng+chi_sim` | 无文字层时使用，结果标 `ocr` |

`audit.py` 不联网、不需安装：

```bash
python3 audit.py examples/demo.json    # 0 通过 / 1 需复核 / 2 结构错
```

## 3. 调用步骤

1. 把本目录装到 skills 路径（平台为 `/skills/weekly-skill`），确认 `SKILL.md` frontmatter 的 `name`/`description` 合法。
2. Agent 读 `/input/case.json`：取 `case_id`、原文路径、**段落清单（expected_ids）**、语向、`output_contract`。
3. 按 `SKILL.md` 第 2 节：抽段编号 → 建术语表 → 逐段翻译（携带上文与术语）→ 双语对照自检。
4. 写 `/app/output/result.json`（结构见 `SKILL.md` 第 3 节），契约字段原样保留。
5. `python3 audit.py /app/output/result.json`，返回 1 按 `flags` 修。

## 4. 输入与输出

输入最小形状：

```json
{"case_id": "case-1",
 "materials": [{"path": "paper.pdf"}],
 "source_lang": "en", "target_lang": "zh",
 "expected_ids": ["s1", "s2", "s3"],
 "output_contract": {"translation": "array", "termbase": "array"}}
```

输出最小可校验骨架（`expected_ids` 为案例原文，`segments` 的 id 序列必须与之逐位相同）：

```json
{"case_id": "case-1", "status": "success",
 "expected_ids": ["s1", "s2"],
 "termbase": [{"source_term": "spike sorting", "target_term": "锋电位分类", "first_occurrence": "s1"}],
 "segments": [{"id": "s1", "source": "32 channels (Fig. 2).", "target": "32 个通道（图 2）。",
               "status": "ok", "locator": "p1.p1"}],
 "untranslated": [], "uncertainty": [], "gaps": []}
```

## 5. 关键方法（相对不装 Skill 的改善点）

| 方法 | 针对的失败 | 做法 |
| --- | --- | --- |
| 先对齐后翻译 | 漏段、重段、编号错位 | 先落盘段落清单并与案例 `expected_ids` 逐位核对，再动笔 |
| 术语表锁定 + 全篇回填 | 同一术语前后不同译名 | 抽术语→锁定→译完回扫，改动记 `change_log` |
| 上下文携带 | 跨页/长文指代丢失、段落重复译 | 每段带上文末句与命中术语，跨页段合并 |
| 字面量守恒 | 数字/单位/引用被改写 | 译文原位保留，`audit.py` 对比 source/target 的字面量集合 |
| 状态显式化 | 没译的段被当成功 | `status: ok/unclear/skipped` 三态，缺省即 ok，必须显式声明 |

## 6. 失败处理

| 触发 | 处置 |
| --- | --- |
| 扫描件/无文字层 | OCR 后翻译，段 `locator` 标 `ocr`，可疑字符进 `uncertainty` |
| 公式为图片 | 保留编号与位置，主体写占位，不臆造公式 |
| 原文残缺 | 该段 `status: unclear` + 说明缺什么，不补写 |
| 语言混杂 | 按段主语言定语向，专有名词原样保留 |
| 术语冲突 | 以首次出现为准，冲突进 `uncertainty` |
| 输入缺失 | 直接产出 `status: blocked` 的 result.json |

## 7. 自查清单

- [ ] `audit.py` 返回 0；
- [ ] `segments` 的 id 序列与 `expected_ids` 完全一致；
- [ ] 未译段显式标 `unclear`/`skipped` 并写明理由；
- [ ] 术语表每条都被 `segments[].terms` 命中过；
- [ ] 抽查三段：`may/might` 未被强化，`not all` 未译成"都不"；
- [ ] 数字、单位、`[n]`、`(3)`、`Fig./Table` 编号在译文中位置未变。

## 8. 范围与限制

适用：英→中/中→英的科研文献段落级翻译、双语对照、术语一致性校验。局限：不评价文风优劣；图片文字靠 OCR；极端版式下段落边界可能需人工确认（会在 `gaps` 标明页）。

## 9. 变更记录

- v1：原型（单文件 SKILL.md + 窄检查）。
- v2（本次）：重写 SKILL.md，补齐运行时契约、四步流程、`status` 三态、术语回填与字面量守恒规则；新增本文档与 `examples/demo.json`。
