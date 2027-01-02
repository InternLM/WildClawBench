import json
import tempfile
import unittest
from pathlib import Path

from src.agents.codex import CodexAgent
from src.utils.transcript_loader import load_transcript


class CodexTranscriptTests(unittest.TestCase):
    def test_custom_calls_keep_freeform_input_and_out_of_order_results(self):
        patch = "*** Begin Patch\n*** Add File: note.md\n+hello\n*** End Patch"
        raw = '  {"label": "draft"}  '
        items = [
            {"type": "custom_tool_call", "call_id": "a", "name": "apply_patch", "input": patch},
            {"type": "custom_tool_call", "call_id": "b", "name": "echo", "input": raw},
            {"type": "custom_tool_call_output", "call_id": "b", "output": []},
            {"type": "custom_tool_call_output", "call_id": "a", "output": "Done"},
        ]
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "rollout.jsonl"
            dest = Path(tmp) / "chat.jsonl"
            src.write_text(
                "".join(json.dumps({"type": "response_item", "payload": item}) + "\n" for item in items),
                encoding="utf-8",
            )
            self.assertEqual(CodexAgent()._translate_codex_to_openclaw(src, dest), 4)
            messages = [row["message"] for row in load_transcript(str(dest))]

        self.assertEqual([m["role"] for m in messages], ["assistant", "assistant", "user", "user"])
        self.assertEqual(
            [m["content"][0] for m in messages],
            [
                {"type": "tool_use", "id": "a", "name": "apply_patch", "input": {"_raw": patch}},
                {"type": "tool_use", "id": "b", "name": "echo", "input": {"_raw": raw}},
                {"type": "tool_result", "tool_use_id": "b", "content": "[]"},
                {"type": "tool_result", "tool_use_id": "a", "content": "Done"},
            ],
        )
