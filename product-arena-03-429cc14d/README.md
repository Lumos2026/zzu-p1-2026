# cite-sync-manager — 使用与方法说明

> 交付物是可被 Agent 调用的 Skill。平台用自己的固定案例（稿件 + 文献库）运行本 Skill。

## 1. 用途

把"稿件 + 文献库"整理成**正文与文末文献表双向同步**的成品：引用插到该支撑的论断上、编号按首次使用顺序、重复条目合并有依据、格式按目标规范转换、每条引用可回溯真实记录。

## 2. 文件与依赖

```
SKILL.md             Skill 本体
README.md            本文档
audit.py             结构检查器：id 唯一、DOI 判重、键存在、首次使用顺序（零依赖）
examples/demo.json   最小示例（合成材料）
```

无需安装第三方包；`audit.py` 仅用 Python 3.8+ 标准库。

```bash
python3 audit.py examples/demo.json    # 0 通过 / 1 需复核 / 2 结构错
```

## 3. 调用步骤

1. 装到 skills 路径（平台为 `/skills/weekly-skill`）。
2. 读 `/input/case.json`：稿件、文献库、目标引用样式、目标格式、`output_contract`。
3. 解析文献库 → 建唯一 `id` 与 DOI 归一化映射。
4. 逐句标出需要来源的论断 → 匹配文献（写出匹配依据）。
5. 按首次使用顺序重编号，同步正文/列表/图表注/交叉引用。
6. 去重合并（DOI → 题名+年+首作者 → 预印本/正式版 → 中英题名），写 `merge_reason`。
7. 目标格式转换，缺字段留空并记 `uncertainty`。
8. 写 `/app/output/result.json`，跑 `audit.py`。

## 4. 输入与输出

输入最小形状：

```json
{"case_id": "case-1",
 "materials": [{"path": "manuscript.md"}, {"path": "library.bib"}],
 "style": "numeric", "target_format": "GB/T 7714-2015",
 "output_contract": {"references": "array", "uses": "array", "claims": "array"}}
```

输出骨架：

```json
{"case_id": "case-1", "status": "success", "style": "numeric",
 "references": [{"id": "ref001", "doi": "10.1000/xyz123", "title": "...", "year": 2017}],
 "uses": ["ref001", "ref001"], "ordinals": {"ref001": 1},
 "claims": [{"claim_id": "c1", "sentence": "...", "refs": ["ref001"],
             "match_basis": "DOI 直配", "status": "matched"}],
 "unverified": [], "uncertainty": [], "gaps": []}
```

## 5. 关键方法

| 方法 | 针对的失败 | 做法 |
| --- | --- | --- |
| DOI 归一化判重 | 同一文献不同导出重复入表 | 去 `doi:`/`https://doi.org/` 并小写后比较 |
| 论断级匹配 | 引用挂在段尾、与论断不匹配 | 逐句判 `needs_source`，匹配依据写成可读字符串 |
| 首次使用重编号 | 增删后编号断裂、交叉引用失效 | 以 `uses` 顺序生成 `ordinals`，同步四处标记 |
| 可解释合并 | 误合并同名作者 | 合并判据分级 + `merge_reason`，歧义标 `ambiguous` |
| 缺字段不补造 | 编造卷期页或 DOI | 缺字段留空 + `unverified`/`uncertainty` |

## 6. 失败处理

| 触发 | 处置 |
| --- | --- |
| 字段缺失 | 保留原始串，缺项留空并记录 |
| DOI 解析失败 | 用题名+年+作者指纹判重，条目标 `unverified` |
| 同名作者歧义 | 不自动合并，交人工 |
| 原稿已有编号冲突 | 重排并记录映射 |
| 稿件为扫描件 | 先转文本，不能转则 `status: partial` |
| 文件损坏 | 立即 `status: blocked` |

## 7. 自查清单

- [ ] `audit.py` 返回 0；
- [ ] `uses` 里没有库里不存在的键；
- [ ] `ordinals` 与首次使用顺序一致；
- [ ] 每对合并条目都有 `merge_reason`；
- [ ] 正文标记数 = `uses` 长度；
- [ ] 没有补造的 DOI/卷期页。

## 8. 范围与限制

适用：顺序编码制/著者-年制稿件的引用整理、编号同步、去重、格式转换、一致性核验。局限：不联网，DOI 真实性依赖库内一致性与格式校验；合并为启发式，歧义交人工；特定期刊自定义样式需人工确认边角。

## 9. 变更记录

- v1：原型（单文件 SKILL.md + 窄检查）。
- v2（本次）：重写 SKILL.md，补齐运行时契约、六类动作流程、DOI 归一化与 `ordinals` 规则、可解释合并；新增本文档与示例。
