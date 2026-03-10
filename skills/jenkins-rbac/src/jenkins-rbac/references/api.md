# Jenkins Role Strategy API notes

## Base assumptions

- Jenkins uses Role-based Authorization Strategy plugin.
- Authentication uses Jenkins basic auth with username + API token.
- Write operations may require a crumb.
- Role strategy endpoints live under:
  - `/role-strategy/strategy/...`

## Relevant endpoints

### Read
- `GET /role-strategy/strategy/getAllRoles?type=projectRoles`
  - Return all item roles and their assigned entries.
- `GET /role-strategy/strategy/getRole?type=projectRoles&roleName=...`
  - Return one role including pattern and template.
- `GET /role-strategy/strategy/getRoleAssignments?type=projectRoles`
  - Return SID-to-roles mapping.
- `GET /role-strategy/strategy/getTemplate?name=...`
  - Return one permission template and whether it is used.
- `GET /role-strategy/strategy/getMatchingJobs?pattern=...&maxJobs=...`
  - Validate regex against actual jobs/folders.

### Write
- `POST /role-strategy/strategy/addRole`
  - Params: `type`, `roleName`, `permissionIds`, `overwrite`, optional `pattern`, optional `template`
  - For item roles with templates, template can be used and permissions are refreshed from template.
- `POST /role-strategy/strategy/assignUserRole`
  - Params: `type`, `roleName`, `user`
- `POST /role-strategy/strategy/unassignUserRole`
  - Params: `type`, `roleName`, `user`
- `POST /role-strategy/strategy/removeRoles`
  - Params: `type`, `roleNames`

## Role type values

- `globalRoles`
- `projectRoles`
- `slaveRoles`

For this skill, folder authorization should usually use `projectRoles`.

## Pattern considerations

The plugin matches full item names using regex.

Useful folder-oriented patterns from plugin docs:
- same permissions for folder and children:
  - `(?i)folder($|/.*)`
- separate permissions for folder and child jobs may require separate roles.

For this workspace's convention, prefer explicit anchored patterns built from the real folder path.

Recommended convention here:
- top-level folder `DEVOPS`:
  - `^DEVOPS($|/.*)`
- nested folder `DEVOPS/PLATFORM` with parent visibility preserved:
  - `^DEVOPS($|/PLATFORM($|/.*))`
- deeper folder `DEVOPS/PLATFORM/API` with full ancestor visibility preserved:
  - `^DEVOPS($|/PLATFORM($|/API($|/.*)))`

This lets a user see the ancestor folders required for navigation while still restricting deeper access to the intended subtree. Use it only when the same permission template is acceptable on both the visible ancestors and the target subtree.
