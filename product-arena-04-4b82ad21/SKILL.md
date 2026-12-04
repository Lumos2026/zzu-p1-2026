---
name: grounded-intro-writer
description: Draft an introduction and related-work section whose every assertive sentence is anchored to a cited work or to this paper's own artifacts, with claims tagged as background, prior_work, gap, finding or contribution and each gap derived from cited limitations. Use when a case supplies a manuscript, a reading list or reference library, and this paper's method/results, and asks for introduction, related work, gap statement, contribution list, or citation coverage checking.
---

# 引言与相关工作写作 — 断言有锚点 Skill

交付可直接进论文的**引言 + 相关工作**，四部分（研究背景、相关工作、研究空白、贡献）彼此承接，且**每一句断言都能追到引用或本文自己的图表/实验**。

四条硬约束（对应评分四问）：

1. **立得住**：背景指向真实研究脉络与**具体的**未解决问题，不写"近年来受到广泛关注"式空铺垫；
2. **分得清**：相关工作按问题/方法/技术路线分组比较，准确转述结论、适用条件、局限，不是逐篇摘要拼接；
3. **说得实**：空白由**已引文献的缺口**推出，并说明本文如何填补；断言处有证据或是明确的作者判断；
4. **对得上**：贡献表述与本文方法、图表、实验结果一一对应，引用元数据可逐条核对。

## 0. 何时使用

- 案例给了稿件、文献库/阅读清单、本文方法与结果，要求写引言、相关工作、研究空白或贡献；
- 要求在既有段落上"补引用""核对贡献是否与结果一致"。

不该触发：纯文献翻译、纯语言润色（另走对应流程）。

## 1. 运行时契约

1. 读 `/input/case.json`：`case_id`、稿件、文献库/阅读清单、本文方法/结果材料、目标期刊风格、`output_contract`。
2. 读 `task.md` 确认四部分是否全写、篇幅、引用样式、是否要求覆盖指定数量的工作。
3. 产物写 `/app/output/result.json`（含正文与 claim 表）；若案例要求成稿，另写 `/app/output/intro.md`。
4. 预算 64 请求 / 900 秒 / 16k token。先建 claim 表再写句子——**先有锚点，后有文字**。
5. 不编造文献、不编造本文结果；材料不足就少写并显式标缺口。

## 2. 工作流程

### 第 1 步：盘点材料，建立三类事实源

- **文献源**：每条文献的 `id`、作者、年份、结论要点、适用条件、局限（局限只能写原文说了的，不能推断）；
- **本文源**：方法模块、图表编号、实验结果（含数值与出处：`Table 3`、`Fig. 4`、`run.log`）；
- **缺口源**：从文献局限里抽取"尚未解决什么"，每条必须挂到具体文献 id。

材料不足时先记录：文献库为空 → 相关工作只能写"直接相关的工作"并标 `insufficient_material`；本文结果缺失 → 贡献只能写 `status: planned`。

### 第 2 步：先写 claim 表（本 Skill 的核心结构）

每个**断言句**一行，`kind` 五选一：

| kind | 含义 | 必须带 |
| --- | --- | --- |
| `background` | 领域背景、公认事实 | 引用或标注为常识 |
| `prior_work` | 他人做了什么、结论、条件、局限 | 引用 |
| `gap` | 尚未解决什么 | 引用（引用中体现的局限）+ 推导说明 |
| `finding` | 本文观察到的结果 | 本文图表/日志锚点，或引用 |
| `contribution` | 本文贡献 | `status: executed/planned/unconfirmed` + 对应图表或实验 |

`locators` 每条填具体位置：文献用 `ref001#p4`（文献 id + 页/节），本文用 `Table 3` / `Fig. 4` / `results/run.log`。**空 locators 会被 `audit.py` 判 `assertive sentence lacks citations or artifact anchors`。**

### 第 3 步：写正文（按四段结构）

1. **研究背景**：从领域问题 → 已有做法 → 具体未解问题，收在"因此需要 X"；
2. **相关工作**：按技术路线分组（每组 2-5 篇），每组写"共同思路 + 差异 + 共同局限"，不做逐篇罗列；
3. **研究空白**：直接从第 2 步的 `gap` 条目展开，每条给"哪篇文献的哪条局限 → 因此缺什么"；
4. **贡献**：3-5 条，每条对应本文一个图表/实验，动词要可验证（"我们提出…并在 Table 2 上比 X 提升 Y"），不用"显著提升"这类无锚点表述。

写作纪律：

- 转述他人工作时只用原文支持的结论，**不得**把"我们在相似设置下观察到"写成"该文证明了"；
- 一句话里混入多个来源时，分开挂锚点（一句两引要标明各自支撑哪半句）；
- 对未验证的推断，写"我们推测/可能"，并在 claim 表标 `uncertain`。

### 第 4 步：一致性回扫

