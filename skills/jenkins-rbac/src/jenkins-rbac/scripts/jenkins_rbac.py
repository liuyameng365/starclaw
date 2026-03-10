#!/usr/bin/env python3
import argparse
import base64
import json
import os
import re
import sys
import urllib.parse
import urllib.request
from typing import Any, Dict, Optional

ALLOWED_TEMPLATES = {"SCM", "DEV", "ReadOnly"}
ROLE_TYPE = "projectRoles"


def getenv_required(name: str) -> str:
    value = os.environ.get(name)
    if not value:
        raise SystemExit(f"Missing required environment variable: {name}")
    return value.rstrip("/") if name == "JENKINS_URL" else value


def auth_headers() -> Dict[str, str]:
    user = getenv_required("JENKINS_USER")
    token = getenv_required("JENKINS_API_TOKEN")
    raw = f"{user}:{token}".encode()
    return {
        "Authorization": "Basic " + base64.b64encode(raw).decode(),
        "Accept": "application/json",
    }


def build_url(path: str, params: Optional[Dict[str, Any]] = None) -> str:
    base = getenv_required("JENKINS_URL")
    if params:
        return f"{base}{path}?{urllib.parse.urlencode(params)}"
    return f"{base}{path}"


def request_json(path: str, params: Optional[Dict[str, Any]] = None) -> Any:
    req = urllib.request.Request(build_url(path, params), headers=auth_headers(), method="GET")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8", "ignore") or "{}")


def get_crumb() -> Dict[str, str]:
    req = urllib.request.Request(build_url("/crumbIssuer/api/json"), headers=auth_headers(), method="GET")
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.loads(r.read().decode("utf-8", "ignore") or "{}")
        field = data.get("crumbRequestField")
        crumb = data.get("crumb")
        if not field or not crumb:
            return {}
        return {field: crumb}


def post_form(path: str, data: Dict[str, Any]) -> Dict[str, Any]:
    payload = urllib.parse.urlencode({k: str(v) for k, v in data.items()}).encode()
    headers = auth_headers()
    headers.update(get_crumb())
    headers["Content-Type"] = "application/x-www-form-urlencoded"
    req = urllib.request.Request(build_url(path), data=payload, headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=30) as r:
        body = r.read().decode("utf-8", "ignore")
        if not body.strip():
            return {"ok": True, "status": r.status}
        try:
            return json.loads(body)
        except Exception:
            return {"ok": True, "status": r.status, "raw": body}


def normalize_folder(folder: str) -> str:
    folder = folder.strip().strip("/")
    if not folder:
        raise ValueError("folder path is required")
    parts = [p.strip() for p in folder.split("/") if p.strip()]
    invalid = [p for p in parts if not re.fullmatch(r"[A-Z0-9_-]+", p)]
    if invalid:
        raise ValueError("folder segments must use uppercase English naming with digits/_/- only: " + ", ".join(invalid))
    return "/".join(parts)


def role_name(folder: str, template: str) -> str:
    if template not in ALLOWED_TEMPLATES:
        raise ValueError("template must be one of: SCM, DEV, ReadOnly")
    return normalize_folder(folder).replace("/", "_") + f"_{template}"


def folder_pattern(folder: str) -> str:
    folder = normalize_folder(folder)
    parts = [re.escape(p) for p in folder.split("/")]

    expr = parts[-1] + r"($|/.*)"
    for part in reversed(parts[:-1]):
        expr = part + r"($|/" + expr + r")"
    return "^" + expr


def cmd_templates(_: argparse.Namespace):
    out = {}
    for name in sorted(ALLOWED_TEMPLATES):
        try:
            out[name] = request_json("/role-strategy/strategy/getTemplate", {"name": name})
        except Exception as e:
            out[name] = {"ok": False, "error": str(e)}
    print(json.dumps(out, ensure_ascii=False, indent=2))


def cmd_role_info(args: argparse.Namespace):
    print(json.dumps(request_json("/role-strategy/strategy/getRole", {"type": ROLE_TYPE, "roleName": args.role}), ensure_ascii=False, indent=2))


def cmd_roles(_: argparse.Namespace):
    print(json.dumps(request_json("/role-strategy/strategy/getAllRoles", {"type": ROLE_TYPE}), ensure_ascii=False, indent=2))


def cmd_assignments(_: argparse.Namespace):
    print(json.dumps(request_json("/role-strategy/strategy/getRoleAssignments", {"type": ROLE_TYPE}), ensure_ascii=False, indent=2))


