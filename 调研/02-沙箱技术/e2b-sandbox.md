# E2B 沙箱分析

> 调研日期：2026-04-18
> 调研类型：网络调研（官方文档 + GitHub + 技术博客）
> GitHub：e2b-dev/e2b（Apache 2.0）

---

## 1. 产品概述

### 1.1 定位

E2B 是专为 AI 代理代码执行构建的**开源云基础设施**，使用 Firecracker microVM 为每个沙箱提供独立内核和硬件级隔离。

### 1.2 核心数据

- 基于 AWS Firecracker（与 AWS Lambda 相同技术）
- 每个沙箱运行独立的 Linux 内核
- 冷启动时间约 **150ms**
- 开源，Apache 2.0 许可证
- GitHub 约 11k stars

---

## 2. 架构设计

### 2.1 Firecracker microVM

每个沙箱是一个独立的 Firecracker microVM：
- 独立 Linux 内核
- 独立文件系统
- 独立网络栈
- 硬件级隔离（KVM 虚拟化）

### 2.2 沙箱生命周期

| 状态 | 说明 |
|------|------|
| Running | 活跃运行中 |
| Paused | 暂停（可恢复） |
| Killed | 终止 |

- 默认 5 分钟不活跃超时
- Hobby 计划最长 1 小时，Pro 计划最长 24 小时

### 2.3 沙箱持久化（公测）

- **暂停**：保存完整状态（文件系统、内存、运行进程、加载变量），约 4 秒/GiB RAM
- **恢复**：从快照恢复，约 1 秒
- 适合长时间运行的分析任务

### 2.4 代码执行

- 内置 Jupyter 服务器
- 支持 Python、JavaScript/TypeScript、R、Java、Bash
- `runCode()` 调用间共享上下文（变量持久化）
- 支持交互式 PTY（伪终端）

---

## 3. 安全模型

| 维度 | 详情 |
|------|------|
| 隔离级别 | **硬件级隔离**（Firecracker microVM，独立内核） |
| 网络限制 | 基本网络策略（无精细出站控制） |
| 文件系统 | 完全隔离，每个沙箱独立文件系统 |
| 资源限制 | 最高 8 vCPU / 8GB RAM |
| 存储 | Hobby: 10GB, Pro: 20GB |

---

## 4. IO 协议

### 4.1 代码执行

```python
from e2b_code_interpreter import Sandbox

with Sandbox() as sandbox:
    sandbox.run_code("x = 1")
    execution = sandbox.run_code("x += 1; x")
    print(execution.text)  # 输出 2
```

### 4.2 Shell 命令

```python
result = await sandbox.commands.run('ls -la /home')
print(result.stdout)
```

### 4.3 输出流式传输

- 支持 `onStdout`、`onStderr`、`onResult` 回调
- 实时流式传输
- `onResult` 支持富输出类型（matplotlib 图表、表格等）

### 4.4 文件操作

```python
# 上传文件
sandbox.files.write("/home/user/data.csv", csv_content)

# 下载文件
content = sandbox.files.read("/home/user/result.png")

# 目录监控
sandbox.files.watch("/home/user/output/", callback)
```

---

## 5. 自定义模板

E2B 支持自定义沙箱模板，可以预装任何软件和库：

```dockerfile
# e2b.Dockerfile
FROM e2b/base

RUN pip install pandas numpy scipy matplotlib seaborn \
    scikit-learn cvxpy backtrader ta-lib empyrical \
    mplfinance plotly statsmodels

# 预配置金融数据环境
COPY financial_utils.py /home/user/
```

```bash
e2b template build --name "finclaw-sandbox"
```

---

## 6. LLM 框架集成

| 框架 | 集成方式 |
|------|---------|
| OpenAI | 直接集成 |
| Anthropic | 直接集成 |
| LangChain | `E2BCodeInterpreterTool` |
| LlamaIndex | 插件集成 |
| Vercel AI SDK | 直接集成 |
| Mistral | 直接集成 |

### 集成示例（OpenAI）

```python
from openai import OpenAI
from e2b_code_interpreter import Sandbox

client = OpenAI()
response = client.chat.completions.create(
    model="gpt-4o",
    messages=[{"role": "user", "content": prompt}]
)
code = response.choices[0].message.content

with Sandbox() as sandbox:
    execution = sandbox.run_code(code)
    print(execution.text)
```

---

## 7. 成本模型

### 7.1 计划

| 计划 | 基础费用 | 会话时长 | 并发数 |
|------|----------|----------|--------|
| Hobby | 免费 + $100 一次性信用 | 最长 1 小时 | 20 |
| Pro | $150/月 | 最长 24 小时 | 100 |
| Enterprise | 自定义 | 自定义 | 1,100+ |

### 7.2 按秒计费

| 资源 | 费率 |
|------|------|
| vCPU | $0.000014/秒/vCPU（约 $0.05/小时） |
| 内存 | $0.0000045/GiB/秒（约 $0.016/GiB/小时） |

暂停或终止的沙箱不计费。

---

## 8. 金融场景适用性

### 8.1 优势

- **完全自定义环境**：通过自定义模板安装任何金融库
- 8 vCPU / 8GB RAM 可处理中等规模计算
- 多语言支持（Python + R 适合量化分析）
- 沙箱持久化可保存分析状态
- **完全的互联网访问**（可连接金融数据 API）
- 开源可自托管

### 8.2 限制

- 最长 24 小时会话（Pro 计划）
- 无 GPU 支持（不适合深度学习模型训练）
- 8GB RAM 上限可能不足以处理超大数据集

---

## 9. 对 FinClaw 的启示

### 9.1 可借鉴的设计

1. **自定义模板**：预装金融全家桶，用户无需等待安装。FinClaw 可以构建 `finclaw-sandbox` 模板
2. **沙箱持久化**：暂停/恢复机制适合长时间运行的回测任务
3. **硬件级隔离**：Firecracker microVM 提供最强的安全隔离
4. **多框架集成**：不绑定特定 LLM，支持多种框架
5. **按秒计费**：精细的成本控制

### 9.2 推荐使用方式

1. **开发阶段**：使用 E2B 云服务快速迭代
2. **生产阶段**：基于 E2B 开源代码自托管，确保数据安全
3. **自定义模板**：预装 FinClaw 金融计算库

### 9.3 行动建议

- **首选方案**：E2B 是 FinClaw Coding 模式的首选沙箱方案
- 构建 `finclaw-sandbox` 自定义模板，预装金融全家桶
- 利用沙箱持久化支持长时间回测
- 评估自托管方案以满足合规要求
