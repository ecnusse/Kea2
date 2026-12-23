#!/usr/bin/env python3
"""Read-only page inspection, offline validation, and Activity list helper for kea2-blacklisting."""

from __future__ import annotations

import argparse
import ast
from contextlib import redirect_stdout
import importlib.util
import inspect
import io
import json
import os
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

UNSUPPORTED_KWARGS = {
    "instance",
    "textMatches",
    "classNameMatches",
    "descriptionMatches",
    "packageNameMatches",
    "resourceIdMatches",
}

UNSUPPORTED_METHODS = {
    "left",
    "right",
    "up",
    "down",
    "child_by_text",
    "child_by_description",
    "child_by_instance",
    "parent",
}

PLACEHOLDER_ACTIVITY_PREFIXES = (
    "com.ss.android.xxx.",
    "com.bytedance.xxxx.",
)


def normalize_activity(package: str, activity: str) -> str:
    """Expand relative Activity names (starting with '.') using package."""
    act = (activity or "").strip()
    pkg = (package or "").strip()
    if not act:
        return ""
    if act.startswith(".") and pkg:
        return pkg + act
    if "." not in act and pkg:
        return f"{pkg}.{act}"
    return act


def is_placeholder_activity(entry: str) -> bool:
    return any(entry.startswith(prefix) for prefix in PLACEHOLDER_ACTIVITY_PREFIXES)


def _parse_xml_root(xml_text: str):
    try:
        from lxml import etree  # type: ignore

        return etree.fromstring(xml_text.encode("utf-8"))
    except ImportError:
        import xml.etree.ElementTree as ET

        return ET.fromstring(xml_text.encode("utf-8"))


def _count_descendant_nodes(elem: Any) -> int:
    total = 0
    for child in elem:
        if getattr(child, "tag", None) == "node":
            total += 1 + _count_descendant_nodes(child)
        else:
            total += _count_descendant_nodes(child)
    return total


def summarize_hierarchy_xml(
    xml_text: str,
    search: Optional[str] = None,
    include_all: bool = False,
) -> Dict[str, Any]:
    """Parse hierarchy XML into a compact list of UI nodes for agent inspection."""
    root = _parse_xml_root(xml_text)
    all_nodes: List[Dict[str, Any]] = []
    counter = [0]

    def walk(elem: Any, depth: int, parent_id: Optional[str]) -> int:
        if getattr(elem, "tag", None) != "node":
            desc = 0
            for child in elem:
                desc += walk(child, depth, parent_id)
            return desc

        node_id = f"n{counter[0]}"
        counter[0] += 1

        direct_children = [c for c in elem if getattr(c, "tag", None) == "node"]
        rec: Dict[str, Any] = {
            "node_id": node_id,
            "parent_id": parent_id,
            "depth": depth,
            "child_count": len(direct_children),
            "descendant_count": 0,
            "class": elem.get("class", ""),
            "resource_id": elem.get("resource-id", ""),
            "text": elem.get("text", ""),
            "content_desc": elem.get("content-desc", ""),
            "package": elem.get("package", ""),
            "bounds": elem.get("bounds", ""),
            "index": elem.get("index", ""),
            "clickable": elem.get("clickable", "false") == "true",
            "scrollable": elem.get("scrollable", "false") == "true",
            "checkable": elem.get("checkable", "false") == "true",
            "checked": elem.get("checked", "false") == "true",
            "enabled": elem.get("enabled", "true") == "true",
        }
        all_nodes.append(rec)

        desc_total = 0
        for child in direct_children:
            desc_total += 1 + walk(child, depth + 1, node_id)
        rec["descendant_count"] = desc_total
        return desc_total

    walk(root, 0, None)

    search_lower = (search or "").strip().lower()
    filtered: List[Dict[str, Any]] = []
    for node in all_nodes:
        if search_lower:
            haystack = " ".join(
                [
                    node["text"],
                    node["content_desc"],
                    node["resource_id"],
                    node["class"],
                ]
            ).lower()
            if search_lower not in haystack:
                continue
        elif not include_all:
            interesting = bool(
                node["text"]
                or node["content_desc"]
                or node["resource_id"]
                or node["clickable"]
                or node["scrollable"]
                or node["checkable"]
                or node["child_count"] >= 2
            )
            if not interesting:
                continue

        compact: Dict[str, Any] = {
            "node_id": node["node_id"],
            "parent_id": node["parent_id"],
            "depth": node["depth"],
            "child_count": node["child_count"],
            "descendant_count": node["descendant_count"],
            "class": node["class"],
            "bounds": node["bounds"],
        }
        if node["resource_id"]:
            compact["resource_id"] = node["resource_id"]
        if node["text"]:
            compact["text"] = node["text"]
        if node["content_desc"]:
            compact["content_desc"] = node["content_desc"]
        if node["clickable"]:
            compact["clickable"] = True
        if node["scrollable"]:
            compact["scrollable"] = True
        if node["checkable"]:
            compact["checkable"] = True
            compact["checked"] = node["checked"]
        if not node["enabled"]:
            compact["enabled"] = False
        filtered.append(compact)

    return {
        "total_nodes": len(all_nodes),
        "returned_nodes": len(filtered),
        "nodes": filtered,
    }


