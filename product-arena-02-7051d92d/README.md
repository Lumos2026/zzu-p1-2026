# minimal-edit-polisher — 使用与方法说明

> 交付物是可被 Agent 调用的 Skill，不是预制改稿。平台用自己的固定案例运行本 Skill。

## 1. 用途

对学术稿件做最小编辑式润色，同时交付"润色后全文 + 逐句修改表"。核心是**不改变作者主张**：限定强度、数据、单位、引用编号、图表指向全部守恒，每处修改可被第三方复核。

## 2. 文件与依赖

```
SKILL.md            Skill 本体
README.md           本文档
audit.py            结构 + 受保护字面量检查器（Python 3.8+ 标准库，零依赖）
examples/demo.json  最小示例（合成材料）
```

无需安装第三方包。若案例给的是 PDF/docx，先用平台提供的文本抽取工具转纯文本（`pdftotext -layout` 或对应 Office 解析），再进入润色流程。

```bash
python3 audit.py examples/demo.json    # 0 通过 / 1 需复核 / 2 结构错
```

## 3. 调用步骤

1. 装到 skills 路径（平台为 `/skills/weekly-skill`）。
2. 读 `/input/case.json`：稿件路径、目标文体、处理范围、`output_contract`。
3. 按句切分并记录"不可动清单"（数字/单位/引用/图表编号/LaTeX 命令）。
4. 按最小编辑原则改：硬错误 → 搭配 → 句法 → 语域 → 术语统一。
5. 做限定强度守恒检查（`may/might` 不升格，`associated with` 不升因果，`not all` 不收窄）。
6. 写 `/app/output/result.json`（`pairs` 覆盖所有处理过的句对），跑 `audit.py`。

## 4. 输入与输出

输入最小形状：

```json
{"case_id": "case-1", "materials": [{"path": "manuscript.txt"}],
 "target_register": "journal_paper", "scope": "abstract + introduction",
 "output_contract": {"polished_text": "string", "changes": "array"}}
```

输出最小骨架：

```json
{"case_id": "case-1", "status": "success", "target_register": "journal_paper",
 "polished_text": "We analyzed data from 12 subjects.",
 "pairs": [{"id": "s1.1", "before": "We performed an analysis of the data of 12 subjects.",
            "after": "We analyzed data from 12 subjects.", "type": "structure",
            "reason": "冗余名词化；12 subjects 受保护", "locator": "p1.l2"}],
 "termbase": [], "risk_notes": [], "uncertainty": [], "gaps": []}
```

## 5. 关键方法

| 方法 | 针对的失败 | 做法 |
| --- | --- | --- |
| 句子级最小编辑 | 整段重写后限定词消失 | 以句为编辑单元，能改词就不重写句 |
| 受保护字面量清单 | 数字/单位/引用被顺手改掉 | 先列不可动清单，改后由 `audit.py` 比对集合 |
| 限定强度守恒表 | 结论被偷偷加强/削弱 | 可能性/范围/因果/数量/归因五类逐一对照 |
| 术语回扫 | 术语在章节间漂移 | 润色后全篇扫同一概念写法，统一并记录 |
| 修改类型标签 | "为什么改"说不清 | 每处给 grammar/word_choice/structure/register/term/hedge 之一 + 一句理由 |

## 6. 失败处理

| 触发 | 处置 |
| --- | --- |
| 输入超长 | 分章节处理，`gaps` 写明未覆盖范围 |
| 编码混乱 | 先清洗，乱码处标 `uncertainty`，不猜原词 |
| 公式/引用混杂 | 视为不可动，只在 `risk_notes` 说明 |
| 术语冲突 | 以首次出现或领域惯例为准，冲突进 `uncertainty` |
| 文体不明 | 默认期刊论文语域，写入 `target_register` 并标注假设 |
| 文件缺失 | 直接 `status: blocked` |

## 7. 自查清单

- [ ] `audit.py` 返回 0（无 `verify changed protected literals`）；
- [ ] `pairs` 覆盖全部处理过的句对，未改句也在（`type: no_change`）；
- [ ] 抽 3 句含 `may/associated with/not all` 的，强度未变；
- [ ] `polished_text` 与 `pairs` 的改动一致；
- [ ] 术语全篇一个写法，缩写首次出现已展开；
- [ ] 没有新增原文没有的数据或引用。

## 8. 范围与限制

适用：期刊论文、学位论文、摘要、基金申请、审稿回复的语言润色与术语统一。局限：不判断科学正确性；不做排版模板校验；目标文体依赖案例给定或默认假设。

## 9. 变更记录

- v1：原型（单文件 SKILL.md + 窄检查）。
- v2（本次）：重写 SKILL.md，补齐运行时契约、四步流程、限定强度守恒表、`pairs` 全覆盖约定与受保护字面量规则；新增本文档与示例。
