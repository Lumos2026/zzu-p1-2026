---
name: termlocked-bilingual-translate
description: Translate requested passages of a scientific paper with paragraph-level bilingual alignment, evidence locators, locked terms and reversible protection of numerical values, citations and equations. Also use to audit a supplied scientific translation against the source.
---

# 文献翻译与译文核验

读取 /input/case.json、实际 task.md 和指定原始材料。先确定任务是翻译、续译还是核验，记录语言方向、范围、可读性、段落编号与输出要求。以实际 output_contract 的字段名、数据类型、嵌套、枚举及指定产物为准。示例中的 source、target、locator 等只是内部记录字段。若契约不允许附加字段，按要求把证据和检查记录放入已有字段或指定产物。把草稿和审计中间件存到 /app/work，按要求将真实成品和包含 case_id 的 result.json 写到 /app/output。平台运行固定案例，提交包中只有 Skill 和配套工具。

## 1. 建立原文清单

- 逐页读取任务范围。优先用原生文本；PDF 用可用的 pdftotext 分页提取，多栏按阅读顺序核对，页眉页脚与版面断行不能成为新段。扫图页按需渲染和 OCR，核查数字、上下标、负号与公式。用 PDF 文件名、物理页码及栏目、段号、表格或句首短语定位；扫描页保留 OCR 来源和置信不足处。跨页段记录页码范围，图注、表头和脚注归到其真实对象。
- 优先使用案例的段落 ID 和顺序。对于未给编号的输入，按原文自然段生成稳定 ID，先建立范围清单。明确记录不可读、明确排除、未开始和已完成的段落。核验模式保留给定译文与段落 ID，报告问题及有依据的修订。
- 尽快存下覆盖所有段号的诚实部分结果，逐批替换未完成状态；关键段完成后尽早更新成品。按案例要求处理正文、标题、图表注和参考文献。先把必填内容做全，再在剩余预算内打磨。

## 2. 锁定术语与关键字面量

- 在翻译前，先用标题、摘要、方法和图注建术语表。记录原词、目标译名、缩写、原文定位和选词依据。使用案例指定术语与译法优先，区分多义词与引用原文。每批译文回填对应的术语 ID。首处全称和后文缩写可兼容，术语表记录允许形式。
- 将当前批次写为 /app/work/batch.json，形状为 {"segments":[{"id":"案例原段号","source":"原文"}]}。工具用源码中的字面量生成可逆占位符，覆盖可识别的带单位数字、数值范围、引用、图表标签、DOI、LaTeX 引用及行内公式。请运行：
  ~~~sh
  python3 /skills/weekly-skill/audit.py protect /app/work/batch.json /app/work/protected.json
  ~~~
- 以原文、掩码文本、上下文和术语表一起翻译。把每个占位符逐字拷贝且恰好保留一次，短语在目标语言中的位置可调整，所修饰的数值与对象要保持配对。把译文写成 {"segments":[{"id":"案例原段号","target":"带占位符的译文"}]}，再将占位符还原：
  ~~~sh
  python3 /skills/weekly-skill/audit.py restore /app/work/protected.json /app/work/translated.json /app/work/restored.json
  ~~~
- 还原遇到占位符丢失、重复或段落错位时，先改出错段再重试。工具只检查可识别的字面量，对未覆盖的符号、百分位、条件、指代、否定范围、比较方向、单位对应和因果强度逐句核对。对图像公式保留可见编号、位置和原文字面记录，无法可靠转写时标注范围和原因。遇到受限工具时用原文做逐句对照，注明哪些核查实际执行了。

## 3. 整理可复核结果

- 每个交付段在契约允许的范围内提供源段 ID、原文、译文与原文定位。对边界不清的句子给出精确疑点、佐证和可人工接管的位置。未译段写状态与原因。已有译文的核验按“原文证据→问题→建议修订→原因”输出，逐项对应。
- 在 /app/work 中可建规范形状的审计文件。填写 case_id、expected_ids（独立原文清单）、按实际状态标注的 segments 和可选的 termbase。执行：
  ~~~sh
  python3 /skills/weekly-skill/audit.py check /app/work/translation-audit.json
  ~~~
- 核对字段与交付路径，逐段比较字面量数量和同一术语在关键位置的译法。把每条核查结论定位至原文。工具通过只支持结构与字面量一致的结论，语义质量依赖本轮实际复核。按 README.md 的合成示例了解输入输出；正式案例逐题决定字段和产物。
