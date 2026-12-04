---
name: evidence-grounded-kg
description: Build a citation-grounded knowledge graph from papers: nodes are entities that literally appear in the text, edges carry predicate, direction, scope and a page locator, aliases are merged only with recorded evidence, and every node and edge can be traced back to a source snippet. Use when a case asks for a knowledge graph, entity/relation extraction with provenance, cross-paper entity alignment, or graph queries over a paper set.
---

# 文献知识图谱构建 — 实体落地 + 边有出处 Skill

把一批论文转成**带证据的节点与边**，并且图谱能回答真实查询、每条边都能回到原文位置。

四条硬约束（对应评分四问）：

1. **抽得准**：实体对应论文里**真实出现**的科研对象（研究者、材料、方法、任务、指标、结论），不凭常识补全；
2. **连得对**：关系类型、方向、适用条件与原文一致，不把共现、综述转述、推测当成直接证据；
3. **对得齐**：同一对象的别名/缩写/大小写/同名冲突处理正确，既不重复建点，也不误合并；
4. **查得到、回得去**：图谱能回答问题，节点与边都能回到具体位置与原文片段。

## 0. 何时使用

- 案例给一篇或多篇论文，要求建知识图谱、抽实体关系、跨文对齐、回答图谱查询；
- 要求"每条边有出处"、"合并要有依据"。

不该触发：只要单篇断言+证据（走 nanopublication 流程）。

## 1. 运行时契约

1. 读 `/input/case.json`：`case_id`、论文清单、实体/关系类型要求（若有）、查询问题（若有）、`output_contract`。
2. 读 `task.md` 确认要覆盖的实体类型、关系类型、必答查询。
3. 产物写 `/app/output/result.json`；大图谱可另存 `graph.json`（同源）。
4. 预算 64 请求 / 900 秒 / 16k token。**先建实体表，再连边**，避免边引用了不存在的点。
5. 只用材料内信息；外部常识不进图谱（要进必须标 `source: external` 并说明）。

## 2. 工作流程

### 第 1 步：实体抽取（抽得准）

- 逐篇扫，抽 `method`、`task`、`dataset`、`metric`、`material`、`finding`、`author/venue` 等类型；
- **每个实体必须有原文出现证据**：`mentions[]` 记 `locator` + `surface`（原文写法）；
- 实体 `id` 用稳定 slug：`method:continuity-reorder`、`dataset:synthetic-2col-120p`、`metric:order-accuracy`；
- 文中没出现但被常识补出来的概念**不入图**。

### 第 2 步：别名与合并（对得齐）

- 收集每实体的表面形式：全称、缩写（`SS` = spike sorting）、大小写变体、不同语言写法；
- 合并判据（按证据强度）：同一论文内缩写展开 > 跨论文题名/定义一致 > 同一 DOI 的同一对象；
- **只有"名字像"不许合并**（`BERT` vs `BERT-based ranker` 是两个对象）；
- 每次合并记 `merge`：`{merged: [...], into: "id", basis: "缩写展开（p2 定义 SS = spike sorting）"}`；
- 同名不同义（两篇论文都叫"Model A"但指不同模型）→ 建不同 id，`disambiguation` 记差异。

### 第 3 步：连边（连得对）

每条边写全：

- `source` / `target`：必须是已存在的节点 id；
- `predicate`：受控动词（`uses`、`trained_on`、`evaluated_on`、`outperforms`、`improves`、`requires`、`part_of`、`reports`）；
- 方向：`A outperforms B` 不能写成 `B outperforms A`；
- `scope`：适用条件（数据集/任务/设置），无信息写 `unspecified`；
- `locator`：页 + 段/表/图，**必填**；
- `evidence`：原文片段（≤2 句）；
- `claim_type`：`direct`（原文直述）/ `aggregated`（跨句归纳）/ `cited`（转述他人工作）——**这三类不可混同**，`cited` 的边不能当作本文结论使用。

### 第 4 步：查询与自检

- 若案例给了查询问题：逐题用图回答，答案里带支撑边 id（`supported_by: ["e12"]`）；
- 答不了的问题写 `unanswerable` + 缺什么（缺实体？缺边？原文未报告）；
- 去重：同一 `(source, predicate, target, scope)` 只保留一条，多出处合并到 `provenance[]`（不新建重复边）。

## 3. result.json 结构

