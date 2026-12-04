# 玻尔高校挑战赛 · 郑州大学分站赛 第一期 · 十题 Skill 作品集

本仓库是「郑大分站赛第一期」十道赛题（AI 文献阅读与学术写作）的参赛 Skill 集合。每题一个独立目录，目录名即赛题 ID，可直接对应到赛题页面 `https://play.bohrium.com/challenge/<目录名>`。

仓库地址：**https://github.com/Lumos2026/zzu-p1-2026** （公开，未登录可访问）

每个赛题目录根部都放有 `GITHUB_URL.txt`：第一行是本仓库地址，第二行是该题在本仓库中的相对路径。

## 目录对应

| 赛题 ID | 题目 | 作品目录 |
| --- | --- | --- |
| product-arena-08-3027d350 | 阅读01｜文献文档解析 | `product-arena-08-3027d350/` |
| product-arena-01-5a9928c1 | 阅读03｜文献翻译 | `product-arena-01-5a9928c1/` |
| product-arena-06-6d8cf72b | 阅读10｜文献总结与结构化笔记 | `product-arena-06-6d8cf72b/` |
| product-arena-09-0e8befd4 | 阅读14｜Nanopublication | `product-arena-09-0e8befd4/` |
| product-arena-10-760d1a0b | 阅读15｜文献知识图谱构建 | `product-arena-10-760d1a0b/` |
| product-arena-02-7051d92d | 写作02｜学术语言润色 | `product-arena-02-7051d92d/` |
| product-arena-03-429cc14d | 写作04｜参考文献与引用管理 | `product-arena-03-429cc14d/` |
| product-arena-04-4b82ad21 | 写作08｜引言与相关工作写作 | `product-arena-04-4b82ad21/` |
| product-arena-05-64faa4a2 | 写作09｜方法与实验章节写作 | `product-arena-05-64faa4a2/` |
| product-arena-07-865de7e4 | 写作13｜LaTeX 写作与编译 | `product-arena-07-865de7e4/` |

## 每个目录的结构

```
SKILL.md             Skill 本体：触发条件、运行时契约、工作流程、输出结构、异常处置、自检、局限
README.md            使用与方法说明：依赖、调用步骤、输入输出、关键方法、失败处理、自查清单
audit.py             零依赖结构检查器（Python 3.8+ 标准库，不联网）
examples/demo.json  最小示例（合成材料，非正式案例结果）
```

## 共同设计原则

十题共用同一套作业纪律，这是本作品集与"单题随手写个提示词"的主要差别：

1. **先读契约**：一切以 `/input/case.json` 的 `case_id`、材料清单与 `output_contract` 为准，不用题目标签或本 Skill 的示例代替真实输入。
2. **先落盘再改进**：在 64 请求 / 900 秒 / 16k token 的预算内，先出一版诚实的部分结果，再逐条改进。
3. **证据可回**：每条关键结论都能指回页/段/表/图/日志；读不出的标 `unreadable` 或不进结论，不靠猜补齐。
4. **状态显式**：`status` 三态（success / partial / blocked）+ `gaps` + `uncertainty`，没做到的检查不写成成功。
5. **确定性自检**：每题配一个 `audit.py` 做窄检查（结构、坐标、锚点、字面量守恒），通过不代表语义正确，但能挡住最常见的硬错误。

## 自检方式

```bash
cd product-arena-08-3027d350 && python3 audit.py examples/demo.json   # 期望 {"status": "pass", "flags": []}
```

`audit.py` 返回码：`0` 通过 / `1` 需复核（附 `flags`）/ `2` 输入结构异常。

## 说明

- 这里的 `examples/demo.json` 全部是**合成示例**，用于演示接口形状，不是任何正式案例的结果。
- 仓库不含平台隐藏案例、对照白板、他人作品或任何凭据。
- 题面与评分口径以赛题页面为准；本仓库只包含 Skill 与其必要资源。
