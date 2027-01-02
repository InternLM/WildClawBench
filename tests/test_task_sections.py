import tempfile
import unittest
from pathlib import Path

from src.utils.task_parser import parse_task_md


class TaskSectionTest(unittest.TestCase):
    def read(self, prompt, checks):
        with tempfile.TemporaryDirectory() as tmp:
            task = Path(tmp) / "task.md"
            task.write_text(
                f"---\nid: example\n---\n## Prompt\n{prompt}\n"
                f"## Automated Checks\n```python\n{checks}\n```\n"
                "## Workspace Path\nworkspace\n## Env\nexample",
                encoding="utf-8",
            )
            return parse_task_md(task)

    def test_markdown_example_is_part_of_the_prompt(self):
        for marker in ("```", "~~~"):
            with self.subTest(marker=marker):
                prompt = f"Use this outline:\n{marker}markdown\n## Summary\n## Results\n{marker}\nKeep both."
                task = self.read(prompt, "pass")
                self.assertEqual(task["prompt"], prompt)
                self.assertEqual(task["env"], "example")

    def test_shorter_marker_does_not_close_outer_fence(self):
        prompt = "````markdown\n```\n## Example\n```\n````"
        self.assertEqual(self.read(prompt, "pass")["prompt"], prompt)

    def test_comment_in_automated_checks_is_not_a_section(self):
        checks = "## Check the result\nassert result == 1"
        self.assertEqual(self.read("hello", checks)["automated_checks"], checks)
