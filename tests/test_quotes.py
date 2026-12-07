"""Regression tests for quote matching. Run: python -m unittest discover -s tests -v."""
import importlib.util
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "quotes.py"
spec = importlib.util.spec_from_file_location("quotes", SCRIPT)
quotes = importlib.util.module_from_spec(spec)
spec.loader.exec_module(quotes)


class QuoteMatchingTests(unittest.TestCase):
    def check(self, quote, source, kind="plain", position=None):
        text = quotes.norm(source)
        data = {"plain": text, "paged": {1: text}, "timed": [(0, text)]}[kind]
        return quotes.check_quote(quote, "source", position, {"source": (kind, data)})[0]

    def test_correct_chinese_matches(self):
        self.assertIsNone(self.check("人工智能可以辅助视频制作", "人工智能可以辅助视频制作。"))

    def test_unrelated_chinese_is_rejected(self):
        self.assertIsNotNone(self.check("完全不相关的错误引文", "人工智能可以辅助视频制作"))

    def test_changed_chinese_next_to_same_english_is_rejected(self):
        self.assertIsNotNone(self.check("AI 完全不相关", "AI 辅助视频制作"))

    def test_mixed_chinese_and_english_matches(self):
        self.assertIsNone(self.check("AI 辅助视频制作，Version 2", "AI 辅助视频制作，Version 2。"))

    def test_english_normalization_is_preserved(self):
        self.assertIsNone(self.check("We DON'T need, more tools!", "We don’t need more tools."))
        self.assertIsNotNone(self.check("We need more tools", "We don't need more tools"))

    def test_other_unicode_letters_are_preserved(self):
        for text in ("café déjà vu", "Привет мир", "مرحبا بالعالم", "हिन्दी भाषा"):
            with self.subTest(text=text):
                self.assertIsNone(self.check(text, text))
                self.assertIsNotNone(self.check(text, "unrelated source"))

    def test_combining_marks_are_not_erased(self):
        self.assertIsNotNone(self.check("कि", "की"))
        self.assertIsNotNone(self.check("café", "cafè"))

    def test_width_and_canonical_equivalence_are_not_added(self):
        self.assertIsNone(self.check("ＡＩ１２", "ＡＩ１２"))
        self.assertIsNotNone(self.check("ＡＩ１２", "AI12"))
        self.assertIsNone(self.check("cafe\u0301", "cafe\u0301"))
        self.assertIsNotNone(self.check("cafe\u0301", "café"))

    def test_single_characters_and_numbers_remain_literal(self):
        self.assertIsNone(self.check("中", "中文"))
        self.assertIsNotNone(self.check("错", "中文"))
        self.assertIsNone(self.check("123", "123"))
        self.assertIsNotNone(self.check("124", "123"))

    def test_empty_normalized_quotes_are_rejected_for_each_source_kind(self):
        for kind, position in (("plain", None), ("paged", "page 1"), ("timed", "00:00")):
            for text in ("", " ", "!!!", "...", "……", "🙂"):
                with self.subTest(kind=kind, text=text):
                    self.assertIsNotNone(self.check(text, "source", kind, position))

    def test_chinese_is_checked_in_paged_and_timed_sources(self):
        for kind, position in (("paged", "page 1"), ("timed", "00:00")):
            with self.subTest(kind=kind):
                self.assertIsNone(self.check("人工智能辅助制作", "人工智能辅助制作", kind, position))
                self.assertIsNotNone(self.check("完全错误的引文", "人工智能辅助制作", kind, position))

    def test_empty_source_does_not_match_nonempty_quote(self):
        self.assertIsNotNone(self.check("人工智能", "!!!"))

    def test_english_cuts_and_position_checks_are_preserved(self):
        self.assertIsNone(self.check("alpha beta ... gamma delta", "alpha beta and gamma delta"))
        self.assertIsNotNone(self.check("alpha ... gamma delta", "alpha and gamma delta"))
        self.assertIsNotNone(self.check("alpha beta", "alpha beta", "paged", "page 2"))
        self.assertIsNotNone(self.check("alpha beta", "alpha beta", "timed", None))
        self.assertIsNotNone(self.check("gamma delta ... alpha beta", "alpha beta and gamma delta"))

    def test_wrong_timestamp_is_rejected(self):
        sources = {"source": ("timed", [(0, quotes.norm("目标引文")),
                                        (60, quotes.norm("第一段")),
                                        (120, quotes.norm("第二段")),
                                        (180, quotes.norm("另一段"))])}
        self.assertIsNotNone(quotes.check_quote("目标引文", "source", "03:00", sources)[0])

    def test_cut_length_policy_remains_unchanged(self):
        self.assertIsNotNone(self.check("完整中文片段……另一个片段", "完整中文片段和另一个片段"))


class QuoteCliTests(unittest.TestCase):
    def run_checker(self, source, quote, position=""):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            raw = root / "sources" / "raw"
            raw.mkdir(parents=True)
            (raw / "source.txt").write_text(source, encoding="utf-8")
            (root / "note.md").write_text(f'# Note\n\n“{quote}” (source{position})\n', encoding="utf-8")
            return subprocess.run([sys.executable, "-I", str(SCRIPT), str(root)],
                                  capture_output=True, text=True, encoding="utf-8")

    def test_chinese_cli_passes_valid_and_rejects_invalid_quotes(self):
        for source, position in (("人工智能可以辅助视频制作", ""),
                                 ("Page 1\n人工智能可以辅助视频制作", " page 1"),
                                 ("[00:00] 人工智能可以辅助视频制作", " 00:00")):
            for quote, expected in (("人工智能可以辅助视频制作", 0), ("完全不相关的错误引文", 1), ("!!!", 1)):
                with self.subTest(source=source, quote=quote):
                    result = self.run_checker(source, quote, position)
                    self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
                    self.assertIn("1 quotes checked", result.stdout)

    def test_english_negation_cut_is_still_rejected(self):
        result = self.run_checker("we should not remove this rule", "we should ... remove this rule")
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("a cut drops a negation", result.stdout)


if __name__ == "__main__":
    unittest.main()
