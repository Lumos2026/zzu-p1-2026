---
name: latex-build-verify
description: Produce a LaTeX deliverable that actually compiles under the given template, fix errors down to the root cause (undefined references, duplicated labels, missing packages, broken math/table environments), and report an honest build record with exit code, log excerpt and PDF existence. Use when a case supplies .tex sources or a manuscript to typeset and asks for LaTeX writing, template compliance, formula/table/citation correctness, or a verified successful build.
---

# LaTeX 写作与编译 — 真编译 + 根因定位 Skill

交付**能在指定模板下编译通过、可继续编辑**的 `.tex` 成果，并给出真实编译记录。

四条硬约束（对应评分四问）：

1. **编译得通**：按预期轮次跑通，报错能定位到文件、行号与**根因**，不停在第一条错误；
2. **改得对**：公式符号与编号、表格数值与列宽、交叉引用与参考文献、模板必填项，既合原文意图又合模板要求；
3. **交得可用**：交付源码（不是 PDF/截图/无法编译的片段），结构清楚可维护；
4. **复现得了**：他人按记录的模板版本、宏包、字体、命令与轮次能得到同一份 PDF。

## 0. 何时使用

- 案例给了 `.tex` 源码、`.cls/.sty` 模板、bib 文件，要求编译、改错、按模板调整；
- 要求把内容写进 LaTeX 并交付可编译产物。

不该触发：只要求纯文本润色、不涉及编译的任务。

## 1. 运行时契约

1. 读 `/input/case.json`：`case_id`、源码/模板/bib 路径、目标编译器（pdflatex/xelatex/lualatex）、要求轮次、`output_contract`。
2. 读 `task.md` 确认改动点、模板必填项、是否需要 bibtex/biber。
3. 产物：`.tex` 源码写 `/app/output/`（保持相对结构），编译产生的 PDF 与 log 一并交付；结果写 `/app/output/result.json`。
4. 预算 64 请求 / 900 秒。**先跑一次看真实报错，再动手改**；不要凭猜测批量改。
5. 不伪造编译成功：`exit_code`、`pdf_exists` 必须是真实值。

## 2. 工作流程

### 第 1 步：环境与模板确认

```bash
which pdflatex xelatex lualatex latexmk bibtex biber
xelatex --version | head -2
```

- 模板要求的引擎优先（中文/特殊字体常需 xelatex 或 lualatex）；
- 检查模板必填项：`\documentclass` 参数、必填宏包、`\title/\author/\affiliation`、声明段（如 `\DeclareMathOperator`）、参考文献样式；
- 记录：引擎与版本、宏包列表（`\listfiles` 输出）、字体、编译命令与轮次。

### 第 2 步：首轮编译，读完整 log

```bash
latexmk -xelatex -interaction=nonstopmode -halt-on-error main.tex 2>&1 | tail -40
# 或分步：xelatex -interaction=nonstopmode main.tex
```

读 log 的顺序（**不要只看第一条错误**）：

1. `! ` 开头的真正的 TeX 错误：看上下文行号与宏展开；
2. `LaTeX Warning: Reference 'x' undefined` / `Citation 'y' undefined` → 需要多轮或键名错；
3. `There were multiply-defined labels` → `\label` 重复；
4. `Package xxx Error/Warning` → 宏包冲突或缺参数；
5. `Overfull \hbox` → 排版溢出（不致命，但表格列宽要处理）。

### 第 3 步：改错到根因

常见根因与修法：

| 现象 | 根因 | 修法 |
| --- | --- | --- |
| `Undefined control sequence` | 宏包未加载 / 拼写错 / 模板自定义命令缺失 | 补 `\usepackage` 或按模板定义补命令 |
| `Reference undefined` | 未跑第二遍 / `\label` 拼错 / 引用在 `\ref` 之后才定义（应无影响） | 跑足够轮次（交叉引用 2 轮，bib 1+1） |
| `Citation undefined` | `.bib` 未编译 / 键名不符 / `\bibliography` 路径错 | 跑 bibtex/biber，核对键名 |
| `multiply-defined labels` | 同一 `\label` 出现两次（复制粘贴） | 重命名或删重复 |
| `Missing $ inserted` | 数学符号写在文本模式 | 补 `$...$` 或 `\(...\)` |
| `Runaway argument` | 括号/环境未闭合 | 逐环境核对 `\begin/\end` |
| 中文不显示/乱码 | 引擎或 `ctex`/`fontspec` 配置错 | 换 xelatex + `\usepackage{ctex}` |
| 表格超出页宽 | 列宽/tabular 环境不当 | 用 `tabularx`/`\resizebox`/调列宽 |

**改动纪律**：一次只改一类问题，改完立即重编译，确认 log 里该类警告消失；不为了"编译通过"而删掉内容或把公式换成图片。

### 第 4 步：内容与模板对齐

