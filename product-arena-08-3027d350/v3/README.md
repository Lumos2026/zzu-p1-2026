# 文献文档解析 Skill 用法

用 Python 3.9+，依赖 Poppler 的 pdftotext；没有该命令时可用环境已安装的 pdfplumber。OCR 和页面渲染视原始材料需要，由案例环境提供。无需下载模型。坐标索引用于定位核对；栏顺序、跨页段落、复杂表头、混合扫描页和公式有专门的复核步骤。

合成示例。假设 mock.pdf 的物理第 3 页有相邻两栏，左栏第一行是「Synthetic methods」。执行 python3 pdf_evidence.py index mock.pdf index.json --pages 3，从实际 index.json 读取行 ID，再建 evidence.json。若工具把该行抽到 p3.l1，示意输入为：

~~~json
{"evidence":[{"page":3,"line_ids":["p3.l1"],"quote":"Synthetic methods"}]}
~~~

运行 python3 pdf_evidence.py check index.json evidence.json。示意通过输出为 {"status":"pass","problems":[]}。若把物理页写错或修改引文内容，检查返回 1。没有文字层的页会留在索引且标明无文字内容，下一步应按 SKILL.md 做 OCR 或标记材料缺口。此例演示工具接口，正式结果按实际案例完成。