- 贡献条目 vs 结果图表：每个 `contribution` 的 locator 必须真实存在；
- 引用覆盖：每个 `prior_work` 的文献 id 必须在文献库里；
- 空白 vs 引用：每个 `gap` 至少一条引用，且该引用确实说了对应局限；
- 篇幅与风格：按目标期刊调整（缩写、时态、自称"we/本文"）。

## 3. result.json 结构

```json
{
  "case_id": "<来自 case.json>",
  "status": "success | partial | blocked",
  "sections": {
    "background": "正文段落…",
    "related_work": "按路线分组…",
    "gap": "由已引文献局限推出…",
    "contributions": ["贡献 1…", "贡献 2…"]
  },
  "claims": [
    {"id": "c1", "kind": "background", "sentence": "多栏文献解析仍是瓶颈",
     "locators": ["ref001#p2"], "note": "该文报告了 12% 串栏错误"},
    {"id": "c7", "kind": "prior_work", "sentence": "X 方法在长文档上依赖版面先验",
     "locators": ["ref003#sec3"], "note": "该文自述局限"},
    {"id": "c9", "kind": "gap", "sentence": "尚无方法在不依赖版面先验时恢复跨栏顺序",
     "locators": ["ref003#sec3", "ref005#p7"], "note": "由两文局限合并推出"},
    {"id": "c12", "kind": "contribution", "sentence": "我们提出基于句子连续性的跨栏重排，在 Table 2 上把顺序准确率从 78% 提到 91%",
     "locators": ["Table 2", "results/run.log"], "status": "executed"}
  ],
  "coverage": {"prior_work_groups": 3, "works_cited": 12, "gaps": 2, "contributions": 3},
  "uncertainty": [],
  "gaps": [],
  "sources": [{"file": "library.bib + manuscript.md + results/run.log", "method": "先建 claim 表再成文"}],
  "change_log": [{"step": 4, "action": "回扫后为 3 条 contribution 补图表锚点"}]
}
```

字段纪律（`audit.py` 会查）：

- `claims[]` 里 `kind ∈ {gap, finding, contribution, prior_work}` 的条目，`locators` 必须非空且每项非空字符串；
- `kind == "contribution"` 的条目必须带 `status ∈ {executed, planned, unconfirmed}`；
- `kind == "background"` 不强制 locator，但建议给（常识句可豁免并在 `note` 说明）。

## 4. 异常处置

| 情况 | 处置 |
| --- | --- |
| 文献库为空 | 相关工作只写"直接相关"，标注 `insufficient_material`，不编文献 |
| 文献查不到原文（只有元数据） | 只写元数据能支持的结论，标 `uncertain` |
| 本文结果缺失 | 贡献标 `status: planned`，不写数值 |
| 目标期刊格式未知 | 默认顺序编码制 + 期刊论文语域，写入 `assumptions` |
| 空白缺乏引用依据 | 该 gap 降级为 `background` 或删除，不能硬挂引用 |
| 材料与标签冲突 | 以材料为准，冲突记 `uncertainty` |

## 5. 写盘前自检

```bash
python3 audit.py /app/output/result.json
```

返回 1 常见 flag：`assertive sentence lacks citations or artifact anchors`（该 claim 的 locators 为空）、`contribution execution status missing`（没写 status）。

人工确认：

1. 每个 `gap` 的 note 能说出"哪篇文献的哪条局限"；
2. 每条 `contribution` 的 locator 在本文材料里真实存在（图表号、日志）；
3. 相关工作段落里没有"逐篇摘要拼接"（每组有比较结论，不是"A 做了…B 做了…"）；
4. 没有"近年来受到广泛关注"式空句。

## 6. 最小示例（合成材料，非正式案例结果）

```json
{"case_id": "demo-synthetic", "status": "success",
 "sections": {"background": "多栏文献解析仍是瓶颈[ref001]…",
              "related_work": "现有方法分两类：依赖版面先验[ref001]，与端到端序列[ref003]…",
              "gap": "前者在无版式假设文档上退化[ref003]，后者未见跨页续接处理[ref005]…",
              "contributions": ["提出句子连续性重排，Table 2 上 78%→91%"]},
 "claims": [
  {"id": "c1", "kind": "background", "sentence": "多栏文献解析仍是瓶颈", "locators": ["ref001#p2"]},
  {"id": "c2", "kind": "gap", "sentence": "尚无方法在不依赖版面先验时恢复跨栏顺序", "locators": ["ref003#sec3", "ref005#p7"]},
  {"id": "c3", "kind": "contribution", "sentence": "提出句子连续性跨栏重排", "locators": ["Table 2"], "status": "executed"}],
 "coverage": {"prior_work_groups": 2, "works_cited": 3, "gaps": 1, "contributions": 1},
 "uncertainty": [], "gaps": [], "sources": [{"file": "demo", "method": "合成示例"}]}
```

## 7. 局限

- 不评价科学创新性，只保证"引用—空白—贡献"的链条自洽与可核验。
- 无法联网核验文献元数据真实性，只能保证与所给库一致。
- 相关工作的"分组粒度"依赖材料规模，材料不足时只能覆盖少数路线，会在 `gaps` 声明。
