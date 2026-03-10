# Jenkins RBAC Skill 使用说明

本文说明 `jenkins-rbac` skill 当前已实现并验证通过的能力、使用方式与注意事项。

## 1. 适用范围

本 skill 适用于当前 Jenkins 中基于 **Role-based Authorization Strategy** 插件的文件夹级权限管理。

适用场景：
- 按文件夹创建 item role
- 基于 `SCM` / `DEV` / `ReadOnly` 模板授权
- 给用户分配或回收 role
- 给用户组分配或回收 role
- 查询 role、模板、授权关系
- 安全删除 role

---

## 2. 当前约定

### 2.1 权限模板

当前固定使用以下模板：
- `SCM`
- `DEV`
- `ReadOnly`

模板边界已在 Jenkins 中配置完成，创建 role 时只需要指定模板。

### 2.2 role 命名规范

格式：

`<文件夹路径按下划线展开>_<模板名>`

示例：
- `DEVOPS_DEV`
- `DEVOPS_PLATFORM_DEV`
- `DEVOPS_PLATFORM_API_ReadOnly`

### 2.3 多级目录 pattern 规则

对于多级文件夹授权：
- role 仍然按**目标文件夹**定义
- pattern 允许同时匹配**祖先目录**和**目标子树**
- 以保证路径可见性
- 但**不得匹配无关兄弟目录**

示例：
- 文件夹：`DEVOPS`
  - pattern：`^DEVOPS($|/.*)`
- 文件夹：`DEVOPS/PLATFORM`
  - pattern：`^DEVOPS($|/PLATFORM($|/.*))`
- 文件夹：`DEVOPS/PLATFORM/API`
  - pattern：`^DEVOPS($|/PLATFORM($|/API($|/.*)))`

---

## 3. 环境变量

执行脚本前需要设置：

```bash
export JENKINS_URL="http://your-jenkins:8080"
export JENKINS_USER="your-user"
export JENKINS_API_TOKEN="your-api-token"
```

---

## 4. 脚本位置

```bash
python3 skills/jenkins-rbac/scripts/jenkins_rbac.py ...
```

离线命名辅助脚本：

```bash
python3 skills/jenkins-rbac/scripts/role_name.py ...
```

---

## 5. 常用命令

## 5.1 查询模板

```bash
python3 skills/jenkins-rbac/scripts/jenkins_rbac.py templates
```

用途：
- 查询 `SCM` / `DEV` / `ReadOnly` 模板信息
- 检查模板是否存在、是否被使用

---

## 5.2 查询全部 item roles

```bash
python3 skills/jenkins-rbac/scripts/jenkins_rbac.py roles
```

用途：
- 查看当前 Jenkins 中所有 item roles

---

## 5.3 查询单个 role

```bash
python3 skills/jenkins-rbac/scripts/jenkins_rbac.py role-info --role DEVOPS_PLATFORM_DEV
```

用途：
- 查询 role 的模板
- 查询 role 的 pattern
- 查询 role 当前关联的用户/组

---

## 5.4 预览授权计划

```bash
python3 skills/jenkins-rbac/scripts/jenkins_rbac.py plan \
  --folder DEVOPS/PLATFORM \
  --template DEV \
  --user deea-scm
```

输出重点包括：
- `roleName`
- `pattern`
- `visibilityMode`
- `covers`

用途：
- 在真正执行前检查 role 命名和 pattern 是否符合预期
- 适合多级目录授权前人工审核

---

## 5.5 创建 role（如不存在）

```bash
python3 skills/jenkins-rbac/scripts/jenkins_rbac.py ensure-role \
  --folder DEVOPS/PLATFORM \
  --template DEV
```

行为：
- 如果 role 不存在，则创建
- 如果 role 已存在，则返回当前结果
- 会做 pattern/template 漂移检查

---

## 5.6 给用户授权

```bash
python3 skills/jenkins-rbac/scripts/jenkins_rbac.py assign-user \
  --user deea-scm \
  --folder DEVOPS/PLATFORM \
  --template DEV
```

用途：
- 将目标用户分配到指定 role

---

## 5.7 检查用户授权

