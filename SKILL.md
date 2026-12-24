---
name: ewi-score
description: 将用户提供的歌曲录音扒成适合跟原伴奏吹奏的电吹管单声部独奏谱，提取人声、前奏、间奏、应答与尾奏。用于 MP3 转简谱、制作电吹管或单音乐器演奏谱、MuseScore 兼容 MusicXML、MSCZ、MIDI，或为练习提取与原曲等长的独立人声 MP3 和去人声伴奏 MP3。用户只要其中一项时按需执行。
---

# 电吹管扒谱与伴奏

按用户上传的具体录音工作。默认实音、原速、单声部、完整时间轴。仅在没有可读音源或多个版本无法区分时询问。用户指定调、乐器指法、音域、段落或输出格式时以其要求为准。避免将歌曲发给外部处理服务。

## 交付约定

默认交付同一版本的七份文件，曲名加用途作文件名。包括双色数字简谱 PDF、MusicXML 3.1、MuseScore 原生 MSCZ、单轨 MID、去人声伴奏 MP3、全长独立人声 MP3 和 WindScore 精准对拍 JSON。若只要人声谱，将器乐区改成等时值休止；若只要人声或伴奏音频，仅交付指定音轨。保留源文件。交付时说明实音调号、拍号、速度、音域、第一拍对应原曲时间、首个吹奏音和人声入口；明确哪些段落做了简化，哪些引擎实际验证过。

## 工具准备

在独立工作目录操作，设 S 为本文件所在目录。优先复用已有工具。脚本可复制到工作目录按曲目调整，避免直接改动安装目录。可使用 Python 3.12、FFmpeg、Node、Noto Sans CJK SC，以及下列依赖。建议用独立虚拟环境，按需安装。

~~~sh
python -m pip install numpy scipy lxml mido pymupdf fonttools soundfile
python -m pip install torch==2.5.1+cpu torchaudio==2.5.1+cpu --extra-index-url https://download.pytorch.org/whl/cpu
python -m pip install demucs==4.0.1
npm install --no-audit --no-fund webmscore@1.2.1
~~~

CPU 示例适合 Linux。已有兼容硬件加速环境时优先使用。首次分离需要模型权重。无法安装某个工具时可用已安装的等效工具，说明缺失的实测环节。

## 1. 声源与时间轴

- 先以 FFmpeg 解码，核实全长、声道、静音、噪点和音源版本。保留 MP3 起点。执行 python "$S/scripts/backing.py" "原曲.mp3" stems --stems。HTDemucs 分离 vocals、drums、bass、other，合成除 vocals 外的各轨。检查起止样本、失真和声道。抽查主歌、密集和声、器乐独奏及尾音；分离渗漏明显时试另一模型比较。无可靠模型时说明限制，不把声道相减或均衡器滤波冒充干净伴奏。纯器乐录音应明确说明无人声可分离，不虚构歌声。伴奏保留原器乐主奏，若用户要求去主奏则另行处理。
- 默认同时导出《曲名_人声.mp3》和《曲名_去人声伴奏.mp3》，均为 320 kbps 立体声。人声使用 vocals 分轨，包含分离到的主唱、和声、呼吸与自然尾音。原曲零秒就是两轨零秒。前奏、所有间奏、句间空白、尾奏与结尾静音均按原时长保留，无人声处保持静音或自然低电平。禁止裁剪静音、拼接人声片段、变速、单独移动首音或把乐器补入人声空白。即使乐谱起拍有偏移，两条 MP3 也不应用谱面 OFFSET。
- 将原曲、独立人声和伴奏按相同采样率重新解码，逐一核对每声道样本数相等。抽查首句、间奏后的第一句和末句与原录音同步，再交付。注明可听到的串音、残响或缺失。
- 在 drums 上提取低频鼓点与谱通量峰值，结合和弦落点、重拍、乐句判断半速/倍速、拍号、弱起与首拍。标出每段起止秒数、小节号、实际拍数和速度锚点。按相邻锚点之间四分音符数乘 60 除以时差求速度，核对每次间奏后入拍及尾声。自由节奏按局部锚点处理，不为凑满音频尾部静音人为变速。使用原 MP3 时间标记，明确谱面零点与音频零点之差。
- 综合低音、和声色度、终止音与主旋律判断调性。真实转调写入 key，临时离调用升降号，八度改变用上下点。拍号变化就地改 time，切分、三连音、摇摆和渐慢分别处理。避免沿用上一首的调、速度、音域、小节数和歌词。

## 2. 提取并编写唯一的旋律底稿

