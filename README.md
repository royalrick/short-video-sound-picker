# Short Video Sound Picker

> **配套音频仅用于学习和交流，禁止用于任何商业行为。**
>
> 此限制适用于本地精选包中的 153 条音频，包括 19 段 BGM、124 条音效和 10 条环境声。请勿将这些录音或其剪辑片段用于广告、带货、付费项目、内容变现或素材转售。
>
> GitHub 公开版不含这些录音。[MIT 许可](LICENSE) 适用于代码、文档和模板，不授予任何音频使用权。详见[配套音频使用说明](skills/short-video-sound-picker/assets/audio/README.md)。

从已有 WAV 里按画面动作、对白密度和时长选音，返回文件路径和对齐建议。支持离线试听、波形跳转和收藏。

An offline Agent Skill for Claude Code and OpenAI Codex. The public repository includes 153 tagging presets and no recordings. The separate local audio collection is for learning and discussion only. All commercial use of those recordings is prohibited. Python 3.9+ with the standard library.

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

## 使用本地精选包

完整包的 153 条 WAV、索引和试听页都在 Skill 的 `assets/audio/` 目录。解压后打开 `preview.html` 即可离线试听。要用命令行检索，在 `SKILL.md` 所在目录运行以下命令，无需重新建库。

```sh
python3 scripts/search.py --verify
python3 scripts/search.py --category 转场 --max-seconds 0.6 --at 3.2
```

## 试用 GitHub 公开版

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

代码、文档和模板按 [MIT 许可](LICENSE) 发布，可依照许可条款商用。配套录音的权利归各自权利人所有，公开分发授权尚未核实。学习交流声明不能替代权利人授权，请勿公开上传或转发完整音频包。自行导入的音频遵循各自的授权条款。

本仓库默认忽略音频文件、标签、生成的索引和试听页。将 Skill 复制到其他项目时，请在提交前检查目标项目的忽略规则。
