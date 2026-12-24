# Short Video Sound Picker

从已有 WAV 里按画面动作、对白密度和时长选音，返回文件路径和对齐建议。支持离线试听、波形跳转和收藏。

An offline Agent Skill for Claude Code and OpenAI Codex. Index your own WAV files, browse waveforms, and search by editing intent. Includes 153 tagging presets and no audio recordings. Python 3.9+ with the standard library.

## 安装同一份 Skill

可独立复制的目录为 [skills/short-video-sound-picker](skills/short-video-sound-picker/)。仓库顶层的说明、许可和测试留在仓库中。

```text
skills/short-video-sound-picker/
├── SKILL.md
├── scripts/
│   ├── build.py
│   └── search.py
├── references/
│   ├── library.md
│   └── search.md
└── assets/
    ├── audio/
    ├── player.html
    └── presets.json
```

将整个 `short-video-sound-picker` 文件夹复制到对应的技能目录。保留文件夹名称，确认目标目录没有要保留的旧库。

| 客户端 | 当前项目内 | 个人目录 |
| --- | --- | --- |
| [Claude Code](https://code.claude.com/docs/en/skills) | `.claude/skills/short-video-sound-picker/` | `~/.claude/skills/short-video-sound-picker/` |
| [OpenAI Codex](https://learn.chatgpt.com/docs/build-skills) | `.agents/skills/short-video-sound-picker/` | `~/.agents/skills/short-video-sound-picker/` |

[Agent Skills 规范](https://agentskills.io/specification) 定义了通用的目录、元数据和资源引用方式。本项目只使用通用字段 `name` 和 `description`。音频在本项目中约定存放于 `assets/audio/`。如果两端需要共用一份大型库，也可通过 `SOUND_PICKER_LIBRARY` 指向同一外部目录。

## 无音频也能试用

```sh
git clone https://github.com/royalrick/short-video-sound-picker.git
cd short-video-sound-picker/skills/short-video-sound-picker
python3 scripts/search.py --presets -q 轻转场 --speech dense --limit 1
```

首选为 T01「利落短扫」。[153 个标签模板](skills/short-video-sound-picker/assets/presets.json) 覆盖配乐、情绪、动效、转场、提示、重音与节奏、生活拟音和环境氛围。模板检索返回选音方向。实际文件检索需要本地音频和索引。

## 接入自己的 WAV

把有权使用的 WAV 放在安装后的 `assets/audio/` 中。可选用 `bgm/`、`sfx/` 和 `ambience/` 子目录。根据 [建库说明](skills/short-video-sound-picker/references/library.md) 添加 `labels.json`，即可使用模板里的场景和口播密度标签。已有兼容索引时直接运行校验和检索。

在包含 `SKILL.md` 的目录运行以下命令。

```sh
python3 scripts/build.py
python3 scripts/search.py --verify
python3 scripts/search.py --kind sfx --max-seconds 1 --at 3.2
```

打开 `assets/audio/preview.html` 离线试听。程序读取 `assets/audio/audio-catalog.json`，筛选后默认输出至多三条 JSON 候选。详见 [参数和落点](skills/short-video-sound-picker/references/search.md)。两个脚本都支持 `--library "/path/to/sounds"`。更新标签或音频后，备份需要保留的旧索引和试听页，再用 `scripts/build.py --force` 重建。

可以直接向助手提出这样的剪辑需求。

> 请从我的本地声音库里，为这段讲解挑一段配乐。第 3.2 秒卡片滑走，配一个 0.6 秒以内的轻转场。给出文件路径、时间线入点和选用理由。没试听过的条目标为候选。

## 测试和许可

在仓库根目录运行 `python3 -m unittest discover -s tests -v`。设置环境变量 `PICKER_TEST_WAV` 为一个本地非静音 PCM WAV 路径后，可额外测试真实音频的建库和去重。测试使用临时副本。

[MIT](LICENSE) 许可覆盖仓库中的代码、文档和模板。公开仓库只保留空的音频目录。音频、标签和生成的索引留在本地。向其他项目复制含音频的 Skill 后，提交前请检查目标项目的忽略规则与使用授权。
