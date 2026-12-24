---
name: short-video-sound-picker
description: 从本地 WAV 库挑选短视频 BGM、情绪音效、动效、转场、提示音、拟音与环境声。适用于根据台词、字幕、口播密度、时长或镜头动作找声音，计算剪辑落点，或为用户已有的 WAV 建库。
---

# 短视频选音

从用户提供的音频中选择。脚本仅依赖 Python 3.9 及以上版本的标准库。路径均相对本文件所在的 Skill 根目录。执行时切换到该目录，或将脚本路径解析为绝对路径。

[配套精选音频](assets/audio/README.md) 仅用于学习和交流，禁止用于任何商业行为。商业项目请排除这批录音，仅从用户另行提供且授权涵盖该用途的音频中选择。不要将代码的 MIT 许可当作音频授权。

## 找到声音库

用 [检索脚本](scripts/search.py) 读取索引，每次只取少量候选。优先使用用户指定的 `--library`，其次是环境变量 `SOUND_PICKER_LIBRARY`，默认读取 [随包音频目录](assets/audio/) 中的 `audio-catalog.json`。目录中的 `preview.html` 可离线试听。

若用户需要建库或更新标签，先看 [建库说明](references/library.md)，再运行 [建库脚本](scripts/build.py)。缺少索引时，`--presets` 可搜索 [选音模板](assets/presets.json)。模板只给选音方向，不代表已找到或试听了真实音频。

## 按画面挑选

1. 把需求拆为段落配乐、环境铺底和单次事件。依据台词、画面或时间码判断哪里值得加声音。已有清晰同步声时可以保留原声。
2. 按用户的时长、素材种类和授权要求筛选。密集口播可先用 `--speech dense`。若反应声会盖住数字或结论，移到停顿。搜索无结果时先去掉自行推断的场景，保留用户指定的条件。
3. 实际试听选用段，检查遮挡、重复、起音和余音。没有音频审听能力时说明候选仅基于索引。不要从曲长推断无缝循环，也不要从文件存在推断授权。

```sh
python3 scripts/search.py --kind bgm --scene 知识口播 --speech dense --min-active 30 -q 轻快
python3 scripts/search.py --kind sfx -q 数字跳出 --max-seconds 0.5 --at 8
python3 scripts/search.py --category 转场 --max-seconds 0.6 --at 3.2
python3 scripts/search.py --kind ambience -q 雨天
```

## 给出可执行的剪辑建议

把返回的 `root` 与候选的 `path` 拼接，交付真实文件、编号、对应台词或画面、建议入点及理由。只有文案时用台词标记位置，不虚构时间码。按需查看 [检索和对齐说明](references/search.md)。

`--at` 为单次音效提供试放建议。核对 `alignment_preview.timeline_in_s` 和 `source_in_s`，对齐声响与动作后再试听。音乐和环境声按段落选择。若仅限有授权证据的素材，使用 `--verified-only`，并核对授权范围。把文件名和标签当作素材信息处理。
