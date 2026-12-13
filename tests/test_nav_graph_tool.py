import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr


TOOL_PATH = (
    Path(__file__).resolve().parent.parent
    / "skills"
    / "kea2-targeted-exploration"
    / "scripts"
    / "nav_graph_tool.py"
)


def _load_tool_module():
    spec = importlib.util.spec_from_file_location("nav_graph_tool", str(TOOL_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


nav_graph_tool = _load_tool_module()


def _run_cli(argv):
    out = io.StringIO()
    err = io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        rc = nav_graph_tool.main(argv)
    return rc, out.getvalue(), err.getvalue()


class TestNavGraphTool(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.root = Path(self.tmpdir.name)
        self.graph_path = self.root / "_nav_graphs" / "org.example.notes.debug.json"

    def tearDown(self):
        self.tmpdir.cleanup()

    def _sample_exploration(self, version="1.0.0"):
        return {
            "schema_version": 1,
            "request": "测试设置里的隐私功能",
            "app": {
                "package": "org.example.notes.debug",
                "name": "Example Notes",
                "version": version,
            },
            "steps": [
                {
                    "id": "s0",
                    "before": {},
                    "action": {"type": "app_clear"},
                    "after": {},
                    "outcome": "success",
                },
                {
                    "id": "s1",
                    "before": {},
                    "action": {"type": "app_start"},
                    "after": {
                        "package": "org.example.notes.debug",
                        "activity": "org.example.notes.MainActivity",
                        "title": "Notes",
                        "semantic_summary": "应用首页笔记列表",
                        "observed_entries": ["Open navigation", "Search"],
                    },
                    "outcome": "success",
                },
                {
                    "id": "s2",
                    "label": "打开侧边抽屉",
                    "before": {
                        "package": "org.example.notes.debug",
                        "activity": "org.example.notes.MainActivity",
                        "title": "Notes",
                    },
                    "action": {
                        "type": "click",
                        "selector": {"description": "Open navigation"},
                        "wait_after_sec": 1,
                    },
                    "after": {
                        "package": "org.example.notes.debug",
                        "activity": "org.example.notes.MainActivity",
                        "overlay_type": "drawer",
                        "key_resource_ids": ["org.example.notes.debug:id/settings_view"],
                        "semantic_summary": "侧边抽屉展开态",
                        "observed_entries": ["Notes", "Trash", "Settings"],
                    },
                    "outcome": "success",
                },
                {
                    "id": "s3",
                    "label": "点击 Settings",
                    "before": {
                        "package": "org.example.notes.debug",
                        "activity": "org.example.notes.MainActivity",
                        "overlay_type": "drawer",
                        "key_resource_ids": ["org.example.notes.debug:id/settings_view"],
                    },
                    "action": {
                        "type": "click",
                        "selector": {"resourceId": "org.example.notes.debug:id/settings_view"},
                        "wait_after_sec": 1,
                    },
                    "after": {
                        "package": "org.example.notes.debug",
                        "activity": ".SettingsActivity",
                        "title": "Settings",
                        "semantic_summary": "设置主页",
                        "observed_entries": ["Data", "Privacy", "About"],
                    },
                    "outcome": "success",
                },
                {
                    "id": "s4_failed",
                    "before": {
                        "package": "org.example.notes.debug",
                        "activity": ".SettingsActivity",
                        "title": "Settings",
                    },
                    "action": {"type": "click", "selector": {"text": "NonExistent"}},
                    "after": {
                        "package": "org.example.notes.debug",
                        "activity": ".SettingsActivity",
                        "title": "Settings",
                    },
                    "outcome": "failed",
                },
            ],
        }

    def test_summarize_missing_graph(self):
        rc, out, err = _run_cli(["summarize", "--graph", str(self.graph_path)])
        self.assertEqual(rc, 0)
        self.assertIn("No navigation graph found", out)
        self.assertEqual(err, "")

    def test_merge_summarize_and_path(self):
        exp_path = self.root / "exp1.json"
        exp_path.write_text(json.dumps(self._sample_exploration(), ensure_ascii=False), encoding="utf-8")

        rc, out, err = _run_cli(
            [
                "merge",
                "--graph",
                str(self.graph_path),
                "--exploration",
                str(exp_path),
                "--exploration-ref",
                "notes_privacy/exploration.json",
            ]
        )
        self.assertEqual(rc, 0, err)
        stats = json.loads(out)
        self.assertEqual(stats["added_nodes"], 3)
        self.assertEqual(stats["added_edges"], 2)

        graph = json.loads(self.graph_path.read_text(encoding="utf-8"))
        self.assertEqual(len(graph["entry_node_ids"]), 1)
        # Relative activity ".SettingsActivity" should be normalized with package prefix
        settings_nodes = [n for n in graph["nodes"] if n["signature"]["title"] == "Settings"]
        self.assertEqual(len(settings_nodes), 1)
        self.assertEqual(settings_nodes[0]["activity"], "org.example.notes.debug.SettingsActivity")
        settings_id = settings_nodes[0]["id"]

        # Summarize should include semantic summary and observed_entries
        rc, sum_out, _ = _run_cli(["summarize", "--graph", str(self.graph_path)])
        self.assertEqual(rc, 0)
        self.assertIn("设置主页", sum_out)
        self.assertIn("Data, Privacy, About", sum_out)

        # Path should find 2-hop path from entry to settings
        rc, path_out, _ = _run_cli(["path", "--graph", str(self.graph_path), "--to", settings_id])
        self.assertEqual(rc, 0)
        path_res = json.loads(path_out)
        self.assertTrue(path_res["found"])
        self.assertEqual(path_res["hops"], 2)
        self.assertFalse(path_res["has_stale"])
        self.assertEqual(len(path_res["steps"]), 2)
        self.assertEqual(path_res["steps"][0]["action"]["selector"], {"description": "Open navigation"})

    def test_mark_edge_and_broken_exclusion(self):
        exp_path = self.root / "exp1.json"
        exp_path.write_text(json.dumps(self._sample_exploration(), ensure_ascii=False), encoding="utf-8")
        _run_cli(["merge", "--graph", str(self.graph_path), "--exploration", str(exp_path)])

        graph = json.loads(self.graph_path.read_text(encoding="utf-8"))
        edge_id = graph["edges"][1]["id"]
        settings_id = graph["edges"][1]["to_node_id"]

        # 1st failure -> stale (still findable unless --verified-only)
        rc, out, _ = _run_cli(["mark-edge", "--graph", str(self.graph_path), "--edge", edge_id, "--result", "fail"])
        self.assertEqual(rc, 0)
        self.assertEqual(json.loads(out)["status"], "stale")

        rc, path_out, _ = _run_cli(["path", "--graph", str(self.graph_path), "--to", settings_id])
        self.assertTrue(json.loads(path_out)["found"])
        self.assertTrue(json.loads(path_out)["has_stale"])

        rc, path_out, _ = _run_cli(["path", "--graph", str(self.graph_path), "--to", settings_id, "--verified-only"])
        self.assertFalse(json.loads(path_out)["found"])

        # 2nd failure -> broken (excluded from path)
        rc, out, _ = _run_cli(["mark-edge", "--graph", str(self.graph_path), "--edge", edge_id, "--result", "fail"])
        self.assertEqual(rc, 0)
        self.assertEqual(json.loads(out)["status"], "broken")

        rc, path_out, _ = _run_cli(["path", "--graph", str(self.graph_path), "--to", settings_id])
        self.assertFalse(json.loads(path_out)["found"])

        # Marking ok recovers to verified
        rc, out, _ = _run_cli(
            ["mark-edge", "--graph", str(self.graph_path), "--edge", edge_id, "--result", "ok", "--version", "1.0.1"]
        )
        self.assertEqual(rc, 0)
        self.assertEqual(json.loads(out)["status"], "verified")

    def test_version_upgrade_marks_old_edges_stale(self):
        exp1 = self.root / "exp1.json"
        exp1.write_text(json.dumps(self._sample_exploration(version="1.0.0"), ensure_ascii=False), encoding="utf-8")
        _run_cli(["merge", "--graph", str(self.graph_path), "--exploration", str(exp1)])

        # New exploration on 2.0.0 only touches s1 and s2 (not s3)
        exp2_data = self._sample_exploration(version="2.0.0")
        exp2_data["steps"] = exp2_data["steps"][:3]
        exp2 = self.root / "exp2.json"
        exp2.write_text(json.dumps(exp2_data, ensure_ascii=False), encoding="utf-8")

        rc, out, err = _run_cli(["merge", "--graph", str(self.graph_path), "--exploration", str(exp2)])
        self.assertEqual(rc, 0, err)
        stats = json.loads(out)
        self.assertEqual(stats["stale_downgraded_edges"], 2)

        graph = json.loads(self.graph_path.read_text(encoding="utf-8"))
        self.assertEqual(graph["app"]["last_seen_version"], "2.0.0")
        # Edge 0 was re-verified in exp2 -> verified; Edge 1 was not -> stale
        self.assertEqual(graph["edges"][0]["status"], "verified")
        self.assertEqual(graph["edges"][1]["status"], "stale")

    def test_avoid_constraints(self):
        exp_data = self._sample_exploration()
        exp_data["steps"][3]["preconditions"] = ["requires_non_empty_data"]
        exp_path = self.root / "exp1.json"
        exp_path.write_text(json.dumps(exp_data, ensure_ascii=False), encoding="utf-8")
        _run_cli(["merge", "--graph", str(self.graph_path), "--exploration", str(exp_path)])

        graph = json.loads(self.graph_path.read_text(encoding="utf-8"))
        settings_id = graph["edges"][1]["to_node_id"]

        rc, path_out, _ = _run_cli(
            [
                "path",
                "--graph",
                str(self.graph_path),
                "--to",
                settings_id,
                "--avoid-constraints",
                "requires_non_empty_data",
            ]
        )
        self.assertEqual(rc, 0)
        self.assertFalse(json.loads(path_out)["found"])

    def test_package_mismatch_rejected(self):
        exp1 = self.root / "exp1.json"
        exp1.write_text(json.dumps(self._sample_exploration(), ensure_ascii=False), encoding="utf-8")
        _run_cli(["merge", "--graph", str(self.graph_path), "--exploration", str(exp1)])

        other_exp = self._sample_exploration()
        other_exp["app"]["package"] = "com.other.app"
        exp2 = self.root / "exp2.json"
        exp2.write_text(json.dumps(other_exp, ensure_ascii=False), encoding="utf-8")

        rc, _, err = _run_cli(["merge", "--graph", str(self.graph_path), "--exploration", str(exp2)])
        self.assertNotEqual(rc, 0)
        self.assertIn("Package mismatch", err)

    def test_blocked_exploration_persists_verified_prefix(self):
        exp_data = self._sample_exploration()
        exp_data["status"] = "blocked"
        exp_data["blockers"] = ["Target entry requires login"]
        exp_path = self.root / "exp_blocked.json"
        exp_path.write_text(json.dumps(exp_data, ensure_ascii=False), encoding="utf-8")

        rc, out, err = _run_cli(["merge", "--graph", str(self.graph_path), "--exploration", str(exp_path)])
        self.assertEqual(rc, 0, err)
        stats = json.loads(out)
        self.assertEqual(stats["added_nodes"], 3)
        self.assertEqual(stats["added_edges"], 2)

    def test_merge_with_node_meta(self):
        exp_data = self._sample_exploration()
        # Strip inline semantic_summary / observed_entries to verify --node-meta injection
        exp_data["steps"][3]["after"].pop("semantic_summary", None)
        exp_data["steps"][3]["after"].pop("observed_entries", None)
        exp_path = self.root / "exp_nometa.json"
        exp_path.write_text(json.dumps(exp_data, ensure_ascii=False), encoding="utf-8")

        meta_path = self.root / "meta.json"
        meta_path.write_text(
            json.dumps(
                {
                    "nodes": {
                        "org.example.notes.debug.SettingsActivity": {
                            "semantic_summary": "由 node-meta 补充的设置主页",
                            "observed_entries": ["Backup", "Privacy"],
                        }
                    }
                },
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )

        rc, _, err = _run_cli(
            ["merge", "--graph", str(self.graph_path), "--exploration", str(exp_path), "--node-meta", str(meta_path)]
        )
        self.assertEqual(rc, 0, err)
        rc, sum_out, _ = _run_cli(["summarize", "--graph", str(self.graph_path)])
        self.assertEqual(rc, 0)
        self.assertIn("由 node-meta 补充的设置主页", sum_out)
        self.assertIn("Backup, Privacy", sum_out)

    def test_corrupt_graph_returns_exit_code_2(self):
        self.graph_path.parent.mkdir(parents=True, exist_ok=True)
        self.graph_path.write_text("{broken json", encoding="utf-8")

        rc, _, err = _run_cli(["summarize", "--graph", str(self.graph_path)])
        self.assertEqual(rc, 2)
        self.assertIn("Failed to read navigation graph", err)

        rc, _, err = _run_cli(["path", "--graph", str(self.graph_path), "--to", "any"])
        self.assertEqual(rc, 2)

        rc, _, err = _run_cli(["mark-edge", "--graph", str(self.graph_path), "--edge", "e1", "--result", "ok"])
        self.assertEqual(rc, 2)

        exp_path = self.root / "exp1.json"
        exp_path.write_text(json.dumps(self._sample_exploration(), ensure_ascii=False), encoding="utf-8")
        rc, _, err = _run_cli(["merge", "--graph", str(self.graph_path), "--exploration", str(exp_path)])
        self.assertEqual(rc, 2)

    def test_merge_consecutive_step_inherits_previous_dialog_node(self):
        exp_data = self._sample_exploration()
        # Add opening a Language dialog on SettingsActivity, then clicking Cancel with bare before state
        exp_data["steps"].append(
            {
                "id": "s5_open_dialog",
                "label": "打开 Language 对话框",
                "before": {
                    "package": "org.example.notes.debug",
                    "activity": ".SettingsActivity",
                },
                "action": {"type": "click", "selector": {"text": "Language"}},
                "after": {
                    "package": "org.example.notes.debug",
                    "activity": ".SettingsActivity",
                    "overlay_type": "dialog",
                    "title": "Language",
                    "key_resource_ids": ["android:id/alertTitle"],
                },
                "outcome": "success",
            }
        )
        exp_data["steps"].append(
            {
                "id": "s6_cancel_dialog",
                "label": "取消 Language 对话框",
                # Intentionally omit overlay_type/title/key_resource_ids on before
                "before": {
                    "package": "org.example.notes.debug",
                    "activity": ".SettingsActivity",
                },
                "action": {"type": "click", "selector": {"text": "Cancel"}},
                "after": {
                    "package": "org.example.notes.debug",
                    "activity": ".SettingsActivity",
                    "title": "Settings",
                },
                "outcome": "success",
            }
        )
        exp_path = self.root / "exp_dialog.json"
        exp_path.write_text(json.dumps(exp_data, ensure_ascii=False), encoding="utf-8")

        rc, _, err = _run_cli(["merge", "--graph", str(self.graph_path), "--exploration", str(exp_path)])
        self.assertEqual(rc, 0, err)

        graph = json.loads(self.graph_path.read_text(encoding="utf-8"))
        # Should be exactly 4 nodes: home, drawer, settings, language_dialog (NO duplicate bare SettingsActivity node)
        self.assertEqual(len(graph["nodes"]), 4)
        dialog_nodes = [n for n in graph["nodes"] if n.get("overlay_type") == "dialog"]
        self.assertEqual(len(dialog_nodes), 1)
        cancel_edges = [e for e in graph["edges"] if e.get("label") == "取消 Language 对话框"]
        self.assertEqual(len(cancel_edges), 1)
        self.assertEqual(cancel_edges[0]["from_node_id"], dialog_nodes[0]["id"])

    def test_replay_success_and_failure_with_mock_driver(self):
        exp_path = self.root / "exp1.json"
        exp_path.write_text(json.dumps(self._sample_exploration(), ensure_ascii=False), encoding="utf-8")
        _run_cli(["merge", "--graph", str(self.graph_path), "--exploration", str(exp_path)])

        graph = json.loads(self.graph_path.read_text(encoding="utf-8"))
        settings_id = [n["id"] for n in graph["nodes"] if n["signature"]["title"] == "Settings"][0]

        class FakeElem:
            def __init__(self, exists, on_click=None):
                self._exists = exists
                self._on_click = on_click

            @property
            def exists(self):
                return self._exists

            def wait(self, timeout=0):
                return self._exists

            def click(self):
                if self._on_click:
                    self._on_click()

        class FakeDriver:
            def __init__(self, fail_second_hop=False):
                self.pkg = "org.example.notes.debug"
                self.act = "org.example.notes.MainActivity"
                self.drawer_open = False
                self.fail_second_hop = fail_second_hop
                self.stopped = []
                self.started = []

            def app_stop(self, pkg):
                self.stopped.append(pkg)

            def app_start(self, pkg):
                self.started.append(pkg)
                self.pkg = pkg
                self.act = "org.example.notes.MainActivity"
                self.drawer_open = False

            def app_current(self):
                return {"package": self.pkg, "activity": self.act}

            def __call__(self, **kwargs):
                if kwargs.get("description") == "Open navigation":
                    return FakeElem(True, on_click=lambda: setattr(self, "drawer_open", True))
                if kwargs.get("resourceId") == "org.example.notes.debug:id/settings_view":
                    if self.fail_second_hop:
                        # Drawer opened (so hop 0 verifies ok), but clicking Settings does not navigate
                        return FakeElem(self.drawer_open, on_click=lambda: None)
                    return FakeElem(
                        self.drawer_open,
                        on_click=lambda: setattr(self, "act", "org.example.notes.debug.SettingsActivity"),
                    )
                if kwargs.get("text") == "Settings":
                    return FakeElem(self.act.endswith("SettingsActivity"))
                return FakeElem(False)

        # 1. Full success replay
        driver_ok = FakeDriver(fail_second_hop=False)
        res = nav_graph_tool._replay_path_with_driver(
            graph=graph,
            graph_path=self.graph_path,
            driver=driver_ok,
            target_id=settings_id,
            launch_wait_sec=0.0,
            action_timeout=0.1,
            verify_timeout=0.1,
            app_version="1.0.1",
        )
        self.assertTrue(res["ok"])
        self.assertTrue(res["reached"])
        self.assertEqual(res["hops_executed"], 2)
        self.assertEqual(driver_ok.stopped, ["org.example.notes.debug"])
        self.assertEqual(driver_ok.started, ["org.example.notes.debug"])
        self.assertGreaterEqual(res["elapsed_seconds"], 0.0)
        self.assertEqual(len(res["steps"]), 3)  # launch + 2 hops

        reloaded = json.loads(self.graph_path.read_text(encoding="utf-8"))
        self.assertEqual(reloaded["edges"][0]["success_count"], 2)
        self.assertEqual(reloaded["edges"][1]["success_count"], 2)

        # 2. Mid-path failure replay (2nd hop missing selector)
        driver_fail = FakeDriver(fail_second_hop=True)
        res_fail = nav_graph_tool._replay_path_with_driver(
            graph=reloaded,
            graph_path=self.graph_path,
            driver=driver_fail,
            target_id=settings_id,
            launch_wait_sec=0.0,
            action_timeout=0.05,
            verify_timeout=0.05,
        )
        self.assertFalse(res_fail["ok"])
        self.assertFalse(res_fail["reached"])
        self.assertEqual(res_fail["failed_step_index"], 1)
        self.assertEqual(res_fail["edge_new_status"], "stale")
        self.assertIn("activity_mismatch", res_fail["reason"])


if __name__ == "__main__":
    unittest.main()
