# jenkins-rbac 索引说明

这个目录保存的是当前已经验证可用的 **Jenkins RBAC skill 完整版本**。

之所以单独放在 `skills/jenkins-rbac/` 下，是为了给未来多个 skill 预留统一结构。

目录结构如下：

```text
skills/
└── jenkins-rbac/
    ├── README.md
    ├── docs/
    │   ├── JENKINS_AUTHORIZATION_RULES.md
    │   └── JENKINS_RBAC_SKILL_USAGE.md
    ├── src/
    │   └── jenkins-rbac/
    │       ├── SKILL.md
    │       ├── references/
    │       └── scripts/
    └── dist/
        └── jenkins-rbac.skill
```

---

## 1. 目录内容说明

### `docs/`
这里放人读的文档。

包含：
- `JENKINS_AUTHORIZATION_RULES.md`
  - Jenkins 授权规则说明
  - 定义命名规范、模板约定、多级目录 pattern 规则
- `JENKINS_RBAC_SKILL_USAGE.md`
  - skill 的正式使用手册
  - 说明如何执行、如何测试、如何验证

适用场景：
- 团队交接
- 人工查阅
- 运维操作参考
- 作为 AI 的补充上下文

### `src/jenkins-rbac/`
这里是 **skill 源码目录**，也是 OpenClaw/AgentSkills 规范里的 skill 本体。

包含：
- `SKILL.md`
  - skill 主入口说明
- `references/api.md`
  - Jenkins Role Strategy API 说明
- `scripts/jenkins_rbac.py`
  - 核心执行脚本
- `scripts/role_name.py`
  - role 命名辅助脚本

适用场景：
- 修改 skill
- 继续开发增强
- 在支持 skill 目录的环境中直接使用

### `dist/jenkins-rbac.skill`
这里放 **打包产物**。

用途：
- 作为可分发版本保存
- 用于导入/安装/归档
- 作为某个稳定版本的冻结产物

---

## 2. 哪些文件是运行必需的

### 如果只想复用 skill 功能
最小只需要以下二选一：

#### 方式 A：使用源码目录
```text
skills/jenkins-rbac/src/jenkins-rbac/
```

#### 方式 B：使用打包产物
```text
skills/jenkins-rbac/dist/jenkins-rbac.skill
```

也就是说：
- `jenkins-rbac.skill` 可以替代 `src/jenkins-rbac/` 用于分发
- 但它本质上是 **由源码目录打包生成** 的产物
- 日常开发和修改，仍然应该改 `src/jenkins-rbac/`

### 如果要复用完整成果
建议同时保留：
- `src/jenkins-rbac/`
- `docs/`
- `dist/jenkins-rbac.skill`

---

## 3. jenkins-rbac.skill 如何打包

`jenkins-rbac.skill` 不是手写文件，而是由 skill 源码目录打包生成的。

当前使用的打包命令是：

```bash
python3 /opt/homebrew/lib/node_modules/openclaw/skills/skill-creator/scripts/package_skill.py ./skills/jenkins-rbac/src/jenkins-rbac ./skills/jenkins-rbac/dist
```

如果不显式指定输出目录，也可以写成：

```bash
python3 /opt/homebrew/lib/node_modules/openclaw/skills/skill-creator/scripts/package_skill.py ./skills/jenkins-rbac/src/jenkins-rbac
```

这样会在当前目录下生成 `.skill` 文件。为了保持仓库结构清晰，推荐使用前一种写法，把产物固定输出到：

```text
skills/jenkins-rbac/dist/
```

### 打包命令会做什么

打包脚本会自动做两件事：
1. **校验 skill 结构是否合规**
   - 是否有 `SKILL.md`
   - frontmatter 是否正确
   - skill 名称与目录结构是否符合要求
   - 引用文件是否有效
2. **打包生成 `.skill` 文件**
   - 产物本质上是一个 zip 形式的 skill 包
   - 会把 `src/jenkins-rbac/` 下的内容一起打进去

