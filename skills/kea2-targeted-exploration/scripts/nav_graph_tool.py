#!/usr/bin/env python3
"""Lightweight CLI helper for managing Kea2 semantic navigation graphs (nav_graph.json).

Pure Python standard library (Python 3.8+ compatible). No LLM calls, no device access.
Subcommands:
  - summarize: Print a compact LLM-friendly summary of nodes and edges.
  - path:      Find the best reusable path from entry nodes to a target anchor node.
  - mark-edge: Update an edge's verification status after a fast-forward attempt.
  - merge:     Incrementally merge verified transitions from exploration.json into nav_graph.json.
"""

import argparse
from datetime import datetime, timezone
import heapq
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import time
from typing import Any, Dict, Iterable, List, Optional, Set, Tuple

SCHEMA_VERSION = 1
LAUNCH_ACTION_TYPES = {"app_start", "launch", "restart_app", "stop_then_default_launch"}
IGNORED_ACTION_TYPES = {"app_clear", "clear_data", "app_stop"}


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def normalize_activity(package: Optional[str], activity: Optional[str]) -> str:
    if not activity:
        return ""
    act = activity.strip()
    if act.startswith(".") and package:
        return package.strip() + act
    return act


def short_activity_name(activity: str) -> str:
    if not activity:
        return "unknown"
    tail = activity.rsplit(".", 1)[-1]
    return tail or activity


def slugify(text: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9]+", "_", text).strip("_").lower()
    return cleaned or "node"


