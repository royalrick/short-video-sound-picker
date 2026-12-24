"""Run with python3 -m unittest discover -s tests -v. No media is bundled."""

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "skills" / "short-video-sound-picker"


def cli(*args, script="search", status=0):
    proc = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / (script + ".py")), *args],
        capture_output=True,
        check=False,
        text=True,
        encoding="utf-8",
        env={**os.environ, "PYTHONUTF8": "1"},
    )
    if proc.returncode != status:
        raise AssertionError(proc.stderr + proc.stdout)
    return json.loads(proc.stdout)


class Templates(unittest.TestCase):
    def test_inventory(self):
        self.assertEqual(cli("--presets")["matched"], 153)
        self.assertEqual(cli("--presets", "--top")["matched"], 30)
        self.assertEqual(cli("--presets", "--kind", "bgm")["matched"], 19)

    def test_semantic_query(self):
        result = cli(
            "--presets",
            "-q",
            "轻转场",
            "--speech",
            "dense",
            "--scene",
            "口播",
            "--limit",
            "1",
        )
        self.assertEqual(result["mode"], "presets")
        self.assertEqual(result["results"][0]["id"], "T01")
        self.assertNotIn("path", result["results"][0])


class LocalIndex(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        # Metadata-only fixture. The query path does not need to decode audio.
        self.file = self.root / "fixture.wav"
        self.file.touch()
        self.entry = {
            "id": "S01",
            "path": self.file.name,
            "sha256": hashlib.sha256(b"").hexdigest(),
            "category": "转场音效",
            "name": "短扫",
            "kind": "sfx",
            "priority": True,
            "tip": "滑动",
            "tags": ["甩镜"],
            "scenes": ["知识口播"],
            "group": "推进",
            "speech_fit": "dense",
            "rights": "unverified",
            "duration_s": 0.5,
            "onset_s": 0.07,
            "active_end_s": 0.4,
            "strongest_s": 0.112,
            "anchor": "strongest",
            "source": "fixture.wav",
        }
        self.write_catalog()

    def write_catalog(self):
        catalog = {"schema": "short-video-audio/v1", "count": 1, "assets": [self.entry]}
        (self.root / "audio-catalog.json").write_text(
            json.dumps(catalog), encoding="utf-8"
        )

    def query(self, *args, **kwargs):
        return cli("--library", str(self.root), *args, **kwargs)

    def test_timing(self):
        for moment in (0, 0.05, 3.2):
            r = self.query("--at", str(moment), "-q", "甩镜", "--max-seconds", "0.6")[
                "results"
            ][0]
            cue = r["alignment_preview"]
            self.assertAlmostEqual(
                cue["timeline_in_s"] + r["anchor_s"] - cue["source_in_s"], moment
            )
            self.assertGreaterEqual(min(cue["timeline_in_s"], cue["source_in_s"]), 0)

    def test_hard_constraints(self):
        for arg in (
            ("--verified-only",),
            ("--max-seconds", "0.4"),
            ("--min-active", "0.5"),
            ("--kind", "bgm"),
        ):
            self.assertEqual(self.query(*arg)["matched"], 0)

    def test_missing_and_modified_files(self):
        self.assertEqual(self.query("--verify")["ok"], 1)
        self.file.write_bytes(b"changed")
        self.assertEqual(
            self.query("--verify", status=1)["errors"][0][1], "hash_mismatch"
        )
        self.file.unlink()
        self.assertEqual(self.query("--verify", status=1)["errors"][0][1], "missing")

    def test_path_boundary(self):
        self.entry["path"] = "../other.wav"
        self.write_catalog()
        self.assertEqual(
            self.query("--verify", status=1)["errors"][0][1], "unsafe_path"
        )

    def test_rebuild_requires_explicit_flag(self):
        self.query(script="build", status=2)
        self.assertEqual(self.query("--verify")["ok"], 1)

    def test_empty_input_does_not_replace_index(self):
        self.query("--force", script="build", status=1)
        self.assertEqual(self.query("--verify")["ok"], 1)

    @unittest.skipUnless(
        os.environ.get("PICKER_TEST_WAV"), "set PICKER_TEST_WAV to a non-silent PCM WAV"
    )
    def test_real_wav(self):
        shutil.copyfile(os.environ["PICKER_TEST_WAV"], self.file)
        shutil.copyfile(self.file, self.root / "second.wav")
        labels = {
            "fixture.wav": {
                "preset": "T01",
                "name": "A & B",
                "tip": "</script><b>literal</b>",
            }
        }
        (self.root / "labels.json").write_text(json.dumps(labels), encoding="utf-8")
        out = self.query("--force", script="build")
        self.assertEqual(out["count"], 1)
        self.assertEqual(len(out["skipped"]), 1)
        self.assertEqual(self.query("--verify")["ok"], 1)
        self.assertEqual(self.query("-q", "轻转场")["results"][0]["name"], "A & B")
        self.assertNotIn(
            labels["fixture.wav"]["tip"],
            (self.root / "preview.html").read_text(encoding="utf-8"),
        )


class PortableSkill(unittest.TestCase):
    def test_skill_folder_and_internal_references(self):
        import re

        entry = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        self.assertEqual(entry.splitlines()[1], "name: " + ROOT.name)
        self.assertTrue(entry.splitlines()[2].startswith("description: "))
        self.assertFalse((ROOT / "agents").exists())
        for path in re.findall(r"\]\(([^)]+)\)", entry):
            dest = (ROOT / path).resolve()
            self.assertIn(ROOT.resolve(), dest.parents)
            self.assertTrue(dest.exists(), path)

    def test_copy_looks_inside_own_assets_from_unrelated_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            here = Path(tmp)
            pkg = here / "project" / ".claude" / "skills" / ROOT.name
            shutil.copytree(
                ROOT, pkg, ignore=shutil.ignore_patterns("audio", "__pycache__")
            )
            lib = pkg / "assets" / "audio"
            lib.mkdir()
            env = {**os.environ, "PYTHONUTF8": "1", "PYTHONDONTWRITEBYTECODE": "1"}
            env.pop("SOUND_PICKER_LIBRARY", None)

            def run(command, status=0):
                p = subprocess.run(
                    [sys.executable, *command],
                    cwd=here,
                    env=env,
                    text=True,
                    encoding="utf-8",
                    capture_output=True,
                    check=False,
                )
                self.assertEqual(p.returncode, status, (p.stdout, p.stderr))
                return json.loads(p.stdout)

            search = pkg / "scripts" / "search.py"
            self.assertEqual(run([search, "--presets", "--id", "T01"])["matched"], 1)
            data = run([search], status=2)
            self.assertEqual(data["error"], "missing_catalog")
            self.assertEqual(Path(data["library"]), lib.resolve())
            sample = env.get("PICKER_TEST_WAV")
            if sample:
                shutil.copyfile(sample, lib / "example.wav")
                (lib / "labels.json").write_text(
                    json.dumps(
                        {
                            "example.wav": {
                                "preset": "T01",
                                "id": "CLIP01",
                                "alt_preview_s": 0.01,
                            }
                        }
                    ),
                    encoding="utf-8",
                )
                self.assertEqual(run([pkg / "scripts" / "build.py"])["count"], 1)
                item = run([search, "--id", "CLIP01", "--detail"])["results"][0]
                self.assertEqual(item["alt_preview_s"], 0.01)
                self.assertEqual(item["category"], "转场音效")
                self.assertEqual(run([search, "--verify"])["ok"], 1)