```json
{
  "case_id": "<来自 case.json>",
  "status": "success | partial | blocked",
  "nodes": [
    {"id": "method:continuity-reorder", "type": "method",
     "label": "Sentence-continuity reorder", "aliases": ["continuity reorder", "CR"],
     "mentions": [{"paper": "p1", "locator": "p4, Sec. 3.2", "surface": "continuity-based reordering"}]},
    {"id": "metric:order-accuracy", "type": "metric", "label": "Order accuracy",
     "aliases": ["accuracy"], "mentions": [{"paper": "p1", "locator": "p6, Table 3", "surface": "Accuracy"}]}
  ],
  "edges": [
    {"source": "method:continuity-reorder", "predicate": "outperforms",
     "target": "method:rule-based", "scope": "120-page two-column test set",
     "locator": "p6, Table 3", "evidence": "Ours 91.2 vs Rule-based 78.4",
     "claim_type": "direct"},
    {"source": "method:continuity-reorder", "predicate": "evaluated_on",
     "target": "metric:order-accuracy", "scope": "test split",
     "locator": "p6, Sec. 4.2", "evidence": "we report order accuracy",
     "claim_type": "direct"}
  ],
  "merges": [{"into": "method:continuity-reorder", "merged": ["CR", "continuity-based reordering"],
              "basis": "p4 首次出现时给出缩写定义"}],
  "disambiguation": [{"label": "Model A", "nodes": ["method:model-a-p1", "method:model-a-p2"],
                      "basis": "两篇论文的 Model A 参数与任务不同（p2 vs p5）"}],
  "queries": [{"question": "哪种方法在长文档顺序恢复上更好？",
               "answer": "continuity-reorder 在 120 页测试集上优于 rule-based",
               "supported_by": ["e1"], "status": "answered"}],
  "uncertainty": [], "gaps": [],
  "sources": [{"file": "p1.pdf, p2.pdf", "pages": "1-8 / 1-10", "method": "pdftotext + 表格核对"}],
  "change_log": [{"step": 3, "action": "合并重复边 e1/e7 为一条并保留双出处"}]
}
```

字段纪律（`audit.py` 会查）：

- `nodes[].id` 唯一非空；
- 每条边的 `source`、`target` 必须是已存在的节点 id；`predicate` 非空；
- 每条边必须有非空 `locator`；
- 同一 `(source, predicate, target, scope)` 不得重复出现——多出处请合并到 `provenance[]`。

## 4. 异常处置

| 情况 | 处置 |
| --- | --- |
| 实体只见于图/表 | 用题注文本建点，`surface` 记题注，标 `from_caption` |
| 缩写未定义 | 不猜展开；`aliases` 只记原文写法，`uncertainty` 说明 |
| 关系方向不明（"A 与 B 相关"） | 用 `associated_with` 无向表达，不加方向性动词 |
| 跨文同名歧义 | 建不同 id + `disambiguation` |
| 转述他人工作 | `claim_type: cited`，不与本文 `direct` 混用 |
| 论文间结论冲突 | 两条边都保留，`uncertainty` 记冲突，不取平均 |

## 5. 写盘前自检

```bash
python3 audit.py /app/output/result.json
```

返回 1 常见 flag：`unknown endpoint or predicate`（端点不在 nodes 或 predicate 空）、`edge has no evidence location`（缺 locator）、`duplicate scoped edge`（重复边未合并）。

人工确认：

1. 抽 3 个节点，回原文确认该 surface 真的出现；
2. 抽 3 条边，确认方向与原文一致、evidence 真的支撑；
3. 合并项都有 `basis`，且没有"仅名字像"的合并；
4. 必经查询都有答案或明确 `unanswerable`。

## 6. 最小示例（合成材料，非正式案例结果）

```json
{"case_id": "demo-synthetic", "status": "success",
 "nodes": [{"id": "method:cr", "type": "method", "label": "Continuity reorder", "aliases": ["CR"],
            "mentions": [{"paper": "p1", "locator": "p4", "surface": "continuity-based reordering"}]},
           {"id": "method:rule", "type": "method", "label": "Rule-based", "aliases": [],
            "mentions": [{"paper": "p1", "locator": "p2", "surface": "rule-based"}]}],
 "edges": [{"source": "method:cr", "predicate": "outperforms", "target": "method:rule",
            "scope": "120-page test set", "locator": "p6, Table 3",
            "evidence": "91.2 vs 78.4", "claim_type": "direct"}],
 "merges": [], "disambiguation": [], "queries": [],
 "uncertainty": [], "gaps": [], "sources": [{"file": "demo.pdf", "pages": "1-8"}]}
```

## 7. 局限

- 不做外部知识补全，图谱只反映材料内陈述；跨文合并依赖原文证据，证据不足时保留独立节点。
- 大型语料（>20 篇）在 900 秒内可能只覆盖核心实体与关系，会如实标 `partial` 并在 `gaps` 列未处理篇目。
- 谓词表为可读英文动词，不做本体对齐（如映射到 Wikidata 属性）。
