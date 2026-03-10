#!/usr/bin/env python3
import argparse
import json
import re
import sys

ALLOWED_TEMPLATES = {"SCM", "DEV", "ReadOnly"}


def normalize_folder(folder: str) -> str:
    folder = folder.strip().strip("/")
    if not folder:
        raise ValueError("folder path is required")
    parts = [p.strip() for p in folder.split("/") if p.strip()]
    if not parts:
        raise ValueError("folder path is required")
    invalid = [p for p in parts if not re.fullmatch(r"[A-Z0-9_-]+", p)]
    if invalid:
        raise ValueError(
            "folder segments must use uppercase English naming with digits/_/- only: "
            + ", ".join(invalid)
        )
    return "_".join(parts)


def build_role(folder: str, template: str) -> dict:
    if template not in ALLOWED_TEMPLATES:
        raise ValueError("template must be one of: SCM, DEV, ReadOnly")
    normalized = normalize_folder(folder)
    role_name = f"{normalized}_{template}"
    return {
        "folder": folder.strip().strip("/"),
        "normalizedFolder": normalized,
        "template": template,
        "roleName": role_name,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate Jenkins item role names from folder path and template")
    parser.add_argument("--folder", required=True, help="Folder path, e.g. OPS/API")
    parser.add_argument("--template", required=True, help="SCM, DEV, or ReadOnly")
    parser.add_argument("--pretty", action="store_true", help="Pretty-print JSON")
    args = parser.parse_args()

    try:
        result = build_role(args.folder, args.template)
    except ValueError as e:
        print(json.dumps({"ok": False, "error": str(e)}, ensure_ascii=False, indent=2), file=sys.stderr)
        sys.exit(2)

    if args.pretty:
        print(json.dumps({"ok": True, **result}, ensure_ascii=False, indent=2))
    else:
        print(json.dumps({"ok": True, **result}, ensure_ascii=False))
