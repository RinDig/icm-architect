import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import index


class IndexPathTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name) / "workspace"
        self.root.mkdir()

        self.folder = self.root / "notes"
        self.folder.mkdir()

        self.script = self.root / "_tools"
        self.script.mkdir()
        (self.script / "index.py").write_text("", encoding="utf-8")

    def tearDown(self):
        self.temp.cleanup()

    def test_folder_traversal_outside_workspace_is_rejected(self):
        outside = Path(self.temp.name) / "outside"
        outside.mkdir()

        with patch.object(index, "__file__", str(self.script / "index.py")):
            with patch("sys.argv", ["index.py", "../outside"]):
                index.main()

        self.assertFalse((outside / "_index.md").exists())

    def test_folder_symlink_outside_workspace_is_rejected(self):
        outside = Path(self.temp.name) / "outside"
        outside.mkdir()

        link = self.root / "external"
        try:
            link.symlink_to(outside, target_is_directory=True)
        except (OSError, NotImplementedError):
            self.skipTest("Symlinks are not supported")

        with patch.object(index, "__file__", str(self.script / "index.py")):
            with patch("sys.argv", ["index.py", "external"]):
                index.main()

        self.assertFalse((outside / "_index.md").exists())

    def test_output_symlink_is_not_followed(self):
        outside = Path(self.temp.name) / "outside.md"
        outside.write_text("Do not overwrite\n", encoding="utf-8")

        output = self.folder / "_index.md"
        try:
            output.symlink_to(outside)
        except (OSError, NotImplementedError):
            self.skipTest("Symlinks are not supported")

        with patch.object(index, "__file__", str(self.script / "index.py")):
            with patch("sys.argv", ["index.py", "notes"]):
                index.main()

        self.assertEqual(outside.read_text(encoding="utf-8"), "Do not overwrite\n")    


if __name__ == "__main__":
    unittest.main()