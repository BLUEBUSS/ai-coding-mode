# Cursor / Windsurf 分析

> 调研日期：2026-04-18
> 调研类型：网络调研（官方文档 + 技术博客 + 用户评测）

---

## 1. 产品概述

### 1.1 Cursor

- **定位**：AI-first 代码编辑器，基于 VS Code 构建
- **核心能力**：代码补全、代码生成、代码编辑、Agent 模式
- **Agent 模式**：自主规划和执行多步骤编码任务

### 1.2 Windsurf

- **定位**：AI 代码编辑器，强调"Agentic IDE"概念
- **核心能力**：Cascade（多步骤 Agent）、代码补全、代码搜索
- **差异化**：更强调 Agent 的自主性和上下文理解

---

## 2. 技术实现

### 2.1 代码生成-执行-修复循环

Cursor/Windsurf 的 Agent 模式实现了完整的代码生成-执行-修复循环：

```
用户描述需求
    → Agent 分析需求，制定计划
    → 生成代码修改
    → 执行终端命令（构建/测试）
    → 检查执行结果
    ├── 成功 → 继续下一步
    └── 失败 → 分析错误 → 修改代码 → 重新执行
    → 完成所有步骤
```

### 2.2 上下文管理

**Cursor 的上下文策略**：
- **自动上下文**：自动索引项目文件，理解代码结构
- **@引用**：用户可以 @文件、@函数、@文档 精确指定上下文
- **长上下文窗口**：支持大量代码上下文
- **代码库索引**：全项目语义索引，支持代码搜索

**Windsurf 的上下文策略**：
- **Cascade**：多步骤 Agent，自动收集和管理上下文
- **深度代码理解**：分析代码依赖关系和调用链
- **自动文件发现**：根据任务自动找到相关文件

### 2.3 工具调用决策

Agent 模式下的工具集：
- **文件操作**：读取、创建、编辑文件
- **终端命令**：执行 shell 命令
- **代码搜索**：语义搜索代码库
- **网络搜索**：搜索文档和解决方案

Agent 通过 LLM 决定何时使用哪个工具，形成自主的工作流。

### 2.4 沙箱/终端执行

- **无独立沙箱**：直接在用户的本地环境中执行
- **终端集成**：通过集成终端执行命令
- **信任模型**：信任用户环境，不做额外隔离

---

## 3. 对 FinClaw 的启示

### 3.1 可借鉴的设计

1. **代码生成-执行-修复循环**：这是 FinClaw Coding 模式的核心机制。Cursor/Windsurf 证明了这个循环的有效性。

2. **上下文管理策略**：
   - 自动索引项目上下文
   - 用户可精确指定上下文（@引用）
   - FinClaw 可以设计类似的上下文机制：@数据集、@策略、@指标

3. **Agent 自主规划**：Agent 可以自主分解任务、选择工具、执行和验证。FinClaw 的 Code Agent 可以借鉴这种自主性。

4. **多步骤执行**：复杂任务分解为多个步骤，每步执行后验证结果。

### 3.2 不适合 FinClaw 的方面

- Cursor/Windsurf 是通用代码编辑器，不专注金融领域
- 无独立沙箱，不适合多租户场景
- 面向开发者，不面向金融分析师

### 3.3 行动建议

- 实现代码生成-执行-修复循环作为核心机制
- 设计金融领域的上下文管理（数据集、策略、指标的引用）
- 借鉴 Agent 自主规划能力，但增加金融领域的安全护栏

---

# Devin / OpenHands 分析

> 调研日期：2026-04-18
> 调研类型：网络调研（官方文档 + GitHub + 技术博客）

---

## 1. 产品概述

### 1.1 Devin

- **定位**：全球首个 AI 软件工程师，能自主完成复杂编程任务
- **核心能力**：自主规划、代码编写、调试、部署
- **沙箱**：每个任务在独立的云端沙箱中执行

### 1.2 OpenHands（原 OpenDevin）

- **定位**：开源 AI 软件开发 Agent 平台
- **核心能力**：自主编码、调试、终端操作、浏览器操作
- **开源**：MIT 许可证，GitHub 50k+ stars

---

## 2. 技术实现

### 2.1 Devin 的自主规划

```
用户描述任务
    → 理解需求，制定详细计划
    → 设置开发环境
    → 编写代码
    → 运行测试
    ├── 测试通过 → 继续
    └── 测试失败 → 分析错误 → 修复 → 重新测试
    → 代码审查
    → 提交/部署
```

### 2.2 OpenHands 架构

**核心组件**：
- **Controller**：Agent 控制器，管理执行循环
- **EventStream**：事件流，记录所有操作
- **Runtime**：执行环境（Docker 沙箱）
- **Observation/Action**：观察-行动循环

**Docker 沙箱**：
```python
# OpenHands 的 Docker 沙箱
class DockerRuntime:
    def __init__(self):
        self.container = docker.create_container(
            image="openhands/sandbox",
            mem_limit="4g",
            cpu_period=100000,
            cpu_quota=200000,  # 2 CPU
        )
    
    def execute(self, command: str) -> Observation:
        result = self.container.exec_run(command)
        return CmdOutputObservation(
            content=result.output,
            exit_code=result.exit_code
        )
```

**EventStream 设计**：
```python
# 所有操作记录为事件流
class EventStream:
    events: List[Event]  # Action | Observation
    
    def add_action(self, action: Action):
        self.events.append(action)
    
    def add_observation(self, observation: Observation):
        self.events.append(observation)
```

### 2.3 错误恢复机制

1. **自动诊断**：分析错误信息，定位问题根因
2. **多策略修复**：尝试不同的修复策略
3. **回滚机制**：修复失败时回滚到上一个正确状态
4. **人工介入**：多次修复失败后请求人工帮助

---

## 3. 对 FinClaw 的启示

### 3.1 可借鉴的设计

1. **EventStream 模式**：记录所有操作为事件流，支持回放、审计和调试。FinClaw 可以记录代码执行的完整事件流。

2. **Docker 沙箱**：OpenHands 的 Docker 沙箱设计简洁实用，包含资源限制（内存、CPU）。

3. **自主规划能力**：复杂任务的自动分解和执行。FinClaw 的复杂金融分析任务可以借鉴。

4. **错误恢复机制**：多策略修复 + 回滚机制。金融代码执行的错误恢复尤为重要。

5. **观察-行动循环**：Agent 执行一步 → 观察结果 → 决定下一步。这是 FinClaw Code Agent 的基本执行模式。

### 3.2 行动建议

- 参考 EventStream 设计 FinClaw 的代码执行日志系统
- 借鉴 Docker 沙箱的资源限制配置
- 实现多策略错误修复机制
- 设计观察-行动循环作为 Code Agent 的基本执行模式
