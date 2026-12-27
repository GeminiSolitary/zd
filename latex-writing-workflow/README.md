# 中文 LaTeX 报告写作技能

这个仓库包含可移植的 `latex-writing-workflow` 技能和随附的中文课程、技术调研及实验报告模板。其他 AI 客户端只要能读取 `SKILL.md` 并保留整个技能目录，就可以按同一流程调用。模板脚本可独立运行，使用时将其复制到本次作业目录。

## 安装

从 GitHub 下载或克隆仓库，然后将整个目录放入所用 Agent 支持的 skills 目录。必须保留根目录的 `SKILL.md`、`agents/` 和 `assets/latex-template/`。

常见路径包括：

- Codex：`~/.codex/skills/latex-writing-workflow`
- Claude Code：`<project>/.claude/skills/latex-writing-workflow` 或用户级 `~/.claude/skills/latex-writing-workflow`
- 其他支持 Agent Skills 的客户端：按客户端文档设置技能目录

如果客户端使用不同的技能约定，可让它直接读取本仓库的 `SKILL.md`，并在调用期间提供 `assets/latex-template/` 路径。

## 调用示例

> 使用 latex-writing-workflow，根据当前作业目录中的材料写报告，在作业目录复制并编辑随附模板，编译 PDF，逐页检查版面并交付源码。

> 使用 latex-writing-workflow 修改现有报告，只调整我指定的内容，重新编译并检查排版。

## 模板要求

模板默认使用 XeLaTeX、A4 和中文 Windows 字体方案。Windows 以外的系统需要检查本机字体，并按目标项目调整复制后的工程配置。参考文献启用时需要 Biber 和 biblatex-gb7714-2015。完整依赖、脚本命令和模板结构见 `assets/latex-template/README.md`。

## 隐私与内容

仓库只包含通用技能说明和报告模板源码。每次作业都复制模板并在作业目录内写作，不把个人元信息或报告内容写回技能目录。普通写作不需要配置科研服务凭据。
