# 文献翻译 Skill 用法

安装本目录后，让 Agent 依照 SKILL.md 处理真实原文和任务范围。Python 3.9+ 标准库可运行 audit.py。PDF 原文有文字层时使用平台提供的 PDF 文本工具，必要时再用渲染和 OCR 工具；平台资源以案例所附环境说明为准。不可读部分用来源定位与原因标记。

下面是合成的最小示例，用于演示调用。它不是任何正式案例结果。

1. 创建 batch.json，内容为：

   ~~~json
   {"segments":[{"id":"p1","source":"Recall may reach 95% at 20 mg (Fig. 2) [7]."}]}
   ~~~

2. 运行 python3 audit.py protect batch.json protected.json。Agent 翻译其中 masked_source，把占位符全部保留，生成 translated.json：

   ~~~json
   {"segments":[{"id":"p1","target":"在 ⟦PG_0002⟧ 条件下，召回率可能达到 ⟦PG_0001⟧（⟦PG_0003⟧）⟦PG_0004⟧。"}]}
   ~~~

3. 运行 python3 audit.py restore protected.json translated.json restored.json。示意译文为「在 20 mg 条件下，召回率可能达到 95%（Fig. 2）[7]。」补充原文定位、段状态与术语后，可在内部用 python3 audit.py check translation-audit.json 核查。内部文件示意：

   ~~~json
   {"case_id":"demo","expected_ids":["p1"],"termbase":[{"source_term":"Recall","target_term":"召回率"}],"segments":[{"id":"p1","source":"Recall may reach 95% at 20 mg (Fig. 2) [7].","target":"在 20 mg 条件下，召回率可能达到 95%（Fig. 2）[7]。","locator":"synthetic.txt, paragraph 1","status":"ok"}]}
   ~~~

4. 按实际 output_contract 生成 result.json 和指定成品。把差异、缺段或工具缺失写入契约规定的状态或证据位置。隐含指代、否定范围、长公式、上标和术语变体可能需要人工核对。脚本返回 0 表示此次操作成功，1 表示 check 发现需复核事项，2 表示输入无效或还原没有通过检查。