def canonical_json(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def dedupe_str_list(items: Optional[Iterable[Any]]) -> List[str]:
    seen: Set[str] = set()
    result: List[str] = []
    if not items:
        return result
    for item in items:
        if item is None:
            continue
        s = str(item).strip()
        if s and s not in seen:
            seen.add(s)
            result.append(s)
    return result


def load_json_file(path: Path) -> Dict[str, Any]:
    with path.open("r", encoding="utf-8") as fh:
        data = json.load(fh)
    if not isinstance(data, dict):
        raise ValueError("Expected top-level JSON object in {}".format(path))
    return data


def atomic_write_json(path: Path, data: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=".nav_graph_", suffix=".tmp", dir=str(path.parent))
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(data, fh, ensure_ascii=False, indent=2)
            fh.write("\n")
        os.replace(str(tmp_path), str(path))
    except Exception:
        if tmp_path.exists():
            try:
                tmp_path.unlink()
            except OSError:
                pass
        raise


def empty_graph(package: str, name: str = "", version: str = "") -> Dict[str, Any]:
    return {
        "schema_version": SCHEMA_VERSION,
        "app": {
            "package": package,
            "name": name,
            "last_seen_version": version,
        },
        "updated_at": utc_now_iso(),
        "entry_node_ids": [],
        "nodes": [],
        "edges": [],
    }


def extract_signature(state: Dict[str, Any]) -> Dict[str, Any]:
    raw_sig = state.get("signature") if isinstance(state.get("signature"), dict) else {}
    title = raw_sig.get("title")
    if title is None:
        title = state.get("title")
    selected_tab = raw_sig.get("selected_tab")
    if selected_tab is None:
        selected_tab = state.get("selected_tab")
    key_rids = raw_sig.get("key_resource_ids")
    if key_rids is None:
        key_rids = state.get("key_resource_ids")
    key_texts = raw_sig.get("key_texts")
    if key_texts is None:
        key_texts = state.get("key_texts")

    return {
        "title": str(title).strip() if title else None,
        "selected_tab": str(selected_tab).strip() if selected_tab else None,
        "key_resource_ids": sorted(dedupe_str_list(key_rids)),
        "key_texts": sorted(dedupe_str_list(key_texts)),
    }


def signature_key(package: str, activity: str, overlay_type: Optional[str], signature: Dict[str, Any]) -> Tuple[Any, ...]:
    return (
        package,
        activity,
        overlay_type or "",
        signature.get("title") or "",
        signature.get("selected_tab") or "",
        tuple(sorted(dedupe_str_list(signature.get("key_resource_ids")))),
    )


def generate_node_id(
    existing_ids: Set[str],
    activity: str,
    overlay_type: Optional[str],
    signature: Dict[str, Any],
    preferred_id: Optional[str] = None,
) -> str:
    if preferred_id:
        candidate = slugify(preferred_id)
        if candidate not in existing_ids:
            return candidate
    parts = [short_activity_name(activity)]
    if overlay_type:
        parts.append(overlay_type)
    if signature.get("selected_tab"):
        parts.append(str(signature["selected_tab"]))
    elif signature.get("title"):
        parts.append(str(signature["title"]))
    base = slugify("_".join(parts))
    if base not in existing_ids:
        return base
    idx = 2
    while "{}_{}".format(base, idx) in existing_ids:
        idx += 1
    return "{}_{}".format(base, idx)


def canonical_action_key(action: Dict[str, Any]) -> str:
    normalized = {
        "type": action.get("type"),
        "selector": action.get("selector"),
        "key": action.get("key"),
        "direction": action.get("direction"),
    }
    return canonical_json(normalized)


def cmd_summarize(args: argparse.Namespace) -> int:
    graph_path = Path(args.graph)
    if not graph_path.exists():
        print("No navigation graph found at {}".format(graph_path))
        return 0

    try:
        graph = load_json_file(graph_path)
    except Exception as exc:
        print("Failed to read navigation graph {}: {}".format(graph_path, exc), file=sys.stderr)
        return 2

    app = graph.get("app") or {}
    pkg = app.get("package") or "unknown"
    name = app.get("name") or ""
    ver = app.get("last_seen_version") or "unknown"
    entries = graph.get("entry_node_ids") or []
    nodes = graph.get("nodes") or []
    edges = graph.get("edges") or []

    header = "App: {}".format(pkg)
    if name:
        header += " ({})".format(name)
    header += " | last_seen_version: {}".format(ver)
    print(header)
    print("Entries: {}".format(", ".join(entries) if entries else "(none)"))
    print("")
    print("[Nodes] ({})".format(len(nodes)))
    for node in nodes:
        nid = node.get("id", "?")
        act = short_activity_name(node.get("activity", ""))
        overlay = node.get("overlay_type")
        meta = [act]
        if overlay:
            meta.append("overlay={}".format(overlay))
        constraints = dedupe_str_list(node.get("state_constraints"))
        if constraints:
            meta.append("constraints={}".format(",".join(constraints)))
        summary = (node.get("semantic_summary") or "").strip() or "(no summary)"
        obs = dedupe_str_list(node.get("observed_entries"))
        line = "- {} ({}): {}".format(nid, ", ".join(meta), summary)
        if obs:
            line += " | entries: {}".format(", ".join(obs))
        print(line)

    print("")
    visible_edges = [
        e for e in edges
        if args.include_broken or (e.get("status") != "broken" and e.get("reusable", True))
    ]
    print("[Edges] ({} shown / {} total)".format(len(visible_edges), len(edges)))
    for edge in visible_edges:
        eid = edge.get("id", "?")
        src = edge.get("from_node_id", "?")
        dst = edge.get("to_node_id", "?")
        label = (edge.get("label") or "").strip() or (edge.get("action") or {}).get("type", "action")
        status = edge.get("status", "verified")
        reusable = edge.get("reusable", True)
        flags = [status]
        if not reusable:
            flags.append("non-reusable")
        preconds = dedupe_str_list(edge.get("preconditions"))
        if preconds:
            flags.append("pre={}".format(",".join(preconds)))
        print("- {} --[{}]--> {} ({}, id={})".format(src, label, dst, ", ".join(flags), eid))

    return 0


def _find_best_path(
    graph: Dict[str, Any],
    target_id: str,
    from_node: Optional[str] = None,
    verified_only: bool = False,
    avoid_constraints: Optional[Set[str]] = None,
    max_hops: int = 15,
) -> Tuple[Dict[str, Any], List[Dict[str, Any]]]:
    nodes_by_id: Dict[str, Dict[str, Any]] = {
        n["id"]: n for n in (graph.get("nodes") or []) if isinstance(n, dict) and n.get("id")
    }
    if target_id not in nodes_by_id:
        return {"found": False, "reason": "target_node_not_found", "to": target_id}, []

    avoid = avoid_constraints or set()
    start_ids: List[str]
    if from_node:
        if from_node not in nodes_by_id:
            return {"found": False, "reason": "start_node_not_found", "from": from_node}, []
        start_ids = [from_node]
    else:
        start_ids = [nid for nid in (graph.get("entry_node_ids") or []) if nid in nodes_by_id]
        if not start_ids:
            start_ids = [nid for nid, n in nodes_by_id.items() if n.get("is_entry")]

    if not start_ids:
        return {"found": False, "reason": "no_entry_nodes"}, []

    adj: Dict[str, List[Dict[str, Any]]] = {}
    for edge in graph.get("edges") or []:
        if not edge.get("reusable", True):
            continue
        status = edge.get("status", "verified")
        if status == "broken":
            continue
        if verified_only and status != "verified":
            continue
        edge_preconds = set(dedupe_str_list(edge.get("preconditions")))
        if avoid and (edge_preconds & avoid):
            continue
        src = edge.get("from_node_id")
        dst = edge.get("to_node_id")
        if src not in nodes_by_id or dst not in nodes_by_id:
            continue
        dst_constraints = set(dedupe_str_list(nodes_by_id[dst].get("state_constraints")))
        if avoid and (dst_constraints & avoid):
            continue
        adj.setdefault(src, []).append(edge)

    heap: List[Tuple[int, int, int, int, str, str, List[Dict[str, Any]]]] = []
    best_cost: Dict[str, Tuple[int, int, int]] = {}
    counter = 0

    for sid in start_ids:
        s_constraints = set(dedupe_str_list(nodes_by_id[sid].get("state_constraints")))
        if avoid and (s_constraints & avoid):
            continue
        best_cost[sid] = (0, 0, 0)
        counter += 1
        heapq.heappush(heap, (0, 0, 0, counter, sid, sid, []))

    while heap:
        stale_cnt, hops, neg_succ, _, curr, origin, path_edges = heapq.heappop(heap)
        if best_cost.get(curr, (10**9, 10**9, 10**9)) < (stale_cnt, hops, neg_succ):
            continue
        if curr == target_id:
            steps_out = []
            for e in path_edges:
                to_node = nodes_by_id[e["to_node_id"]]
                steps_out.append(
                    {
                        "edge_id": e.get("id"),
                        "from_node_id": e.get("from_node_id"),
                        "to_node_id": e.get("to_node_id"),
                        "label": e.get("label"),
                        "status": e.get("status", "verified"),
                        "action": e.get("action"),
                        "expected_to_node": {
                            "id": to_node.get("id"),
                            "package": to_node.get("package"),
                            "activity": to_node.get("activity"),
                            "overlay_type": to_node.get("overlay_type"),
                            "signature": to_node.get("signature"),
                        },
                    }
                )
            return (
                {
                    "found": True,
                    "from": origin,
                    "to": target_id,
                    "hops": hops,
                    "has_stale": stale_cnt > 0,
                    "steps": steps_out,
                },
                path_edges,
            )

        if hops >= max_hops:
            continue

        for edge in adj.get(curr, []):
            nxt = edge["to_node_id"]
            is_stale = 1 if edge.get("status", "verified") == "stale" else 0
            succ = int(edge.get("success_count") or 0)
            new_cost = (stale_cnt + is_stale, hops + 1, neg_succ - succ)
            if new_cost < best_cost.get(nxt, (10**9, 10**9, 10**9)):
                best_cost[nxt] = new_cost
                counter += 1
                heapq.heappush(
                    heap,
                    (new_cost[0], new_cost[1], new_cost[2], counter, nxt, origin, path_edges + [edge]),
                )

    return {"found": False, "reason": "no_path", "to": target_id}, []


def cmd_path(args: argparse.Namespace) -> int:
    graph_path = Path(args.graph)
    if not graph_path.exists():
        print(json.dumps({"found": False, "reason": "graph_not_found"}, ensure_ascii=False))
        return 0

    try:
        graph = load_json_file(graph_path)
    except Exception as exc:
        print("Failed to read navigation graph {}: {}".format(graph_path, exc), file=sys.stderr)
        return 2

    avoid_constraints: Set[str] = set()
    if args.avoid_constraints:
        avoid_constraints = {c.strip() for c in args.avoid_constraints.split(",") if c.strip()}

    result, _ = _find_best_path(
        graph=graph,
        target_id=args.to,
        from_node=args.from_node,
        verified_only=args.verified_only,
        avoid_constraints=avoid_constraints,
        max_hops=args.max_hops,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2 if result.get("found") else None))
    return 0


