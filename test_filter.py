import contextlib
import io
import runpy
import subprocess
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch


class FilterTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        module = runpy.run_path(str(Path(__file__).with_name("pwr")))
        cls.filter = staticmethod(module["do_filter"])

    def filter_entries(self, entries, select):
        data = {"sources": {"example": {"seen": [], "entries": entries}}}
        written = io.StringIO()
        saved = []

        filter_file = MagicMock()
        data_dir = MagicMock()
        data_dir.__truediv__.return_value = filter_file
        filter_file.open.side_effect = lambda mode: (
            contextlib.nullcontext(written) if mode == "w" else io.StringIO(edited)
        )

        def fake_editor(*args):
            nonlocal edited
            lines = written.getvalue().splitlines(keepends=True)
            edited = "".join(
                "r " + line[2:] if line.startswith("d ") and select(line[2:])
                else line
                for line in lines
            )
            return subprocess.CompletedProcess(args, 0)

        edited = ""
        with patch.dict(
            self.filter.__globals__,
            {
                "data_dir": data_dir,
                "load_data": lambda: data,
                "save_data": saved.append,
                "speedbump": lambda *args: None,
            },
        ), patch("subprocess.run", side_effect=fake_editor):
            self.filter()
        self.assertEqual(len(saved), 1)
        return saved[0]["sources"]["example"]["entries"]

    def test_blank_title_does_not_shift_visible_selection(self):
        for title in ("", "   ", "\t\n"):
            with self.subTest(title=title):
                entries = [
                    ["https://example.com/untitled", title],
                    ["https://example.com/desired", "Article I selected"],
                ]
                selected = self.filter_entries(
                    entries, lambda title: title.startswith("Article I selected")
                )
                self.assertEqual(selected, [entries[1]])

    def test_untitled_entry_can_be_selected(self):
        entries = [
            ["https://example.com/untitled", "  "],
            ["https://example.com/desired", "Article I did not select"],
        ]
        selected = self.filter_entries(
            entries, lambda title: title.startswith("(untitled)")
        )
        self.assertEqual(selected, [entries[0]])

    def test_wrapped_title_preserves_following_index(self):
        entries = [
            ["https://example.com/long", "A long title " * 30],
            ["https://example.com/desired", "Article I selected"],
        ]
        selected = self.filter_entries(
            entries, lambda title: title.startswith("Article I selected")
        )
        self.assertEqual(selected, [entries[1]])


if __name__ == "__main__":
    unittest.main()
