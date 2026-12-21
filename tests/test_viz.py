import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from unittest import mock
from scripts import viz


class GraphLoadingTests(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def write_graph(self, content):
        path = self.root / "graph.jsonl"
        path.write_text(content, encoding="utf-8")
        return path

    def test_missing_graph_reports_clear_error(self):
        missing = self.root / "missing.jsonl"

        with self.assertRaises((FileNotFoundError, ValueError)):
            viz.load(missing)

    def test_malformed_json_reports_clear_error(self):
        graph = self.write_graph("{invalid json}\n")

        with self.assertRaises(ValueError):
            viz.load(graph)

    def test_non_object_record_is_rejected(self):
        graph = self.write_graph('"not an object"\n')

        with self.assertRaises(ValueError):
            viz.load(graph)

    def test_empty_graph_is_handled(self):
        graph = self.write_graph("")

        result = viz.load(graph)

        self.assertEqual(result, (None, [], []))

    def test_node_record_must_have_required_fields(self):
        graph = self.write_graph(
            '{"root": "."}\n'
            '{"node": "notes/example.md"}\n'
        )

        with self.assertRaises(ValueError):
            viz.load(graph)

    def test_edge_must_have_two_endpoints(self):
        graph = self.write_graph(
            '{"root": "."}\n'
            '{"edge": ["notes/a.md"]}\n'
        )

        with self.assertRaises(ValueError):
            viz.load(graph)

    def test_edge_endpoints_must_be_strings(self):
        graph = self.write_graph(
            '{"root": "."}\n'
            '{"edge": ["notes/a.md", 123]}\n'
        )

        with self.assertRaises(ValueError):
            viz.load(graph)


    def test_node_path_traversal_is_rejected(self):
        outside = self.root.parent / "outside.md"
        outside.write_text("# Outside", encoding="utf-8")
        self.addCleanup(lambda: outside.unlink(missing_ok=True))

        graph = self.write_graph(
            '{"root": "."}\n'
            '{"node": "../outside.md", "title": "Outside", '
            '"type": "note", "description": "", "tags": ""}\n'
        )

        with patch("sys.argv", ["viz.py", str(graph)]):
            with self.assertRaises(ValueError):
                viz.main()

    def test_catalog_node_path_traversal_is_rejected(self):
        graph = self.write_graph(
            '{"root": "."}\n'
            '{"node": "../AGENTS.md", "title": "Outside", '
            '"type": "note", "description": "", "tags": []}\n'
        )

        with patch("sys.argv", ["viz.py", str(graph)]):
            with self.assertRaisesRegex(ValueError, "escapes graph root"):
                viz.main()            

    def test_node_symlink_escape_is_rejected(self):
        outside = self.root.parent / "outside.md"
        outside.write_text("# Outside", encoding="utf-8")
        self.addCleanup(lambda: outside.unlink(missing_ok=True))

        link = self.root / "escape.md"
        try:
            link.symlink_to(outside)
        except (OSError, NotImplementedError):
            self.skipTest("Symlinks are not supported")

        graph = self.write_graph(
            '{"root": "."}\n'
            '{"node": "escape.md", "title": "Escape", '
            '"type": "note", "description": "", "tags": ""}\n'
        )

        with patch("sys.argv", ["viz.py", str(graph)]):
            with self.assertRaises(ValueError):
                viz.main()

    def test_markdown_link_outside_workspace_is_not_rewritten(self):
        notes = self.root / "notes"
        notes.mkdir()

        outside = self.root.parent / "outside.md"
        outside.write_text("# Outside", encoding="utf-8")
        self.addCleanup(lambda: outside.unlink(missing_ok=True))

        (notes / "inside.md").write_text(
            "# Inside\n\n[Outside](../../outside.md)\n",
            encoding="utf-8",
        )

        graph = self.write_graph(
            '{"root": "."}\n'
            '{"node": "notes/inside.md", "title": "Inside", '
            '"type": "note", "description": "", "tags": ""}\n'
        )

        with patch("sys.argv", ["viz.py", str(graph)]):
            viz.main()

        html = (self.root / "viz.html").read_text(encoding="utf-8")
        self.assertIn("../../outside.md", html)
        self.assertNotIn("# Outside", html)

    def test_edge_path_traversal_is_rejected(self):
        graph = self.write_graph(
            '{"root": "."}\n'
            '{"node": "notes/a.md", "title": "A", '
            '"type": "note", "description": "", "tags": ""}\n'
            '{"edge": ["notes/a.md", "../outside.md"]}\n'
        )

        (self.root / "notes").mkdir()
        (self.root / "notes" / "a.md").write_text("# A", encoding="utf-8")

        with patch("sys.argv", ["viz.py", str(graph)]):
            with self.assertRaises(ValueError):
                viz.main()


    def test_list_valued_tags_are_supported(self):
        notes = self.root / "notes"
        notes.mkdir()
        (notes / "example.md").write_text("# Example", encoding="utf-8")

        graph = self.write_graph(
            '{"root": "."}\n'
            '{"node": "notes/example.md", "title": "Example", '
            '"type": "note", "description": "", "tags": ["python", "testing"]}\n'
        )

        with patch("sys.argv", ["viz.py", str(graph)]):
            viz.main()

        html = (self.root / "viz.html").read_text(encoding="utf-8")
        self.assertIn('"python"', html)
        self.assertIn('"testing"', html)

    def test_script_data_escapes_closing_script_tags(self):
        payload = "</SCRIPT><script>alert(1)</script>"

        (self.root / "AGENTS.md").write_text(
            f"# {payload}\n",
            encoding="utf-8",
        )

        notes = self.root / "notes"
        notes.mkdir()
        (notes / "example.md").write_text(
            f"# Example\n\n{payload}\n",
            encoding="utf-8",
        )

        graph = self.write_graph(
            '{"root": "."}\n'
            '{"node": "notes/example.md", "title": "Example", '
            '"type": "note", "description": "", "tags": []}\n'
        )

        with patch("sys.argv", ["viz.py", str(graph)]):
            viz.main()

        html = (self.root / "viz.html").read_text(encoding="utf-8")

        self.assertNotIn("</SCRIPT>", html)
        self.assertIn(r"\u003c/SCRIPT\u003e", html)

    def test_output_cannot_overwrite_input_graph(self):
        graph = self.write_graph('{"root": "."}\n')

        with patch("sys.argv", ["viz.py", str(graph), "-o", str(graph)]):
            with self.assertRaises(ValueError):
                viz.main()


    def test_missing_output_directory_is_rejected(self):
        graph = self.write_graph('{"root": "."}\n')
        output = self.root / "missing" / "viz.html"

        with patch("sys.argv", ["viz.py", str(graph), "-o", str(output)]):
            with self.assertRaises(ValueError):
                viz.main()


    def test_symlink_output_is_rejected(self):
        graph = self.write_graph('{"root": "."}\n')
        target = self.root / "target.html"
        target.write_text("do not overwrite", encoding="utf-8")
        output = self.root / "viz.html"

        try:
            output.symlink_to(target)
        except (OSError, NotImplementedError):
            self.skipTest("Symlinks are not supported")

        with patch("sys.argv", ["viz.py", str(graph), "-o", str(output)]):
            with self.assertRaises(ValueError):
                viz.main()


    def test_missing_output_argument_is_rejected(self):
        graph = self.write_graph('{"root": "."}\n')

        with patch("sys.argv", ["viz.py", str(graph), "-o"]):
            with self.assertRaises(ValueError):
                viz.main()

    def test_main_rejects_graph_without_root(self):
        graph = self.write_graph(
            '{"node": "notes/a.md", "title": "A", '
            '"type": "note", "description": "", "tags": ""}\n'
        )

        with patch("sys.argv", ["viz.py", str(graph)]):
            with self.assertRaises(ValueError):
                viz.main()

    def test_node_without_md_extension_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            graph = Path(tmp) / "graph.jsonl"
            graph.write_text(
                '{"root": "."}\n'
                '{"node": "notes.txt", "title": "Notes", '
                '"type": "note", "description": "Test", "tags": []}\n',
                encoding="utf-8",
            )

            with self.assertRaisesRegex(ValueError, "Markdown file"):
                viz.load(graph)

    def test_duplicate_nodes_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            graph = Path(tmp) / "graph.jsonl"
            node = (
                '{"node": "notes.md", "title": "Notes", '
                '"type": "note", "description": "Test", "tags": []}\n'
            )
            graph.write_text(
                '{"root": "."}\n' + node + node,
                encoding="utf-8",
            )

            with self.assertRaisesRegex(ValueError, "Duplicate node"):
                viz.load(graph)

    def test_duplicate_roots_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            graph = Path(tmp) / "graph.jsonl"
            graph.write_text(
                '{"root": "."}\n{"root": "."}\n',
                encoding="utf-8",
            )

            with self.assertRaisesRegex(ValueError, "Duplicate root"):
                viz.load(graph)            

    def test_missing_node_file_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            graph = root / "graph.jsonl"
            graph.write_text(
                '{"root": "."}\n'
                '{"node": "missing.md", "title": "Missing", '
                '"type": "note", "description": "Test", "tags": []}\n',
                encoding="utf-8",
            )

            with self.assertRaisesRegex(ValueError, "does not exist"):
                with unittest.mock.patch("sys.argv", ["viz.py", str(graph)]):
                    viz.main()

    def test_node_directory_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "notes.md").mkdir()
            graph = root / "graph.jsonl"
            graph.write_text(
                '{"root": "."}\n'
                '{"node": "notes.md", "title": "Notes", '
                '"type": "note", "description": "Test", "tags": []}\n',
                encoding="utf-8",
            )

            with self.assertRaisesRegex(ValueError, "does not exist"):
                with unittest.mock.patch("sys.argv", ["viz.py", str(graph)]):
                    viz.main()

    def test_missing_graph_file_reports_clear_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            graph = Path(tmp) / "missing.jsonl"

            with self.assertRaisesRegex(ValueError, "Cannot read graph file"):
                viz.load(graph)

    def test_invalid_utf8_graph_reports_clear_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            graph = Path(tmp) / "invalid.jsonl"
            graph.write_bytes(b'{"root": ". "}\n\xff')

            with self.assertRaisesRegex(ValueError, "Cannot read graph file"):
                viz.load(graph)       

    def test_output_write_failure_reports_clear_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            node = root / "notes.md"
            node.write_text("# Notes\n", encoding="utf-8")

            graph = root / "graph.jsonl"
            graph.write_text(
                '{"root": "."}\n'
                '{"node": "notes.md", "title": "Notes", '
                '"type": "note", "description": "Test", "tags": []}\n',
                encoding="utf-8",
            )

            output = root / "viewer.html"

            with mock.patch.object(Path, "write_text", side_effect=OSError("disk full")):
                with mock.patch("sys.argv", ["viz.py", str(graph), "-o", str(output)]):
                    with self.assertRaisesRegex(ValueError, "Cannot write viewer output"):
                        viz.main()        

    def test_metadata_symlink_escape_is_rejected(self):
        with tempfile.TemporaryDirectory() as outside_dir:
            outside = Path(outside_dir) / "AGENTS.md"
            outside.write_text("# External workspace\n", encoding="utf-8")

            metadata = self.root / "AGENTS.md"
            try:
                metadata.symlink_to(outside)
            except (OSError, NotImplementedError):
                self.skipTest("Symlinks are not supported")

            notes = self.root / "notes"
            notes.mkdir()
            (notes / "example.md").write_text("# Example\n", encoding="utf-8")

            graph = self.write_graph(
                '{"root": "."}\n'
                '{"node": "notes/example.md", "title": "Example", '
                '"type": "note", "description": "", "tags": []}\n'
            )

            with patch("sys.argv", ["viz.py", str(graph)]):
                with self.assertRaisesRegex(ValueError, "Metadata path escapes workspace"):
                    viz.main()                                 

