# Windows 安装与首次使用

把压缩包里的 ewi-score 整个文件夹复制到 %USERPROFILE%\.agents\skills\ 下。确认最终路径为 %USERPROFILE%\.agents\skills\ewi-score\SKILL.md。若使用 WSL 内的 Codex，放入 WSL 用户的 ~/.agents/skills/ 目录。已有同名技能时先备份，避免两层 ewi-score。

在新对话中输入 $ewi-score 并提供音频文件。首次使用可直接让 Codex 执行以下请求。

> 请使用 $ewi-score。先检查 Python、FFmpeg、Node.js、中文字体及脚本依赖，在项目独立环境中按需安装，确认中文简谱能显示。请从我提供的原曲制作电吹管单声部全曲演奏谱，导出 PDF、MusicXML、MSCZ、MID、与原曲等长的去人声伴奏 MP3 和独立人声 MP3。保留原始音频时间轴并做回读检查。

## 运行环境

- 依赖命令见 SKILL.md。建议 Python 3.12 虚拟环境。FFmpeg 和 Node.js 需能在当前终端调用。在工作目录安装 webmscore，运行 native.cjs 时保持相同工作目录。
- Windows PowerShell 中设置技能路径和中文字体后再调用 Python。以下以系统已有的微软雅黑字体为例。若文件不存在，请换用实际存在的、允许嵌入的中文字体路径。默认为 Linux 字体路径。
~~~powershell
$S = Join-Path $HOME '.agents\skills\ewi-score'
$env:CJK_FONT = Join-Path $env:WINDIR 'Fonts\msyh.ttc'
Test-Path $env:CJK_FONT
~~~
- 在原生 Windows 运行时如模型或第三方依赖遇到兼容问题，可在 WSL 中使用 Linux 环境。初次分离需要联网下载模型。包内没有模型权重、依赖库或歌曲。
- 脚本提供分轨、音高候选、排版、导出和校验。由 Codex 按各曲实际旋律生成底稿并复核，不要把音高候选直接当成最终乐谱。