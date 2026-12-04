---
name: cite-sync-manager
description: Insert citations at the claim that needs support, renumber in first-use order, merge duplicate references by normalised DOI, convert between BibTeX/RIS/GB-T-7714/APA, and verify every citation against a real record. Use when a case supplies a manuscript plus a reference library and asks for citation insertion, renumbering, deduplication, format conversion, or claim-by-claim source verification, especially when the body and the reference list must stay in sync.
---

# 参考文献与引用管理 — 正文与文献表双向同步 Skill

从"**一份真实稿件 + 一份真实文献库**"出发，交付可继续编辑的稿件与同步的文献表，并让每条引用可回溯到真实记录与匹配依据。

四条硬约束（对应评分四问）：

1. **挂得对**：引用落在真正需要来源支撑的那句论断上，不是整段末尾或图注附近；
2. **编得顺**：插入/删除/调序后，正文标记、文末序号、图表注、交叉引用同步更新，编号连续；
3. **收得净**：同一文献的中英题名/预印本与正式版/不同库导出，合并成一条并给出合并依据；
4. **对得上**：每条引用真实存在、元数据准确、正文论断与所引文献主题匹配，能逐句说清。

## 0. 何时使用

- 案例给稿件（docx/md/tex）与文献库（bib/ris/endnote 导出/纯文本），要求插引用、重编号、去重、转格式、核验来源；
- 要求输出"正文 + 文献表"且两者必须一致。

不适用：只要文献综述文字写作、不需要编号与来源核验的任务（那走写作流程）。

## 1. 运行时契约

1. 读 `/input/case.json`：`case_id`、稿件路径、文献库路径、目标引用样式（顺序编码/著者-出版年/脚注）、目标格式（GB/T 7714—2015、APA 7、BibTeX 等）、`output_contract`。
2. 读 `task.md` 确认六类动作中哪些要做、以及是否要保留原稿可编辑性。
3. 产物写 `/app/output/result.json`；若要求成品稿件，同时写 `/app/output/manuscript.<ext>` 与 `/app/output/references.<ext>`。
4. 预算 64 请求 / 900 秒 / 16k token。**先解析文献库与稿件建立 id 映射，再做任何编号改动**。
5. 不联网臆造文献：无法核验的条目写进 `unverified`，不要补 DOI、补卷期页。

## 2. 工作流程

### 第 1 步：解析文献库，建立唯一 id

- 每条文献一个稳定 `id`（`ref001`…），并记 `doi`、`title`、`authors`、`year`、`venue`、`type`、`raw`（原始导出串）；
- DOI 归一化：去掉 `doi:` 前缀与 `https://doi.org/`，转小写后比较（`audit.py` 用同一规则判重）；
- 无 DOI 的条目用 `title+year+first_author` 生成指纹，指纹只用于内部判重，不当 DOI 写进结果。

### 第 2 步：标出需要来源的论断（挂得对）

- 逐句扫正文，标出**事实性论断**：具体数值、他人方法、他人结论、领域共识、对比性陈述；
- 对每条论断记 `claim_id`、句子原文、`needs_source: true/false`、`why`（为何需要来源）；
- 已有引用的句子，记原引用键与新位置；一句多引时保持引用组内的逻辑顺序（如"方法[3]，数据[7]"）。

### 第 3 步：匹配引用（对得上）

- 匹配依据必须写出来：题名关键词/作者+年份/DOI 直配/摘要主题一致；
- 论断与文献主题不匹配时**不要硬挂**：标 `status: "needs_manual"`，写"候选文献 X 主题为…，与论断…不完全对应"，进 `uncertainty`；
- 允许"证据不足"：`needs_source: true` 但库中无合适条目 → `unverified` 列表，不编造。

### 第 4 步：编号与同步（编得顺）

- 顺序编码制：按**正文首次使用顺序**编号，`uses` 记录使用序列（可重复），`ordinals` 为 `{ref_id: 序号}`，且 `ordinals` 必须等于"按首次出现去重后依次编号"的结果；
- 删除或合并条目后重排全部编号，同步：正文标记、文末列表、图表注、附录、交叉引用（`\ref`/超链接）；
- 样式统一：上标/方括号/著者-年三种风格不要混用。

### 第 5 步：去重与合并（收得净）

- 合并判据按优先级：DOI 相同 > 题名+年份+首作者相同 > 预印本与正式版（题名相同、venue 不同） > 中英题名对应；
- 合并时保留信息最全的一条为主记录，其余写入 `merged_from`，并记 `merge_reason`；
- **禁止**只凭"作者姓氏相同"合并（同名不同人是常见误判），此时标 `ambiguous` 交人工。

### 第 6 步：格式转换

