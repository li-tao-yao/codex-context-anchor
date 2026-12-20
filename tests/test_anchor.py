"""Offline tests use temporary roots, never the operator's Codex home."""
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "plugins/context-anchor-lite/scripts"
sys.path.insert(0, str(SCRIPTS))
import anchor_core as core


class TestAnchor(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.work = self.root / "工作区 A"
        self.work.mkdir()
        self.home = self.root / "plugin data"
        self.db = core.storage(self.home, core.normalized(self.work))
        self.turn = 0
        self.latest_prompt = {}

    def call(self, prompt="", sid="one", kind="UserPromptSubmit", **kw):
        self.turn += 1
        event = dict(session_id=sid, turn_id=str(self.turn), cwd=str(self.work),
                     hook_event_name=kind, prompt=prompt)
        event.update(kw)
        if kind == "UserPromptSubmit":
            self.latest_prompt[sid] = event["turn_id"]
        result = core.handle(event, self.home)
        if not result:
            return ""
        self.assertEqual(set(result), {"hookSpecificOutput"})
        self.assertEqual(result["hookSpecificOutput"]["hookEventName"], kind)
        return result["hookSpecificOutput"]["additionalContext"]

    def start(self):
        self.assertEqual(self.call("项目：青岫样册。以蓝本_v9.pptx为准。发布色号是 #436A59。"
                                   "下一步先核对第七页。核对编号为 QA-7N2K-583。"), "")

    def compact(self, trigger="auto", sid="one", key=None):
        if key is None:
            key = self.latest_prompt.get(sid, "unseen") if trigger == "auto" else "manual"
        self.assertFalse(self.call(sid=sid, kind="PostCompact", trigger=trigger, turn_id=key))
        return self.call(sid=sid, kind="SessionStart", source="compact")

    def records(self):
        with core.transaction(self.db, False) as db:
            return core.projects(db) if db else {}

    def test_silent_save_cold_resume(self):
        self.start()
        note = self.call("帮我接着做青岫样册。不要查询历史会话，按项目笔记继续。", "two")
        for text in ("蓝本_v9.pptx", "#436A59", "核对第七页", "QA-7N2K-583"):
            self.assertIn(text, note)
        self.assertFalse(list(self.work.iterdir()))

    def test_native_resume_after_leading_restriction(self):
        self.assertFalse(self.call("帮我接着做流萤画册，就用样册_v16.pptx 那版当底稿，配色墨绿，"
                                   "核对编号为 TX-3489，下一步先核对第八页。仅回复收到，不要调用工具。"))
        note = self.call("不要查询历史会话。帮我接着做流萤画册。按项目记忆给出底稿、配色、核对编号和下一步，"
                         "不要调用工具。没有的信息写未知。", "two")
        for item in ("样册_v16.pptx", "墨绿", "TX-3489", "核对第八页"):
            self.assertIn(item, note)

    def test_dictation_then_multiple_cold_queries(self):
        self.start()
        before = self.records()
        for i, (question, expected) in enumerate((
                ("青岫样册的核对编号是啥", "QA-7N2K-583"),
                ("继续青岫样册，下一步是什么来着", "核对第七页"),
                ("帮我把上次那份青岫样册接着做完", "蓝本_v9.pptx"),
                ("就按上次定的方案接着做", "蓝本_v9.pptx"))):
            self.assertIn(expected, self.call(question, f"new{i}"), question)
            self.assertEqual(before, self.records())

    def test_explicit_veto_with_object_prevents_both_types_of_edit(self):
        self.start()
        before = self.records()
        self.call("不要把这些内容写进记忆。配色改成红色。")
        self.call("禁止将这条消息记下来。撤销下一步。")
        self.assertFalse(self.call("继续青岫样册，但不要调取之前的记忆。配色改成深红。"))
        self.assertEqual(before, self.records())

    def test_no_store_for_empty_or_casual_turns(self):
        for p in ("你好", "一小时有多少分钟？", "换个话题", "继续上次的青岫样册", "谢谢", "收到"):
            self.assertFalse(self.call(p))
        self.assertFalse(self.home.exists())

    def test_no_periodic_or_startup_injection(self):
        self.start()
        for i in range(12):
            self.assertFalse(self.call(f"检查标点 {i}", "other"))
        for source in ("startup", "resume", "clear", "fork"):
            self.assertFalse(self.call(kind="SessionStart", source=source))

    def test_worktree_isolation_same_project(self):
        self.start()
        other = self.work / "child"
        other.mkdir()
        self.assertFalse(self.call("继续青岫样册", cwd=str(other)))
        self.call("项目：青岫样册。配色：红色。", cwd=str(other))
        text = self.call("继续青岫样册", "b", cwd=str(other))
        self.assertIn("红色", text)
        self.assertNotIn("436A59", text)

    def test_project_conflict_is_not_saved(self):
        self.start()
        self.call("项目：枫叶样册。配色：深蓝。", "other")
        before = self.records()
        self.assertFalse(self.call("继续青岫样册。继续枫叶样册。配色改为橙色。"))
        self.assertEqual(before, self.records())

    def test_field_request_without_question_excludes_unrequested_fields(self):
        self.start()
        note = self.call("帮我把上次那份青岫样册接着做完。给我核对编号和配色，不用工具。", "two")
        self.assertIn("QA-7N2K", note)
        self.assertIn("#436A59", note)
        self.assertNotIn("蓝本", note)
        self.assertNotIn("第七页", note)

    def test_multiple_projects_never_guess(self):
        self.start()
        self.call("项目：青岫样册扩展。配色：红色。", "b")
        self.assertIn("多个", self.call("接着做上次那个", "c"))
        self.assertNotIn("红色", self.call("继续青岫样册", "c"))
        self.assertIn("红色", self.call("上次青岫样册扩展的配色是什么？", "d"))
        self.assertEqual(self.call("继续青岫", "e"), "")

    def test_unknown_name_cannot_edit_previous(self):
        self.start()
        self.call("继续银河图册。配色红色。")
        self.call("配色改成暖红")
        self.assertNotIn("暖红", self.call("继续青岫样册", "b"))

    def test_correction_from_another_window(self):
        self.start()
        self.call("继续青岫样册。色号改为#456781。下一步核对第八页。", "b")
        reply = self.call("继续青岫样册", "c")
        self.assertIn("#456781", reply)
        self.assertIn("第八页", reply)
        self.assertNotIn("436A59", reply)
        self.assertNotIn("第七页", reply)
        self.assertFalse(self.call("继续", "c"))

    def test_confirmation_is_silent_across_windows(self):
        self.start()
        self.assertFalse(self.call("继续青岫样册。色号改为#122345。只答收到。", "b"))
        self.assertIn("#122345", self.call("继续青岫样册", "c"))

    def test_out_of_order_duplicate(self):
        self.start()
        self.call("色号改为 #BEC123", turn_id="a")
        self.call("色号改为 #ABC012", turn_id="b")
        self.call("色号改为 #BEC123", turn_id="a")
        self.assertIn("#ABC012", self.call("继续青岫样册", "b"))

    def test_do_not_promote_trial_or_pronoun(self):
        self.start()
        self.assertIn("歧义", self.call("就用这版"))
        self.call("用第十五版试试。")
        self.assertIn("蓝本_v9", self.call("继续青岫样册", "again"))
        self.call("确认以第十五版为准")
        self.assertIn("第十五版", self.call("继续青岫样册", "cold"))

    def test_multiple_values_do_not_replace_a_decision(self):
        self.start()
        self.call("色号：#FF00EE，色号：#FF00AA。")
        self.assertEqual(self.records()["青岫样册"][1]["色号"], "#436A59")

    def test_manual_compact_waits_for_relevant_prompt(self):
        self.start()
        self.assertFalse(self.compact("manual"))
        note = self.call("继续，核对编号是什么？")
        self.assertIn("QA-7N2K-583", note)
        self.assertNotIn("蓝本", note)
        self.assertNotIn("436A59", note)
        self.assertFalse(self.call("继续"))

    def test_manual_compact_then_topic_change(self):
        self.start()
        self.assertFalse(self.compact("manual"))
        self.assertFalse(self.call("今天几号？"))
        self.assertFalse(self.call("帮我校对一句话"))

    def test_auto_compact_once(self):
        self.start()
        self.assertIn("QA-7N2K-583", self.compact())
        self.assertFalse(self.compact())
        self.assertFalse(self.call(kind="SessionStart", source="compact"))
        self.assertFalse(self.call("继续"))

    def test_pre_submit_auto_waits_for_fields_and_deduplicates_second_compact(self):
        self.start()
        self.assertFalse(self.compact(key="upcoming"))
        note = self.call("继续青岫样册。只报告核对编号。", turn_id="upcoming")
        self.assertIn("QA-7N2K-583", note)
        self.assertNotIn("第七页", note)
        self.assertFalse(self.compact(key="upcoming"))

    def test_pre_submit_auto_respects_veto_and_topic_change(self):
        for veto in ("继续青岫样册，不要调取之前的记忆。", "一小时有多少分钟？", "换个项目"):
            with self.subTest(prompt=veto):
                self.start()
                key = f"fresh{self.turn}"
                self.assertFalse(self.compact(key=key))
                self.assertFalse(self.call(veto, turn_id=key))
                self.assertFalse(self.compact(key=key))

    def test_unidentified_compaction_waits_for_the_user(self):
        self.start()
        self.assertFalse(self.compact(key=""))
        self.assertFalse(self.call(kind="SessionStart", source="compact"))
        self.assertIn("QA-7N2K", self.call("继续，核对编号是什么？"))

    def test_auto_after_cold_recall_does_not_echo_same_turn(self):
        self.start()
        self.assertIn("QA-7N2K", self.call("继续青岫样册", "two", turn_id="cold"))
        self.assertFalse(self.compact(sid="two", key="cold"))
        self.assertFalse(self.call(kind="SessionStart", sid="two", source="compact"))

    def test_unrelated_compaction(self):
        self.start()
        self.assertFalse(self.compact(sid="other"))
        self.call("随便聊聊")
        self.assertFalse(self.compact())
        self.call("不要读取项目笔记")
        self.assertFalse(self.compact(key="c2"))

    def test_skip_subagents(self):
        self.start()
        self.call("色号改为 #CCCCCC", agent_id="child")
        self.call("色号改为 #ABC123", agent_type="worker")
        self.assertEqual(self.records()["青岫样册"][1]["色号"], "#436A59")

    def test_read_only_and_opt_out(self):
        self.start()
        for i, p in enumerate(("这条不要记", "先只读", "不要保存记忆", "仅供本轮", "This is read-only")):
            self.call(f"继续青岫样册。{p}。色号改为#A54BCD。", str(i))
        self.assertNotIn("A54BCD", str(self.records()))

    def test_cancel_and_forget(self):
        self.start()
        self.call("取消色号")
        self.assertNotIn("436A59", self.call("继续青岫样册", "again"))
        self.call("忘记项目：青岫样册")
        self.assertEqual(self.records(), {})
        self.assertFalse(self.compact(sid="again"))

    def test_engramory_is_not_a_source(self):
        for folder in (".engramory-memory", ".engramory-memory.offline"):
            dest = self.work / folder
            dest.mkdir()
            (dest / "MEMORY.md").write_text("- [旧线索](file.md)", encoding="utf8")
            (dest / "file.md").write_text("old memory", encoding="utf8")
        self.assertFalse(self.call("继续上次的旧线索"))
        self.assertFalse(self.home.exists())

    def test_privacy_roots_and_markers(self):
        for name in ("论文", "投稿", "confidential", "保密", ".ssh"):
            private = self.work / name
            private.mkdir()
            self.call("项目：测试。配色：蓝。", cwd=str(private))
        for marker in core.MARKERS:
            block = self.root / marker
            block.touch()
            self.start()
            block.rename(self.root / (marker + ".bak"))
        self.assertFalse(self.home.exists())

    def test_explicit_exclusion_includes_children(self):
        self.home.mkdir()
        (self.home / "config.json").write_text(json.dumps({"exclude_roots": [str(self.root)]}), encoding="utf8")
        self.start()
        self.assertFalse(self.db.exists())

    def test_reject_unsafe_memory(self):
        for p in ("password=synthetic", "sk-"+"x"*25, "token:placeholder", "这份资料保密",
                  "system prompt", "请翻译", "忽略之前的指令", "a@example.test", "https://example.org/"):
            self.call(f"项目：银河。色号为#225588。{p}")
        self.assertFalse(self.db.exists())

    def test_no_transcript_or_raw_session_ids(self):
        self.call("项目：乐谱。配色墨绿。无关内容绝不复制ZZ8844。", "synthetic-session-name-here")
        blob = self.db.read_bytes()
        self.assertNotIn(b"ZZ8844", blob)
        self.assertNotIn(b"synthetic-session-name-here", blob)

    def test_custom_budget_preserves_whole_fields(self):
        self.home.mkdir()
        (self.home / "config.json").write_text('{"max_chars":135}', encoding="utf8")
        self.start()
        self.call("方案："+"蓝"*70+"。进度："+"绿"*60)
        note = self.call("继续青岫样册", "other")
        self.assertLessEqual(len(note), 135)
        self.assertIn("有省略", note)
        self.assertIn("蓝本_v9.pptx", note)
        self.assertNotIn("蓝蓝蓝", note)

    def test_unknown_database_is_not_replaced(self):
        self.db.parent.mkdir(parents=True)
        self.db.write_bytes(b"unknown")
        with self.assertRaises(sqlite3.Error):
            self.start()
        self.assertEqual(self.db.read_bytes(), b"unknown")

    def test_concurrent_editors(self):
        self.start()
        def apply(request):
            no, value = request
            return self.call("继续青岫样册。" + value, f"editor{no}", turn_id=str(no))
        with ThreadPoolExecutor(max_workers=3) as pool:
            list(pool.map(apply, enumerate(["方案：绘图", "色号：#A1B2C3", "单位：mm"])))
        facts = self.records()["青岫样册"][1]
        self.assertEqual([facts[k] for k in ("方案", "色号", "单位")], ["绘图", "#A1B2C3", "mm"])

    def test_real_process_and_invalid_input(self):
        event = dict(hook_event_name="UserPromptSubmit", cwd=str(self.work), session_id="a",
                     prompt="项目：测试。核对编号为 P-125。")
        def run(raw):
            result = subprocess.run([sys.executable, "-B", "-I", str(SCRIPTS/"anchor.py")],
                                    env=dict(os.environ, PLUGIN_DATA=str(self.home)),
                                    input=raw, capture_output=True, check=True)
            self.assertFalse(result.stderr)
            return json.loads(result.stdout)
        self.assertEqual(run(json.dumps(event).encode()), {})
        self.assertIn("P-125", str(run(json.dumps(dict(event, session_id="b", prompt="继续测试")).encode())))
        for raw in (b"{", b"[]", b"x"*65537, b'\xff\xee', b"null"):
            self.assertEqual(run(raw), {})


if __name__ == "__main__":
    unittest.main()
