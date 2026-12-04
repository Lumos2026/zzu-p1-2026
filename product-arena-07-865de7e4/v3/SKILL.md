---
name: latex-build-verify
description: Repair, adapt, or write editable LaTeX for a scientific manuscript, then run a clean bounded build and verify the actual PDF, references and template. Use for TeX source, templates, equations, tables, bibliography or compile diagnostics.
---

# LaTeX 写作与编译

读 /input/case.json、task.md 和真实工程。列出必须完成的改动、模板与编译器、允许的依赖、结果字段和交付文件。保留原有相对路径、模板与参考文献运行方式。仅改题目要求的内容；缺少作者、数据、基金或伦理信息时标缺口。从 /app/work 的副本编译，按实际 output_contract 把 case_id、真实构建结果、编辑源文件及所需 PDF/日志交付到 /app/output。按实际契约的类型与枚举填写，不把示例字段当作固定输出。

## 1. 取得能复现的基线

找到根文件、文档类、宏包、字体、参考文献和引用数据。记录 latexmk 及指定引擎版本；仓库和模板明确的构建命令优先。检查源文件、模板和构建参数后执行。常规 PDF 工程从根文件所在目录运行：

~~~sh
python3 /skills/weekly-skill/build_verify.py main.tex /app/work/baseline --engine pdflatex --timeout 120
~~~

传入实际要求的 pdflatex、xelatex 或 lualatex。案例允许 Tectonic 且有缓存时可传 tectonic。工具在新目录运行并保留 build.log、build.json、原生 .log、PDF 和辅助文件，用真实退出码、PDF 解析结果与最终日志判定。已有同名 PDF 不能当作当前构建结果。latexmk 路线会处理其支持的 BibTeX/Biber 与多遍编译；没有 latexmk 时，直接引擎路线只支持无外部文献处理的常规工程。模板需要专用命令时用其已审阅命令，不把替代引擎的成功冒充指定环境成功。

## 2. 依据日志修复并核对内容

- 按“文件与行号 → 触发原因 → 最小改动 → 重新构建”记录每类问题。先修会触发级联的第一处真正错误，再处理未解析引用、重复 label、缺字和溢出。
- 对公式核对源文中的符号、上下标、编号和正文引用；表格逐项对比数值、单位、行列和表注。在保持模板与内容的前提下调整版式。引用样式、引擎和字体依据模板或案例。
- 用新目录重新构建。查阅终轮日志；阶段性的 rerun 提示不能当最终失败，终轮仍未解析、缺少必需要素或手工引擎未收敛要如实标为部分完成。检查实际 PDF 中题目要求的页与对象，记录预览及核查范围。没有真实 PDF 时保留可编辑源码、缺失依赖、真实日志和接管步骤。
- 提交前确认每个要求都有来源和状态。最终目录只保留可复现的可编辑源码、所需资源、PDF、日志与契约要求的结果。给出引擎/命令/工作目录、缺失项、错误位置和改动对照。构建器的 success 只表明检测到可打开 PDF 且未命中已知硬问题，科学与排版内容仍需核对。

本地复用方式、合成示例和返回码见 README.md。
