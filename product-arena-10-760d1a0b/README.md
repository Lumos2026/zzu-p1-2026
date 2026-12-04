# evidence-grounded-kg — 使用与方法说明

> 交付物是可被 Agent 调用的 Skill。平台用自己的固定案例（论文集）运行本 Skill。

## 1. 用途

把一批论文构成带证据的知识图谱：实体只取原文真实出现者，边带谓词/方向/适用范围/页码出处，别名合并必须有依据，并能回答指定查询。目标是"查得到、回得去"，不是画一张好看的关系图。

## 2. 文件与依赖

```
SKILL.md             Skill 本体
README.md            本文档
audit.py             检查器：节点唯一、端点存在、谓词非空、边有 locator、无重复边（零依赖）
examples/demo.json   最小示例（合成材料）
```

| 需要 | 命令 | 说明 |
| --- | --- | --- |
| 抽文本 | `pdftotext -layout` | 多篇论文逐篇抽取 |
| 表格/图注核对 | `pdftoppm -r 150 -png` | 实体来自表头/图注时 |

```bash
python3 audit.py examples/demo.json    # 0 通过 / 1 需复核 / 2 结构错
```

## 3. 调用步骤

1. 装到 skills 路径（平台为 `/skills/weekly-skill`）。
2. 读 `/input/case.json`：论文清单、实体/关系类型、查询问题、`output_contract`。
3. 建实体表（每实体带 `mentions`：locator + surface 原文写法）。
4. 别名合并（记录 `basis`），同名歧义建不同 id 并记 `disambiguation`。
5. 连边：source/predicate/target/scope/locator/evidence/claim_type 全填，重复边合并。
6. 回答查询（带 `supported_by` 边 id），写 `/app/output/result.json`，跑 `audit.py`。

## 4. 输入与输出

输入最小形状：

```json
{"case_id": "case-1", "materials": [{"path": "p1.pdf"}, {"path": "p2.pdf"}],
 "entity_types": ["method", "dataset", "metric"],
 "queries": ["哪种方法在长文档顺序恢复上更好？"],
 "output_contract": {"nodes": "array", "edges": "array", "queries": "array"}}
```

输出骨架：

```json
{"case_id": "case-1", "status": "success",
 "nodes": [{"id": "method:cr", "type": "method", "label": "Continuity reorder", "aliases": ["CR"],
            "mentions": [{"paper": "p1", "locator": "p4", "surface": "continuity-based reordering"}]}],
 "edges": [{"source": "method:cr", "predicate": "outperforms", "target": "method:rule",
            "scope": "120-page test set", "locator": "p6, Table 3",
            "evidence": "91.2 vs 78.4", "claim_type": "direct"}],
 "merges": [], "disambiguation": [], "queries": []}
```

## 5. 关键方法

| 方法 | 针对的失败 | 做法 |
| --- | --- | --- |
| 实体必有 mentions | 凭常识造实体 | 每个节点挂 locator + 原文 surface |
| 合并分级 | 误合并同名对象 | 缩写展开 > 题名/定义一致 > 同 DOI；"名字像"不合并 |
| 边四要素 + 出处 | 边无出处、方向反 | source/predicate/target/scope + locator + evidence |
| claim_type 分治 | 转述当结论 | direct / aggregated / cited 三态 |
| 重复边合并 | 平行边污染图谱 | 同四元组合并，多出处进 `provenance[]` |

## 6. 失败处理

| 触发 | 处置 |
| --- | --- |
| 实体只在图/表注 | 用题注文本建点，标 `from_caption` |
| 缩写无定义 | 不猜展开，记 `uncertainty` |
| 关系方向不明 | 用 `associated_with` 无向表达 |
| 跨文同名 | 不同 id + `disambiguation` |
| 论文结论冲突 | 两边都留，记冲突，不取平均 |
| 语料过大 | `partial` + `gaps` 列未处理篇目 |

## 7. 自查清单

- [ ] `audit.py` 返回 0；
- [ ] 每个节点都有 mentions；
- [ ] 每条边都有 locator 与 evidence；
- [ ] 合并项都有 `basis`；
- [ ] 必经查询有答案或 `unanswerable`；
- [ ] 没有 `cited` 边被当本文结论。

## 8. 范围与限制

适用：论文集的实体关系抽取、跨文对齐、证据可回溯的图谱构建与查询。局限：不做外部知识补全与本体映射；大语料在预算内可能只覆盖核心部分。

## 9. 变更记录

- v1：原型（单文件 SKILL.md + 窄检查）。
- v2（本次）：重写 SKILL.md，补齐运行时契约、三阶段流程、合并判据与 claim_type、重复边合并；新增本文档与示例。
