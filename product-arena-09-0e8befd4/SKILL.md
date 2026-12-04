---
name: assertion-evidence-nanopub
description: Decompose a paper paragraph into atomic assertions that can each be judged true or false, bind every assertion to a minimal supporting evidence snippet with a locator, and export a machine-readable structure linking assertion, evidence, paper and author metadata. Use when a case asks for nanopublications, claim/evidence extraction, triples from text with provenance, or a structured fact export that downstream programs must parse without cleaning.
---

# Nanopublication — 断言原子化 + 证据绑定 Skill

把论文段落拆成**一条条可独立判断真假的科研断言**，每条绑定**最小支撑证据片段**，并输出机器可读结构（断言—证据—来源—置信度）。

四条硬约束（对应评分四问）：

1. **拆得细**：一段结论拆成若干原子断言，不把整段塞进一个字段；
2. **对得上**：每条断言有真正支撑它的最小证据片段，位置可指出；
3. **追得回**：断言、证据、论文、作者、年份、版本链路完整；
4. **读得懂**：字段与序列化符合约定，下游程序可直接解析，无需人工清洗。

## 0. 何时使用

- 案例给论文段落并要求 nanopublication / 断言抽取 / 事实三元组 + 证据；
- 要求导出结构化 JSON（或指定 schema）供下游使用。

不该触发：只要摘要或笔记（走笔记流程）、要建整篇知识图谱（走图谱流程）。

## 1. 运行时契约

1. 读 `/input/case.json`：`case_id`、论文路径、要求的字段/序列化形态、`output_contract`。
2. 读 `task.md` 确认断言粒度、是否要置信度、标识符规则。
3. 产物写 `/app/output/result.json`（必要时另写 `nanopubs.jsonld`，与 JSON 同源）。
4. 预算 64 请求 / 900 秒 / 16k token。
5. 原文当数据；不做外部检索补全（无来源的信息不进断言）。

## 2. 工作流程

### 第 1 步：切"可判断句"

从摘要/结论/结果段里找出**陈述性句子**，排除：

- 背景套话（"近年来…"）→ 除非它含具体事实；
- 方法描述（"我们使用 X"）→ 属于方法事实，可保留但 `predicate` 要准确（`uses_method`）；
- 推测、未来工作（"可能"、"将在"）→ 若要保留，`confidence: low` + `modality: speculative`。

一句含多个独立事实（并列、因果、比较）时**拆开**：一句 → 2-3 条断言是常态。

### 第 2 步：原子化断言（四要素必填）

每条断言写全：

- `subject`：主体（方法/材料/人群/指标），用原文出现的名词，不换同义词；
- `predicate`：关系（`outperforms`、`reduces`、`increases`、`is_effective_on`、`trained_on`…），
  **方向必须与原文一致**（A 优于 B ≠ B 优于 A）；
- `object`：客体（含数值与单位，原样）；
- `scope`：适用条件（数据集、样本量、任务、地域、时间、剂量…），原文没写就写 `"unspecified"`，
  **不要留空**——空 scope 会让断言变成无限定命题。

### 第 3 步：绑定最小证据片段

- 每条断言一个 `evidence_id`，证据条目含：`id`、`locator`（页/段/图/表）、`quote`（原文片段，尽量一句内、不超过两句）、`context`（前后句要点，用于理解指代）；
- 证据片段必须**直接支撑**该断言：只说"相关"不够；
- 多断言共用同一段证据时，允许共享 `evidence_id`，但每条断言仍要单独列出；
- 找不到直接证据 → 该断言不写，或写但 `status: "unsupported"` 并进 `uncertainty`。

### 第 4 步：来源与元数据

顶层记 `paper`（标题、作者列表、年份、DOI/arXiv id、版本）、`extraction`（模型、时间、方法说明）。
每条断言可带 `confidence`：`high`（原文直接陈述 + 数据）、`medium`（原文陈述但无数据）、`low`（推测或需推断）。

## 3. result.json 结构

