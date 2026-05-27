# Claude Analysis Tool / Code Execution Tool 分析

> 调研日期：2026-04-18
> 调研类型：网络调研（官方文档 + 技术博客）

---

## 1. 产品概述

### 1.1 演进历程

Claude 的代码执行工具经历了两个阶段：
- **Analysis Tool（2024年10月）**：基于 Pyodide/WASM 的浏览器端 JavaScript 执行
- **Code Execution Tool（2025年）**：服务端沙箱容器，运行 Python 和 Node.js

当前 API 中的 Code Execution Tool 是**服务端容器方案**。

### 1.2 定位

Claude Code Execution Tool 是 Anthropic Messages API 中的内置工具，允许 Claude 在安全的沙箱容器中编写和运行 Python/Node.js 代码。

---

## 2. 架构设计

### 2.1 容器环境

| 维度 | 详情 |
|------|------|
| OS | Ubuntu 24.04.2 LTS (Noble)，Linux 内核 4.4.0 |
| 架构 | x86_64 |
| Python | 3.12.3 |
| Node.js | v18.19.1 |
| Shell | GNU Bash 5.2.21 |
| 磁盘 | 约 4.9GB 总量，4.6GB 可用 |
| 内存 | 约 9GB RAM |
| 用户 | root（工作目录 `/home/claude`） |

### 2.2 网络架构

通过 Envoy 代理实现严格的域名白名单：
- Anthropic 服务：api.anthropic.com, statsig.anthropic.com
- 版本控制：github.com
- Python 包管理：pypi.org, files.pythonhosted.org
- JS 包管理：registry.npmjs.org, yarnpkg.com

**关键特性：可以 `pip install` 额外包**（这是与 OpenAI Code Interpreter 的关键区别）

---

## 3. 安全模型

| 维度 | 详情 |
|------|------|
| 隔离级别 | Anthropic 管理的沙箱容器 |
| 网络限制 | Envoy 代理白名单，仅允许包管理器和 Anthropic 服务 |
| 文件系统 | 容器内隔离 |
| 资源限制 | 约 9GB RAM，约 5GB 磁盘 |
| 文件大小限制 | 上传/下载最大 30MB/文件 |

### Claude Code（本地代理）的沙箱

- 使用 OS 级原语：Linux Bubblewrap、macOS Seatbelt
- 文件系统隔离：仅允许读写当前工作目录
- 网络隔离：通过 Unix domain socket 连接代理服务器
- 沙箱减少 84% 的权限提示

---

## 4. IO 协议

### 4.1 API 调用方式

```python
import anthropic

client = anthropic.Anthropic()
response = client.messages.create(
    model="claude-sonnet-4-20250514",
    max_tokens=4096,
    tools=[{"type": "code_execution_20250522", "name": "code_execution"}],
    messages=[{"role": "user", "content": "分析这组数据"}],
    betas=["code-execution-2025-05-22"]
)
```

### 4.2 输出格式

```json
{
    "type": "code_execution_result",
    "stdout": "计算结果...",
    "stderr": "",
    "return_code": 0,
    "content": [
        {"type": "image", "source": {"type": "base64", "data": "..."}}
    ]
}
```

### 4.3 Programmatic Tool Calling

Claude 可在代码执行环境中调用外部工具：
- 中间结果不进入 Claude 上下文，仅最终输出返回
- Token 消耗减少 37%
- 适合多步骤数据处理流水线

---

## 5. 金融场景适用性

### 5.1 优势

- **可安装额外包**：可以 `pip install` 金融专用库（TA-Lib、backtrader、cvxpy 等）
- 预装 numpy（已验证可用）
- 9GB RAM 适合中等规模数据处理
- Node.js 支持可用于前端可视化
- Programmatic Tool Calling 适合多步骤金融分析

### 5.2 限制

- 30MB 文件大小限制，不适合大型金融数据集
- 无法直接访问外部金融 API（网络白名单限制）
- 容器有过期机制（具体时间未公开）

---

## 6. 成本模型

- **$0.05/会话小时**，最低 5 分钟/会话（约 $0.00415/会话）
- 如果请求包含文件，即使代码执行工具未被调用也会计费
- Token 费用另计

---

## 7. 对 FinClaw 的启示

### 7.1 可借鉴的设计

1. **可安装额外包**：通过网络白名单允许 pip install，在安全和灵活性之间取得平衡
2. **Programmatic Tool Calling**：在代码中编排多个工具调用，减少 token 消耗。FinClaw 可以设计类似的"代码内工具调用"机制
3. **Envoy 代理白名单**：精细的网络控制，允许包管理器但阻止其他网络访问

### 7.2 不适合 FinClaw 的方面

1. **30MB 文件限制**：金融数据集可能超过此限制
2. **网络白名单**：无法直接访问金融数据 API
3. **供应商锁定**：绑定 Anthropic 模型

### 7.3 行动建议

- 借鉴 Envoy 代理白名单模式，设计 FinClaw 的网络安全策略
- 参考 Programmatic Tool Calling 设计代码内工具调用机制
- 考虑允许 pip install 预审核的金融库白名单