def ancestor_covers(folder: str):
    folder = normalize_folder(folder)
    parts = folder.split("/")
    covers = []
    for i in range(len(parts)):
        prefix = "/".join(parts[: i + 1])
        covers.append(prefix if i < len(parts) - 1 else prefix + "/...")
    if len(parts) == 1:
        covers = [parts[0], parts[0] + "/..."]
    return covers


def cmd_plan(args: argparse.Namespace):
    folder = normalize_folder(args.folder)
    role = role_name(folder, args.template)
    print(json.dumps({
        "folder": folder,
        "template": args.template,
        "roleName": role,
        "pattern": folder_pattern(folder),
        "visibilityMode": "ancestors-and-target-subtree",
        "covers": ancestor_covers(folder),
        "action": "assign-existing-role" if args.exists else "create-role-then-assign-user",
        "user": args.user,
    }, ensure_ascii=False, indent=2))


def role_drift_info(role_data: dict, expected_pattern: str, expected_template: str):
    actual_pattern = role_data.get("pattern")
    actual_template = role_data.get("template")
    drift = {
        "patternMatches": actual_pattern == expected_pattern,
        "templateMatches": actual_template == expected_template,
        "actualPattern": actual_pattern,
        "expectedPattern": expected_pattern,
        "actualTemplate": actual_template,
        "expectedTemplate": expected_template,
    }
    drift["hasDrift"] = not (drift["patternMatches"] and drift["templateMatches"])
    return drift


def cmd_ensure_role(args: argparse.Namespace):
    folder = normalize_folder(args.folder)
    role = role_name(folder, args.template)
    pattern = folder_pattern(folder)
    existing = request_json("/role-strategy/strategy/getAllRoles", {"type": ROLE_TYPE})
    if role in existing:
        role_info = request_json("/role-strategy/strategy/getRole", {"type": ROLE_TYPE, "roleName": role})
        drift = role_drift_info(role_info, pattern, args.template)
        print(json.dumps({"ok": True, "changed": False, "roleName": role, "pattern": pattern, "template": args.template, "drift": drift}, ensure_ascii=False, indent=2))
        return
    data = {
        "type": ROLE_TYPE,
        "roleName": role,
        "permissionIds": "hudson.model.Item.Read",
        "overwrite": "false",
        "pattern": pattern,
        "template": args.template,
    }
    result = post_form("/role-strategy/strategy/addRole", data)
    print(json.dumps({"ok": True, "changed": True, "roleName": role, "pattern": pattern, "template": args.template, "result": result}, ensure_ascii=False, indent=2))


def cmd_assign_user(args: argparse.Namespace):
    role = args.role or role_name(args.folder, args.template)
    result = post_form("/role-strategy/strategy/assignUserRole", {"type": ROLE_TYPE, "roleName": role, "user": args.user})
    print(json.dumps({"ok": True, "roleName": role, "user": args.user, "result": result}, ensure_ascii=False, indent=2))


def role_assignments(role: str):
    data = request_json("/role-strategy/strategy/getRole", {"type": ROLE_TYPE, "roleName": role})
    sids = data.get("sids", []) if isinstance(data, dict) else []
    users = [sid.get("sid") for sid in sids if sid.get("type") == "USER"]
    groups = [sid.get("sid") for sid in sids if sid.get("type") == "GROUP"]
    return {"users": users, "groups": groups}


def cmd_remove_role(args: argparse.Namespace):
    role = args.role or role_name(args.folder, args.template)
    assignments = role_assignments(role)
    if assignments["users"] or assignments["groups"]:
        print(json.dumps({
            "ok": False,
            "error": "role-still-assigned",
            "roleName": role,
            "assignedUsers": assignments["users"],
            "assignedGroups": assignments["groups"],
        }, ensure_ascii=False, indent=2))
        return
    result = post_form("/role-strategy/strategy/removeRoles", {"type": ROLE_TYPE, "roleNames": role})
    print(json.dumps({"ok": True, "roleName": role, "changed": True, "result": result}, ensure_ascii=False, indent=2))


def cmd_unassign_user(args: argparse.Namespace):
    role = args.role or role_name(args.folder, args.template)
    before = get_user_roles(args.user)
    already_missing = role not in before
    if already_missing:
        result = {"ok": True, "status": "already-unassigned"}
    else:
        result = post_form("/role-strategy/strategy/unassignUserRole", {"type": ROLE_TYPE, "roleName": role, "user": args.user})
    after = get_user_roles(args.user)
    print(json.dumps({
        "ok": True,
        "roleName": role,
        "user": args.user,
        "changed": not already_missing,
        "result": result,
        "userRolesBefore": before,
        "userRolesAfter": after,
        "hasRoleAfter": role in after,
    }, ensure_ascii=False, indent=2))