def _contains_xpath_call(node: ast.AST) -> bool:
    for sub in ast.walk(node):
        if isinstance(sub, ast.Call) and isinstance(sub.func, ast.Attribute):
            if sub.func.attr == "xpath":
                return True
    return False


def analyze_widget_block_ast(source: str) -> Tuple[List[str], List[str]]:
    """Statically inspect widget.block.py AST for syntax and unsupported Kea2 selectors."""
    errors: List[str] = []
    warnings: List[str] = []

    try:
        tree = ast.parse(source)
    except SyntaxError as exc:
        errors.append(f"SyntaxError at line {exc.lineno}: {exc.msg}")
        return errors, warnings

    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            for kw in node.keywords:
                if kw.arg in UNSUPPORTED_KWARGS:
                    errors.append(
                        f"Line {node.lineno}: unsupported selector keyword '{kw.arg}' "
                        f"is not supported in Kea2 widget.block.py"
                    )
            if isinstance(node.func, ast.Attribute):
                attr = node.func.attr
                if attr in UNSUPPORTED_METHODS:
                    errors.append(
                        f"Line {node.lineno}: unsupported selector method '.{attr}()' "
                        f"is not supported in Kea2 widget.block.py"
                    )
                if attr == "xpath" and _contains_xpath_call(node.func.value):
                    errors.append(
                        f"Line {node.lineno}: chained '.xpath().xpath()' "
                        f"is not supported in Kea2 widget.block.py"
                    )
        elif isinstance(node, ast.BinOp) and isinstance(node.op, (ast.BitAnd, ast.BitOr)):
            if _contains_xpath_call(node.left) or _contains_xpath_call(node.right):
                op_name = "&" if isinstance(node.op, ast.BitAnd) else "|"
                errors.append(
                    f"Line {node.lineno}: XPath logical operator '{op_name}' "
                    f"is not supported in Kea2 widget.block.py"
                )

    return errors, warnings


class _MockScriptDriver:
    def __init__(self, package: str = "", activity: str = ""):
        self._package = package
        self._activity = activity
        self.jsonrpc = None

    def app_current(self) -> Dict[str, str]:
        return {"package": self._package, "activity": self._activity}


def _describe_xml_node(elem: Any) -> Dict[str, Any]:
    info: Dict[str, Any] = {
        "class": elem.get("class", ""),
        "bounds": elem.get("bounds", ""),
        "subtree_node_count": _count_descendant_nodes(elem),
    }
    if elem.get("resource-id"):
        info["resource_id"] = elem.get("resource-id")
    if elem.get("text"):
        info["text"] = elem.get("text")
    if elem.get("content-desc"):
        info["content_desc"] = elem.get("content-desc")
    if elem.get("clickable") == "true":
        info["clickable"] = True
    return info


