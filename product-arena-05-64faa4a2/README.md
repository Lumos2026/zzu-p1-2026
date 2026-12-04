# methods-from-artifacts — 使用与方法说明

> 交付物是可被 Agent 调用的 Skill。平台用自己的固定案例（配置/日志/代码）运行本 Skill。

## 1. 用途

把配置、日志、代码、数据说明整理成可复做的方法与实验章节，并保证正文每个数值都能指回材料：`run + field + kind + locator`。配置与日志冲突时显式标注，不为段落顺畅编数值。

## 2. 文件与依赖

```
SKILL.md             Skill 本体
README.md            本文档
audit.py             检查器：参数是否有来源、冲突是否标注（零依赖）
examples/demo.json   最小示例（合成材料）
```

`audit.py` 仅需 Python 3.8+ 标准库。

```bash
python3 audit.py examples/demo.json    # 0 通过 / 1 需复核 / 2 结构错
```

## 3. 调用步骤

1. 装到 skills 路径（平台为 `/skills/weekly-skill`）。
2. 读 `/input/case.json`：材料清单、章节范围、目标格式、`output_contract`。
3. 逐份材料抽参数 → 每个参数一行（run/field/kind/value/locator）。
4. 核对一致性：`author_confirmed > config > log > code_default > paper_text`。
5. 按"数据→预处理→方法→训练→评测→统计"写步骤，补复现信息（环境/种子/命令/划分）。
6. 写限制（具体失效场景）与缺口（缺什么、影响哪句、需谁确认）。
7. 写 `/app/output/result.json`，跑 `audit.py`。

## 4. 输入与输出

输入最小形状：

```json
{"case_id": "case-1",
 "materials": [{"path": "configs/base.yaml"}, {"path": "logs/train.log"}, {"path": "train.py"}],
 "scope": "methods + experimental setup",
 "output_contract": {"sections": "object", "parameters": "array"}}
```

输出骨架：

```json
{"case_id": "case-1", "status": "success",
 "sections": {"setup": "...", "procedure": "...", "training": "...", "evaluation": "...", "limitations": "..."},
 "parameters": [{"run": "main", "field": "learning_rate", "kind": "config",
                 "value": "3e-4", "locator": "configs/base.yaml:l14", "conflict": false}],
 "reproducibility": {"seeds": [0, 1, 2], "repeats": 3, "commands": ["python train.py --seed 0"]},
 "uncertainty": [], "gaps": []}
```

## 5. 关键方法

| 方法 | 针对的失败 | 做法 |
| --- | --- | --- |
| 先表后文 | 正文数值与配置不符、凭空补值 | 参数表先落盘，段落只做自然语言化 |
| 来源分层裁决 | 配置/日志/代码互相矛盾却静默取舍 | 定优先级，差异写 `conflict` + `alternative` |
| 复现信息清单 | 读者无法复做 | 环境/硬件/种子/重复次数/命令/划分数量全给 |
| 限制具体化 | "未来将进一步优化"式套话 | 写成可检验的失效场景（如长度>4096 显存平方增长） |
| 缺口交作者 | 缺信息被猜补 | `gaps` 写"缺什么+影响哪句+需谁确认" |

## 6. 失败处理

| 触发 | 处置 |
| --- | --- |
| 无配置/无日志 | 参数标 `paper_text` 或进 `gaps`，不猜 |
| 配置与日志冲突 | 以日志为准 + `conflict` 标注 |
| 参数无来源 | 写"未报告"，进 `gaps` |
| 数据版本不明 | 说明影响复现，进 `gaps` |
| 材料读不到 | `status: partial`，写明缺哪份 |

## 7. 自查清单

- [ ] `audit.py` 返回 0；
- [ ] 章节里每个数字都能在 `parameters` 找到；
- [ ] 冲突项标了 `conflict` 与 `alternative`；
- [ ] 复现信息含环境+种子+命令+划分；
- [ ] 限制是具体失效场景；
- [ ] `gaps` 每条有影响与确认方。

## 8. 范围与限制

适用：ML/实验类论文的方法与实验章节起草、参数表整理、正文数值核对。局限：不评估方法科学性；材料未记录的信息只能标缺口；冲突最终裁决需作者确认。

## 9. 变更记录

- v1：原型（单文件 SKILL.md + 窄检查）。
- v2（本次）：重写 SKILL.md，补齐运行时契约、参数表结构与冲突判定、来源优先级、复现清单；新增本文档与示例。
