# 中文 LaTeX 报告模板

适用于中文课程报告、技术调研和实验报告。复制后独立编译，运行时不依赖任何原始报告、开发目录或模板目录。

## 开始使用

在模板目录运行：

```powershell
.\init.ps1 -Destination '.\报告 工程' -Title '技术分析报告' -Course '课程名称' -OutputName '技术分析报告.pdf'
```

然后进入目标目录，填写 `project.json`，根据任务材料修改 `latex/abstract.tex` 与 `latex/sections/body.tex`。长文可在 `main.tex` 中增加 `\input{sections/文件名.tex}`。图形放进 `latex/figures/`，实际参考文献放进 `latex/references.bib`。

需要 Python 3.9+、XeLaTeX、Poppler 的 `pdfinfo`/`pdftoppm`、TeX 的 `kpsewhich`；使用参考文献时另需 Biber 和 biblatex-gb7714-2015。默认字体为 ctex Windows 方案（宋体、黑体、楷体、微软雅黑、仿宋）及 TeX Gyre Termes、TeX Gyre Heros、Consolas。脚本先检查工具与主要 TeX 包，字体缺失会在 XeLaTeX 日志中报告；不自动安装和替换。其他系统可按项目要求调整 `main.tex` 的 fontset 与样式字体。

```powershell
.\build.ps1 -Doctor          # 检查当前配置需要的工具
.\build.ps1                  # 编译、日志检查、页数检查、渲染候选
.\check.ps1                  # 重新检查和渲染最近成功候选
.\check.ps1 -Publish -Reviewed # 逐页查看后发布 PDF 和源码 ZIP
```

无需 PowerShell 的等价命令（项目根目录）：

```text
python scripts/workflow.py init ".\报告 工程" --title "技术分析报告" --course "课程名称"
python scripts/workflow.py doctor
python scripts/workflow.py build
python scripts/workflow.py check
python scripts/workflow.py check --publish --reviewed
```

## 配置

`project.json` 为 UTF-8 JSON。所有元信息是单行普通文本，不填写 LaTeX 命令。`& % $ # _ { } ~ ^ \` 自动转义，JSON 的反斜杠本身需写 `\\`。正文仍使用正常 LaTeX 语法。课程填写 `课程名称` 或 `《课程名称》` 均显示一层书名号。`report_type` 可为“课程报告”“技术调研报告”或“实验报告”，不需要课程时可把 `course` 留空。作者和学号留空则不显示相应标签。

`short_title` 控制页眉右侧，保持简短；过长的标题或元信息造成溢出时，调整标题措辞或按项目要求修改标题布局。`output_name` 只填 PDF 文件名，不含目录。`bibliography` 默认 `false`；设为 `true` 后载入 GB/T 7714—2015 样式，脚本运行 Biber，并要求正文中所有引用有真实条目。无参考文献的工程无需 Biber。

`pages` 默认 `null`，不检查页数。需限制时填 `{"min": 3, "max": 5}`，也可只设一端。范围由本次任务确定，没有通用固定页数。

## 构建与发布机制

每次构建把 `latex/` 快照复制到独立的 `.work/runs/时间-编号/`，生成元信息，再在该目录运行 XeLaTeX。开启参考文献时用相对作业名 `biber main`，避免 Biber 的绝对中文日志路径问题。之后再编译两次，解析日志，统计页数，渲染全部页图。引用、缺字、溢出或页数不合格即报错。Biber 警告也须修正后重建。Underfull 等其他警告记录在 `checks.json`，结合页图判断。

`.work/latest.json` 指向最近一次成功构建；源文件改变时旧候选不能发布。所有构建中间产物留在 `.work/`，不会出现在 `delivery/`。脚本不替 Agent 判断视觉质量：需打开该 run 的全部 `preview/page-*.png` 后才使用 `-Reviewed`。检查后发布采用临时文件与原子替换；失败保留上一 PDF。阅读器锁住正式文件时另存“新版本”PDF，返回实际路径。

源码包与正式 PDF 同放 `delivery/`，包括配置、完整 `latex/`（含实际 `.bib` 和图形）、脚本和说明；不含 `.work/`、旧 PDF、演示工程、研究服务配置或凭据。解压后直接运行自带 `build.ps1`。

初始化不携带任何生成文件。重复初始化默认报错且不覆盖文件。已有工程先检查，`-MergeMissing` / `--merge-missing` 仅补缺；不自动合并 LaTeX 入口，不替换已有配置，也不能同时给已有配置传入新元信息。模板升级须由用户明确要求，不能把新项目正文写回原件。

## 常见问题

- `Command failed`：打开报错给出的该次 run 日志，修正文档后重新构建；勿复制失败候选到正式目录。
- `Candidate is stale`：源码或配置变更，重新 build。
- 无 `latest.json`：尚无成功候选，先 build。
- 页数超限：调整论证范围、图表安排或与用户核对要求；不靠缩字、挤行或空白凑页数。
- 某条 Biber 警告：修正引用键或 `.bib` 元数据，不跳过引用检查。
- 有其他版式要求：在项目副本修改配置、类选项或样式，格式要求优先。字号、边距不是不可修改的全局规则。