def validate_widget_block_file(
    file_path: Path,
    xml_path: Path,
    package: str = "",
    activity: str = "",
) -> Dict[str, Any]:
    """Offline-validate configs/widget.block.py against a captured hierarchy XML."""
    errors: List[str] = []
    warnings: List[str] = []
    functions_report: List[Dict[str, Any]] = []

    if not file_path.is_file():
        return {
            "ok": False,
            "errors": [f"widget.block.py not found: {file_path}"],
            "warnings": [],
            "functions": [],
        }
    if not xml_path.is_file():
        return {
            "ok": False,
            "errors": [f"hierarchy XML not found: {xml_path}"],
            "warnings": [],
            "functions": [],
        }

    source = file_path.read_text(encoding="utf-8")
    ast_errors, ast_warnings = analyze_widget_block_ast(source)
    errors.extend(ast_errors)
    warnings.extend(ast_warnings)

    if any(e.startswith("SyntaxError") for e in ast_errors):
        return {
            "ok": False,
            "errors": errors,
            "warnings": warnings,
            "functions": [],
        }

    try:
        from lxml import etree  # type: ignore
        from kea2.keaUtils import PRECONDITIONS_MARKER
        from kea2.u2Driver import (
            StaticU2UiObject,
            StaticXpathObject,
            U2StaticDevice,
            _HindenWidgetFilter,
        )
    except Exception as exc:
        errors.append(f"Failed to import Kea2 static validation engine: {exc}")
        return {
            "ok": False,
            "errors": errors,
            "warnings": warnings,
            "functions": [],
        }

    xml_bytes = xml_path.read_bytes()
    try:
        xml_root = etree.fromstring(xml_bytes)
        _HindenWidgetFilter(xml_root)
    except Exception as exc:
        errors.append(f"Failed to parse hierarchy XML: {exc}")
        return {
            "ok": False,
            "errors": errors,
            "warnings": warnings,
            "functions": [],
        }

    static_dev = U2StaticDevice(_MockScriptDriver(package=package, activity=activity))
    static_dev.xml = xml_root

    module_name = f"_kea2_validate_block_{os.getpid()}"
    try:
        spec = importlib.util.spec_from_file_location(module_name, str(file_path))
        if spec is None or spec.loader is None:
            raise RuntimeError(f"Could not create module spec for {file_path}")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
    except Exception as exc:
        errors.append(f"Failed to load {file_path}: {exc}")
        return {
            "ok": False,
            "errors": errors,
            "warnings": warnings,
            "functions": [],
        }

    for func_name, func in inspect.getmembers(mod, inspect.isfunction):
        if func.__module__ != mod.__name__:
            continue

        if func_name == "global_block_widgets":
            kind = "global_widget"
            is_global = True
        elif func_name == "global_block_tree":
            kind = "global_tree"
            is_global = True
        elif func_name.startswith("block_") and not func_name.startswith("block_tree_"):
            kind = "conditional_widget"
            is_global = False
        elif func_name.startswith("block_tree_"):
            kind = "conditional_tree"
            is_global = False
        else:
            if not func_name.startswith("_"):
                warnings.append(
                    f"Function '{func_name}' does not match Kea2 naming conventions "
                    f"(global_block_widgets, global_block_tree, block_*, block_tree_*) "
                    f"and will be ignored at runtime."
                )
            continue

        preconds = getattr(func, PRECONDITIONS_MARKER, None)
        if is_global:
            precond_passed = True
            has_precondition = False
        else:
            if preconds is None:
                warnings.append(
                    f"Function '{func_name}' has no @precondition; Kea2 will treat it as globally active."
                )
                precond_passed = True
                has_precondition = False
            else:
                has_precondition = True
                try:
                    precond_passed = all(bool(p(static_dev)) for p in preconds)
                except Exception as exc:
                    precond_passed = False
                    errors.append(f"Error evaluating @precondition for '{func_name}': {exc}")

        selector_results: List[Dict[str, Any]] = []
        try:
            raw_widgets = func(static_dev)
            widgets = raw_widgets if isinstance(raw_widgets, list) else [raw_widgets]
        except Exception as exc:
            errors.append(f"Error executing '{func_name}(d)': {exc}")
            widgets = []

        for idx, w in enumerate(widgets):
            if not isinstance(w, (StaticU2UiObject, StaticXpathObject)):
                errors.append(
                    f"Function '{func_name}' item #{idx} is {type(w).__name__}, "
                    f"expected StaticU2UiObject or StaticXpathObject."
                )
                continue

            with redirect_stdout(io.StringIO()):
                xpath = w.selector_to_xpath(w.selector)
            if xpath == "//error":
                errors.append(
                    f"Function '{func_name}' item #{idx} failed selector_to_xpath conversion ('//error')."
                )
                selector_results.append(
                    {
                        "index": idx,
                        "xpath": xpath,
                        "valid": False,
                        "matched_count": 0,
                        "matched_nodes": [],
                    }
                )
                continue

            try:
                matched = xml_root.xpath(xpath)
            except Exception as exc:
                errors.append(
                    f"Function '{func_name}' item #{idx} produced invalid XPath '{xpath}': {exc}"
                )
                matched = []

            selector_results.append(
                {
                    "index": idx,
                    "xpath": xpath,
                    "valid": True,
                    "matched_count": len(matched),
                    "matched_nodes": [_describe_xml_node(m) for m in matched[:20]],
                }
            )

        functions_report.append(
            {
                "name": func_name,
                "kind": kind,
                "has_precondition": has_precondition,
                "precondition_passed": precond_passed,
                "selector_count": len(selector_results),
                "selectors": selector_results,
            }
        )

    return {
        "ok": len(errors) == 0,
        "file": str(file_path),
        "xml": str(xml_path),
        "package": package,
        "activity": activity,
        "errors": errors,
        "warnings": warnings,
        "functions": functions_report,
    }