```bash
python3 skills/jenkins-rbac/scripts/jenkins_rbac.py check-user \
  --user deea-scm \
  --folder DEVOPS/PLATFORM \
  --template DEV
```

用途：
- 检查用户是否已拥有目标 role
- 返回用户当前关联的全部 roles

---

## 5.8 一步式授权

```bash
python3 skills/jenkins-rbac/scripts/jenkins_rbac.py ensure-and-assign \
  --folder DEVOPS/PLATFORM \
  --template DEV \
  --user deea-scm
```

行为：
1. 检查 role 是否存在
2. 不存在则创建
3. 检查用户是否已拥有该 role
4. 没有则授权
5. 回查结果

输出重点：
- `roleCreated`
- `assignmentCreated`
- `drift`
- `hasRoleAfter`

适合：
- 日常为用户开通目标文件夹权限

---

## 5.9 回收用户授权

```bash
python3 skills/jenkins-rbac/scripts/jenkins_rbac.py unassign-user \
  --user deea-scm \
  --folder DEVOPS/PLATFORM \
  --template DEV
```

用途：
- 从指定 role 中移除用户

---

## 5.10 给用户组授权

```bash
python3 skills/jenkins-rbac/scripts/jenkins_rbac.py assign-group \
  --group IT \
  --folder DEVOPS/PLATFORM \
  --template DEV
```

用途：
- 将目标用户组分配到指定 role

---

## 5.11 检查用户组授权

```bash
python3 skills/jenkins-rbac/scripts/jenkins_rbac.py check-group \
  --group IT \
  --folder DEVOPS/PLATFORM \
  --template DEV
```

用途：
- 检查用户组是否已拥有目标 role
- 返回该组当前关联的全部 roles

---

## 5.12 回收用户组授权

```bash
python3 skills/jenkins-rbac/scripts/jenkins_rbac.py unassign-group \
  --group IT \
  --folder DEVOPS/PLATFORM \
  --template DEV
```

用途：
- 从指定 role 中移除用户组

---

## 5.13 安全删除 role

```bash
python3 skills/jenkins-rbac/scripts/jenkins_rbac.py remove-role \
  --folder DEVOPS/PLATFORM \
  --template DEV
```

安全规则：
- 会先检查 role 是否仍有关联的用户或用户组
- 只有在**没有任何用户/组关联**时，才允许删除

如果仍有关联，会返回：
- `assignedUsers`
- `assignedGroups`

---

## 6. 漂移检测说明

当 `ensure-role` 或 `ensure-and-assign` 发现 role 已存在时，会检查：
- 现有 role 的 `pattern` 是否等于按规则生成的 pattern
- 现有 role 的 `template` 是否等于期望模板

如果不一致，则视为**配置漂移**，会停止继续执行并返回：
- `error: role-drift-detected`

这用于防止误复用已有但定义不一致的 role。

---

## 7. 已验证通过的能力

以下能力已经在真实 Jenkins 环境中验证通过：

### 用户相关
- `assign-user`
- `unassign-user`
- `check-user`
- `ensure-and-assign`

### 用户组相关
- `assign-group`
- `unassign-group`
- `check-group`

### role 相关
- `ensure-role`
- `remove-role` 的安全拦截
- `role-info`

### 规则相关
- role 命名生成
- 多级目录 pattern 生成
- `plan` 预览输出
- 漂移检测

---

## 8. 推荐使用方式

日常操作建议按以下顺序：

### 场景 A：给用户开通权限
1. `plan`
2. `ensure-and-assign`
3. `check-user`

### 场景 B：给用户组开通权限
1. `plan`
2. `assign-group`
3. `check-group`

### 场景 C：回收用户/组权限
1. `unassign-user` 或 `unassign-group`
2. `check-user` / `check-group`
3. 如确实不再需要该 role，再执行 `remove-role`

### 场景 D：删除 role
1. 先确认无用户关联
2. 再确认无用户组关联
3. 执行 `remove-role`

---

## 9. 当前不做的内容

当前版本暂不包含：
- batch 批量处理
- 更业务化的命令别名（如 `grant-folder-access`）
- 自动修复漂移

这些后续可以按需要继续扩展。
