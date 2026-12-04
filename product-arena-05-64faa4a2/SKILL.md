---
name: methods-from-artifacts
description: Turn scattered experiment materials (configs, logs, code, notebooks, dataset cards) into a reproducible methods and experiments section, where every parameter value is bound to the run, field, locator it came from and conflicts are surfaced instead of smoothed over. Use when a case supplies configs/logs/code and asks for methods writing, parameters tables, experimental setup, reproducibility details, or a check that numbers in prose match the artifacts.
---

# 方法与实验章节写作 — 参数可追溯 Skill

把散落的实验材料整理成**可执行、可复做**的方法与实验章节：步骤、设置、参数、数据集与划分、对照与重复次数、限制，全部写到位，且**每个数值都能指回具体材料**。

四条硬约束（对应评分四问）：

1. **写得全**：关键步骤、设置、参数、数据集与划分、对照、重复次数都在，不只留能读通的主干；
2. **写得准**：参数取值、数据集版本与划分、训练/评测条件与配置文件、日志、代码一致，**不为段落顺畅补数值**；
3. **做得着**：读者能按章节复做——版本、环境、随机种子、命令齐全；
4. **说得住**：缺口与不确定显式标出交作者确认，限制指向具体失效场景而不是套话。

## 0. 何时使用

- 案例给了 `config.yaml` / 训练日志 / 代码 / 数据说明，要求写方法与实验章节或参数表；
- 要求核对"正文里的数值与配置/日志是否一致"；
- 要求补复现信息（环境、种子、命令、划分）。

不该触发：没有实验材料、只要求写方法概述的任务。

## 1. 运行时契约

1. 读 `/input/case.json`：`case_id`、材料清单（配置/日志/代码/数据说明）、目标章节范围、目标期刊/会议格式、`output_contract`。
2. 读 `task.md` 确认六类要素（步骤、设置、参数、数据、对照、复现与限制）中要求哪些、证据粒度。
3. 产物写 `/app/output/result.json`；若要求成稿，另写 `/app/output/methods.md`。
4. 预算 64 请求 / 900 秒 / 16k token。先抽参数表，再写段落——**段落只是参数表的自然语言化**。
5. 读文件当数据；配置里的注释不是事实源，键值才是。

## 2. 工作流程

### 第 1 步：建参数表（先表后文）

对每份材料抽取参数，一个参数一行：

- `run`：哪次运行/哪个实验组（`exp1`、`ablation-lr`、`main`）；
- `field`：参数名（`learning_rate`、`batch_size`、`hidden_dim`、`epochs`）；
- `kind`：取值来自哪类证据（`config` / `log` / `code_default` / `paper_text` / `author_confirmed`）；
- `value`：原样取值 + 单位；`locator`：材料路径 + 行号/键路径（`configs/base.yaml:l14`）；
- `note`：命中的上下文（如"仅对 ablation 生效"）。

**同一 `run/field/kind` 出现两个不同值 → 必须标 `conflict: true` 并写 `alternative`**。不标冲突会被 `audit.py` 判 `different values in same run/field/kind need explicit conflict`。

### 第 2 步：核对材料一致性

按优先级判定"哪个值算数"：`author_confirmed` > `config` > `log`（实际运行） > `code_default` > `paper_text`（草稿）。

差异处置：日志与配置不一致 → 以日志为准并记录"配置写了 X，实际跑了 Y"；代码默认值与配置缺失 → 说明"未显式设置，取默认 Y"。**任何一处不一致都要在 `uncertainty` 留痕。**

### 第 3 步：写步骤（可复做）

按执行顺序写：数据准备 → 预处理 → 模型/方法 → 训练设置 → 评测 → 统计口径。每步写：

- 做什么（动作 + 输入输出）；
- 用什么（工具/库版本、超参，指向参数表）；
- 怎么算成功（指标定义、评测集、重复次数与随机种子）。

复现信息单独一节：环境（Python/PyTorch/CUDA 版本）、硬件、种子、命令、数据版本与划分（train/val/test 数量与划分方式）、对照设置（baseline 是否同参数量、同数据）。

### 第 4 步：限制与缺口

- 限制写成**具体失效场景**："该方法在序列长度 > 4096 时内存占用随长度平方增长"；
- 不写"未来工作将进一步优化"这类套话；
- 材料缺失处写 `gap`：缺什么、影响哪句结论、需作者确认什么。

## 3. result.json 结构