def update_activity_list_file(
    file_path: Path,
    add_entries: Sequence[str] = (),
    remove_entries: Sequence[str] = (),
    drop_placeholders: bool = False,
    dry_run: bool = False,
) -> Dict[str, Any]:
    """Incrementally add/remove full Activity class names in abl.strings or awl.strings."""
    errors: List[str] = []
    existing: List[str] = []
    if file_path.is_file():
        for raw_line in file_path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if line and line not in existing:
                existing.append(line)

    removed_placeholders: List[str] = []
    if drop_placeholders:
        kept: List[str] = []
        for entry in existing:
            if is_placeholder_activity(entry):
                removed_placeholders.append(entry)
            else:
                kept.append(entry)
        existing = kept

    removed: List[str] = []
    remove_set = {r.strip() for r in remove_entries if r.strip()}
    if remove_set:
        kept = []
        for entry in existing:
            if entry in remove_set:
                removed.append(entry)
            else:
                kept.append(entry)
        existing = kept

    added: List[str] = []
    already_present: List[str] = []
    for raw_add in add_entries:
        entry = raw_add.strip()
        if not entry:
            continue
        if any(ch.isspace() for ch in entry):
            errors.append(f"Invalid Activity name (contains whitespace): '{entry}'")
            continue
        if entry.startswith(".") or "." not in entry:
            errors.append(
                f"Activity name must be a full class name (not relative): '{entry}'"
            )
            continue
        if entry in existing:
            already_present.append(entry)
        else:
            existing.append(entry)
            added.append(entry)

    if errors:
        return {
            "ok": False,
            "file": str(file_path),
            "errors": errors,
            "added": [],
            "already_present": already_present,
            "removed": [],
            "removed_placeholders": [],
            "entries": existing,
        }

    if not dry_run:
        file_path.parent.mkdir(parents=True, exist_ok=True)
        content = "\n".join(existing) + ("\n" if existing else "")
        file_path.write_text(content, encoding="utf-8")

    return {
        "ok": True,
        "file": str(file_path),
        "dry_run": dry_run,
        "added": added,
        "already_present": already_present,
        "removed": removed,
        "removed_placeholders": removed_placeholders,
        "entries": existing,
    }