def _read_current_state(driver: Any) -> Dict[str, Any]:
    cur = driver.app_current() or {}
    pkg = (cur.get("package") or "").strip()
    act = normalize_activity(pkg, cur.get("activity"))
    return {"package": pkg, "activity": act}


def _selector_exists(driver: Any, selector: Dict[str, Any]) -> bool:
    if not isinstance(selector, dict) or not selector:
        return False
    if "xpath" in selector:
        return bool(driver.xpath(selector["xpath"]).exists)
    return bool(driver(**selector).exists)


def _execute_action(driver: Any, action: Dict[str, Any], timeout: float = 3.0) -> Tuple[bool, Optional[str]]:
    act_type = str(action.get("type") or "").strip().lower()
    if act_type == "press":
        key = action.get("key") or "back"
        driver.press(key)
        return True, None

    selector = action.get("selector")
    if not isinstance(selector, dict) or not selector:
        return False, "missing_selector_for_{}".format(act_type or "unknown")

    if "xpath" in selector:
        elem = driver.xpath(selector["xpath"])
        if hasattr(elem, "wait"):
            if not elem.wait(timeout=timeout):
                return False, "selector_not_found"
        elif not elem.exists:
            return False, "selector_not_found"
    else:
        elem = driver(**selector)
        if hasattr(elem, "wait"):
            if not elem.wait(timeout=timeout):
                return False, "selector_not_found"
        elif not elem.exists:
            return False, "selector_not_found"

    if act_type == "click":
        elem.click()
        return True, None
    if act_type == "long_click":
        elem.long_click()
        return True, None
    return False, "unsupported_replay_action:{}".format(act_type)


def _verify_expected_node(
    driver: Any,
    expected_node: Dict[str, Any],
    timeout: float = 2.0,
    poll_interval: float = 0.25,
) -> Tuple[bool, Dict[str, Any], Optional[str]]:
    exp_pkg = (expected_node.get("package") or "").strip()
    exp_act = normalize_activity(exp_pkg, expected_node.get("activity"))
    sig = extract_signature(expected_node)
    key_rids = sig.get("key_resource_ids") or []
    title = sig.get("title")
    selected_tab = sig.get("selected_tab")

    deadline = time.monotonic() + max(timeout, 0.0)
    last_state: Dict[str, Any] = {}
    last_reason = "state_mismatch"

    while True:
        last_state = _read_current_state(driver)
        pkg_ok = (not exp_pkg) or (last_state.get("package") == exp_pkg)
        act_ok = (not exp_act) or (last_state.get("activity") == exp_act)
        if pkg_ok and act_ok:
            sig_ok = True
            if key_rids:
                if not _selector_exists(driver, {"resourceId": key_rids[0]}):
                    sig_ok = False
                    last_reason = "missing_key_resource_id:{}".format(key_rids[0])
            elif title:
                if not _selector_exists(driver, {"text": title}):
                    sig_ok = False
                    last_reason = "missing_title:{}".format(title)
            elif selected_tab:
                if not _selector_exists(driver, {"text": selected_tab}):
                    sig_ok = False
                    last_reason = "missing_selected_tab:{}".format(selected_tab)
            if sig_ok:
                return True, last_state, None
        else:
            last_reason = "activity_mismatch:expected={}/{},actual={}/{}".format(
                exp_pkg, exp_act, last_state.get("package"), last_state.get("activity")
            )

        if time.monotonic() >= deadline:
            return False, last_state, last_reason
        time.sleep(min(poll_interval, max(0.0, deadline - time.monotonic())))