def cmd_assign_group(args: argparse.Namespace):
    role = args.role or role_name(args.folder, args.template)
    result = post_form("/role-strategy/strategy/assignGroupRole", {"type": ROLE_TYPE, "roleName": role, "group": args.group})
    print(json.dumps({"ok": True, "roleName": role, "group": args.group, "result": result}, ensure_ascii=False, indent=2))


def cmd_unassign_group(args: argparse.Namespace):
    role = args.role or role_name(args.folder, args.template)
    before = get_group_roles(args.group)
    already_missing = role not in before
    if already_missing:
        result = {"ok": True, "status": "already-unassigned"}
    else:
        result = post_form("/role-strategy/strategy/unassignGroupRole", {"type": ROLE_TYPE, "roleName": role, "group": args.group})
    after = get_group_roles(args.group)
    print(json.dumps({
        "ok": True,
        "roleName": role,
        "group": args.group,
        "changed": not already_missing,
        "result": result,
        "groupRolesBefore": before,
        "groupRolesAfter": after,
        "hasRoleAfter": role in after,
    }, ensure_ascii=False, indent=2))


def cmd_check_group(args: argparse.Namespace):
    result = {"group": args.group, "roles": get_group_roles(args.group), "hasRole": False}
    if args.role:
        result["hasRole"] = args.role in result["roles"]
    elif args.folder and args.template:
        expected = role_name(args.folder, args.template)
        result["expectedRole"] = expected
        result["hasRole"] = expected in result["roles"]
    print(json.dumps(result, ensure_ascii=False, indent=2))


def get_assignments():
    data = request_json("/role-strategy/strategy/getRoleAssignments", {"type": ROLE_TYPE})
    if isinstance(data, dict):
        return data.get("sids", [])
    if isinstance(data, list):
        return data
    return []


def get_user_roles(user: str):
    for entry in get_assignments():
        if entry.get("type") == "USER" and entry.get("name") == user:
            return entry.get("roles", [])
    return []


def get_group_roles(group: str):
    for entry in get_assignments():
        if entry.get("type") == "GROUP" and entry.get("name") == group:
            return entry.get("roles", [])
    return []


def cmd_check_user(args: argparse.Namespace):
    result = {"user": args.user, "roles": get_user_roles(args.user), "hasRole": False}
    if args.role:
        result["hasRole"] = args.role in result["roles"]
    elif args.folder and args.template:
        expected = role_name(args.folder, args.template)
        result["expectedRole"] = expected
        result["hasRole"] = expected in result["roles"]
    print(json.dumps(result, ensure_ascii=False, indent=2))


def cmd_ensure_and_assign(args: argparse.Namespace):
    folder = normalize_folder(args.folder)
    role = role_name(folder, args.template)
    pattern = folder_pattern(folder)

    existing_roles = request_json("/role-strategy/strategy/getAllRoles", {"type": ROLE_TYPE})
    role_exists = role in existing_roles
    role_changed = False
    assign_changed = False
    drift = None

    if not role_exists:
        create_result = post_form("/role-strategy/strategy/addRole", {
            "type": ROLE_TYPE,
            "roleName": role,
            "permissionIds": "hudson.model.Item.Read",
            "overwrite": "false",
            "pattern": pattern,
            "template": args.template,
        })
        role_changed = True
    else:
        role_info = request_json("/role-strategy/strategy/getRole", {"type": ROLE_TYPE, "roleName": role})
        drift = role_drift_info(role_info, pattern, args.template)
        if drift["hasDrift"]:
            print(json.dumps({
                "ok": False,
                "error": "role-drift-detected",
                "folder": folder,
                "template": args.template,
                "roleName": role,
                "pattern": pattern,
                "drift": drift,
            }, ensure_ascii=False, indent=2))
            return
        create_result = {"ok": True, "status": "exists"}

    user_roles_before = get_user_roles(args.user)
    already_has_role = role in user_roles_before
    if not already_has_role:
        assign_result = post_form("/role-strategy/strategy/assignUserRole", {
            "type": ROLE_TYPE,
            "roleName": role,
            "user": args.user,
        })
        assign_changed = True
    else:
        assign_result = {"ok": True, "status": "already-assigned"}

    user_roles_after = get_user_roles(args.user)

    print(json.dumps({
        "ok": True,
        "folder": folder,
        "template": args.template,
        "roleName": role,
        "pattern": pattern,
        "visibilityMode": "ancestors-and-target-subtree",
        "covers": ancestor_covers(folder),
        "drift": drift,
        "roleCreated": role_changed,
        "roleCreateResult": create_result,
        "user": args.user,
        "assignmentCreated": assign_changed,
        "assignResult": assign_result,
        "userRolesBefore": user_roles_before,
        "userRolesAfter": user_roles_after,
        "hasRoleAfter": role in user_roles_after,
    }, ensure_ascii=False, indent=2))


