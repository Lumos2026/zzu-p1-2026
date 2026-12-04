# latex-build-verify — 使用与方法说明

> 交付物是可被 Agent 调用的 Skill。平台用自己的固定案例（.tex 源码 + 模板）运行本 Skill。

## 1. 用途

交付"真能编译通过"的 LaTeX 成果：把报错定位到文件/行号/根因，按模板要求改对公式、表格、交叉引用与必填项，并给出真实的编译记录（引擎、命令、轮次、exit code、log、PDF 是否存在）。不伪造成功。

## 2. 文件与依赖

```
SKILL.md             Skill 本体
README.md            本文档
audit.py             检查器：log 是否干净、exit_code 是否为 0、PDF 是否存在（零依赖）
examples/demo.json   最小示例（合成材料）
```

运行时依赖 TeX 发行版（TeX Live / MiKTeX）：`pdflatex`、`xelatex`、`latexmk`、`bibtex`/`biber`。模板要求的引擎优先；中文文档通常需 `xelatex` + `ctex`。

```bash
python3 audit.py examples/demo.json    # 0 通过 / 1 需复核 / 2 结构错
```

## 3. 调用步骤

1. 装到 skills 路径（平台为 `/skills/weekly-skill`）。
2. 读 `/input/case.json`：源码/模板/bib 路径、目标引擎、要求轮次、`output_contract`。
3. 首轮编译并**读完整 log**（`! ` 错误 → undefined ref/cite → multiply-defined → 宏包 → overfull）。
4. 一次改一类问题，改完立即重编译，确认该类告警消失。
5. 对齐模板必填项与内容要求（公式编号、表列宽、引用、声明段）。
6. 交 `.tex` + 依赖 + PDF + log，写 `/app/output/result.json`，跑 `audit.py`。

## 4. 输入与输出

输入最小形状：

```json
{"case_id": "case-1",
 "materials": [{"path": "main.tex"}, {"path": "cas-dc.cls"}, {"path": "refs.bib"}],
 "engine": "xelatex", "output_contract": {"tex": "file", "pdf": "file", "log": "string"}}
```

输出骨架：

```json
{"case_id": "case-1", "status": "success", "engine": "xelatex",
 "commands": ["latexmk -xelatex -interaction=nonstopmode main.tex"],
 "rounds": 3, "exit_code": 0, "pdf_exists": true,
 "log": "Output written on main.pdf (9 pages)...",
 "files": ["main.tex", "refs.bib", "main.pdf"],
 "errors_fixed": [], "warnings": []}
```

## 5. 关键方法

| 方法 | 针对的失败 | 做法 |
| --- | --- | --- |
| 完整 log 分析 | 停在第一条错误、后续根因未修 | 按"错误→引用→重复标签→宏包→溢出"顺序通读 |
| 一次一类改动 | 批量改导致错误互相掩盖 | 改一类 → 重编译 → 确认告警消失 |
| 轮次足够 | 交叉引用/文献仍 undefined | 引用 2 轮，bibtex 后再 2 轮，用 latexmk 一次跑完 |
| 根因表 | 反复改同一处不奏效 | 常见 8 类现象→根因→修法对照表 |
| 真实记录 | 伪造编译成功 | `exit_code`/`pdf_exists`/`log` 取真实值 |

## 6. 失败处理

| 触发 | 处置 |
| --- | --- |
| 宏包缺失 | 等价替换并记录差异，不删功能 |
| 引擎缺失 | 换引擎（pdflatex↔xelatex），记录影响 |
| 字体缺失 | 换等价字体并记录 |
| bib 损坏 | 修复或重建最小 bib，`gaps` 说明 |
| 超时 | 降图片分辨率/减轮次，标 `partial` |
| 无法编译 | `partial/blocked` + 真实 log + 已定位根因，不伪造 |

## 7. 自查清单

- [ ] `audit.py` 返回 0；
- [ ] `main.pdf` 真实存在且页数合理；
- [ ] `log` 是最后一次编译的 log；
- [ ] 所有 `\ref`/`\cite` 有对应 label/条目；
- [ ] 模板必填项齐全；
- [ ] 没有为通过编译而删内容或图片化公式。

## 8. 范围与限制

适用：期刊/会议模板下的 .tex 编译排错、公式与表格修正、交叉引用与文献表同步。局限：不评判内容科学性；类文件内部规则与常规冲突时以类文件为准；超大文档在预算内可能只完成部分章节。

## 9. 变更记录

- v1：原型（单文件 SKILL.md + 窄检查）。
- v2（本次）：重写 SKILL.md，补齐运行时契约、log 阅读顺序、8 类根因-修法表、真实编译记录字段；新增本文档与示例。