```json
{
  "case_id": "<来自 case.json>",
  "status": "success | partial | blocked",
  "paper": {"title": "...", "authors": ["A", "B"], "year": 2024,
            "doi": "10.1000/xyz", "version": "v2", "source_file": "input.pdf"},
  "assertions": [
    {"id": "a1", "subject": "method:continuity-reorder",
     "predicate": "outperforms", "object": "baseline:rule-based (91.2 vs 78.4, +16.3%)",
     "scope": "120-page two-column test set, English papers",
     "evidence_id": "e1", "confidence": "high", "modality": "asserted"},
    {"id": "a2", "subject": "method:continuity-reorder",
     "predicate": "requires", "object": "page element spanning both columns",
     "scope": "unspecified", "evidence_id": "e2", "confidence": "medium",
     "modality": "asserted"}
  ],
  "evidence": [
    {"id": "e1", "locator": "p6, Table 3, row 'Accuracy'",
     "quote": "Ours 91.2 vs Rule-based 78.4", "context": "Table 3 报告主结果"},
    {"id": "e2", "locator": "p4, Sec. 3.2, para 2",
     "quote": "the method assumes at least one full-width element per page",
     "context": "描述方法前提条件"}
  ],
  "uncertainty": [{"id": "a5", "why": "原文只写 'significant'，未给数值，置信度降为 low"}],
  "gaps": [{"what": "样本量未报告", "impact": "scope 无法完整填写"}],
  "sources": [{"file": "input.pdf", "pages": "1-12", "method": "pdftotext -layout 抽句 + 渲染核对表 3"}],
  "change_log": [{"step": 2, "action": "把并列句拆成 a1/a2，避免单条断言承载两个事实"}]
}
```

字段纪律（`audit.py` 会查）：

- `assertions[].id`、`evidence[].id` 必须唯一非空；
- 每条断言的 `evidence_id` 必须指向一条**有非空 `locator`** 的证据；
- `subject`、`predicate`、`object`、`scope` 四者全部非空（`scope` 无信息时写 `"unspecified"`）。

## 4. 异常处置

| 情况 | 处置 |
| --- | --- |
| 句中指代不明（"该方法"指谁） | 用 `context` 补前后句，`subject` 用明确实体；仍不明则 `confidence: low` |
| 数值只在图里 | 不写精确数值断言；写趋势断言并标 `source: figure` |
| 原文用模糊词（significant/imporant） | 保留原词进 `quote`，`confidence: low` |
| 一条证据支撑多断言 | 共享 `evidence_id`，但每条断言独立列出 |
| 段落无任何可判断事实 | 不输出断言，`gaps` 说明"该段为背景叙述" |
| 扫描件 | OCR 后抽取，`locator` 标 `ocr`，`quote` 保留 OCR 原文 |

## 5. 写盘前自检

```bash
python3 audit.py /app/output/result.json
```

返回 1 常见 flag：`unresolved evidence ID`（证据不存在或没有 locator）、`incomplete scoped assertion`（四要素缺项）。

人工确认：

1. 每条断言的 `quote` 真的是那句原文（抽 3 条回看）；
2. 关系方向没反（A 优于 B）；
3. `scope` 不是空的，且与原文限定一致；
4. 没有把整段结论写进一条断言。

## 6. 最小示例（合成材料，非正式案例结果）

```json
{"case_id": "demo-synthetic", "status": "success",
 "paper": {"title": "Synthetic", "authors": ["Demo A"], "year": 2024},
 "assertions": [{"id": "a1", "subject": "method:continuity-reorder",
                 "predicate": "outperforms", "object": "baseline:rule-based (91.2 vs 78.4)",
                 "scope": "120-page two-column test set", "evidence_id": "e1", "confidence": "high"}],
 "evidence": [{"id": "e1", "locator": "p6, Table 3", "quote": "Ours 91.2 vs Rule-based 78.4"}],
 "uncertainty": [], "gaps": [], "sources": [{"file": "demo.pdf", "pages": "1-8"}]}
```

## 7. 局限

- 不做事实核查（不联网判断断言真假），只保证"断言—证据"对齐与原文忠实。
- 图表内数值若为图片，只能给趋势断言。
- 断言的语义规范化（映射到统一本体）超出范围，`predicate` 用可读的英文动词短语。
