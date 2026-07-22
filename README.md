# 审报通 - 财务分析报告智能生成系统

基于 FastAPI + Vue3 的全栈 Web 应用，集成自研 Agent 引擎与 MCP 协议，实现财务数据解析、指标计算、勾稽检查、风险分析及报告智能生成。

## 技术栈

- **后端**: FastAPI (Python 3.11+), SQLAlchemy, SQLite
- **前端**: Vue 3, TypeScript, Vite, Zustand
- **AI**: 自研 Agent 引擎 + MCP 协议工具调用
- **部署**: Uvicorn (开发), Nginx + Gunicorn (生产)

## 项目结构

```
backend/
├── app/
│   ├── agents/          # Agent 引擎（对话管理、工具调度）
│   ├── routers/         # API 路由
│   ├── models/          # 数据库模型
│   ├── services/        # 业务服务层
│   ├── utils/           # 工具函数
│   ├── database.py      # 数据库配置
│   └── main.py          # 应用入口
├── requirements.txt
└── .env.example

frontend/
├── src/
│   ├── api/             # API 客户端
│   ├── components/      # 组件
│   ├── stores/          # 状态管理
│   ├── views/           # 页面视图
│   ├── types/           # TypeScript 类型定义
│   └── main.tsx         # 入口文件
├── package.json
└── vite.config.ts

mcp-server/              # MCP 协议服务器
docs/                    # 项目文档
```

## 快速开始

### 后端

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate  # Windows
pip install -r requirements.txt
cp .env.example .env     # 编辑配置
python -m uvicorn app.main:app --reload --port 8000
```

### 前端

```bash
cd frontend
npm install
npm run dev
```

### MCP 服务器

```bash
cd mcp-server
pip install -r requirements.txt
python server.py
```

## 功能特性

- 财务报表解析（PDF/图片/Excel）
- 财务指标自动计算
- 勾稽关系智能检查
- 风险识别与预警
- 报告智能生成与导出
- 多轮对话式分析
- 工具调用可视化

## 环境要求

- Python 3.11+
- Node.js 18+
- 腾讯云 ADP 服务（可选，用于多 Agent 模式）