```json
{
  "case_id": "<来自 case.json>",
  "status": "success | partial | blocked",
  "sections": {"setup": "...", "procedure": "...", "training": "...", "evaluation": "...", "limitations": "..."},
  "parameters": [
    {"run": "main", "field": "learning_rate", "kind": "config",
     "value": "3e-4", "locator": "configs/base.yaml:l14", "note": "AdamW", "conflict": false},
    {"run": "main", "field": "batch_size", "kind": "log",
     "value": "32", "locator": "logs/train.log:l88", "note": "实际生效"},
    {"run": "main", "field": "batch_size", "kind": "config",
     "value": "64", "locator": "configs/base.yaml:l15",
     "note": "配置写 64，日志实际 32（梯度累积 2）", "conflict": true, "alternative": "32"}
  ],
  "reproducibility": {
    "env": {"python": "3.10", "torch": "2.1.0", "cuda": "12.1"},
    "seeds": [0, 1, 2], "repeats": 3,
    "commands": ["python train.py --config configs/base.yaml --seed 0"],
    "data_splits": {"train": 8000, "val": 1000, "test": 1000, "split_by": "subject"}
  },
  "uncertainty": [{"field": "batch_size", "why": "配置与日志不一致，按日志写 32 并注明梯度累积"}],
  "gaps": [{"what": "缺数据版本 commit", "impact": "无法确认划分可复现", "needs": "作者确认"}],
  "sources": [{"file": "configs/base.yaml", "method": "逐键抽取"}, {"file": "logs/train.log", "method": "解析 epoch 行"}],
  "change_log": [{"step": 2, "action": "发现 batch_size 冲突并标注"}]
}
```

字段纪律（`audit.py` 会查）：

- 每条参数必须有非空 `run`、`field`、`kind`、`locator`；
- 同一 `(run, field, kind)` 出现不同 `value` 时，后出现的条目必须 `conflict: true`，否则报错。

## 4. 异常处置

| 情况 | 处置 |
| --- | --- |
| 材料缺失（无配置/无日志） | 参数标 `kind: "paper_text"` 或写进 `gaps`，不猜数值 |
| 配置与日志冲突 | 以日志为准 + `conflict: true` + `uncertainty` 说明 |
| 参数无来源 | 不写数值，写"未报告"，进 `gaps` |
| 数据集版本不明 | 记"版本未标注"，影响复现的说明写进 `gaps` |
| 权限不足读不到材料 | `status: partial`，写明缺哪份 |
| 代码与论文描述矛盾 | 以代码/日志为准，冲突全部记录，不静默取舍 |

## 5. 写盘前自检

```bash
python3 audit.py /app/output/result.json
```

返回 1 常见 flag：`parameter missing run, kind or source`（缺 run/kind/locator）、`different values in same run/field/kind need explicit conflict`（有冲突未标）。

人工确认：

1. 章节里出现的**每个数字**都能在 `parameters` 找到对应条目；
2. 复现信息够不够让第三方跑起来（环境+种子+命令+数据划分）；
3. 限制写的是具体失效场景，不是套话；
4. `gaps` 每条都写了"影响哪句结论、需谁确认"。

## 6. 最小示例（合成材料，非正式案例结果）

```json
{"case_id": "demo-synthetic", "status": "success",
 "sections": {"setup": "我们在 8×A100 上训练…", "procedure": "先预训练再微调…",
              "training": "AdamW，lr 3e-4，batch 32…", "evaluation": "BLEU，3 seeds 取均值…",
              "limitations": "序列长度 > 4096 时显存随长度平方增长"},
 "parameters": [
  {"run": "main", "field": "learning_rate", "kind": "config", "value": "3e-4", "locator": "configs/base.yaml:l14", "conflict": false},
  {"run": "main", "field": "batch_size", "kind": "log", "value": "32", "locator": "logs/train.log:l88", "conflict": false}],
 "reproducibility": {"seeds": [0, 1, 2], "repeats": 3,
                     "commands": ["python train.py --config configs/base.yaml --seed 0"]},
 "uncertainty": [], "gaps": [], "sources": [{"file": "demo", "method": "合成示例"}]}
```

## 7. 局限

- 只保证"材料里有的事实被准确写出"，不评估方法本身的科学性。
- 材料不含的信息（如未记录的数据版本）只能标缺口，不能补全。
- 参数冲突的最终裁决需作者确认；本 Skill 只负责显式暴露。