因此可以把它理解成：
- `src/jenkins-rbac/` = 源码
- `dist/jenkins-rbac.skill` = 构建产物

推荐流程：
1. 修改 `src/jenkins-rbac/`
2. 本地测试
3. 更新 `docs/`
4. 执行打包命令
5. 生成新的 `dist/jenkins-rbac.skill`
6. 再提交仓库

---

## 4. 这个 skill 是做什么的

这个 skill 用于管理 Jenkins 中基于 **Role-based Authorization Strategy** 的文件夹级权限。

适合处理的场景包括：
- 按文件夹创建 item role
- 基于 `SCM` / `DEV` / `ReadOnly` 模板授权
- 给用户分配 role
- 给用户组分配 role
- 回收用户或用户组的 role
- 安全删除 role
- 检查现有 role 的 pattern/template 是否发生漂移

当前默认遵循的授权模型是：
- 权限控制对象是 **Jenkins 文件夹**
- role 命名格式是：`<文件夹路径下划线展开>_<模板名>`
- 模板固定为：`SCM` / `DEV` / `ReadOnly`
- 多级文件夹授权时：
  - role 按目标文件夹定义
  - pattern 同时匹配祖先目录和目标子树
  - 不匹配无关兄弟目录

---

## 5. 如何使用这个 skill

### 5.1 设置 Jenkins 环境变量

在执行任何在线操作前，先设置：

```bash
export JENKINS_URL="http://your-jenkins:8080"
export JENKINS_USER="your-user"
export JENKINS_API_TOKEN="your-api-token"
```

### 5.2 执行脚本

源码方式：

```bash
python3 skills/jenkins-rbac/src/jenkins-rbac/scripts/jenkins_rbac.py <command> ...
```

命名辅助脚本：

```bash
python3 skills/jenkins-rbac/src/jenkins-rbac/scripts/role_name.py --folder DEVOPS/PLATFORM --template DEV --pretty
```

### 5.3 常见操作示例

#### 查询模板

```bash
python3 skills/jenkins-rbac/src/jenkins-rbac/scripts/jenkins_rbac.py templates
```

#### 预览授权计划

```bash
python3 skills/jenkins-rbac/src/jenkins-rbac/scripts/jenkins_rbac.py plan \
  --folder DEVOPS/PLATFORM \
  --template DEV \
  --user deea-scm
```

#### 一步式给用户授权

```bash
python3 skills/jenkins-rbac/src/jenkins-rbac/scripts/jenkins_rbac.py ensure-and-assign \
  --folder DEVOPS/PLATFORM \
  --template DEV \
  --user deea-scm
```

#### 回收用户权限

```bash
python3 skills/jenkins-rbac/src/jenkins-rbac/scripts/jenkins_rbac.py unassign-user \
  --user deea-scm \
  --folder DEVOPS/PLATFORM \
  --template DEV
```

#### 给用户组授权

```bash
python3 skills/jenkins-rbac/src/jenkins-rbac/scripts/jenkins_rbac.py assign-group \
  --group IT \
  --folder DEVOPS/PLATFORM \
  --template DEV
```

#### 回收用户组权限

```bash
python3 skills/jenkins-rbac/src/jenkins-rbac/scripts/jenkins_rbac.py unassign-group \
  --group IT \
  --folder DEVOPS/PLATFORM \
  --template DEV
```

#### 安全删除 role

```bash
python3 skills/jenkins-rbac/src/jenkins-rbac/scripts/jenkins_rbac.py remove-role \
  --folder DEVOPS/PLATFORM \
  --template DEV
```

说明：
- 删除前会自动检查 role 是否还有用户或组关联
- 若仍有关联，会拒绝删除

---

## 6. 如何测试这个 skill

### 6.1 离线测试

#### 检查脚本语法

