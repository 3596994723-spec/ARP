# 审报通 · 财会专业报告智能生成系统

> 上传财务报表，1分钟生成专业分析报告。所有结论支持全链路溯源核验。

[![Python](https://img.shields.io/badge/python-3.11+-green.svg)](https://www.python.org/)
[![React](https://img.shields.io/badge/react-18+-61dafb.svg)](https://react.dev/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100+-009688.svg)](https://fastapi.tiangolo.com/)
[![TypeScript](https://img.shields.io/badge/TypeScript-5.0+-3178c6.svg)](https://www.typescriptlang.org/)
[![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

---

## 🎯 项目定位

**审报通**是一款面向中小企业财务人员、审计助理、财会专业学生的**财会专业报告智能生成系统**。用户上传财务报表（Excel/PDF），系统通过**自研 Agent 引擎 + MCP 协议**自动完成报表解析、指标计算、勾稽校验、风险识别和专业报告生成，所有结论支持**全链路溯源核验**。可选接入扣子智能体增强对话，未配置或不可用时自动降级回自研引擎。

> 不是通用文本生成器，是**懂会计准则的专业财务分析系统**。

---

## ✨ 核心亮点

### 🔍 8大勾稽关系校验（独创）
内置资产负债表算术勾稽、会计恒等式校验、净利润跨表勾稽等8条核心规则，自动检测数据质量问题，异常智能分级（严重/中等/轻微）。

### 📌 全链路数据溯源
每个数据结论标注来源（报表名称 + 行次 + 单元格），点击可溯源跳转原始数据位置，满足审计严谨性要求，报告溯源覆盖率 100%。

### 🤖 自研 Agent 引擎为主，扣子可选接入
基于自研 engine.py 为核心，支持工具调用、流式输出、多模型切换、对话持久化。可选接入扣子（Coze）智能体增强对话体验，未配置或不可用时自动降级回自研引擎，确保服务连续性。

### 🔧 MCP 协议工具化
基于 FastMCP 构建 9 个财务专业工具，Agent 可自主调用，工具调用过程可视化展示，支持熔断保护和自动重连。

### 📊 6大类32项财务指标
覆盖盈利能力、偿债能力、营运能力、成长能力、现金流、债务结构六大类，纯规则引擎计算，准确率 100%。

---

## 📋 功能特性

| 模块 | 功能 | 说明 |
|------|------|------|
| 📄 **报表解析** | Excel/PDF/CSV 支持 | 自动识别三大报表类型，100+ 科目智能映射 |
| 📈 **指标计算** | 6大类32项指标 | 盈利/偿债/营运/成长/现金流/结构，100% 准确率 |
| ✅ **勾稽校验** | 8大核心规则 | 自动检测数据冲突，异常三级分级 |
| 📝 **报告生成** | 9章节专业报告 | 结构化输出，专业术语+大白话双语呈现 |
| ⚠️ **风险报告** | 智能风险识别 | 指标异常、勾稽冲突、数据质量多维度评估 |
| 🔗 **数据溯源** | 全链路可追溯 | 每个结论有据可查，点击跳转原始位置 |
| 💬 **智能对话** | 自然语言问答 | 多轮对话深入解读，工具调用可视化，RAG知识库增强 |
| 📚 **知识库** | 向量检索增强 | 上传财务/准则文档，FAISS 向量索引，辅助智能问答与报告 |
| 👤 **用户系统** | 注册登录认证 | JWT认证，多用户隔离，数据安全（注销即硬删除），任务历史记录 |
| 📊 **指标看板** | 指标概览 + 冲突检测 | 6 大类 32 项指标可视化 + 冲突检测批量处理，风险/多期对比引导至报告页 |
| 📱 **Web 界面** | 完整交互页面 | 上传面板、指标看板、报告列表（含多期对比入口）、报告预览、知识库 |

---

## 🏗️ 技术架构

```
┌─────────────────────────────────────────────────────────┐
│                     前端 (React 18 + TypeScript)         │
│  ┌─────────┬──────────┬──────────┬──────────┐         │
│  │ 上传面板 │ 指标看板  │ 报告列表  │ 智能对话  │         │
│  │ 风险报告 │ 知识库   │ 多期对比  │ 用户认证  │         │
│  └─────────┴──────────┴──────────┴──────────┘         │
└────────────────────────────┬────────────────────────────┘
                             │ HTTP / SSE
┌────────────────────────────▼────────────────────────────┐
│                  后端 (FastAPI + Python 3.11)            │
│  ┌──────────────────────────────────────────────────┐  │
│  │         扣子智能体（主）· 自研TRAE引擎（备）      │  │
│  │  对话管理 · 工具调度 · LLM调用 · 流式输出        │  │
│  │  熔断保护 · 自动降级 · 并发安全 · 连接池复用      │  │
│  └───────────────────────┬──────────────────────────┘  │
│                          │ MCP 协议                      │
│  ┌───────────────────────▼──────────────────────────┐  │
│  │              MCP Server (FastMCP)                │  │
│  │  报表解析 · 指标计算 · 勾稽校验 · 报告生成        │  │
│  └──────────────────────────────────────────────────┘  │
│                          │                              │
│  ┌───────────────────────▼──────────────────────────┐  │
│  │              数据库 (SQLite)                     │  │
│  │  用户·任务·报表·科目·指标·校验·冲突·报告·风险·   │  │
│  │  溯源·对话·消息·知识库·用户记忆（18张表）        │  │
│  └──────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────┘
                             │
┌────────────────────────────▼────────────────────────────┐
│               大模型（硅基流动 / 扣子）                   │
│  DeepSeek-V4-Pro · DeepSeek-V4-Flash · V3.2 · Qwen2.5  │
└─────────────────────────────────────────────────────────┘
```

### 技术栈

| 层级 | 技术 | 版本 |
|------|------|------|
| 前端 | React + TypeScript + Vite + Tailwind CSS | React 18 |
| 后端 | FastAPI + SQLAlchemy 2.0 + Pydantic | Python 3.11+ |
| 数据库 | SQLite（开发）/ MySQL（生产） | - |
| Agent | 扣子（Coze）智能体（主） + 自研TRAE引擎（备） | - |
| MCP | FastMCP（子进程/HTTP双模式） | - |
| 大模型 | 硅基流动 / 扣子（DeepSeek / Qwen） | 多模型可切换 |
| 图表 | Recharts | - |
| 状态管理 | Zustand | - |

---

## 📁 项目结构

```
AuditReportPass/
├── backend/                    # 后端服务（FastAPI + Python）
│   ├── app/
│   │   ├── agents/            # Agent 引擎
│   │   │   ├── engine.py      # 核心引擎（对话管理、工具调度、LLM调用）
│   │   │   ├── prompts.py     # 系统提示词（多版本+多模型自动适配）
│   │   │   └── citation_manager.py  # 引用溯源管理器
│   │   ├── routers/           # API 路由（16个模块，含知识库）
│   │   ├── models/            # 数据库模型（18张表）
│   │   ├── services/          # 业务服务层
│   │   │   ├── finance_parser.py      # 报表解析引擎
│   │   │   ├── finance_calculator.py  # 财务指标计算引擎
│   │   │   ├── articulation_checker.py # 勾稽校验引擎
│   │   │   ├── report_generator.py    # 报告生成引擎
│   │   │   └── ...
│   │   ├── schemas/           # Pydantic请求/响应模型
│   │   ├── utils/             # 工具函数
│   │   ├── config.py          # 配置管理
│   │   ├── database.py        # 数据库配置
│   │   └── main.py            # 应用入口
│   ├── data/                  # 数据目录
│   ├── tests/                 # 测试用例
│   ├── requirements.txt
│   └── .env.example
│
├── frontend/                   # 前端应用（React + TypeScript）
│   ├── src/
│   │   ├── components/        # 组件库
│   │   │   ├── chat/          # 对话组件
│   │   │   ├── report/        # 报告组件
│   │   │   ├── riskReport/    # 风险报告组件
│   │   │   ├── charts/        # 图表组件
│   │   │   ├── upload/        # 上传组件
│   │   │   ├── conflict/      # 冲突检测组件
│   │   │   ├── metrics/       # 指标卡片组件
│   │   │   ├── common/        # 通用组件
│   │   │   ├── layout/        # 布局组件
│   │   │   ├── onboarding/    # 新手引导组件
│   │   │   └── search/        # 全局搜索组件
│   │   ├── views/             # 页面视图（17个页面，含知识库/工作台/多期对比/个人中心）
│   │   ├── stores/            # 状态管理（Zustand）
│   │   ├── api/               # API 客户端
│   │   ├── types/             # TypeScript 类型定义
│   │   ├── router/            # React Router 路由配置
│   │   ├── utils/             # 工具函数
│   │   └── styles/            # 全局样式
│   ├── package.json
│   └── vite.config.ts
│
├── mcp-server/                 # MCP 协议服务器（独立模块）
│   ├── server.py              # MCP 工具定义（9个工具）
│   ├── db.py                  # 数据库访问层
│   ├── requirements.txt
│   ├── .env.example
│   ├── mcp-config-cmd.json    # MCP 配置模板
│   ├── scripts/               # 辅助脚本
│   │   ├── check-status.ps1   # 状态检查脚本
│   │   └── migrate_add_content.py # 数据库迁移脚本
│   └── tests/                 # 测试文件
│       ├── test_e2e.py        # 端到端测试
│       └── test_data/         # 测试数据
│
├── docs/                       # 项目文档
│   ├── 01-项目说明.md
│   ├── 02-数据库字典.md
│   ├── 03-API接口文档.md
│   ├── 04-部署指南.md
│   ├── 05-规划功能清单.md
│   ├── 06-MCP-Server配置说明.md
│   ├── 07-扣子MCP插件版本描述.md
│   ├── 10-项目差距分析与改进建议.md
│   └── 审报通项目详细介绍.docx
│
├── _archive_to_review/         # 待归档文件（不纳入版本控制）
│
├── .env.example
├── .gitignore
└── README.md
```

---

## 🚀 快速开始

### 环境要求

- Python 3.11+
- Node.js 18+
- 硅基流动 API Key（可选，用于 AI 对话功能；未配置时自动降级为规则引擎模式）

### 1. 克隆项目

```bash
git clone https://gitee.com/huang-rutong/audit-report-pass.git
cd audit-report-pass
```

### 2. 后端启动

```bash
cd backend

# 创建虚拟环境
python -m venv .venv
.\.venv\Scripts\activate  # Windows
# source .venv/bin/activate  # macOS/Linux

# 安装依赖
pip install -r requirements.txt

# 配置环境变量（可选）
copy .env.example .env
# 编辑 .env，填入 LLM_API_KEY 等配置（未配置也可运行，自动降级）

# 启动服务（数据库自动初始化）
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

后端 API 文档：http://localhost:8000/docs

### 3. 前端启动

```bash
cd frontend

# 安装依赖
npm install

# 启动开发服务器
npm run dev
```

前端访问：http://localhost:8080

### 4. MCP 服务器（可选，独立运行）

```bash
cd mcp-server

# 创建虚拟环境
python -m venv venv
.\venv\Scripts\activate

# 安装依赖
pip install -r requirements.txt

# 配置环境变量
cp .env.example .env

# 启动
python server.py
```

> 默认情况下，后端通过子进程方式自动启动 MCP Server，无需单独启动。

---

## 🤖 Agent 能力

### 自研 Agent 引擎（核心引擎）

- **对话上下文管理**：LRU内存缓存 + 数据库持久化，并发安全（asyncio.Lock）
- **LLM 调用重试**：网络错误/5xx自动重试，429尊重Retry-After头
- **MCP 工具调度**：工具发现、参数解析、结果回传全链路，支持熔断保护
- **SSE 流式输出**：逐字回复，体验流畅
- **多模型支持**：DeepSeek-V4-Pro / V4-Flash / V3.2 / Qwen2.5 一键切换
- **多版本提示词**：full / compact / tool_only / teaching 四版本，自动适配模型
- **httpx 连接池**：50连接/10长连接，全局复用
- **RAG 知识库**：FAISS向量检索 + 财务知识库，增强专业分析能力
- **任务上下文注入**：自动关联报表数据、指标结果，提供精准分析

### 扣子智能体（可选增强）

- **扣子平台原生支持**：基于字节跳动扣子（Coze）平台构建，开箱即用
- **配置开关**：COZE_ENABLED 可完全关闭，未配置或调用失败时自动无缝降级回自研引擎
- **多模型支持**：DeepSeek-V4-Pro / V4-Flash / V3.2 / Qwen2.5 一键切换

### MCP 工具列表（9个）

| 工具名 | 功能 | 说明 |
|--------|------|------|
| `parse_statement` | 报表解析 | 解析 Excel/PDF 财务报表，自动识别报表类型 |
| `calculate_metrics` | 指标计算 | 计算 6 大类 32 项财务指标 |
| `check_articulation` | 勾稽校验 | 8 大勾稽关系智能校验 |
| `generate_report` | 报告生成 | 生成 9 章节专业财务分析报告 |
| `get_financial_metrics` | 指标详情 | 查询具体指标的详细信息 |
| `get_conflict_list` | 冲突列表 | 获取勾稽校验异常详情 |
| `get_report_preview` | 报告预览 | 查看报告章节内容 |
| `get_task_progress` | 任务进度 | 查询处理进度 |
| `health_check` | 健康检查 | 验证MCP Server及核心组件运行状态 |

---

## 📈 数据成果

| 指标 | 数值 | 说明 |
|------|------|------|
| 效率提升 | **97%** | 人工半天 → AI 1分钟 |
| 指标计算准确率 | **100%** | 纯规则引擎，零误差 |
| 报告溯源覆盖率 | **100%** | 每个数据结论都有来源 |
| 财务指标 | **32项** | 覆盖 6 大类别 |
| 勾稽规则 | **8 条** | 核心报表关系全覆盖 |
| 数据库表 | **18张** | 用户/任务/报表/科目/指标/校验/冲突/报告/风险/溯源/对话/消息等 |
| API接口 | **约50个** | 16个功能模块（含知识库） |
| 前端页面 | **13个** | 首页/工作台/看板/报告/对话/风险/知识库/个人中心/登录/注册/忘记密码等 |
| 支持科目 | **100+** | 智能映射，自动适配 |

---

## 🎯 应用场景

### 中小企业财务
每月 3 号出月报，原来加班半天，现在上传即生成，财务人员专注分析而非计算。

### 审计助理
初步分析性复核，原来要手动算指标、勾稽检查，现在自动出结果，效率翻倍。

### 财会学生
课程作业、实习报告，原来不知道怎么写、写不专业，现在有专业模板和讲解。

### 投研简报
快速生成企业财务概况，原来要整理数据半天，现在 1 分钟出初步分析。

---

## 📚 文档索引

| 文档 | 说明 |
|------|------|
| [01-项目说明.md](docs/01-项目说明.md) | 项目概述、技术架构、文件结构详解 |
| [02-数据库字典.md](docs/02-数据库字典.md) | 15张数据表结构、字段说明、索引设计 |
| [03-API接口文档.md](docs/03-API接口文档.md) | 14个模块、约44个API接口详细说明 |
| [04-部署指南.md](docs/04-部署指南.md) | 开发环境、生产环境部署步骤 |
| [05-规划功能清单.md](docs/05-规划功能清单.md) | 功能规划与迭代路线图 |
| [06-MCP-Server配置说明.md](docs/06-MCP-Server配置说明.md) | MCP 服务器配置与启动说明 |
| [07-扣子MCP插件版本描述.md](docs/07-扣子MCP插件版本描述.md) | 扣子 MCP 插件版本迭代记录 |

---

## 📄 License

MIT License

---

## 🙏 致谢

- [FastAPI](https://fastapi.tiangong.com/) - 现代 Python Web 框架
- [React](https://react.dev/) - 前端框架
- [FastMCP](https://github.com/jlowin/fastmcp) - MCP 协议框架
- [扣子（Coze）](https://www.coze.cn/) - 智能体平台
- [硅基流动](https://siliconflow.cn/) - 大模型 API 服务
- [Recharts](https://recharts.org/) - React 图表库
- [Zustand](https://zustand-demo.pmnd.rs/) - 轻量级状态管理

---

<p align="center">
  <b>审报通 · 让财务分析更专业</b><br>
  <sub>基于自研 Agent 引擎 + MCP 协议打造</sub>
</p>