def _replay_path_with_driver(
    graph: Dict[str, Any],
    graph_path: Path,
    driver: Any,
    target_id: str,
    from_node: Optional[str] = None,
    verified_only: bool = False,
    avoid_constraints: Optional[Set[str]] = None,
    max_hops: int = 15,
    skip_launch: bool = False,
    launch_wait_sec: float = 1.5,
    action_timeout: float = 3.0,
    verify_timeout: float = 2.0,
    app_version: str = "",
    broken_threshold: int = 2,
) -> Dict[str, Any]:
    t0 = time.monotonic()
    path_result, path_edges = _find_best_path(
        graph=graph,
        target_id=target_id,
        from_node=from_node,
        verified_only=verified_only,
        avoid_constraints=avoid_constraints,
        max_hops=max_hops,
    )
    if not path_result.get("found"):
        return {
            "ok": False,
            "reached": False,
            "reason": path_result.get("reason", "no_path"),
            "elapsed_seconds": round(time.monotonic() - t0, 3),
            "steps": [],
        }

    package = ((graph.get("app") or {}).get("package") or "").strip()
    recorded_steps: List[Dict[str, Any]] = []
    step_idx = 0

    if not skip_launch and package:
        before_launch = _read_current_state(driver)
        driver.app_stop(package)
        driver.app_start(package)
        if launch_wait_sec > 0:
            time.sleep(launch_wait_sec)
        after_launch = _read_current_state(driver)
        step_idx += 1
        recorded_steps.append(
            {
                "id": "ff_{}".format(step_idx),
                "timestamp": utc_now_iso(),
                "label": "从默认入口重启应用",
                "before": before_launch,
                "action": {"type": "app_start", "package": package},
                "after": after_launch,
                "outcome": "success",
                "reused_from_edge_id": None,
            }
        )

    nodes_by_id: Dict[str, Dict[str, Any]] = {
        n["id"]: n for n in (graph.get("nodes") or []) if isinstance(n, dict) and n.get("id")
    }
    now = utc_now_iso()
    hops_executed = 0

    for edge in path_edges:
        eid = edge.get("id")
        action = edge.get("action") or {}
        expected_to = nodes_by_id[edge["to_node_id"]]
        before_state = _read_current_state(driver)
        before_state["node_id"] = edge.get("from_node_id")

        ok_exec, exec_err = _execute_action(driver, action, timeout=action_timeout)
        if not ok_exec:
            fail_count = int(edge.get("fail_count") or 0) + 1
            edge["fail_count"] = fail_count
            edge["status"] = "broken" if fail_count >= broken_threshold else "stale"
            graph["updated_at"] = utc_now_iso()
            atomic_write_json(graph_path, graph)
            cur = _read_current_state(driver)
            step_idx += 1
            recorded_steps.append(
                {
                    "id": "ff_{}".format(step_idx),
                    "timestamp": utc_now_iso(),
                    "label": edge.get("label") or "",
                    "before": before_state,
                    "action": action,
                    "after": cur,
                    "outcome": "failed",
                    "error": exec_err,
                    "reused_from_edge_id": eid,
                }
            )
            return {
                "ok": False,
                "reached": False,
                "failed_edge_id": eid,
                "failed_step_index": hops_executed,
                "edge_new_status": edge["status"],
                "reason": exec_err,
                "current_state": cur,
                "hops_executed": hops_executed,
                "elapsed_seconds": round(time.monotonic() - t0, 3),
                "steps": recorded_steps,
            }

        wait_after = float(action.get("wait_after_sec") if action.get("wait_after_sec") is not None else 0.5)
        if wait_after > 0:
            time.sleep(wait_after)

        verified, cur_state, verify_err = _verify_expected_node(driver, expected_to, timeout=verify_timeout)
        if not verified:
            fail_count = int(edge.get("fail_count") or 0) + 1
            edge["fail_count"] = fail_count
            edge["status"] = "broken" if fail_count >= broken_threshold else "stale"
            graph["updated_at"] = utc_now_iso()
            atomic_write_json(graph_path, graph)
            step_idx += 1
            recorded_steps.append(
                {
                    "id": "ff_{}".format(step_idx),
                    "timestamp": utc_now_iso(),
                    "label": edge.get("label") or "",
                    "before": before_state,
                    "action": action,
                    "after": cur_state,
                    "outcome": "failed",
                    "error": verify_err,
                    "reused_from_edge_id": eid,
                }
            )
            return {
                "ok": False,
                "reached": False,
                "failed_edge_id": eid,
                "failed_step_index": hops_executed,
                "edge_new_status": edge["status"],
                "reason": verify_err,
                "current_state": cur_state,
                "hops_executed": hops_executed,
                "elapsed_seconds": round(time.monotonic() - t0, 3),
                "steps": recorded_steps,
            }

        # Verified OK
        now = utc_now_iso()
        edge["success_count"] = int(edge.get("success_count") or 0) + 1
        edge["fail_count"] = 0
        edge["status"] = "verified"
        edge["last_verified_at"] = now
        if app_version:
            edge["app_version"] = app_version
            graph.setdefault("app", {})["last_seen_version"] = app_version
        hops_executed += 1
        step_idx += 1
        after_enriched = dict(cur_state)
        after_enriched["node_id"] = edge.get("to_node_id")
        if expected_to.get("overlay_type"):
            after_enriched["overlay_type"] = expected_to["overlay_type"]
        recorded_steps.append(
            {
                "id": "ff_{}".format(step_idx),
                "timestamp": now,
                "label": edge.get("label") or "",
                "before": before_state,
                "action": action,
                "after": after_enriched,
                "outcome": "success",
                "reused_from_edge_id": eid,
            }
        )

    graph["updated_at"] = now
    atomic_write_json(graph_path, graph)
    final_state = _read_current_state(driver)
    return {
        "ok": True,
        "reached": True,
        "anchor_node_id": target_id,
        "hops_executed": hops_executed,
        "elapsed_seconds": round(time.monotonic() - t0, 3),
        "current_state": final_state,
        "steps": recorded_steps,
    }


