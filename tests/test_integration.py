"""Packaging, operator controls and bounded-state checks."""
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import unittest
from unittest.mock import patch
import test_anchor as support

SCRIPTS = support.SCRIPTS
core = support.core


class Integration(unittest.TestCase):
    def setUp(self):
        self.t = support.TestAnchor()
        self.t.setUp()
        self.addCleanup(self.t.doCleanups)
        self.call = self.t.call

    def test_management_cli(self):
        def cli(*args):
            result = subprocess.run([sys.executable, "-I", "-B", str(SCRIPTS / "manage.py"), *args],
                                    env=dict(os.environ, PLUGIN_DATA=str(self.t.home), PYTHONUTF8="1"),
                                    cwd=self.t.work, check=True, capture_output=True)
            return json.loads(result.stdout)
        self.assertTrue(cli("status")["enabled_for_directory"])
        self.assertFalse(cli("status")["exists"])
        self.t.start()
        self.assertEqual(cli("list"), ["青岫样册"])
        self.assertEqual(cli("show", "青岫样册")["facts"]["核对编号"], "QA-7N2K-583")
        self.assertEqual(cli("forget", "青岫样册"), {"forgotten":"青岫样册"})
        self.assertEqual(cli("list"), [])

    def test_plugin_and_marketplace_reference_existing_files(self):
        plugin = SCRIPTS.parent
        marketplace = plugin.parents[1] / ".agents/plugins/marketplace.json"
        catalog = json.loads(marketplace.read_text(encoding="utf8"))
        entry = catalog["plugins"][0]
        self.assertEqual((marketplace.parents[2] / entry["source"]["path"]).resolve(), plugin)
        manifest = json.loads((plugin/".codex-plugin/plugin.json").read_text(encoding="utf8"))
        self.assertEqual(entry["name"], manifest["name"])
        config = json.loads((plugin / manifest["hooks"]).read_text(encoding="utf8"))["hooks"]
        self.assertEqual(set(config), {"SessionStart", "UserPromptSubmit", "PostCompact"})
        self.assertEqual(config["SessionStart"][0]["matcher"], "compact")
        for event in config.values():
            handler = event[0]["hooks"][0]
            self.assertLessEqual(handler["timeout"], 5)
            for key in ("command", "commandWindows"):
                self.assertIn("PLUGIN_ROOT", handler[key])
                self.assertNotIn("%PLUGIN_ROOT%", handler[key])
                self.assertIn("-I -B", handler[key])

    def test_native_command_expands_environment_from_python(self):
        plugin = SCRIPTS.parent
        handler = json.loads((plugin/"hooks/hooks.json").read_text(encoding="utf8"))["hooks"]["UserPromptSubmit"][0]["hooks"][0]
        # Pick the host Python for tests regardless of py launcher availability.
        code = handler["commandWindows"].split(' -c "',1)[1].removesuffix('"')
        env = dict(os.environ, PLUGIN_ROOT=str(plugin), PLUGIN_DATA=str(self.t.home))
        for sid, prompt in (("first", "项目：配图。配色：草绿。"), ("second", "继续配图")):
            event = dict(session_id=sid, cwd=str(self.t.work), hook_event_name="UserPromptSubmit", prompt=prompt)
            result = subprocess.run([sys.executable, "-I", "-B", "-c", code], cwd=self.t.work,
                                    env=env, capture_output=True, input=json.dumps(event).encode(), check=True)
        self.assertIn("草绿", str(json.loads(result.stdout)))

    def test_unnamed_decision_in_single_workspace(self):
        self.assertFalse(self.call("这次确定采用 SQLite，下一步先核对数据。"))
        self.assertIn("SQLite", self.call("接着做上次那个", "new"))

    def test_manual_compact_with_new_binding(self):
        self.t.start()
        self.call("项目：雨林。配色：深绿。", "other")
        self.t.compact("manual")
        note = self.call("继续雨林")
        self.assertIn("深绿", note)
        self.assertNotIn("QA-7", note)

    def test_auto_compaction_tracks_newest_revision(self):
        self.t.start()
        self.call("继续青岫样册。核对编号改为 XT-78。", "second")
        block = self.t.compact()
        self.assertIn("XT-78", block)
        self.assertNotIn("QA-7", block)

    def test_no_overwrite_after_delayed_forget(self):
        self.t.start()
        self.call("忘记项目：青岫样册", turn_id="clear")
        self.call("项目：青岫样册。配色：深蓝。", turn_id="new")
        self.call("忘记项目：青岫样册", turn_id="clear")
        self.assertIn("深蓝", self.call("继续青岫样册", "other"))

    def test_unknown_schema_is_not_modified(self):
        self.t.db.parent.mkdir(parents=True)
        conn = sqlite3.connect(self.t.db)
        conn.execute("create table someone_else (value text)")
        conn.commit()
        conn.close()
        before = self.t.db.read_bytes()
        with self.assertRaises(ValueError):
            self.t.start()
        self.assertEqual(self.t.db.read_bytes(), before)

    def test_expired_binding_not_recovered_by_auto_compaction(self):
        self.t.start()
        with patch.object(core.time, "time", return_value=core.time.time() + core.SESSION_TTL + 1):
            self.assertFalse(self.t.compact())

    def test_concurrent_initialization(self):
        with ThreadPoolExecutor(max_workers=5) as workers:
            list(workers.map(lambda i: self.call(f"项目：图册{i}。色号：#112233。", str(i)), range(5)))
        self.assertEqual(len(self.t.records()), 5)

    def test_bounded_sessions(self):
        self.t.start()
        for i in range(132):
            self.call("继续青岫样册", f"new-{i}")
        with core.transaction(self.t.db, False) as db:
            self.assertLessEqual(db.execute("select count(*) from sessions").fetchone()[0], 128)

    def test_configuration_pause_is_reversible(self):
        self.t.start()
        path = self.t.home / "config.json"
        path.write_text('{"paused":true}', encoding="utf8")
        self.assertEqual(self.call("继续青岫样册。核对编号改为 AX-995。", "a"), "")
        path.write_text('{}', encoding="utf8")
        self.assertIn("QA-7N2K", self.call("继续青岫样册", "b"))

    def test_no_recall_for_non_user_events(self):
        self.t.start()
        for kind in ("Stop", "PostToolUse", "PreToolUse", "AgentMessage", "SessionEnd"):
            self.assertFalse(self.call("继续青岫样册。核对编号改为 AB-78。", kind=kind))
        self.assertNotIn("AB-78", str(self.t.records()))

    def test_selection_does_not_recall_unasked_fields(self):
        self.t.start()
        msg = self.call("继续青岫样册，底稿和核对编号是什么？", "next")
        self.assertIn("蓝本", msg)
        self.assertIn("QA-7", msg)
        self.assertNotIn("色号", msg)
        self.assertNotIn("核对第七页", msg)