class ViewerSecurityTests(unittest.TestCase):

    def test_dompurify_loads_before_marked(self):
        dompurify = viz.SHELL.index("dompurify@3.5.1")
        marked = viz.SHELL.index("marked@12.0.0")

        self.assertLess(dompurify, marked)

    def test_markdown_is_sanitized_before_insertion(self):
        self.assertRegex(
            viz.SHELL,
            r"bodyEl\.innerHTML\s*=\s*DOMPurify\.sanitize\(html\)",
        )

    def test_markdown_rendering_uses_sanitized_html(self):
        self.assertIn(
            "bodyEl.innerHTML = DOMPurify.sanitize(html);",
            viz.SHELL,
        )

    def test_internal_links_do_not_use_javascript_url(self):
        self.assertNotIn(
            'setAttribute("href", "javascript:void(0)")',
            viz.SHELL,
        )

    def test_unsafe_url_schemes_are_blocked(self):
        self.assertIn('["http", "https", "mailto"]', viz.SHELL)
        self.assertIn("a.removeAttribute", viz.SHELL)

    def test_external_links_use_safe_rel_attributes(self):
        self.assertIn(
            'setAttribute("rel", "noopener noreferrer")',
            viz.SHELL,
        )    

    def test_resource_link_uses_safe_url_validation(self):
        self.assertIn(
            "data.resource && isSafeLinkHref(data.resource)",
            viz.SHELL,
        )

    def test_resource_link_uses_text_content_for_fallback(self):
        self.assertIn(
            'resourceEl.textContent = data.resource ? "Unavailable" : "—";',
            viz.SHELL,
        )

    def test_resource_link_uses_safe_rel_attributes(self):
        self.assertIn(
            'a.rel = "noopener noreferrer";',
            viz.SHELL,
        )    

if __name__ == "__main__":
    unittest.main()