- 目标样式明确后逐条映射字段：作者（全名/缩写）、年份、题名、期刊/会议、卷(期)、页码、DOI、文献类型标识（`[J]/[C]/[M]/[D]/[EB/OL]`）；
- 中英文混排按目标规范处理标点（GB/T 7714 用全角冒号逗号，APA 用半角）；
- 缺字段就留空并在 `uncertainty` 记录，不要用"et al."掩盖作者缺失。

## 3. result.json 结构

```json
{
  "case_id": "<来自 case.json>",
  "status": "success | partial | blocked",
  "style": "numeric | author_year | footnote",
  "target_format": "GB/T 7714-2015",
  "references": [
    {"id": "ref001", "doi": "10.1000/xyz123", "title": "Attention is all you need",
     "authors": ["Vaswani A", "Shazeer N"], "year": 2017, "venue": "NeurIPS",
     "type": "C", "raw": "@inproceedings{...}", "merged_from": [], "merge_reason": null}
  ],
  "uses": ["ref001", "ref002", "ref001"],
  "ordinals": {"ref001": 1, "ref002": 2},
  "claims": [
    {"claim_id": "c1", "sentence": "Transformer 在 WMT 上达到 28.4 BLEU",
     "refs": ["ref001"], "match_basis": "DOI 直配", "status": "matched"}
  ],
  "unverified": [{"claim_id": "c7", "reason": "库中无对应条目，未编造引用"}],
  "uncertainty": [],
  "gaps": [],
  "sources": [{"file": "manuscript.md + library.bib", "method": "解析 bib + 逐句标论断"}],
  "change_log": [{"step": 4, "action": "删除 ref003 合并入 ref001，全表重编号 12 处"}]
}
```

字段纪律（`audit.py` 会查）：

- `references[].id` 必须唯一非空；
- 非空 `doi` 归一化后不得重复（重复会报 `duplicate DOI needs review`）；
- `set(uses) ⊆ {r.id}`，出现库里没有的键会报 `unknown citation key`；
- 若给了 `ordinals`，必须**严格等于**按 `uses` 首次出现顺序编号的结果，否则报 `numbering not in first-use order`。

## 4. 异常处置

| 情况 | 处置 |
| --- | --- |
| 文献库字段缺失 | 保留原始串，缺字段留空，`uncertainty` 记录 |
| DOI 解析失败 | 不补造 DOI；用题名+年份+作者指纹判重，标 `unverified` |
| 条目歧义（同名作者） | 标 `ambiguous`，不自动合并 |
| 编号冲突（原稿已有序号） | 以首次使用顺序重排，`change_log` 记录映射 |
| 稿件格式不支持（扫描件/图片） | 先转文本，无法转则 `status: partial` 并说明 |
| 文件损坏 | 立即 `status: blocked` |

## 5. 写盘前自检

```bash
python3 audit.py /app/output/result.json
```

返回 1 时按 `flags` 修：`duplicate DOI` → 去重或说明为何是两篇；`unknown citation key` → 补条目或改键；`numbering not in first-use order` → 重排 `ordinals`。

人工确认：

1. 每条 `claims[].refs` 的匹配依据都能说出"为什么是这篇"；
2. 正文标记数 = `uses` 长度 = 文末列表实际被引次数；
3. 合并条目有 `merge_reason`，且没有"仅姓氏相同"的合并。

## 6. 最小示例（合成材料，非正式案例结果）

```json
{"case_id": "demo-synthetic", "status": "success", "style": "numeric",
 "target_format": "GB/T 7714-2015",
 "references": [
  {"id": "ref001", "doi": "10.1000/xyz123", "title": "Attention is all you need",
   "authors": ["Vaswani A"], "year": 2017, "venue": "NeurIPS", "type": "C"},
  {"id": "ref002", "doi": null, "title": "Spike sorting for 32 channels",
   "authors": ["Smith J"], "year": 2020, "venue": "J Neurosci Methods", "type": "J"}],
 "uses": ["ref001", "ref002", "ref001"],
 "ordinals": {"ref001": 1, "ref002": 2},
 "claims": [{"claim_id": "c1", "sentence": "自注意力在机器翻译上有效",
             "refs": ["ref001"], "match_basis": "DOI 直配", "status": "matched"}],
 "unverified": [], "uncertainty": [], "gaps": [],
 "sources": [{"file": "demo.bib + demo.md", "method": "合成示例"}]}
```

## 7. 局限

- 不联网，DOI 真实性只能靠库内一致性与格式校验；真实检索核验需外部工具。
- 合并判据是启发式，同名作者与系列标题可能误判，冲突一律交人工（`ambiguous`）。
- 复杂样式（特定期刊自定义格式）需人工确认边角规则。
