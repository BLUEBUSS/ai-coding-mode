# Devin / OpenHands 分析

> 调研日期：2026-04-18
> 调研类型：网络调研（官方文档 + GitHub + 技术博客）

---

## 1. 产品概述

### 1.1 Devin（Cognition AI）

- **定位**：全球首个 AI 软件工程师，能自主完成复杂编程任务
- **核心能力**：自主规划、代码编写、调试、部署
- **沙箱**：每个任务在独立的云端沙箱中执行
- **商业模式**：SaaS，按任务计费

### 1.2 OpenHands（原 OpenDevin）

- **定位**：开源 AI 软件开发 Agent 平台
- **核心能力**：自主编码、调试、终端操作、浏览器操作
- **开源**：MIT 许可证，GitHub 50k+ stars
- **架构**：Controller + EventStream + Runtime（Docker 沙箱）

---

## 2. Devin 技术分析

### 2.1 自主规划能力

Devin 的核心差异化在于**端到端自主完成**复杂编程任务：

```
用户描述任务（自然语言）
    → 理解需求，制定详细计划（显示给用户）
    → 设置开发环境（安装依赖、配置工具）
    → 编写代码（多文件、多模块）
    → 运行测试
    ├── 测试通过 → 继续下一步
    └── 测试失败 → 分析错误 → 修复 → 重新测试（最多 N 次）
    → 代码审查（自我审查）
    → 提交 PR / 部署
```

### 2.2 沙箱设计

- 每个任务在独立的云端沙箱中执行
- 沙箱包含完整的开发环境（编辑器、终端、浏览器）
- 支持长时间运行（小时级别）
- 用户可以实时观察 Agent 的操作

### 2.3 错误恢复

- **自动诊断**：分析错误信息，定位问题根因
- **多策略修复**：尝试不同的修复策略
- **回滚机制**：修复失败时回滚到上一个正确状态
- **人工介入**：多次修复失败后请求人工帮助

---

## 3. OpenHands 技术分析

### 3.1 核心架构

```
┌─────────────────────────────────────┐
│  Controller（Agent 控制器）           │
│  ├── AgentController                │
│  ├── State Management               │
│  └── Max Iterations Control          │
├─────────────────────────────────────┤
│  EventStream（事件流）               │
│  ├── Actions（Agent 动作）           │
│  │   ├── CmdRunAction               │
│  │   ├── FileWriteAction             │
│  │   ├── BrowseURLAction             │
│  │   └── MessageAction               │
│  └── Observations（环境反馈）         │
│      ├── CmdOutputObservation        │
│      ├── FileReadObservation          │
│      └── BrowserOutputObservation     │
├─────────────────────────────────────┤
│  Runtime（执行环境）                  │
│  ├── DockerRuntime（Docker 沙箱）    │
│  ├── E2BRuntime（E2B 沙箱）          │
│  └── LocalRuntime（本地执行）         │
└─────────────────────────────────────┘
```

### 3.2 Docker 沙箱实现

```python
class DockerRuntime:
    def __init__(self):
        self.container = docker.create_container(
            image="openhands/sandbox",
            mem_limit="4g",
            cpu_period=100000,
            cpu_quota=200000,  # 2 CPU
            network_mode="bridge",
        )
    
    def execute(self, command: str) -> Observation:
        result = self.container.exec_run(command)
        return CmdOutputObservation(
            content=result.output,
            exit_code=result.exit_code
        )
    
    def write_file(self, path: str, content: str):
        # 写入文件到容器
        pass
    
    def read_file(self, path: str) -> str:
        # 从容器读取文件
        pass
```

### 3.3 EventStream 设计

```python
class EventStream:
    """记录所有操作为事件流"""
    events: List[Event]  # Action | Observation
    
    def add_action(self, action: Action):
        self.events.append(action)
    
    def add_observation(self, observation: Observation):
        self.events.append(observation)
    
    def get_history(self) -> List[Event]:
        return self.events
    
    def replay(self):
        """回放事件流，用于调试"""
        for event in self.events:
            print(event)
```

### 3.4 Agent 执行循环

```python
class AgentController:
    def run(self, task: str):
        state = State(task=task)
        
        for i in range(self.max_iterations):
            # 1. Agent 观察当前状态
            observation = self.get_observation(state)
            
            # 2. Agent 决定下一步动作
            action = self.agent.step(state, observation)
            
            # 3. 执行动作
            result = self.runtime.execute(action)
            
            # 4. 记录事件
            self.event_stream.add_action(action)
            self.event_stream.add_observation(result)
            
            # 5. 检查是否完成
            if self.is_done(result):
                break
            
            # 6. 更新状态
            state.update(result)
```

### 3.5 多 Runtime 支持

| Runtime | 隔离级别 | 适用场景 |
|---------|---------|---------|
| DockerRuntime | 容器级 | 生产环境 |
| E2BRuntime | microVM 级 | 云端部署 |
| LocalRuntime | 无隔离 | 开发调试 |

---

## 4. 对 FinClaw 的启示

### 4.1 可借鉴的设计

1. **EventStream 模式**：记录所有操作为事件流，支持回放、审计和调试。FinClaw 可以记录代码执行的完整事件流，用于：
   - 用户查看执行过程
   - 错误诊断和调试
   - 合规审计
   - 执行回放

2. **观察-行动循环**：Agent 执行一步 → 观察结果 → 决定下一步。这是 FinClaw Code Agent 的基本执行模式：
   ```
   生成代码 → 执行 → 观察结果 → 决定是否修改 → 继续或完成
   ```

3. **多 Runtime 支持**：OpenHands 支持 Docker、E2B、Local 三种 Runtime。FinClaw 可以设计类似的可插拔 Runtime 架构。

4. **错误恢复机制**：
   - 自动诊断错误根因
   - 多策略修复（修改代码、调整参数、换方法）
   - 回滚到上一个正确状态
   - 超过重试次数后请求人工介入

5. **资源限制**：Docker 沙箱的 `mem_limit`、`cpu_quota` 配置，确保单个任务不会耗尽系统资源。

### 4.2 差异化机会

- Devin/OpenHands 是通用编程 Agent，不专注金融领域
- FinClaw 可以在金融领域提供更专业的 Agent 能力
- FinClaw 有金融数据底座，可以预注入数据上下文

### 4.3 行动建议

1. **设计 EventStream**：记录代码执行的完整事件流
2. **实现观察-行动循环**：作为 Code Agent 的基本执行模式
3. **可插拔 Runtime**：支持 E2B（推荐）和 Docker 两种 Runtime
4. **多策略错误修复**：实现自动诊断 + 多策略修复 + 回滚机制
5. **资源限制配置**：根据场景类型配置不同的资源限制
