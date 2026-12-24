# 建立或更新音频库

默认目录为 Skill 内的 `assets/audio/`。将有权使用的 WAV 按用途放入 `bgm/`、`sfx/`、`ambience/` 等子目录。在 Skill 根目录执行下面的命令。

```sh
python3 scripts/build.py
python3 scripts/search.py --verify
```

两个脚本都支持 `--library "/path/to/sounds"`，也读取 `SOUND_PICKER_LIBRARY`。一个目录同时承载 WAV、可选的 `labels.json`、生成的 `audio-catalog.json` 和 `preview.html`。移动目录时保留相对路径。脚本默认保护已有输出。确认需要重建时先备份原索引和试听页，再运行 `python3 scripts/build.py --force`。只有写入标签文件的自定义信息才会在重建时保留。

## 标注

用正斜线分隔的相对 WAV 路径作为 `labels.json` 的键。以下三个条目分别使用配乐、转场和环境声模板。

```json
{
  "bgm/warm.wav": {"preset": "BGM04", "name": "温暖吉他"},
  "sfx/slide.wav": {"preset": "T01", "tip": "把重音对准两张卡片交替的一帧"},
  "ambience/rain.wav": {"preset": "AMB07", "tags": ["雨天", "窗边"]}
}
```

模板编号来自 `assets/presets.json`。同名字段覆盖模板，列表整体替换。可单独填写 `kind`、`category`、`group`、`scenes`、`tags`、`speech_fit`、`priority`、`anchor`、`tip`。默认使用文件内容生成编号。手动指定的 `id` 应唯一，使用大写字母、数字、连字符及下划线，以字母或数字开头，最多 64 个字符。另听位置 `alt_preview_s` 用秒表示，须落在音频内。

无标签时，一级目录名包含 `bgm` 或「配乐」时归为音乐，名为 `ambience`、`ambient` 或含「环境」时归为环境声，其余归为音效。场景与口播适配度不会根据响度自动猜测。授权默认 `unverified`，有依据时才能标为 `verified`。

## 检查输出

支持 RIFF/WAVE 整数 PCM 的 8、16、24 和 32 位格式。精确去重按 SHA-256 比较，保留相对路径排序在前的文件。检查 `skipped` 和 `unused_labels`，排查损坏、静音、重复或未匹配标签。隐藏文件、符号链接及其他格式不参与建库。空库不会替换已有索引。校验只覆盖索引中的条目，新文件需要重新建库。
