# 数学建模审查与论文图表

**v2.2.0 · 34 张方法卡 · Python 构建**

检查已有模型、代码、结果与论文。先核对结论对应的证据，再安排论文需要的图和表。 适用于国赛、美赛和一般数学建模任务。

## 在线入口

**[打开手册](https://strider002.github.io/math-modeling-review/)** · **[查找方法卡](https://strider002.github.io/math-modeling-review/methods.html)** · **[下载 Skill ZIP](https://strider002.github.io/math-modeling-review/downloads/math-modeling-review-v2.2.0.zip)** · [建模方法库](https://strider002.github.io/math-modeling-library/)

## 能做什么

| 当前任务 | 可以得到 | 从这里开始 |
| --- | --- | --- |
| 审查已有结果 | 检查公式、数据划分、基线、验证和结论。 | [审查导航](references/审查导航.md) |
| 规划论文图表 | 依模型与主张列候选图表、所需字段及使用条件。 | [模型与图表](https://strider002.github.io/math-modeling-review/figures.html) |
| 核对交付 | 对照题问、论文、数值与交付文件。 | [交付审计](references/论文与交付/交付审计.md) |

每张方法卡依次说明适用任务、输入与产出、实现要点及验证边界，详细公式、步骤与来源见正文。

## 安装和调用

下载并解压 Skill ZIP，将完整的 `math-modeling-review` 文件夹放入 Codex 项目的 `.agents/skills/`。在新对话中输入 `$math-modeling-review`，描述当前题目、资料和任务。[查看安装页](https://strider002.github.io/math-modeling-review/download.html) · [查看 Skill 源码](SKILL.md)

## 本地构建

准备 Python 3.11+ 和 Node.js 22+。Python 读取公开清单并构建方法索引、网页内容和 Skill 压缩包，VitePress 渲染公式和页面交互。项目内已有的 PowerShell 工具适用于支持 PowerShell 7 的环境。

```sh
npm ci
npm test
npm run build
npm run preview
```

软件使用 MIT 许可证，原创文档使用 CC BY 4.0。[许可证范围](LICENSES.md)
