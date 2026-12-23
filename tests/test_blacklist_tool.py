import importlib.util
import io
import json
import re
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
SKILL_DIR = ROOT / "skills" / "kea2-blacklisting"
TOOL_PATH = SKILL_DIR / "scripts" / "blacklist_tool.py"
XPATH_XML = ROOT / "tests" / "xpath_test.xml"


def _load_tool_module():
    spec = importlib.util.spec_from_file_location("blacklist_tool", str(TOOL_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec is not None and spec.loader is not None
    spec.loader.exec_module(module)
    return module


blacklist_tool = _load_tool_module()


def _run_cli(argv):
    out = io.StringIO()
    err = io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        rc = blacklist_tool.main(argv)
    return rc, out.getvalue(), err.getvalue()


class TestBlacklistingSkillReferences(unittest.TestCase):
    def test_skill_frontmatter_and_local_links(self):
        entry = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("name: kea2-blacklisting", entry)
        self.assertIn("description:", entry)
        for path in SKILL_DIR.rglob("*.md"):
            for link in re.findall(r"\]\(([^)]+)\)", path.read_text(encoding="utf-8")):
                if link.startswith(("http://", "https://", "#")):
                    continue
                target = (path.parent / link).resolve()
                self.assertIn(SKILL_DIR.resolve(), target.parents)
                self.assertTrue(target.is_file(), f"Missing link target: {target}")


class TestBlacklistTool(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.root = Path(self.tmpdir.name)

    def tearDown(self):
        self.tmpdir.cleanup()

    def test_normalize_activity(self):
        self.assertEqual(
            blacklist_tool.normalize_activity("com.example.app", ".SettingsActivity"),
            "com.example.app.SettingsActivity",
        )
        self.assertEqual(
            blacklist_tool.normalize_activity(
                "com.example.app", "com.other.pkg.PayActivity"
            ),
            "com.other.pkg.PayActivity",
        )
        self.assertEqual(
            blacklist_tool.normalize_activity("com.example.app", "MainActivity"),
            "com.example.app.MainActivity",
        )

    def test_summarize_xml_and_search(self):
        rc, out, _ = _run_cli(["summarize-xml", "--xml", str(XPATH_XML)])
        self.assertEqual(rc, 0)
        data = json.loads(out)
        self.assertTrue(data["ok"])
        self.assertGreater(data["summary"]["total_nodes"], 0)
        self.assertGreater(data["summary"]["returned_nodes"], 0)

        rc_s, out_s, _ = _run_cli(
            ["summarize-xml", "--xml", str(XPATH_XML), "--search", "clock"]
        )
        self.assertEqual(rc_s, 0)
        data_s = json.loads(out_s)
        self.assertTrue(data_s["ok"])
        self.assertTrue(
            any(
                n.get("resource_id") == "com.android.systemui:id/clock"
                for n in data_s["summary"]["nodes"]
            )
        )

    def test_validate_valid_widget_block_file(self):
        block_file = self.root / "widget.block.py"
        block_file.write_text(
            "\n".join(
                [
                    "from kea2.utils import Device",
                    "from kea2.keaUtils import precondition",
                    "",
                    "def global_block_widgets(d: 'Device'):",
                    "    return [d(resourceId='com.android.systemui:id/clock')]",
                    "",
                    "def global_block_tree(d: 'Device'):",
                    "    return [d(resourceId='com.android.systemui:id/battery')]",
                    "",
                    "@precondition(lambda d: d.app_current().get('activity') == 'com.example.app.MainActivity' and d(text='2:14').exists)",
                    "def block_clock_on_main(d: 'Device'):",
                    "    return [d(text='2:14')]",
                    "",
                    "@precondition(lambda d: d(text='NOT_PRESENT').exists)",
                    "def block_tree_inactive_page(d: 'Device'):",
                    "    return [d.xpath('@com.android.systemui:id/status_bar_end')]",
                    "",
                ]
            ),
            encoding="utf-8",
        )

        rc, out, _ = _run_cli(
            [
                "validate",
                "--file",
                str(block_file),
                "--xml",
                str(XPATH_XML),
                "--package",
                "com.example.app",
                "--activity",
                "com.example.app.MainActivity",
            ]
        )
        self.assertEqual(rc, 0, out)
        data = json.loads(out)
        self.assertTrue(data["ok"])
        self.assertEqual(data["errors"], [])

        by_name = {f["name"]: f for f in data["functions"]}
        self.assertEqual(by_name["global_block_widgets"]["kind"], "global_widget")
        self.assertEqual(
            by_name["global_block_widgets"]["selectors"][0]["matched_count"], 1
        )
        self.assertEqual(by_name["global_block_tree"]["kind"], "global_tree")
        self.assertGreater(
            by_name["global_block_tree"]["selectors"][0]["matched_nodes"][0][
                "subtree_node_count"
            ],
            0,
        )
        self.assertTrue(by_name["block_clock_on_main"]["precondition_passed"])
        self.assertEqual(
            by_name["block_clock_on_main"]["selectors"][0]["matched_count"], 1
        )
        self.assertFalse(by_name["block_tree_inactive_page"]["precondition_passed"])
        self.assertTrue(by_name["block_tree_inactive_page"]["selectors"][0]["valid"])

    def test_validate_rejects_unsupported_selectors_and_warns(self):
        block_file = self.root / "widget.block.py"
        block_file.write_text(
            "\n".join(
                [
                    "from kea2.utils import Device",
                    "from kea2.keaUtils import precondition",
                    "",
                    "def global_block_widgets(d: 'Device'):",
                    "    return [",
                    "        d(className='android.widget.TextView', instance=1),",
                    "        d(textMatches='.*clock.*'),",
                    "        d.xpath('//*[@text=\"2:14\"]') & d.xpath('@com.android.systemui:id/clock'),",
                    "    ]",
                    "",
                    "def block_missing_precond(d: 'Device'):",
                    "    return [d(text='2:14')]",
                    "",
                    "def typo_func_name(d: 'Device'):",
                    "    return []",
                    "",
                ]
            ),
            encoding="utf-8",
        )

        rc, out, _ = _run_cli(
            ["validate", "--file", str(block_file), "--xml", str(XPATH_XML)]
        )
        self.assertEqual(rc, 1)
        data = json.loads(out)
        self.assertFalse(data["ok"])
        joined_errors = "\n".join(data["errors"])
        self.assertIn("instance", joined_errors)
        self.assertIn("textMatches", joined_errors)
        self.assertIn("&", joined_errors)
        joined_warnings = "\n".join(data["warnings"])
        self.assertIn("block_missing_precond", joined_warnings)
        self.assertIn("typo_func_name", joined_warnings)

    def test_update_activity_list(self):
        abl = self.root / "abl.strings"
        abl.write_text(
            "com.ss.android.xxx.DManageActivity\ncom.bytedance.xxxx.DebuggerPanelActivity\n",
            encoding="utf-8",
        )

        rc, out, _ = _run_cli(
            [
                "update-activity-list",
                "--file",
                str(abl),
                "--add",
                "com.example.app.PayActivity",
                "--add",
                "com.example.app.PayActivity",
                "--drop-placeholders",
            ]
        )
        self.assertEqual(rc, 0, out)
        data = json.loads(out)
        self.assertTrue(data["ok"])
        self.assertEqual(data["added"], ["com.example.app.PayActivity"])
        self.assertEqual(data["already_present"], ["com.example.app.PayActivity"])
        self.assertEqual(len(data["removed_placeholders"]), 2)
        self.assertEqual(data["entries"], ["com.example.app.PayActivity"])
        self.assertEqual(abl.read_text(encoding="utf-8"), "com.example.app.PayActivity\n")

        # Reject relative activity name
        rc_bad, out_bad, _ = _run_cli(
            ["update-activity-list", "--file", str(abl), "--add", ".RelativeActivity"]
        )
        self.assertEqual(rc_bad, 1)
        self.assertFalse(json.loads(out_bad)["ok"])

        # Remove activity
        rc_rm, out_rm, _ = _run_cli(
            [
                "update-activity-list",
                "--file",
                str(abl),
                "--remove",
                "com.example.app.PayActivity",
            ]
        )
        self.assertEqual(rc_rm, 0)
        self.assertEqual(json.loads(out_rm)["entries"], [])


if __name__ == "__main__":
    unittest.main()