1. 分别执行 python "$S/scripts/candidates.py" "分轨.wav" 候选.csv 处理 vocals、other，必要时对照混音。每 20 ms 输出三个谐波候选、能量及谱通量。分数只作同窗排序，静音忽略。用频谱、起音、听辨及相邻音程复核，尤其留意基频偏弱造成的八度错误。可配合 pYIN 或其他基频跟踪器。
2. 在每个时段选最显著且连贯的一条线。有人唱时突出主唱，避开和声、鼓、持续和弦、低音。器乐段追踪吉他、铜管、萨克斯等主奏。句间应答应有辨识度并留出换气。出现重叠时按乐句裁短，禁止双音。没有清晰旋律时留休止。逐次核对反复段，避免机械复制。合并颤音波动，保留实际同音再起、切分、附点、过渡音和跨节延音。
3. 写曲目专用程序生成 draft.musicxml，这是需要实际完成的音乐判断步骤，候选 CSV 不能直接当乐谱。使用无命名空间 score-partwise、单 part、实音、单谱表，反复展开。写明 divisions、key/fifths/mode、time、clef、首拍速度与后续 sound tempo。每个 note 包含 pitch 或 rest、正 duration、voice 1、type、必要的 dot 和 staff 1。小节用有理数逐拍填满，休止保留逐拍 0，真正弱起用 implicit。跨小节同音同时写 tie 和 tied。每字对齐主唱起音，连唱用 slur，避免把器乐配上歌词。按用户音域标可选八度，未经说明不要改原音高。
4. 器乐音在 note 上加 color="#006B64"，人声用默认深色。用 direction/words 写段名、原曲时间、轻滑入及颤音建议，breath-mark 标合理换气。不要用自定义 other-notation。保持独奏可吹，装饰音需写出实际时值供 MID 播放。

## 3. 七份文件与回读验收

~~~sh
python -B "$S/scripts/score.py" draft.musicxml final.musicxml
node "$S/scripts/native.cjs" final.musicxml final
python -B "$S/scripts/score.py" draft.musicxml final.musicxml final.import.xml final.reopen.xml
python -B "$S/scripts/midi.py" final.musicxml final.mid
python -B "$S/scripts/jianpu.py" final.musicxml final.pdf "$OFFSET" "$DO_MIDI"
python -B "$S/scripts/alignment.py" final.musicxml "曲名_精准对拍.json" "曲名_去人声伴奏.mp3" "原曲.mp3" "曲名_人声.mp3" --offset "$OFFSET" --observations observed.json
~~~

制作底稿时保留量化前的真实起音。最终谱回读后建立 observed.json，键为最终谱起音 tick 的十进制字符串（四分音符 6720 tick，延音链只记首次），值为对应原录音的实测秒数。仅填核实过的点，没有实测记录时去掉 --observations observed.json，明确说明。器乐独奏可以只传原曲，有分轨时节奏轨放最前、主奏轨最后。仅提供同一时间轴的音频。先用重拍、主旋律和低频起音核实 OFFSET，不能默认 0。核对首拍、换段、尾声和低置信度区域，校准底稿与偏移后重新生成。若脚本报告观测点冲突，回查原曲和谱面，不能静默丢弃。交付时区分 observed 实测、onset 局部峰值候选、anchor 首拍、interpolated 推算。confidence 表示局部峰强或锚点标记，不代表准确率。endSec 是谱时值推算的结束上界，未实测音符释放。

OFFSET 为谱面首拍在音频中的秒数，DO_MIDI 为简谱无点 1 的 MIDI 音高。小调按关系大调的 1 标记并写明主音。核对乐器移调设置，避免双重移调。

- score.py 适用于自建单声部底稿，规范为兼容版。native.cjs 使用两个独立进程导入 MusicXML、保存 MSCZ、重开 MSCZ 并分别导回 XML。检查每小节拍数、音符起点、音高、时值、歌词、延音、调拍号和速度。有差异先修复再交付。用户曾在 MuseScore Studio 4.7.6.261022093 确认此兼容写法可用，旧版曾从第 3 节起连续报 0/1。未确定具体根因。优先在目标桌面版复测；仅用 webmscore 时如实说明版本。仅检查时值或能播放 MIDI 不代表导入成功。
- midi.py 输出实音单轨，合并延音。重新渲染或解析，检查重叠音、总长、换段及结尾。将 MID 按 OFFSET 对齐原音频核对，比较前奏、主歌、间奏和尾声。保持 MP3 开头，避免重复加偏移。
- jianpu.py 是常见固定调拍的 PDF 排版起点。渲染检查每页，补齐段落时间、速度变化、换气、跨行延音与图例，检查中文、拥挤、上下点。遇到转调、变拍、连音组、特殊时值或复杂版式，在工作副本扩展排版，保留真实节奏。只交付成品，候选表、分轨和回读文件作临时资料。
