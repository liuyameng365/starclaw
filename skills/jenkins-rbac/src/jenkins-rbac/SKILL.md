---
name: jenkins-rbac
description: Manage Jenkins folder-level authorization with Role-based Authorization Strategy. Use when working on Jenkins user permissions, item role creation, role naming, folder-to-role mapping, or user-to-role assignment based on reusable templates such as SCM, DEV, and ReadOnly. Especially use for teams that manage access by department or project folders and need consistent role names built from folder path plus template.
---

# Jenkins RBAC

Use this skill to work with Jenkins authorization that is organized as:
- folder = permission scope
- item role = folder path + permission template
- user assignment = grant access by assigning role

## Core model

Assume this operating model unless the user says otherwise:
- Jenkins uses **Role-based Authorization Strategy**.
- Folder is the main permission boundary.
- Departments or projects get their own folders.
- Existing permission templates are `SCM`, `DEV`, and `ReadOnly`.
- Template boundaries are already defined in Jenkins.
- When creating a role, reuse the template; do not redesign individual permissions.

## Naming rules

Follow these rules strictly:
- Folder names use department/project name or abbreviation.
- Folder names are uppercase English words.
- Item role format is `<folder_path>_<template>`.
- For nested folders, replace `/` with `_`.

Examples:
- `OPS_DEV`
- `PAYMENT_ReadOnly`
- `OPS_API_SCM`
- `DEVOPS_PLATFORM_DEV`

## Pattern rules

Use folder-aware regex patterns instead of plain names.

- For a top-level folder like `DEVOPS`, use `^DEVOPS($|/.*)`.
- For a nested folder like `DEVOPS/PLATFORM`, prefer a pattern that keeps the parent folder visible while limiting deeper access to the target subtree.
- Example nested pattern: `^DEVOPS($|/PLATFORM($|/.*))`
- For deeper nesting like `DEVOPS/PLATFORM/API`, include the full ancestor chain.
- Example deep pattern: `^DEVOPS($|/PLATFORM($|/API($|/.*)))`

This pattern design matches:
- the ancestor folders needed for navigation
- the target nested folder
- everything under the target nested folder

It does **not** automatically grant unrelated sibling folders.

Use this approach only when it is acceptable for the parent folder and target subtree to reuse the same permission template. If parent and child need different permissions, split them into multiple roles.

## Environment

Set these variables before using API-backed commands:
- `JENKINS_URL`
- `JENKINS_USER`
- `JENKINS_API_TOKEN`

Use `python3 {baseDir}/scripts/jenkins_rbac.py ...` for live Jenkins operations.
Use `python3 {baseDir}/scripts/role_name.py ...` for offline naming checks.

## Workflow

### 1. Understand the target

Collect only the minimum inputs:
- target folder path
- permission template (`SCM` / `DEV` / `ReadOnly`)
- target user or users
- whether the role already exists

### 2. Normalize the folder path

Convert folder path to role prefix:
- keep semantic path order
- replace `/` with `_`
- preserve uppercase naming convention

Example:
- folder: `OPS/API`
- role prefix: `OPS_API`

### 3. Build the role pattern

Choose pattern generation by folder depth:
- top-level folder: match the folder and all descendants
- nested folder: match the top parent folder plus the target subtree

Examples:
- `DEVOPS` -> `^DEVOPS($|/.*)`
- `DEVOPS/PLATFORM` -> `^DEVOPS($|/PLATFORM($|/.*))`

Use `python3 {baseDir}/scripts/jenkins_rbac.py plan --folder "DEVOPS/PLATFORM" --template DEV` to preview the computed pattern.

### 4. Build the item role name

Append template name to the normalized folder path.

Example:
- folder: `OPS/API`
- template: `DEV`
- item role: `OPS_API_DEV`

Use `python3 {baseDir}/scripts/role_name.py --folder "OPS/API" --template DEV` when useful.

### 5. Plan the authorization action

Use this decision pattern:
- If the role already exists, assign the user to the role.
- If the role does not exist, create the item role first, bind the correct template, then assign the user.
- If naming is non-compliant, recommend correction before execution.

Useful commands:
- `python3 {baseDir}/scripts/jenkins_rbac.py templates`
- `python3 {baseDir}/scripts/jenkins_rbac.py roles`
- `python3 {baseDir}/scripts/jenkins_rbac.py assignments`
- `python3 {baseDir}/scripts/jenkins_rbac.py role-info --role OPS_API_DEV`
- `python3 {baseDir}/scripts/jenkins_rbac.py plan --folder OPS/API --template DEV --user alice`
- `python3 {baseDir}/scripts/jenkins_rbac.py ensure-role --folder OPS/API --template DEV`
- `python3 {baseDir}/scripts/jenkins_rbac.py assign-user --user alice --folder OPS/API --template DEV`
- `python3 {baseDir}/scripts/jenkins_rbac.py unassign-user --user alice --folder OPS/API --template DEV`
- `python3 {baseDir}/scripts/jenkins_rbac.py assign-group --group dev-team --folder OPS/API --template DEV`
- `python3 {baseDir}/scripts/jenkins_rbac.py unassign-group --group dev-team --folder OPS/API --template DEV`
- `python3 {baseDir}/scripts/jenkins_rbac.py check-group --group dev-team --folder OPS/API --template DEV`
- `python3 {baseDir}/scripts/jenkins_rbac.py remove-role --folder OPS/API --template DEV`
- `python3 {baseDir}/scripts/jenkins_rbac.py check-user --user alice --folder OPS/API --template DEV`
- `python3 {baseDir}/scripts/jenkins_rbac.py ensure-and-assign --folder DEVOPS/PLATFORM --template DEV --user alice`

### 6. Validate before execution

Check:
- folder path is correct
- role name matches naming rule
- template is one of `SCM`, `DEV`, `ReadOnly`
- assignment matches requested access scope

## Output format

When helping with an authorization task, prefer a compact execution plan:
- Folder:
- Template:
- Expected item role:
- Pattern:
- Visibility mode:
- Coverage summary:
- Action:
- User assignment:
- Checks:

## Resources

### scripts/
- `role_name.py`: Generate normalized item role names and naming validation output.
- `jenkins_rbac.py`: Query templates, roles, assignments, build authorization plans, create item roles, assign users/groups, unassign users/groups, safely remove roles, run ensure-and-assign, and check user/group role mapping via Jenkins Role Strategy REST API.

Safety rules:
- Before deleting a role, verify that no users or groups are still assigned.
- If an existing role has different pattern/template from the generated expectation, treat it as drift and stop for review instead of silently reusing it.

### references/
- `references/api.md`: Role Strategy plugin API notes and endpoint summary.
