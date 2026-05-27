# OpenAI Code Interpreter / Container API 分析

> 调研日期：2026-04-18
> 调研类型：网络调研（官方文档 + 技术博客）

---

## 1. 产品概述

### 1.1 定位

OpenAI Code Interpreter 是集成在 Responses API 中的内置工具，允许模型在完全沙箱化的虚拟机中编写和运行 Python 代码。核心概念是 **Container（容器）**，每个容器是一个独立的沙箱化虚拟机。

### 1.2 与 Codex 的关系

- **Code Interpreter / Container API**：面向开发者的 API 级别工具
- **Codex**：面向终端用户的云端 AI 编码代理产品（集成在 ChatGPT 中）
- Codex 使用 **Landlock + seccomp** 进行本地沙箱隔离（CLI/IDE 场景）
- Codex 云端任务运行在独立容器中，支持容器缓存（中位启动时间从 48 秒降至 5 秒）

---

## 2. 架构设计

### 2.1 容器创建方式

| 模式 | 说明 | 适用场景 |
|------|------|---------|
| Auto 模式 | `"container": {"type": "auto"}`，系统自动创建/复用容器 | 简单场景 |
| Explicit 模式 | 通过 `v1/containers` 端点显式创建，获取 `container_id` | 需要预上传文件、多轮对话 |

### 2.2 容器生命周期

- 容器在 **20 分钟不活跃** 后自动过期
- 过期后数据不可恢复
- 任何容器操作会自动刷新 `last_active_at` 时间
- 容器应视为临时性资源，重要数据应及时下载

### 2.3 资源配置

| 内存档位 | 说明 |
|----------|------|
| 1GB（默认） | 基础数据分析 |
| 4GB | 中等规模数据处理 |
| 16GB | 大规模数据分析 |
| 64GB | 超大数据集处理 |

---

## 3. 安全模型

| 维度 | 详情 |
|------|------|
| 隔离级别 | 完全沙箱化虚拟机 |
| 网络限制 | **完全无互联网访问**（ChatGPT Code Interpreter） |
| 文件系统 | 容器内隔离，文件存储在 `/mnt/data`，容器过期后数据销毁 |
| 资源限制 | 内存可选 1GB-64GB |

---

## 4. IO 协议

### 4.1 文件上传

- 通过 `Create container file` 端点上传
- 支持 multipart 上传或 JSON body 含 file_id
- 支持格式：CSV、XLSX、PDF、JSON、PNG、JPEG、ZIP、Python 等 30+ 种
- ChatGPT 端文件上传限制 512MB

### 4.2 文件下载

- 通过 `Retrieve container file content` 端点下载
- 模型生成的文件通过 `container_file_citation` 注解返回

### 4.3 图表输出

- 模型使用 matplotlib 等库生成图表
- 以 PNG 文件形式存储在容器中
- 通过注解引用返回给调用方

---

## 5. 金融场景适用性

### 5.1 预装库（金融相关）

- pandas、numpy、scipy、matplotlib、seaborn、plotly、bokeh
- scikit-learn、xgboost
- openpyxl、xlrd（Excel 处理）

### 5.2 优势

- 64GB 内存选项可处理较大数据集
- 预装丰富的数据分析和可视化库
- 迭代执行能力强（代码失败可自动重写重试）
- 零配置即用

### 5.3 限制

- **无法安装额外 Python 包**（无网络访问）
- 容器 20 分钟过期，不适合长时间运行任务
- 无法访问外部数据源（API、数据库）
- 缺少金融专用库（TA-Lib、backtrader、cvxpy 等）

---

## 6. 集成方式

```python
from openai import OpenAI

client = OpenAI()
response = client.responses.create(
    model="o4-mini",
    tools=[{
        "type": "code_interpreter",
        "container": {"type": "auto"}
    }],
    input="分析这组数据的相关性矩阵"
)
```

- 速率限制：100 RPM/组织
- 支持 Python SDK 和 Node.js SDK

---

## 7. 对 FinClaw 的启示

### 7.1 可借鉴的设计

1. **容器即沙箱**：每次代码执行在独立容器中，安全隔离彻底
2. **文件注解协议**：通过 `container_file_citation` 返回生成的文件，协议设计清晰
3. **多内存档位**：根据任务复杂度选择不同资源配置
4. **自动重试**：代码执行失败时模型自动修改代码重试

### 7.2 不适合 FinClaw 的方面

1. **无网络访问**：FinClaw 需要访问金融数据 API
2. **无法安装自定义包**：FinClaw 需要 TA-Lib、backtrader、cvxpy 等金融专用库
3. **20 分钟过期**：回测任务可能需要更长时间
4. **供应商锁定**：绑定 OpenAI 模型

### 7.3 行动建议

- 借鉴容器化沙箱的安全模型，但需要支持自定义包安装
- 参考文件注解协议设计 FinClaw 的代码输出协议
- 实现多资源档位配置，根据场景动态调整
