# grounded-intro-writer — 使用与方法说明

> 交付物是可被 Agent 调用的 Skill。平台用自己的固定案例（稿件 + 文献库 + 本文结果）运行。

## 1. 用途

写引言与相关工作，并把每句断言变成**带锚点的 claim**：背景→引用，相关工作→引用，空白→已引文献的局限，贡献→本文图表/实验。杜绝"广泛关注"式铺垫、逐篇摘要拼接、无锚点贡献。

## 2. 文件与依赖

```
SKILL.md             Skill 本体
README.md            本文档
audit.py             检查器：断言是否有锚点、贡献是否标执行状态（零依赖）
examples/demo.json   最小示例（合成材料）
```

`audit.py` 仅需 Python 3.8+ 标准库。

```bash
python3 audit.py examples/demo.json    # 0 通过 / 1 需复核 / 2 结构错
```

## 3. 调用步骤

1. 装到 skills 路径（平台为 `/skills/weekly-skill`）。
2. 读 `/input/case.json`：稿件、文献库、本文方法/结果、目标风格、`output_contract`。
3. 建三类事实源：文献要点与**原文自述的局限**、本文图表与实验结果、由局限抽出的缺口。
4. **先写 claim 表**（kind + locators），再按四段结构成文。
5. 一致性回扫：贡献↔图表、空白↔引用、相关工作↔文献库。
6. 写 `/app/output/result.json`，跑 `audit.py`。

## 4. 输入与输出

输入最小形状：

```json
{"case_id": "case-1",
 "materials": [{"path": "manuscript.md"}, {"path": "library.bib"}, {"path": "results/run.log"}],
 "target_venue": "conference", "output_contract": {"sections": "object", "claims": "array"}}
```

输出骨架：

```json
{"case_id": "case-1", "status": "success",
 "sections": {"background": "...", "related_work": "...", "gap": "...", "contributions": ["..."]},
 "claims": [{"id": "c1", "kind": "prior_work", "sentence": "...", "locators": ["ref003#sec3"]},
            {"id": "c2", "kind": "contribution", "sentence": "...", "locators": ["Table 2"], "status": "executed"}],
 "coverage": {"prior_work_groups": 3, "works_cited": 12, "gaps": 2, "contributions": 3}}
```

## 5. 关键方法

| 方法 | 针对的失败 | 做法 |
| --- | --- | --- |
| claim 先行 | 先写文字再补引用 → 引用挂虚 | claim 表逐句定 kind 与 locators，再成文 |
| 缺陷来自原文自述 | 空白靠想象、硬挂引用 | 只从文献明确写出的 limitation 抽 gap，note 记推导 |
| 贡献↔产物对齐 | 贡献与实验不符、无锚点 | 每条 contribution 必须挂图表/日志 + `status` |
| 分组比较 | 相关工作变成逐篇摘要 | 每组写"共同思路+差异+共同局限" |
| 转述保真 | 把"观察到"写成"证明了" | 只写原文支持的结论，推测句标 `uncertain` |

## 6. 失败处理

| 触发 | 处置 |
| --- | --- |
| 文献库为空 | 只写直接相关工作，标 `insufficient_material`，不编文献 |
| 只有元数据无全文 | 只写元数据支持的结论，标 `uncertain` |
| 本文结果缺失 | 贡献标 `planned`，不写数值 |
| 期刊格式未知 | 默认顺序编码制 + 期刊语域，写入 `assumptions` |
| gap 无引用支撑 | 降级为 background 或删除 |

## 7. 自查清单

- [ ] `audit.py` 返回 0；
- [ ] 每条 gap 的 note 说得清"哪篇文献的哪条局限"；
- [ ] 每条 contribution 的 locator 在本文材料里真实存在；
- [ ] 相关工作每组有比较结论，不是罗列；
- [ ] 没有"近年来受到广泛关注"式空句；
- [ ] 转述句没有把他人结论加强。

## 8. 范围与限制

适用：会议/期刊论文的引言、相关工作、研究空白、贡献列表起草与核对。局限：不评价创新性；不联网核验元数据；材料不足时覆盖有限并在 `gaps` 声明。

## 9. 变更记录

- v1：原型（单文件 SKILL.md + 窄检查）。
- v2（本次）：重写 SKILL.md，补齐运行时契约、claim 先行流程、gap 推导规则、贡献锚点与执行状态；新增本文档与示例。
