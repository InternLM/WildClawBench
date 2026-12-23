"""Offline transcript tests; no model, credentials, or containers required."""
import json
import tempfile
import unittest
from pathlib import Path

from src.agents.codex.runner import CodexAgent
from src.agents.hermesagent.compat_transcript import _load_messages
from src.utils.grading import extract_usage_from_jsonl
from src.utils.transcript_loader import load_transcript


class JsonlBoundaryTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "chat.jsonl"
        self.text = "one\u2028two\u2029three\u0085four"

    def write_rows(self, rows):
        data = "\r\n".join(json.dumps(row, ensure_ascii=False) for row in rows)
        self.path.write_bytes((data + "\r\n").encode("utf-8"))

    def test_grader_preserves_message_content(self):
        rows = [{"text": "first"}, {"text": self.text}, {"text": "last"}]
        self.write_rows(rows)
        self.assertEqual(load_transcript(str(self.path)), rows)

    def test_usage_includes_the_whole_assistant_message(self):
        msg = {"role": "assistant", "content": self.text, "usage": {"output": 7}}
        self.write_rows([{"type": "message", "message": msg}])
        self.assertEqual(extract_usage_from_jsonl(self.path)["output_tokens"], 7)

    def test_codex_conversion_and_usage(self):
        agent = CodexAgent.__new__(CodexAgent)
        payload = {"type": "message", "role": "assistant", "content": self.text}
        self.write_rows([{"payload": payload, "usage": {"output_tokens": 7}}])
        dest = self.path.with_name("converted.jsonl")
        self.assertEqual(agent._translate_codex_to_openclaw(self.path, dest), 1)
        self.assertIn(self.text, dest.read_text(encoding="utf-8"))
        self.assertEqual(agent._extract_usage_from_jsonl(self.path)["output_tokens"], 7)

    def test_hermes_fallback_reads_last_physical_record(self):
        messages = [{"role": "assistant", "content": self.text}]
        self.write_rows([{"conversations": []}, {"conversations": messages}])
        self.assertEqual(_load_messages(str(self.path.parent), str(self.path)), messages)