- 公式：符号与原文一致，编号用 `\label{eq:x}`，正文引用 `\eqref`；
- 表格：数值逐字保留，列宽可读，表头与单位齐全，跨页用 `longtable`/`\ContinuedFloat`；
- 交叉引用：`\ref/\autoref` 全部指向存在的 label；
- 模板必填：标题、作者、单位、摘要、关键词、基金声明、伦理声明等，缺一不可。

### 第 5 步：交付与记录

- 交付：`.tex` 与所需 `.bib`/图片（相对路径可用）、编译出的 PDF、完整 log；
- `result.json` 记录：`engine`、`commands`、`rounds`、`exit_code`、`pdf_exists`、`log`（关键片段或全文）、`files`、`changes`、`warnings`（非致命项）。

## 3. result.json 结构

```json
{
  "case_id": "<来自 case.json>",
  "status": "success | partial | blocked",
  "engine": "xelatex",
  "commands": ["latexmk -xelatex -interaction=nonstopmode main.tex"],
  "rounds": 3,
  "exit_code": 0,
  "pdf_exists": true,
  "log": "This is XeTeX...\nOutput written on main.pdf (9 pages, 412345 bytes).\n(no undefined references)",
  "errors_fixed": [
    {"type": "undefined_reference", "where": "main.tex:214", "root_cause": "\\label 在两处重复定义", "fix": "重命名为 tab:main / tab:ablation"}
  ],
  "warnings": [{"type": "overfull_hbox", "where": "Table 3", "action": "改用 tabularx 固定列宽"}],
  "files": ["main.tex", "refs.bib", "figures/fig1.pdf", "main.pdf"],
  "template": {"class": "cas-dc.cls", "version": "2023-06", "packages": ["amsmath", "booktabs", "hyperref"]},
  "uncertainty": [],
  "gaps": [],
  "sources": [{"file": "main.tex + cas-dc.cls", "method": "latexmk 编译 + log 逐项核对"}],
  "change_log": [{"step": 2, "action": "首轮编译 3 个错误，逐条修复后 exit 0"}]
}
```

字段纪律（`audit.py` 会查）：

- `log` 必须非空，且**不得**含这些模式：`undefined references/citations/control sequence`、`Reference ... undefined`、`multiply-defined`、行首 `! `、`Fatal error`；
- `exit_code` 必须是整数且为 0；
- `pdf_exists` 必须是 `true`。

也就是说：`log` 要交**真实且干净**的最终编译 log；有残留警告就继续修，或至少在 `warnings` 里说明并在下次编译中消除。

## 4. 异常处置

| 情况 | 处置 |
| --- | --- |
| 模板缺宏包（环境无该包） | 用等价宏包替换，`uncertainty` 记录差异；不静默删功能 |
| 引擎缺失 | 换可用引擎（pdflatex ↔ xelatex），记录差异与影响 |
| 字体缺失 | 换等价字体（如 Noto/思源），记录 |
| bib 文件损坏 | 修复或重建最小 bib，`gaps` 说明 |
| 编译超时（> 900s） | 精简图片分辨率或减少编译轮次，`partial` + 说明 |
| 无法编译通过 | `status: partial/blocked`，交真实 log 与已定位的根因，**不伪造成功** |

## 5. 写盘前自检

```bash
python3 audit.py /app/output/result.json
```

返回 1 常见 flag：`TeX error or unresolved reference/citation`（log 里还有错）、`no verified successful PDF build`（exit_code 非 0 或 pdf 不存在）。

人工确认：

1. 真实存在 `/app/output/main.pdf` 且页数合理；
2. `log` 是最后一次编译的 log，不是中间态；
3. 所有 `\ref`/`\cite` 都有对应 label/条目；
4. 模板必填项齐全，没有为了编译通过而删内容。

## 6. 最小示例（合成材料，非正式案例结果）

```json
{"case_id": "demo-synthetic", "status": "success", "engine": "xelatex",
 "commands": ["latexmk -xelatex -interaction=nonstopmode main.tex"],
 "rounds": 3, "exit_code": 0, "pdf_exists": true,
 "log": "This is XeTeX, Version 3.141592653-2.6-0.999995\nOutput written on main.pdf (2 pages).",
 "errors_fixed": [{"type": "missing_package", "where": "main.tex:7", "root_cause": "未加载 booktabs", "fix": "补 \\usepackage{booktabs}"}],
 "warnings": [], "files": ["main.tex", "main.pdf"],
 "template": {"class": "article", "packages": ["amsmath", "booktabs"]},
 "uncertainty": [], "gaps": [], "sources": [{"file": "main.tex", "method": "合成示例"}]}
```

## 7. 局限

- 只保证"编译通过 + 与模板要求一致"，不评判内容科学性。
- 特定期刊类文件（.cls）的内部规则若与常规冲突，以类文件为准并在 `uncertainty` 说明。
- 巨型文档（> 200 页）在 900 秒预算内可能只能完成部分章节，会如实标 `partial`。