```bash
python3 -m py_compile skills/jenkins-rbac/src/jenkins-rbac/scripts/jenkins_rbac.py
```

#### 检查 role 命名

```bash
python3 skills/jenkins-rbac/src/jenkins-rbac/scripts/role_name.py \
  --folder DEVOPS/PLATFORM \
  --template DEV \
  --pretty
```

#### 检查 plan 输出

```bash
python3 skills/jenkins-rbac/src/jenkins-rbac/scripts/jenkins_rbac.py plan \
  --folder DEVOPS/PLATFORM/API \
  --template ReadOnly \
  --user test-user
```

重点检查：
- `roleName`
- `pattern`
- `visibilityMode`
- `covers`

### 6.2 在线测试（低风险）

建议优先使用测试用户/测试组。

用户测试建议顺序：
1. `check-user`
2. `ensure-and-assign`
3. `check-user`
4. `unassign-user`
5. `check-user`

用户组测试建议顺序：
1. `check-group`
2. `assign-group`
3. `check-group`
4. `unassign-group`
5. `check-group`

### 6.3 删除 role 测试

删除 role 时建议分两步：
1. 验证有关联用户/组时会被拦截
2. 解除所有关联后再验证删除成功

---

## 7. 如何交给 AI 大模型使用

最推荐的方式是把下面这些文件一起提供给模型：
- `skills/jenkins-rbac/src/jenkins-rbac/SKILL.md`
- `skills/jenkins-rbac/docs/JENKINS_AUTHORIZATION_RULES.md`
- `skills/jenkins-rbac/docs/JENKINS_RBAC_SKILL_USAGE.md`

如需 Jenkins Role Strategy API 细节，再补充：
- `skills/jenkins-rbac/src/jenkins-rbac/references/api.md`

### 给 AI 的推荐提示词

```text
请按照仓库中的 Jenkins RBAC skill 规则工作。
先阅读：
1. skills/jenkins-rbac/src/jenkins-rbac/SKILL.md
2. skills/jenkins-rbac/docs/JENKINS_AUTHORIZATION_RULES.md
3. skills/jenkins-rbac/docs/JENKINS_RBAC_SKILL_USAGE.md
如需接口细节，再阅读：
4. skills/jenkins-rbac/src/jenkins-rbac/references/api.md

目标：为 Jenkins 文件夹做权限授权/回收/检查。
必须遵守以下规则：
- 文件夹是权限边界
- 模板固定为 SCM / DEV / ReadOnly
- role 命名遵守 <文件夹路径下划线展开>_<模板名>
- 多级目录 pattern 需要匹配祖先目录与目标子树，但不能匹配无关兄弟目录
- 删除 role 前必须确认没有任何用户或组仍然关联该 role
- 不自动合并权限；保留历史痕迹，除非明确要求清理
```

### AI 执行建议顺序

如果让 AI 直接操作，建议它：
1. 先解释要操作的 folder / template / roleName
2. 输出预期 pattern
3. 如有必要先执行 `plan`
4. 再执行真实变更
5. 变更后执行回查
6. 最后输出结果摘要

---

## 8. 当前已经验证通过的能力

这套 skill 已在真实 Jenkins 环境中验证通过：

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
- `remove-role` 的真实删除
- `role-info`

### 规则相关
- role 命名生成
- 多级目录 pattern 生成
- `plan` 预览输出
- 漂移检测

---

## 9. 建议维护方式

建议把当前版本视为一个稳定版本保留。

推荐流程：
1. 修改 `skills/jenkins-rbac/src/jenkins-rbac/`
2. 本地测试
3. 更新 `skills/jenkins-rbac/docs/`
4. 重新打包生成 `skills/jenkins-rbac/dist/jenkins-rbac.skill`
5. 再提交仓库

如果未来要继续增强：
- 可以增加更业务化的入口命令
- 可以优化 Jenkins 连接配置管理方式
- 稳定后再考虑对外发布