def main():
    p = argparse.ArgumentParser(description="Jenkins RBAC helper for Role Strategy plugin")
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("templates").set_defaults(func=cmd_templates)
    sub.add_parser("roles").set_defaults(func=cmd_roles)
    sub.add_parser("assignments").set_defaults(func=cmd_assignments)

    p_role = sub.add_parser("role-info")
    p_role.add_argument("--role", required=True)
    p_role.set_defaults(func=cmd_role_info)

    p_plan = sub.add_parser("plan")
    p_plan.add_argument("--folder", required=True)
    p_plan.add_argument("--template", required=True, choices=sorted(ALLOWED_TEMPLATES))
    p_plan.add_argument("--user")
    p_plan.add_argument("--exists", action="store_true")
    p_plan.set_defaults(func=cmd_plan)

    p_ensure = sub.add_parser("ensure-role")
    p_ensure.add_argument("--folder", required=True)
    p_ensure.add_argument("--template", required=True, choices=sorted(ALLOWED_TEMPLATES))
    p_ensure.set_defaults(func=cmd_ensure_role)

    p_assign = sub.add_parser("assign-user")
    p_assign.add_argument("--user", required=True)
    p_assign.add_argument("--role")
    p_assign.add_argument("--folder")
    p_assign.add_argument("--template", choices=sorted(ALLOWED_TEMPLATES))
    p_assign.set_defaults(func=cmd_assign_user)

    p_check = sub.add_parser("check-user")
    p_check.add_argument("--user", required=True)
    p_check.add_argument("--role")
    p_check.add_argument("--folder")
    p_check.add_argument("--template", choices=sorted(ALLOWED_TEMPLATES))
    p_check.set_defaults(func=cmd_check_user)

    p_check_group = sub.add_parser("check-group")
    p_check_group.add_argument("--group", required=True)
    p_check_group.add_argument("--role")
    p_check_group.add_argument("--folder")
    p_check_group.add_argument("--template", choices=sorted(ALLOWED_TEMPLATES))
    p_check_group.set_defaults(func=cmd_check_group)

    p_eaa = sub.add_parser("ensure-and-assign")
    p_eaa.add_argument("--folder", required=True)
    p_eaa.add_argument("--template", required=True, choices=sorted(ALLOWED_TEMPLATES))
    p_eaa.add_argument("--user", required=True)
    p_eaa.set_defaults(func=cmd_ensure_and_assign)

    p_unassign = sub.add_parser("unassign-user")
    p_unassign.add_argument("--user", required=True)
    p_unassign.add_argument("--role")
    p_unassign.add_argument("--folder")
    p_unassign.add_argument("--template", choices=sorted(ALLOWED_TEMPLATES))
    p_unassign.set_defaults(func=cmd_unassign_user)

    p_assign_group = sub.add_parser("assign-group")
    p_assign_group.add_argument("--group", required=True)
    p_assign_group.add_argument("--role")
    p_assign_group.add_argument("--folder")
    p_assign_group.add_argument("--template", choices=sorted(ALLOWED_TEMPLATES))
    p_assign_group.set_defaults(func=cmd_assign_group)

    p_unassign_group = sub.add_parser("unassign-group")
    p_unassign_group.add_argument("--group", required=True)
    p_unassign_group.add_argument("--role")
    p_unassign_group.add_argument("--folder")
    p_unassign_group.add_argument("--template", choices=sorted(ALLOWED_TEMPLATES))
    p_unassign_group.set_defaults(func=cmd_unassign_group)

    p_remove = sub.add_parser("remove-role")
    p_remove.add_argument("--role")
    p_remove.add_argument("--folder")
    p_remove.add_argument("--template", choices=sorted(ALLOWED_TEMPLATES))
    p_remove.set_defaults(func=cmd_remove_role)

    args = p.parse_args()
    try:
        args.func(args)
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "ignore")
        print(json.dumps({"ok": False, "status": e.code, "reason": e.reason, "body": body}, ensure_ascii=False, indent=2), file=sys.stderr)
        sys.exit(10)
    except Exception as e:
        print(json.dumps({"ok": False, "error": str(e)}, ensure_ascii=False, indent=2), file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
