# Short Video Sound Picker

从自己的 WAV 库里找短视频配乐和音效。输入「轻转场、口播密集、0.6 秒以内」，得到可用文件和建议放置位置。可以在命令行检索、在浏览器离线试听，也可以交给 AI 剪辑助手。

**Python 3.9+ · 仅标准库 · 本地运行 · MIT**

An offline WAV catalog, browser and AI skill for short video editors. Search your own audio by scene, duration and voice-over density. Includes 153 Chinese tagging presets. No audio files, API keys or third-party dependencies are required to explore the presets.

## 先试一次搜索

```sh
git clone https://github.com/royalrick/short-video-sound-picker.git
cd short-video-sound-picker
python3 scripts/search.py --presets -q 轻转场 --speech dense --limit 1
```

首选模板是 **T01 利落短扫**，适合用在知识口播里快速划走一张卡片。仓库提供 153 个选音模板，覆盖配乐、情绪、动效、转场、提示、重音与节奏、生活拟音、环境氛围 8 类。模板只包含标签和使用建议，**不含音乐、音效或下载地址**。

## 建立自己的声音库

选一个已有的本地目录。下面以仓库外的 `../my-audio` 为例。建库器递归扫描扩展名为 `.wav` 的文件，保留音频原件。

```text
my-audio/
  bgm/
    warm.wav
  sfx/
    slide.wav
  ambience/
    rain.wav
  labels.json       可选
```

可以先不填标签，直接运行下面的命令。建库器会测时长、起音、尾音和最响位置，按文件名、文件夹检索。一级目录名含 `bgm` 或「配乐」时归入音乐，名为 `ambience`、`ambient` 或含「环境」时归入环境声，其余默认为音效。

```sh
python3 scripts/build.py --library ../my-audio
python3 scripts/search.py --library ../my-audio --verify
python3 scripts/search.py --library ../my-audio --kind sfx --max-seconds 1
```

- 打开音频目录中的 **preview.html**，点波形试听，按场景筛选，点心形收藏。收藏保存在当前浏览器中。
- **audio-catalog.json** 使用相对路径，与音频一起移动后仍可用。已存在兼容索引时直接检索即可。
- 支持 RIFF/WAVE 整数 PCM，包括 8、16、24、32 位及相应的扩展格式。跳过隐藏文件、符号链接、空白或不支持的音频。同内容文件按 SHA-256 去重，保留相对路径排序靠前的一条。检查输出的 `skipped` 和 `unused_labels`。

## 给 AI 提供编辑判断

场景和口播适配度由你标注，工具不会根据响度猜测情绪。用 [模板目录](assets/presets.json) 中的编号为自己的文件指定一组标签。键名使用相对路径和正斜线。下面的例子对应上面的三个文件。

```json
{
  "bgm/warm.wav": {"preset": "BGM04", "name": "温暖吉他"},
  "sfx/slide.wav": {"preset": "T01", "tip": "把重音对准两张卡片交替的一帧"},
  "ambience/rain.wav": {"preset": "AMB07", "tags": ["雨天", "窗边"]}
}
```

保存为音频目录下的 `labels.json`。同名字段会覆盖模板，列表字段会整体替换。也可自行填写 `kind`、`category`、`group`、`scenes`、`tags`、`speech_fit`、`priority` 和 `tip`。文件 ID 由内容生成，同一个模板可以对应多份音频。

更新标签或音频后重新建库。`--force` 会替换 **audio-catalog.json** 和 **preview.html**，先备份手工编辑的旧索引。

```sh
python3 scripts/build.py --library ../my-audio --force
python3 scripts/search.py --library ../my-audio --category 转场 --speech dense --max-seconds 0.6 --at 3.2
python3 scripts/search.py --library ../my-audio --kind bgm --min-active 30 --scene 口播
```

| 参数 | 选择规则 |
| --- | --- |
| `--presets` | 只查模板，结果不含本地文件或实测时间 |
| `--kind` | `bgm` 配乐、`sfx` 音效、`ambience` 环境 |
| `--speech` | `dense` 只选密集口播适用项，`light` 也接受稀疏口播，默认不限。未标注项只参与不限条件查询 |
| `-q`、`--scene`、`--category` | 多个检索词放在一对引号里，用空格分隔，每个词都须命中。场景和分类支持部分名称 |
| `--max-seconds`、`--min-active` | 文件总时长上限、起音到尾音的最小跨度，单位为秒。跨度含内部停顿 |
| `--at` | 画面事件的时间。单次音效按起音或最响的约 5 毫秒窗口试对齐 |
| `--limit`、`--top`、`--id`、`--detail` | 默认最多 3 条，可限定常用、按实际文件编号查询或返回完整记录 |
| `--verified-only` | 只匹配本地标为 `rights: verified` 的素材。默认为 `unverified`，需自行核验使用范围 |

## 接入剪辑助手

让助手读取 [SKILL.md](SKILL.md)，并传入素材库路径。也可将 `SOUND_PICKER_LIBRARY` 设为音频目录。脚本优先使用显式的 `--library` 参数。

> 在我的本地声音库里，为这段解说挑一条配乐和两个关键提示音。给出真实文件路径、对应台词和落点。没有合适素材时保留原声。

脚本标准输出为 JSON。用 `root` 拼接每条 `results[].path` 定位 WAV。若 `matched` 为 0，检查过滤条件和 `errors`。核对 `alignment_preview.timeline_in_s`（时间线开始）及 `source_in_s`（素材内部起点）。例如目标时间为 3.2 秒，重音在文件内 0.112 秒时，可从 3.088 秒开始放置。请试听后微调。

## 测试与许可

```sh
python3 -m unittest discover -s tests -v
```

如需实测建库，可将环境变量 `PICKER_TEST_WAV` 设为一个本地非静音 PCM WAV 路径后再运行测试。测试使用临时副本。

[MIT](LICENSE) 许可覆盖本仓库提供的代码、文档和模板。音频由使用者自行提供。生成的索引和试听页包含本地文件名、标签和相对路径，请保留在自己的素材目录。
