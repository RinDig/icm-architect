import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "status.py"


class PipelineStatusTest(unittest.TestCase):
    def test_handoff_reads_contracts_and_checks_without_writing(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            first = root / "stages" / "2_research"
            second = root / "stages" / "10_draft"
            (first / "output").mkdir(parents=True)
            (second / "output").mkdir(parents=True)
            (root / "rules.md").write_text("Rules", encoding="utf-8")
            (first / "CONTEXT.md").write_text(
                "## Inputs\n- Reference (every run): `rules.md`\n"
                "- Example (optional): `examples/`\n\n"
                "## Outputs\n- `notes.md` -> `output/`\n", encoding="utf-8")
            (first / "output" / "notes.md").write_text("Notes", encoding="utf-8")
            (first / "output" / "check.md").write_text("pass\nDetails", encoding="utf-8")
            (second / "CONTEXT.md").write_text(
                "## Inputs\n- Working (this run): `../2_research/output/notes.md`\n"
                "- Reference (every run): `missing.md`\n\n"
                "## Outputs\n- `draft.md` -> `output/`\n", encoding="utf-8")
            third = root / "stages" / "11_publish" / "output"
            third.mkdir(parents=True)
            (third / "check.md").write_text("fail: approval required", encoding="utf-8")
            before = {path: path.read_bytes() for path in root.rglob("*") if path.is_file()}

            result = subprocess.run([sys.executable, "-I", str(SCRIPT), str(root)],
                                    check=True, capture_output=True, text=True)
            self.assertEqual(result.stdout.splitlines(), [
                "2_research",
                "  Reference: rules.md [present]",
                "  Example: examples/ [missing]",
                "  Output: output/notes.md [present]",
                "  Check: pass",
                "10_draft",
                "  Working: ../2_research/output/notes.md [present]",
                "  Reference: missing.md [missing]",
                "  Output: output/draft.md [missing]",
                "  Check: unrecorded (see the stage contract for its check)",
                "11_publish",
                "  Contract: missing CONTEXT.md",
                "  Check: fail: approval required",
            ])
            self.assertEqual({path: path.read_bytes() for path in root.rglob("*") if path.is_file()}, before)

    def test_non_pipeline_root_explains_the_error(self):
        with tempfile.TemporaryDirectory() as directory:
            result = subprocess.run([sys.executable, "-I", str(SCRIPT), directory],
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)
            self.assertIn("no stages/ directory", result.stderr)