def cmd_replay(args: argparse.Namespace) -> int:
    graph_path = Path(args.graph)
    if not graph_path.exists():
        print(json.dumps({"ok": False, "reached": False, "reason": "graph_not_found"}, ensure_ascii=False))
        return 0

    try:
        graph = load_json_file(graph_path)
    except Exception as exc:
        print("Failed to read navigation graph {}: {}".format(graph_path, exc), file=sys.stderr)
        return 2

    try:
        import uiautomator2 as u2
    except Exception as exc:
        print("Failed to import uiautomator2: {}".format(exc), file=sys.stderr)
        return 3

    driver = u2.connect(args.serial) if args.serial else u2.connect()
    avoid_constraints: Set[str] = set()
    if args.avoid_constraints:
        avoid_constraints = {c.strip() for c in args.avoid_constraints.split(",") if c.strip()}

    result = _replay_path_with_driver(
        graph=graph,
        graph_path=graph_path,
        driver=driver,
        target_id=args.to,
        from_node=args.from_node,
        verified_only=args.verified_only,
        avoid_constraints=avoid_constraints,
        max_hops=args.max_hops,
        skip_launch=args.skip_launch,
        launch_wait_sec=args.launch_wait,
        action_timeout=args.timeout,
        verify_timeout=args.verify_timeout,
        app_version=args.version,
        broken_threshold=args.broken_threshold,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


def cmd_mark_edge(args: argparse.Namespace) -> int:
    graph_path = Path(args.graph)
    if not graph_path.exists():
        print("Navigation graph not found: {}".format(graph_path), file=sys.stderr)
        return 1

    try:
        graph = load_json_file(graph_path)
    except Exception as exc:
        print("Failed to read navigation graph {}: {}".format(graph_path, exc), file=sys.stderr)
        return 2
    edges = graph.get("edges") or []
    target_edge: Optional[Dict[str, Any]] = None
    for edge in edges:
        if edge.get("id") == args.edge:
            target_edge = edge
            break

    if target_edge is None:
        print("Edge not found: {}".format(args.edge), file=sys.stderr)
        return 1

    now = utc_now_iso()
    if args.result == "ok":
        target_edge["success_count"] = int(target_edge.get("success_count") or 0) + 1
        target_edge["fail_count"] = 0
        target_edge["status"] = "verified"
        target_edge["last_verified_at"] = now
        if args.version:
            target_edge["app_version"] = args.version
            graph.setdefault("app", {})["last_seen_version"] = args.version
    else:
        fail_count = int(target_edge.get("fail_count") or 0) + 1
        target_edge["fail_count"] = fail_count
        target_edge["status"] = "broken" if fail_count >= args.broken_threshold else "stale"

    graph["updated_at"] = now
    atomic_write_json(graph_path, graph)
    print(
        json.dumps(
            {
                "edge_id": target_edge["id"],
                "status": target_edge["status"],
                "success_count": target_edge.get("success_count", 0),
                "fail_count": target_edge.get("fail_count", 0),
            },
            ensure_ascii=False,
        )
    )
    return 0


def find_or_upsert_node(
    graph: Dict[str, Any],
    state: Dict[str, Any],
    default_package: str,
    app_version: str,
    now: str,
    meta_by_key: Dict[str, Dict[str, Any]],
    stats: Dict[str, int],
) -> Optional[str]:
    if not isinstance(state, dict):
        return None
    package = (state.get("package") or default_package or "").strip()
    activity = normalize_activity(package, state.get("activity"))
    if not package or not activity:
        return None

    explicit_id = state.get("node_id")
    meta: Dict[str, Any] = {}
    if explicit_id and explicit_id in meta_by_key:
        meta = meta_by_key[explicit_id]
    elif activity in meta_by_key:
        meta = meta_by_key[activity]

    merged_state = dict(state)
    for k in ("overlay_type", "signature", "semantic_summary", "observed_entries", "state_constraints", "is_entry"):
        if k in meta and k not in merged_state:
            merged_state[k] = meta[k]

    overlay_type = merged_state.get("overlay_type")
    if overlay_type is not None:
        overlay_type = str(overlay_type).strip() or None
    signature = extract_signature(merged_state)
    sig_key = signature_key(package, activity, overlay_type, signature)

    nodes = graph.setdefault("nodes", [])
    matched: Optional[Dict[str, Any]] = None
    if explicit_id:
        for node in nodes:
            if node.get("id") == explicit_id:
                matched = node
                break

    if matched is None:
        for node in nodes:
            n_sig = extract_signature(node)
            n_key = signature_key(
                node.get("package", ""),
                normalize_activity(node.get("package"), node.get("activity")),
                node.get("overlay_type"),
                n_sig,
            )
            if n_key == sig_key:
                matched = node
                break

    obs_entries = dedupe_str_list(merged_state.get("observed_entries"))
    constraints = dedupe_str_list(merged_state.get("state_constraints"))
    summary = (merged_state.get("semantic_summary") or "").strip()

    if matched is not None:
        matched["observed_entries"] = dedupe_str_list((matched.get("observed_entries") or []) + obs_entries)
        matched["state_constraints"] = dedupe_str_list((matched.get("state_constraints") or []) + constraints)
        if summary:
            matched["semantic_summary"] = summary
        if merged_state.get("is_entry"):
            matched["is_entry"] = True
        matched["last_verified_at"] = now
        # Merge any newly discovered key_texts into signature
        m_sig = extract_signature(matched)
        m_sig["key_texts"] = sorted(dedupe_str_list(m_sig.get("key_texts", []) + signature.get("key_texts", [])))
        matched["signature"] = m_sig
        stats["updated_nodes"] += 1
        return matched["id"]

    existing_ids = {n.get("id", "") for n in nodes}
    node_id = generate_node_id(existing_ids, activity, overlay_type, signature, preferred_id=explicit_id)
    new_node: Dict[str, Any] = {
        "id": node_id,
        "package": package,
        "activity": activity,
        "is_entry": bool(merged_state.get("is_entry", False)),
        "overlay_type": overlay_type,
        "signature": signature,
        "semantic_summary": summary,
        "observed_entries": obs_entries,
        "state_constraints": constraints,
        "first_seen_version": app_version or "",
        "last_verified_at": now,
    }
    nodes.append(new_node)
    stats["added_nodes"] += 1
    return node_id


def cmd_merge(args: argparse.Namespace) -> int:
    graph_path = Path(args.graph)
    exp_path = Path(args.exploration)
    if not exp_path.exists():
        print("Exploration file not found: {}".format(exp_path), file=sys.stderr)
        return 1

    try:
        exploration = load_json_file(exp_path)
    except Exception as exc:
        print("Failed to read exploration file {}: {}".format(exp_path, exc), file=sys.stderr)
        return 2
    app_info = exploration.get("app") or {}
    package = (app_info.get("package") or "").strip()
    if not package:
        print("Exploration file is missing app.package", file=sys.stderr)
        return 1

    app_name = (app_info.get("name") or "").strip()
    app_version = str(app_info.get("version") or "").strip()
    now = utc_now_iso()

    meta_by_key: Dict[str, Dict[str, Any]] = {}
    if args.node_meta:
        meta_raw = load_json_file(Path(args.node_meta))
        if isinstance(meta_raw.get("nodes"), dict):
            meta_by_key = meta_raw["nodes"]
        else:
            meta_by_key = meta_raw

    stats = {
        "added_nodes": 0,
        "updated_nodes": 0,
        "added_edges": 0,
        "updated_edges": 0,
        "stale_downgraded_edges": 0,
        "skipped_steps": 0,
    }

    if graph_path.exists():
        try:
            graph = load_json_file(graph_path)
        except Exception as exc:
            print("Failed to read navigation graph {}: {}".format(graph_path, exc), file=sys.stderr)
            return 2
        existing_pkg = (graph.get("app") or {}).get("package")
        if existing_pkg and existing_pkg != package:
            print(
                "Package mismatch: graph is for '{}', exploration is for '{}'".format(existing_pkg, package),
                file=sys.stderr,
            )
            return 1
    else:
        graph = empty_graph(package=package, name=app_name, version=app_version)

    graph_app = graph.setdefault("app", {})
    graph_app["package"] = package
    if app_name:
        graph_app["name"] = app_name

    old_version = str(graph_app.get("last_seen_version") or "").strip()
    if app_version and old_version and app_version != old_version:
        for edge in graph.get("edges") or []:
            if edge.get("status", "verified") == "verified" and edge.get("app_version") != app_version:
                edge["status"] = "stale"
                stats["stale_downgraded_edges"] += 1
    if app_version:
        graph_app["last_seen_version"] = app_version

    exp_ref = args.exploration_ref or str(exp_path)
    entry_ids: List[str] = dedupe_str_list(graph.get("entry_node_ids"))
    edges: List[Dict[str, Any]] = graph.setdefault("edges", [])
    existing_edge_ids: Set[str] = {e.get("id", "") for e in edges}

    def _node_by_id(nid: Optional[str]) -> Optional[Dict[str, Any]]:
        if not nid:
            return None
        for n in graph.get("nodes") or []:
            if n.get("id") == nid:
                return n
        return None

    def _can_inherit_previous_node(before: Dict[str, Any], prev_node: Optional[Dict[str, Any]]) -> bool:
        if not prev_node or before.get("node_id"):
            return False
        b_pkg = (before.get("package") or package or "").strip()
        b_act = normalize_activity(b_pkg, before.get("activity"))
        p_pkg = (prev_node.get("package") or "").strip()
        p_act = normalize_activity(p_pkg, prev_node.get("activity"))
        if not b_pkg or not b_act or b_pkg != p_pkg or b_act != p_act:
            return False
        b_overlay = before.get("overlay_type")
        if b_overlay is not None and str(b_overlay).strip() != str(prev_node.get("overlay_type") or "").strip():
            return False
        b_sig = extract_signature(before)
        p_sig = extract_signature(prev_node)
        if b_sig.get("title") and p_sig.get("title") and b_sig["title"] != p_sig["title"]:
            return False
        if b_sig.get("selected_tab") and p_sig.get("selected_tab") and b_sig["selected_tab"] != p_sig["selected_tab"]:
            return False
        # Only inherit when before omitted overlay/signature details (subset of prev_node)
        b_rids = set(b_sig.get("key_resource_ids") or [])
        p_rids = set(p_sig.get("key_resource_ids") or [])
        if b_rids and p_rids and not b_rids.issubset(p_rids):
            return False
        return True

    last_after_node_id: Optional[str] = None

    for step in exploration.get("steps") or []:
        if not isinstance(step, dict):
            stats["skipped_steps"] += 1
            continue
        outcome = step.get("outcome")
        if isinstance(outcome, dict):
            status_val = outcome.get("status")
        else:
            status_val = outcome
        if status_val != "success":
            stats["skipped_steps"] += 1
            continue

        action = step.get("action") or {}
        action_type = str(action.get("type") or "").strip().lower()
        if not action_type or action_type in IGNORED_ACTION_TYPES:
            if action_type in IGNORED_ACTION_TYPES:
                last_after_node_id = None
            stats["skipped_steps"] += 1
            continue

        after_state = step.get("after") or {}
        if action_type in LAUNCH_ACTION_TYPES:
            after_copy = dict(after_state)
            after_copy["is_entry"] = True
            entry_node_id = find_or_upsert_node(
                graph, after_copy, package, app_version, now, meta_by_key, stats
            )
            if entry_node_id and entry_node_id not in entry_ids:
                entry_ids.append(entry_node_id)
            last_after_node_id = entry_node_id
            continue

        before_state = step.get("before") or {}
        prev_node = _node_by_id(last_after_node_id)
        if _can_inherit_previous_node(before_state, prev_node):
            from_id = last_after_node_id
        else:
            from_id = find_or_upsert_node(graph, before_state, package, app_version, now, meta_by_key, stats)
        to_id = find_or_upsert_node(graph, after_state, package, app_version, now, meta_by_key, stats)
        last_after_node_id = to_id or last_after_node_id
        if not from_id or not to_id or from_id == to_id:
            stats["skipped_steps"] += 1
            continue

        reusable = bool(step.get("reusable", True))
        if step.get("is_one_time_init"):
            reusable = False
        reused_edge_id = step.get("reused_from_edge_id")
        act_key = canonical_action_key(action)

        matched_edge: Optional[Dict[str, Any]] = None
        if reused_edge_id:
            for e in edges:
                if e.get("id") == reused_edge_id:
                    matched_edge = e
                    break
        if matched_edge is None:
            for e in edges:
                if (
                    e.get("from_node_id") == from_id
                    and e.get("to_node_id") == to_id
                    and canonical_action_key(e.get("action") or {}) == act_key
                ):
                    matched_edge = e
                    break

        step_preconds = dedupe_str_list(step.get("preconditions"))
        label = (step.get("label") or action.get("label") or "").strip()
        if not label:
            sel = action.get("selector")
            if isinstance(sel, dict) and sel:
                first_k, first_v = next(iter(sel.items()))
                label = "{} {}={}".format(action_type, first_k, first_v)
            else:
                label = action_type

        if matched_edge is not None:
            matched_edge["status"] = "verified"
            matched_edge["fail_count"] = 0
            matched_edge["success_count"] = int(matched_edge.get("success_count") or 0) + 1
            matched_edge["last_verified_at"] = now
            if app_version:
                matched_edge["app_version"] = app_version
            matched_edge["reusable"] = matched_edge.get("reusable", True) and reusable
            matched_edge["preconditions"] = dedupe_str_list(
                (matched_edge.get("preconditions") or []) + step_preconds
            )
            matched_edge["source_explorations"] = dedupe_str_list(
                (matched_edge.get("source_explorations") or []) + [exp_ref]
            )
            if label and not matched_edge.get("label"):
                matched_edge["label"] = label
            stats["updated_edges"] += 1
        else:
            base_eid = slugify("e_{}_to_{}".format(from_id, to_id))
            eid = base_eid
            idx = 2
            while eid in existing_edge_ids:
                eid = "{}_{}".format(base_eid, idx)
                idx += 1
            existing_edge_ids.add(eid)
            new_edge: Dict[str, Any] = {
                "id": eid,
                "from_node_id": from_id,
                "to_node_id": to_id,
                "label": label,
                "action": action,
                "reusable": reusable,
                "preconditions": step_preconds,
                "status": "verified",
                "app_version": app_version or "",
                "last_verified_at": now,
                "success_count": 1,
                "fail_count": 0,
                "source_explorations": [exp_ref],
            }
            edges.append(new_edge)
            stats["added_edges"] += 1

    graph["entry_node_ids"] = entry_ids
    graph["updated_at"] = now
    atomic_write_json(graph_path, graph)
    print(json.dumps(stats, ensure_ascii=False))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Kea2 semantic navigation graph helper tool")
    sub = parser.add_subparsers(dest="command", required=True)

    p_sum = sub.add_parser("summarize", help="Print a compact summary of the navigation graph")
    p_sum.add_argument("--graph", required=True, help="Path to nav_graph.json")
    p_sum.add_argument("--include-broken", action="store_true", help="Include broken and non-reusable edges")
    p_sum.set_defaults(func=cmd_summarize)

    p_path = sub.add_parser("path", help="Find shortest reusable path to a target node")
    p_path.add_argument("--graph", required=True, help="Path to nav_graph.json")
    p_path.add_argument("--to", required=True, help="Target anchor node id")
    p_path.add_argument("--from", dest="from_node", default=None, help="Optional start node id (defaults to entry_node_ids)")
    p_path.add_argument("--verified-only", action="store_true", help="Disallow stale edges")
    p_path.add_argument("--avoid-constraints", default="", help="Comma-separated constraints/preconditions to avoid")
    p_path.add_argument("--max-hops", type=int, default=15, help="Maximum hops to search (default: 15)")
    p_path.set_defaults(func=cmd_path)

    p_replay = sub.add_parser("replay", help="Fast-forward a reusable path in one uiautomator2 session with lightweight verification")
    p_replay.add_argument("--graph", required=True, help="Path to nav_graph.json")
    p_replay.add_argument("--to", required=True, help="Target anchor node id")
    p_replay.add_argument("--from", dest="from_node", default=None, help="Optional start node id")
    p_replay.add_argument("--serial", default=None, help="Device serial for uiautomator2.connect")
    p_replay.add_argument("--verified-only", action="store_true", help="Disallow stale edges")
    p_replay.add_argument("--avoid-constraints", default="", help="Comma-separated constraints/preconditions to avoid")
    p_replay.add_argument("--max-hops", type=int, default=15, help="Maximum hops to search (default: 15)")
    p_replay.add_argument("--skip-launch", action="store_true", help="Skip app_stop/app_start if app is already at entry")
    p_replay.add_argument("--launch-wait", type=float, default=1.5, help="Seconds to wait after default launch")
    p_replay.add_argument("--timeout", type=float, default=3.0, help="Per-action selector wait timeout in seconds")
    p_replay.add_argument("--verify-timeout", type=float, default=2.0, help="Per-hop lightweight verification timeout in seconds")
    p_replay.add_argument("--version", default="", help="Observed app version")
    p_replay.add_argument("--broken-threshold", type=int, default=2, help="Consecutive failures before marking broken")
    p_replay.set_defaults(func=cmd_replay)

    p_mark = sub.add_parser("mark-edge", help="Update an edge verification result")
    p_mark.add_argument("--graph", required=True, help="Path to nav_graph.json")
    p_mark.add_argument("--edge", required=True, help="Edge id to update")
    p_mark.add_argument("--result", choices=["ok", "fail"], required=True, help="Fast-forward check result")
    p_mark.add_argument("--version", default="", help="Observed app version")
    p_mark.add_argument("--broken-threshold", type=int, default=2, help="Consecutive failures before marking broken")
    p_mark.set_defaults(func=cmd_mark_edge)

    p_merge = sub.add_parser("merge", help="Merge verified transitions from exploration.json into nav_graph.json")
    p_merge.add_argument("--graph", required=True, help="Path to nav_graph.json")
    p_merge.add_argument("--exploration", required=True, help="Path to exploration.json")
    p_merge.add_argument("--node-meta", default=None, help="Optional JSON file with semantic summaries / observed_entries")
    p_merge.add_argument("--exploration-ref", default=None, help="Optional relative reference recorded in source_explorations")
    p_merge.set_defaults(func=cmd_merge)

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    sys.exit(main())