def cmd_inspect(args: argparse.Namespace) -> int:
    try:
        import adbutils  # type: ignore
        import uiautomator2 as u2  # type: ignore
    except Exception as exc:
        print(
            json.dumps(
                {"ok": False, "error": f"Failed to import uiautomator2/adbutils: {exc}"},
                ensure_ascii=False,
                indent=2,
            )
        )
        return 1

    devices = [d.serial for d in adbutils.adb.device_list()]
    serial = args.serial
    if not serial:
        if len(devices) == 0:
            print(
                json.dumps(
                    {"ok": False, "error": "no_device_connected", "devices": []},
                    ensure_ascii=False,
                    indent=2,
                )
            )
            return 1
        if len(devices) > 1:
            print(
                json.dumps(
                    {"ok": False, "error": "multiple_devices", "devices": devices},
                    ensure_ascii=False,
                    indent=2,
                )
            )
            return 2
        serial = devices[0]

    out_dir = Path(args.out_dir) if args.out_dir else Path(tempfile.mkdtemp(prefix="kea2_blacklist_"))
    out_dir.mkdir(parents=True, exist_ok=True)

    try:
        d = u2.connect(serial)
        current = d.app_current() or {}
        package = current.get("package", "")
        raw_activity = current.get("activity", "")
        full_activity = normalize_activity(package, raw_activity)
        xml_text = d.dump_hierarchy(compressed=False)

        xml_path = out_dir / "hierarchy.xml"
        xml_path.write_text(xml_text, encoding="utf-8")

        screenshot_path: Optional[str] = None
        if args.screenshot:
            shot_file = out_dir / "screenshot.png"
            d.screenshot(str(shot_file))
            screenshot_path = str(shot_file)
    except Exception as exc:
        print(
            json.dumps(
                {"ok": False, "serial": serial, "error": f"Device inspection failed: {exc}"},
                ensure_ascii=False,
                indent=2,
            )
        )
        return 1

    summary = summarize_hierarchy_xml(
        xml_text,
        search=args.search,
        include_all=args.include_all,
    )
    payload = {
        "ok": True,
        "serial": serial,
        "package": package,
        "raw_activity": raw_activity,
        "activity": full_activity,
        "xml_path": str(xml_path),
        "screenshot_path": screenshot_path,
        "summary": summary,
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


def cmd_summarize_xml(args: argparse.Namespace) -> int:
    xml_path = Path(args.xml)
    if not xml_path.is_file():
        print(
            json.dumps(
                {"ok": False, "error": f"XML file not found: {xml_path}"},
                ensure_ascii=False,
                indent=2,
            )
        )
        return 1
    xml_text = xml_path.read_text(encoding="utf-8")
    summary = summarize_hierarchy_xml(
        xml_text,
        search=args.search,
        include_all=args.include_all,
    )
    print(json.dumps({"ok": True, "xml": str(xml_path), "summary": summary}, ensure_ascii=False, indent=2))
    return 0


def cmd_validate(args: argparse.Namespace) -> int:
    result = validate_widget_block_file(
        file_path=Path(args.file),
        xml_path=Path(args.xml),
        package=args.package or "",
        activity=args.activity or "",
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["ok"] else 1


def cmd_update_activity_list(args: argparse.Namespace) -> int:
    result = update_activity_list_file(
        file_path=Path(args.file),
        add_entries=args.add or [],
        remove_entries=args.remove or [],
        drop_placeholders=args.drop_placeholders,
        dry_run=args.dry_run,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["ok"] else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Helper tool for kea2-blacklisting skill (inspect, summarize-xml, validate, update-activity-list)."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_inspect = sub.add_parser("inspect", help="Read-only inspection of the current foreground Android page.")
    p_inspect.add_argument("--serial", help="ADB device serial.")
    p_inspect.add_argument("--out-dir", help="Directory to store hierarchy.xml and optional screenshot.png.")
    p_inspect.add_argument("--screenshot", action="store_true", help="Also capture screenshot.png.")
    p_inspect.add_argument("--search", help="Filter summarized nodes by substring.")
    p_inspect.add_argument("--include-all", action="store_true", help="Include all XML nodes without filtering.")
    p_inspect.set_defaults(func=cmd_inspect)

    p_sum = sub.add_parser("summarize-xml", help="Summarize a saved UI hierarchy XML file offline.")
    p_sum.add_argument("--xml", required=True, help="Path to hierarchy XML file.")
    p_sum.add_argument("--search", help="Filter summarized nodes by substring.")
    p_sum.add_argument("--include-all", action="store_true", help="Include all XML nodes without filtering.")
    p_sum.set_defaults(func=cmd_summarize_xml)

    p_val = sub.add_parser("validate", help="Offline-validate configs/widget.block.py against a hierarchy XML.")
    p_val.add_argument("--file", required=True, help="Path to configs/widget.block.py.")
    p_val.add_argument("--xml", required=True, help="Path to captured hierarchy.xml.")
    p_val.add_argument("--package", default="", help="Mocked current package name for d.app_current().")
    p_val.add_argument("--activity", default="", help="Mocked current full Activity name for d.app_current().")
    p_val.set_defaults(func=cmd_validate)

    p_act = sub.add_parser("update-activity-list", help="Incrementally update configs/abl.strings or configs/awl.strings.")
    p_act.add_argument("--file", required=True, help="Path to abl.strings or awl.strings.")
    p_act.add_argument("--add", action="append", default=[], help="Full Activity class name to add (repeatable).")
    p_act.add_argument("--remove", action="append", default=[], help="Activity class name to remove (repeatable).")
    p_act.add_argument(
        "--drop-placeholders",
        action="store_true",
        help="Remove default Kea2/Fastbot placeholder entries (com.ss.android.xxx.*, com.bytedance.xxxx.*).",
    )
    p_act.add_argument("--dry-run", action="store_true", help="Preview changes without writing the file.")
    p_act.set_defaults(func=cmd_update_activity_list)

    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
