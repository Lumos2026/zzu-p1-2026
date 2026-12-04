# assertion-evidence-nanopub — 使用与方法说明

> 交付物是可被 Agent 调用的 Skill。平台用自己的固定案例（论文段落）运行本 Skill。

## 1. 用途

把论文里的结论句拆成原子断言，每条绑定最小证据片段与位置，导出机器可读结构（断言—证据—论文元数据）。目的是让下游程序能直接消费，而不是再人工清洗"一段摘要"。

## 2. 文件与依赖

```
SKILL.md             Skill 本体
README.md            本文档
audit.py             检查器：断言/证据 id 唯一、证据可解析、四要素齐全（零依赖）
examples/demo.json   最小示例（合成材料）
```

| 需要 | 命令 | 说明 |
| --- | --- | --- |
| 抽文本 | `pdftotext -layout` | 有文字层 |
| 表格核对 | `pdftoppm -r 150 -png` | 数值需目视确认 |

```bash
python3 audit.py examples/demo.json    # 0 通过 / 1 需复核 / 2 结构错
```

## 3. 调用步骤

1. 装到 skills 路径（平台为 `/skills/weekly-skill`）。
2. 读 `/input/case.json`：论文路径、字段要求、序列化形态、`output_contract`。
3. 切"可判断句"，把并列/因果/比较句拆成原子断言。
4. 每条写全 subject / predicate / object / scope（无信息写 `unspecified`）。
5. 绑定最小证据：`evidence_id` + `locator` + `quote`。
6. 补来源元数据与置信度，写 `/app/output/result.json`，跑 `audit.py`。

## 4. 输入与输出

输入最小形状：

```json
{"case_id": "case-1", "materials": [{"path": "paper.pdf"}],
 "require": {"confidence": true, "serialization": "json"},
 "output_contract": {"assertions": "array", "evidence": "array"}}
```

输出骨架：

```json
{"case_id": "case-1", "status": "success",
 "paper": {"title": "...", "authors": ["A"], "year": 2024},
 "assertions": [{"id": "a1", "subject": "method:x", "predicate": "outperforms",
                 "object": "baseline:y (91.2 vs 78.4)", "scope": "120-page test set",
                 "evidence_id": "e1", "confidence": "high"}],
 "evidence": [{"id": "e1", "locator": "p6, Table 3", "quote": "Ours 91.2 vs Rule-based 78.4"}]}
```

## 5. 关键方法

| 方法 | 针对的失败 | 做法 |
| --- | --- | --- |
| 原子化 | 一段塞进一个"断言"字段 | 并列/因果/比较句拆成多条，一句可拆 2-3 条 |
| 四要素强制 | 断言无限定、方向反了 | subject/predicate/object/scope 全填，方向对齐原文 |
| 最小证据 | 证据是整段、无法对应 | quote ≤2 句 + locator 到页/表/图 |
| scope 不空 | 结论被当无限定命题 | 无信息写 `unspecified`，不允许留空 |
| 置信度分层 | 推测和事实同权 | high/medium/low + modality |

## 6. 失败处理

| 触发 | 处置 |
| --- | --- |
| 指代不明 | `context` 补前后句，实体写明确；仍不明则 low |
| 数值只在图里 | 只写趋势断言，标 figure 来源 |
| 模糊词（significant） | 保留原词进 quote，confidence=low |
| 一证据多断言 | 共享 evidence_id，断言仍逐条列出 |
| 段落无可判断事实 | 不输出断言，`gaps` 说明 |
| 扫描件 | OCR 后抽取，locator 标 ocr |

## 7. 自查清单

- [ ] `audit.py` 返回 0；
- [ ] 每条断言的 quote 能在原文找到；
- [ ] 关系方向未反；
- [ ] scope 无空值；
- [ ] 没有"一条断言承载整段结论"；
- [ ] 推测项都标了 low。

## 8. 范围与限制

适用：论文断言抽取、事实三元组 + 证据、nanopublication 结构化导出。局限：不做事实核查、不做本体规范化、图片内数值只能给趋势。

## 9. 变更记录

- v1：原型（单文件 SKILL.md + 窄检查）。
- v2（本次）：重写 SKILL.md，补齐运行时契约、原子化规则、四要素与 scope 纪律、证据最小化；新增本文档与示例。
