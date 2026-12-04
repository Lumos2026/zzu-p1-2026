# anchored-reading-notes — 使用与方法说明

> 交付物是可被 Agent 调用的 Skill。平台用自己的固定案例（论文）运行本 Skill。

## 1. 用途

把论文转成章节对齐、锚点齐全的结构化笔记：每条关键笔记能指回页/段/图表；区分原文报告值、推算值、论文内冲突；结论与"成立条件"分开记，便于下次阅读与写作直接复用。

## 2. 文件与依赖

```
SKILL.md             Skill 本体
README.md            本文档
audit.py             检查器：锚点数量、推算式、冲突双锚点（零依赖）
examples/demo.json   最小示例（合成材料）
```

| 需要 | 命令 | 说明 |
| --- | --- | --- |
| 抽文本 | `pdftotext -layout` | 有文字层 |
| 渲染核对 | `pdftoppm -r 150 -png` | 双栏/图表页 |

```bash
python3 audit.py examples/demo.json    # 0 通过 / 1 需复核 / 2 结构错
```

## 3. 调用步骤

1. 装到 skills 路径（平台为 `/skills/weekly-skill`）。
2. 读 `/input/case.json`：论文路径、笔记字段要求、`output_contract`。
3. 按原文结构建 `skeleton`（保留章节编号与物理页码）。
4. 逐节抽笔记，标 `status`: reported / derived / conflict。
5. 结论与 conditions 分开写；推算值给 `expression`；冲突给两个 locator。
6. 写 `/app/output/result.json`（需要可读版再写 `notes.md`，同源），跑 `audit.py`。

## 4. 输入与输出

输入最小形状：

```json
{"case_id": "case-1", "materials": [{"path": "paper.pdf"}],
 "note_fields": ["claim", "evidence", "conditions", "locators"],
 "output_contract": {"notes": "array", "skeleton": "array"}}
```

输出骨架：

```json
{"case_id": "case-1", "status": "success",
 "skeleton": [{"section": "3", "title": "Method", "page": 4}],
 "notes": [
   {"section": "3", "claim": "...", "evidence": "...", "conditions": "...",
    "locators": ["p4"], "status": "reported"},
   {"section": "4", "claim": "...", "locators": ["p4", "p6"], "status": "derived",
    "expression": "(91.2-78.4)/78.4 = 16.3%"}],
 "questions": [], "reusable": [], "uncertainty": [], "gaps": []}
```

## 5. 关键方法

| 方法 | 针对的失败 | 做法 |
| --- | --- | --- |
| 骨架跟随原文 | 套通用摘要模板、丢失论证顺序 | 用论文自身章节编号建 skeleton |
| 三态笔记 | 报告值/推算值/冲突混为一谈 | reported / derived / conflict 分治，各有必填 |
| 结论与条件分离 | 结论脱离前提被滥用 | `conditions` 必写（无前提则显式写"未报告"） |
| 推算留式 | 数字来路不明、无法复算 | `expression` 写算式 + 两个 locator |
| 冲突不裁决 | 静默二选一 | 双锚点并列，交人工 |

## 6. 失败处理

| 触发 | 处置 |
| --- | --- |
| 扫描件 | OCR 后记笔记，locator 标 `ocr` |
| 页码错乱 | 双记 printed/physical，锚点用物理页 |
| 无"局限"章节 | 从讨论段让步句抽，标 `derived` |
| 数值矛盾 | `status: conflict`，不裁决 |
| 图表为图片 | 只记图号与题注，不推测数值 |
| 材料截断 | `status: partial` + `gaps` |

## 7. 自查清单

- [ ] `audit.py` 返回 0；
- [ ] 每条 `reported` 至少 1 个 locator；
- [ ] 每条 `derived` 有算式且能复算；
- [ ] 每条 `conflict` 有 2 个不同 locator；
- [ ] 结论与 conditions 分开；
- [ ] 未报告的没写成事实。

## 8. 范围与限制

适用：单篇论文的结构化阅读笔记、摘要+要点、跨论文比较前的单篇整理。局限：不替代精读；图片型图表只能记题注；冲突需人工裁决。

## 9. 变更记录

- v1：原型（单文件 SKILL.md + 窄检查）。
- v2（本次）：重写 SKILL.md，补齐运行时契约、三态笔记规则、结论-条件分离、冲突处置；新增本文档与示例。
