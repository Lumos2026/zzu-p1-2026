# LaTeX 写作与编译 Skill 用法

在实际任务的源工程副本中执行。Python 3.9+ 标准库负责驱动构建和记录，另需题目指定的 TeX 引擎及用于验证 PDF 的 pdfinfo。推荐与引擎匹配的 latexmk，工程依赖库和字体以案例为准。启用 Tectonic 前请确认它符合题目要求且已缓存所需资源。

合成示例。准备一个 root.tex：

~~~tex
\documentclass{article}
\begin{document}
See Section~\ref{sec:methods}.
\section{Methods}\label{sec:methods}
A demonstration of a local reference.
\end{document}
~~~

运行 python3 build_verify.py root.tex build-example --engine pdflatex。首次使用的输出目录须不存在，避免沿用过期 PDF 和辅助文件。生成 build.json 及真实 build.log，尝试保留 PDF 和引擎原生日志。若环境完备且引用已解析，示意结果是 status 为 success，pdf_checked 为 true。返回 1 表示构建未完全验证，原因见报告。改动后使用新的目录，比较日志、实际目标页面和来源证据。正式案例产物和元数据依其 output_contract 交付。
