# 审报通系统 - API接口文档

> 本文档描述"审报通"财会专业报告智能生成系统的后端API接口规范，包含接口概览、各模块详细接口定义、错误码及通用格式。
> 框架：FastAPI (Python) | 基础URL：`http://localhost:8000/api/v1` | 数据格式：JSON

---

## 一、接口概览

### 1.1 基础信息

| 项目 | 说明 |
|------|------|
| 基础URL | `http://localhost:8000/api/v1` |
| 通信协议 | HTTP/HTTPS |
| 请求数据格式 | JSON（上传接口使用 `multipart/form-data`） |
| 响应数据格式 | JSON（文件下载接口返回二进制流） |
| 字符编码 | UTF-8 |
| 接口风格 | RESTful API |
| 后端框架 | FastAPI (Python 3.11+) |
| 接口版本 | v1（URL路径版本化 `/api/v1/`） |
| 自动文档 | Swagger UI: `http://localhost:8000/docs`，ReDoc: `http://localhost:8000/redoc` |

### 1.2 认证说明

系统采用 **JWT Bearer Token** 认证机制，认证接口（注册/登录）无需Token，其他接口需在请求头携带Token。

| 认证方式 | 说明 | 配置项 |
|---------|------|--------|
| JWT Token | 请求头携带 `Authorization: Bearer <token>` | `AUTH_ENABLED=true` |
| 无认证模式 | 配置关闭认证，所有接口可直接访问 | `AUTH_ENABLED=false` |

> 通过 `.env` 配置 `AUTH_ENABLED` 控制是否启用认证。MVP演示模式可关闭认证便于调试。

**Token获取方式：**
- 注册成功后自动返回Token
- 登录成功后返回Token
- Token有效期：默认1440分钟（24小时）

**通用请求头（认证接口）：**
```
Content-Type: application/json
Accept: application/json
Authorization: Bearer <your-token>
X-Request-ID: <uuid>（可选，用于链路追踪）
```

**通用响应头：**

```
Content-Type: application/json; charset=utf-8
X-Request-ID: <uuid>（与请求头一致或自动生成）
X-Process-Time: <毫秒数>
```

### 1.3 通用响应格式

所有接口（除文件下载和SSE外）统一使用以下响应格式：

```json
{
    "code": 0,
    "message": "success",
    "data": { ... },
    "request_id": "req-xxxxxx",
    "timestamp": "2025-01-15T10:30:00Z"
}
```

| 字段 | 类型 | 说明 |
|------|------|------|
| code | integer | 业务状态码，0表示成功，非0表示错误（详见第八章错误码） |
| message | string | 业务消息，成功时为"success"，错误时为错误描述 |
| data | object/array/null | 业务数据，成功时返回对应数据，错误时可能为null或包含错误详情 |
| request_id | string | 请求唯一标识，用于问题排查和链路追踪 |
| timestamp | string | 响应时间（ISO8601格式，UTC时区） |

### 1.4 模块划分

本系统API分为 **14大模块**，共 **约50个** 接口：

| 模块 | 路径前缀 | 核心职责 | 接口数 |
|------|---------|---------|--------|
| 系统模块 | `/api/v1/system/*` | 健康检查、系统配置、指标字典 | 3 |
| 认证模块 | `/api/v1/auth/*` | 用户注册、登录、个人信息管理 | 5 |
| 上传模块 | `/api/v1/upload/*` | 任务创建、文件上传、处理触发、任务列表 | 7 |
| 解析模块 | `/api/v1/parse/*` | 解析状态、报表查看、科目明细 | 3 |
| 报表模块 | `/api/v1/statements/*` | 财务报表列表、详情、科目查询 | 3 |
| 分析模块 | `/api/v1/analyze/*` | 指标计算、勾稽校验、指标详情 | 4 |
| 冲突检测模块 | `/api/v1/conflict/*` | 冲突列表、标记解决 | 2 |
| 报告模块 | `/api/v1/report/*` | 报告列表、报告详情、触发生成 | 3 |
| 风险报告模块 | `/api/v1/risk/*` | 风险报告列表、概览、详情 | 3 |
| 溯源引用模块 | `/api/v1/citations/*` | 引用列表、引用溯源详情 | 2 |
| 聊天模块 | `/api/v1/chat/*` | 对话管理（含删除/重命名）、消息发送（SSE流式） | 6 |
| 搜索模块 | `/api/v1/search/*` | 跨模块关键词搜索（任务、报告、对话） | 1 |
| Agent模块 | `/api/v1/agent/*` | Agent任务提交、进度、结果、健康检查 | 4 |
| 溯源/SSE模块 | `/api/v1/source/*` | 任务处理进度（SSE流式推送） | 1 |

> **说明**：更多规划中的接口详见 [05-规划功能清单.md](05-规划功能清单.md)。工作台统计、批量冲突处理、科目映射修正等功能待后续版本实现。

---

## 二、系统模块 API

### 2.1 健康检查

- **接口名称：** 健康检查
- **请求方法：** `GET`
- **接口路径：** `/api/v1/system/health`
- **接口说明：** 检查后端服务及各组件运行状态，前端可定时轮询此接口判断服务是否可用

**请求参数：** 无

**请求体：** 无

**响应体：**
```json
{
    "code": 0,
    "message": "success",
    "data": {
        "status": "healthy",
        "version": "1.0.0",
        "timestamp": "2025-01-15T10:30:00Z",
        "uptime_seconds": 3600,
        "components": {
            "database": "connected",
            "llm_service": "available",
            "file_storage": "writable"
        }
    },
    "request_id": "req-a1b2c3d4",
    "timestamp": "2025-01-15T10:30:00Z"
}
```

**响应字段说明：**

| 字段 | 类型 | 说明 |
|------|------|------|
| data.status | string | 服务整体状态：healthy/degraded/unhealthy |
| data.version | string | 系统版本号 |
| data.uptime_seconds | integer | 服务已运行秒数 |
| data.components.database | string | 数据库连接状态：connected/disconnected |
| data.components.llm_service | string | 大模型服务状态：available/unavailable |
| data.components.file_storage | string | 文件存储状态：writable/readonly/error |

---

### 2.2 获取系统配置

- **接口名称：** 获取系统配置
- **请求方法：** `GET`
- **接口路径：** `/api/v1/system/config`
- **接口说明：** 获取前端所需的系统配置参数（支持的文件类型、大小限制、行业列表等），前端初始化时调用一次

**请求参数：** 无

**请求体：** 无

**响应体：**
```json
{
    "code": 0,
    "message": "success",
    "data": {
        "max_file_size_mb": 50,
        "allowed_extensions": ["xlsx", "xls", "pdf"],
        "max_files_per_task": 10,
        "supported_statement_types": [
            {"value": "balance_sheet", "label": "资产负债表"},
            {"value": "income_statement", "label": "利润表"},
            {"value": "cash_flow_statement", "label": "现金流量表"}
        ],
        "industries": [
            {"value": "manufacturing", "label": "制造业"},
            {"value": "retail", "label": "零售业"},
            {"value": "internet", "label": "互联网"},
            {"value": "other", "label": "其他"}
        ],
        "report_types": [
            {"value": "brief", "label": "简版报告"},
            {"value": "standard", "label": "标准报告"},
            {"value": "detailed", "label": "详细报告"}
        ],
        "llm_enabled": true,
        "llm_model_name": "doubao-pro",
        "default_currency_unit": "元"
    },
    "request_id": "req-b2c3d4e5",
    "timestamp": "2025-01-15T10:31:00Z"
}
```

---

### 2.3 获取指标规则库

- **接口名称：** 获取指标规则库
- **请求方法：** `GET`
- **接口路径：** `/api/v1/system/indicators`
- **接口说明：** 获取系统支持的所有财务指标定义（含公式、参考标准），用于前端指标字典展示和帮助说明

**请求参数：**

| 参数名 | 位置 | 类型 | 必填 | 默认值 | 说明 |
|--------|------|------|------|--------|------|
| category | query | string | 否 | （全部） | 按指标大类筛选：profitability/solvency/operation/growth/cashflow/structure |

**请求体：** 无

**响应体：**
```json
{
    "code": 0,
    "message": "success",
    "data": [
        {
            "metric_code": "roe",
            "metric_name": "净资产收益率",
            "metric_category": "profitability",
            "category_name": "盈利能力",
            "formula_desc": "净利润÷平均所有者权益×100%",
            "unit": "%",
            "is_key_metric": true,
            "calculation_order": 3,
            "evaluation_standard": "≥15%优秀，10%-15%良好，5%-10%一般，<5%较差",
            "description": "反映股东权益的收益水平，是衡量公司运用自有资本效率的核心指标"
        },
        {
            "metric_code": "current_ratio",
            "metric_name": "流动比率",
            "metric_category": "solvency",
            "category_name": "偿债能力",
            "formula_desc": "流动资产÷流动负债",
            "unit": "倍",
            "is_key_metric": true,
            "calculation_order": 10,
            "evaluation_standard": "传统经验值2左右，过高说明资金利用效率低，过低说明短期偿债压力大",
            "description": "衡量企业短期偿债能力的基本指标"
        }
    ],
    "request_id": "req-c3d4e5f6",
    "timestamp": "2025-01-15T10:32:00Z"
}
```

---

## 三、上传模块 API

### 3.1 创建上传任务

- **接口名称：** 创建上传任务
- **请求方法：** `POST`
- **接口路径：** `/api/v1/upload/tasks`
- **接口说明：** 创建一个新的财务分析任务，返回task_id用于后续上传文件和触发处理

**请求参数：** 无（参数在请求体中）

**请求体：**
```json
{
    "task_name": "XX科技2025年度财务分析",
    "company_name": "XX科技有限公司",
    "report_period": "2025年度",
    "industry_type": "internet"
}
```

**请求体字段说明：**

| 字段名 | 类型 | 必填 | 默认值 | 说明 |
|--------|------|------|--------|------|
| task_name | string | 否 | 自动生成 | 任务名称，用户自定义，便于历史任务识别 |
| company_name | string | 否 | null | 被分析企业名称，不传则从报表中自动提取 |
| report_period | string | 否 | null | 报告期间描述，如"2025年度"、"2025年Q3" |
| industry_type | string | 否 | "other" | 行业类型，用于行业基准对比，可选值：manufacturing/retail/internet/other |

**响应体：**
```json
{
    "code": 0,
    "message": "任务创建成功",
    "data": {
        "task_id": 123,
        "task_no": "SBT20250115000001",
        "task_name": "XX科技2025年度财务分析",
        "task_status": "pending",
        "upload_url": "/api/v1/upload/tasks/123/files",
        "expires_at": "2025-01-15T11:30:00Z"
    },
    "request_id": "req-d4e5f6g7",
    "timestamp": "2025-01-15T10:33:00Z"
}
```

**响应字段说明：**

| 字段 | 类型 | 说明 |
|------|------|------|
| data.task_id | integer | 任务ID，后续所有接口均需使用此ID |
| data.task_no | string | 任务编号（业务主键），格式SBT+年月日+6位序号 |
| data.upload_url | string | 文件上传接口路径，前端直接拼接使用 |

---

### 3.2 上传文件

- **接口名称：** 上传财务报表文件
- **请求方法：** `POST`
- **接口路径：** `/api/v1/upload/tasks/{task_id}/files`
- **接口说明：** 向指定任务上传财务报表文件，支持多文件分次上传。使用 `multipart/form-data` 格式。支持Excel（.xlsx/.xls）和PDF格式

**Content-Type：** `multipart/form-data`

**路径参数：**

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| task_id | path | integer | 是 | 任务ID（创建任务接口返回） |

**Form-Data参数：**

| 参数名 | 类型 | 必填 | 默认值 | 说明 |
|--------|------|------|--------|------|
| file | file | 是 | - | 上传的文件（单个文件） |
| statement_type_hint | string | 否 | null | 报表类型提示：balance_sheet/income_statement/cash_flow_statement，不传则系统自动识别 |

**请求体：** form-data格式，无JSON请求体

**响应体：**
```json
{
    "code": 0,
    "message": "文件上传成功",
    "data": {
        "file_id": 456,
        "task_id": 123,
        "original_filename": "资产负债表2025.xlsx",
        "stored_filename": "a1b2c3d4-e5f6-7890-abcd-ef1234567890.xlsx",
        "file_size": 256789,
        "file_type": "xlsx",
        "statement_type_hint": "balance_sheet",
        "parse_status": "pending",
        "uploaded_at": "2025-01-15T10:34:00Z"
    },
    "request_id": "req-e5f6g7h8",
    "timestamp": "2025-01-15T10:34:00Z"
}
```

**错误响应（文件格式不支持）：**
```json
{
    "code": 1001,
    "message": "不支持的文件格式，仅支持xlsx、xls、pdf格式",
    "details": {
        "allowed_extensions": ["xlsx", "xls", "pdf"],
        "received_extension": "csv"
    },
    "request_id": "req-error-001",
    "timestamp": "2025-01-15T10:34:05Z"
}
```

---

### 3.3 获取任务文件列表

- **接口名称：** 获取任务已上传文件列表
- **请求方法：** `GET`
- **接口路径：** `/api/v1/upload/tasks/{task_id}/files`
- **接口说明：** 查询指定任务已上传的所有文件及其解析状态

**路径参数：**

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| task_id | path | integer | 是 | 任务ID |

**查询参数：** 无

**请求体：** 无

**响应体：**
```json
{
    "code": 0,
    "message": "success",
    "data": [
        {
            "file_id": 456,
            "original_filename": "资产负债表2025.xlsx",
            "file_size": 256789,
            "file_type": "xlsx",
            "statement_type_hint": "balance_sheet",
            "parse_status": "parsed",
            "parse_confidence": 95.5,
            "detected_statement_type": "balance_sheet",
            "uploaded_at": "2025-01-15T10:34:00Z"
        },
        {
            "file_id": 457,
            "original_filename": "利润表2025.xlsx",
            "file_size": 128500,
            "file_type": "xlsx",
            "statement_type_hint": null,
            "parse_status": "parsed",
            "parse_confidence": 98.0,
            "detected_statement_type": "income_statement",
            "uploaded_at": "2025-01-15T10:35:00Z"
        }
    ],
    "request_id": "req-f6g7h8i9",
    "timestamp": "2025-01-15T10:36:00Z"
}
```

**parse_status 枚举值：**

| 值 | 含义 |
|----|------|
| pending | 待解析 |
| parsing | 解析中 |
| parsed | 已解析 |
| failed | 解析失败 |

---

### 3.4 删除已上传文件

- **接口名称：** 删除已上传文件
- **请求方法：** `DELETE`
- **接口路径：** `/api/v1/upload/files/{file_id}`
- **接口说明：** 删除已上传的文件。仅在任务状态为pending/uploaded（尚未开始处理）时允许删除

**路径参数：**

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| file_id | path | integer | 是 | 文件ID |

**请求体：** 无

**响应体：**
```json
{
    "code": 0,
    "message": "文件已删除",
    "data": null,
    "request_id": "req-g7h8i9j0",
    "timestamp": "2025-01-15T10:37:00Z"
}
```

**错误响应（任务已开始处理，不允许删除）：**
```json
{
    "code": 1005,
    "message": "任务已开始处理，无法删除文件",
    "details": {
        "current_status": "parsing"
    },
    "request_id": "req-error-002",
    "timestamp": "2025-01-15T10:37:30Z"
}
```

---

### 3.5 开始处理任务

- **接口名称：** 触发任务处理流水线
- **请求方法：** `POST`
- **接口路径：** `/api/v1/upload/tasks/{task_id}/process`
- **接口说明：** 文件上传完成后，触发完整处理流水线（解析→分析→生成报告）。接口异步执行，立即返回，前端通过SSE进度接口或轮询获取处理进度

**路径参数：**

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| task_id | path | integer | 是 | 任务ID |

**请求体：**
```json
{
    "auto_generate_report": true,
    "report_type": "standard",
    "enable_llm_polish": true
}
```

**请求体字段说明：**

| 字段名 | 类型 | 必填 | 默认值 | 说明 |
|--------|------|------|--------|------|
| auto_generate_report | boolean | 否 | true | 分析完成后是否自动生成报告；若为false，分析完成后停在analyzed状态，需手动调用生成报告接口 |
| report_type | string | 否 | "standard" | 报告类型：brief/standard/detailed |
| enable_llm_polish | boolean | 否 | true | 是否启用大模型对报告文字进行润色 |

**响应体（202 Accepted）：**
```json
{
    "code": 0,
    "message": "任务已开始处理",
    "data": {
        "task_id": 123,
        "task_status": "parsing",
        "current_stage": "parse",
        "progress_percent": 20,
        "estimated_seconds": 30,
        "progress_sse_url": "/api/v1/source/tasks/123/progress"
    },
    "request_id": "req-h8i9j0k1",
    "timestamp": "2025-01-15T10:38:00Z"
}
```

**响应字段说明：**

| 字段 | 类型 | 说明 |
|------|------|------|
| data.estimated_seconds | integer | 预计处理耗时（秒），供前端展示倒计时 |
| data.progress_sse_url | string | SSE进度推送接口路径，前端通过EventSource订阅实时进度 |

---

### 3.6 获取任务列表

- **接口名称：** 获取任务列表（分页）
- **请求方法：** `GET`
- **接口路径：** `/api/v1/upload/tasks`
- **接口说明：** 获取当前用户的上传任务列表，支持分页和筛选

**请求头：** `Authorization: Bearer <token>`（认证开启时）

**查询参数：**

| 参数名 | 位置 | 类型 | 必填 | 默认值 | 说明 |
|--------|------|------|------|--------|------|
| task_status | query | string | 否 | （全部） | 按状态筛选：pending/processing/completed/failed |
| keyword | query | string | 否 | - | 按任务名或企业名模糊搜索 |
| page | query | integer | 否 | 1 | 页码 |
| page_size | query | integer | 否 | 10 | 每页条数 |

**响应体：**
```json
{
    "code": 0,
    "message": "success",
    "data": {
        "items": [
            {
                "id": 123,
                "task_no": "SBT20250115000001",
                "task_name": "XX科技2025年度财务分析",
                "task_status": "completed",
                "company_name": "XX科技有限公司",
                "report_period": "2025年度",
                "industry_type": "internet",
                "current_stage": "report",
                "progress_percent": 100,
                "created_at": "2025-01-15T10:30:00Z",
                "completed_at": "2025-01-15T10:45:00Z"
            }
        ],
        "pagination": {
            "page": 1,
            "page_size": 10,
            "total": 5,
            "total_pages": 1,
            "has_prev": false,
            "has_next": false
        }
    },
    "request_id": "req-upload-006",
    "timestamp": "2025-01-15T13:00:00Z"
}
```

---

### 3.7 获取任务详情

- **接口名称：** 获取任务详情（含文件列表）
- **请求方法：** `GET`
- **接口路径：** `/api/v1/upload/tasks/{task_id}`
- **接口说明：** 获取单个任务的详细信息，包含关联的文件列表

**路径参数：**

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| task_id | path | integer | 是 | 任务ID |

**响应体：**
```json
{
    "code": 0,
    "message": "success",
    "data": {
        "id": 123,
        "task_no": "SBT20250115000001",
        "task_name": "XX科技2025年度财务分析",
        "task_status": "completed",
        "company_name": "XX科技有限公司",
        "report_period": "2025年度",
        "industry_type": "internet",
        "current_stage": "report",
        "progress_percent": 100,
        "error_message": null,
        "files": [
            {
                "id": 1,
                "original_filename": "资产负债表.xlsx",
                "file_size": 25600,
                "file_type": "xlsx",
                "statement_type_hint": null,
                "parse_status": "completed",
                "uploaded_at": "2025-01-15T10:32:00Z"
            }
        ],
        "started_at": "2025-01-15T10:35:00Z",
        "completed_at": "2025-01-15T10:45:00Z",
        "created_at": "2025-01-15T10:30:00Z",
        "updated_at": "2025-01-15T10:45:00Z"
    },
    "request_id": "req-upload-007",
    "timestamp": "2025-01-15T13:05:00Z"
}
```

---

## 四、解析模块 API

### 4.1 获取解析状态

- **接口名称：** 获取财务报表解析状态
- **请求方法：** `GET`
- **接口路径：** `/api/v1/parse/tasks/{task_id}/status`
- **接口说明：** 获取文件解析进度、已识别报表列表、未映射科目等信息，用于解析进度展示和人工确认映射

**路径参数：**

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| task_id | path | integer | 是 | 任务ID |

**请求体：** 无

**响应体：**
```json
{
    "code": 0,
    "message": "success",
    "data": {
        "task_id": 123,
        "parse_status": "parsed",
        "progress_percent": 50,
        "files": [
            {
                "file_id": 456,
                "original_filename": "资产负债表2025.xlsx",
                "parse_status": "parsed",
                "parse_confidence": 95.5,
                "detected_statement_type": "balance_sheet",
                "detected_period": "2025-12-31",
                "total_items_found": 42,
                "unmapped_count": 1
            }
        ],
        "statements_found": [
            {"statement_id": 100, "type": "balance_sheet", "name": "资产负债表", "items_count": 42, "is_balanced": true},
            {"statement_id": 101, "type": "income_statement", "name": "利润表", "items_count": 28, "is_balanced": true},
            {"statement_id": 102, "type": "cash_flow_statement", "name": "现金流量表", "items_count": 35, "is_balanced": null}
        ],
        "unmapped_subjects": [
            {
                "item_id": 1050,
                "subject_name_raw": "其他权益工具投资",
                "statement_type": "balance_sheet",
                "mapping_confidence": 45.0,
                "suggested_mappings": [
                    {"subject": "其他非流动金融资产", "confidence": 45},
                    {"subject": "长期股权投资", "confidence": 30}
                ],
                "source_location": {"row": 22, "cell": "C24"}
            }
        ],
        "can_continue_to_analyze": true
    },
    "request_id": "req-i9j0k1l2",
    "timestamp": "2025-01-15T10:40:00Z"
}
```

**响应字段说明：**

| 字段 | 类型 | 说明 |
|------|------|------|
| data.can_continue_to_analyze | boolean | 是否可以继续分析阶段；核心报表（资产负债表+利润表）解析成功且无阻断性异常时为true |
| data.unmapped_subjects | array | 未能自动映射的科目列表，需用户人工确认 |

---

### 4.2 获取财务报表列表

- **接口名称：** 获取财务报表列表
- **请求方法：** `GET`
- **接口路径：** `/api/v1/parse/tasks/{task_id}/statements`
- **接口说明：** 获取解析后识别出的财务报表列表（资产负债表/利润表/现金流量表）

**路径参数：**

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| task_id | path | integer | 是 | 任务ID |

**响应体：**
```json
{
    "code": 0,
    "message": "success",
    "data": [
        {
            "id": 1,
            "statement_type": "balance_sheet",
            "statement_name": "资产负债表",
            "period_start": "2025-01-01",
            "period_end": "2025-12-31",
            "period_type": "year",
            "currency_unit": "人民币元",
            "sheet_name": "Sheet1",
            "total_items": 56,
            "is_balanced": true,
            "parse_remark": "自动识别成功"
        }
    ],
    "request_id": "req-parse-002",
    "timestamp": "2025-01-15T10:42:00Z"
}
```

---

### 4.3 获取财务科目明细

- **接口名称：** 获取财务科目明细
- **请求方法：** `GET`
- **接口路径：** `/api/v1/parse/tasks/{task_id}/items`
- **接口说明：** 获取解析后的财务科目明细数据，支持按报表类型过滤

**路径参数：**

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| task_id | path | integer | 是 | 任务ID |

**查询参数：**

| 参数名 | 位置 | 类型 | 必填 | 默认值 | 说明 |
|--------|------|------|------|--------|------|
| statement_type | query | string | 否 | （全部） | 按报表类型筛选：balance_sheet/income_statement/cash_flow_statement |

**请求体：** 无

**响应体：**
```json
{
    "code": 0,
    "message": "success",
    "data": {
        "task_id": 123,
        "statements": [
            {
                "statement_id": 100,
                "statement_type": "balance_sheet",
                "statement_name": "资产负债表",
                "period_end": "2025-12-31",
                "currency_unit": "元",
                "is_balanced": true,
                "items": [
                    {
                        "item_id": 1001,
                        "subject_name_raw": "货币资金",
                        "subject_name_std": "货币资金",
                        "subject_category": "asset",
                        "ending_value": 1500000.00,
                        "beginning_value": 1200000.00,
                        "row_number": 3,
                        "cell_address_ending": "C5",
                        "cell_address_beginning": "B5",
                        "line_no": "1",
                        "mapping_confidence": 100.00,
                        "mapping_source": "auto",
                        "source_info": {
                            "file_name": "资产负债表2025.xlsx",
                            "sheet_name": "资产负债表",
                            "cell": "C5"
                        }
                    }
                ],
                "summary": {
                    "total_assets_ending": 5000000.00,
                    "total_assets_beginning": 4500000.00,
                    "total_liabilities_ending": 3000000.00,
                    "total_equity_ending": 2000000.00,
                    "balance_check": "passed",
                    "balance_deviation": 0
                }
            }
        ]
    },
    "request_id": "req-j0k1l2m3",
    "timestamp": "2025-01-15T10:41:00Z"
}
```

---

### 4.3 确认/修正科目映射

- **接口名称：** 人工修正科目映射
- **请求方法：** `PUT`
- **接口路径：** `/api/v1/parse/items/{item_id}/mapping`
- **接口说明：** 当自动映射置信度低时，用户可通过此接口手动确认或修正科目映射。修正后科目将以人工确认为准

**路径参数：**

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| item_id | path | integer | 是 | 财务科目数据ID |

**请求体：**
```json
{
    "subject_name_std": "其他非流动金融资产",
    "subject_category": "asset",
    "confirm": true
}
```

**请求体字段说明：**

| 字段名 | 类型 | 必填 | 默认值 | 说明 |
|--------|------|------|--------|------|
| subject_name_std | string | 是 | - | 修正后的标准科目名称（需为系统预置的标准科目） |
| subject_category | string | 是 | - | 修正后的科目大类：asset/liability/equity/revenue/cost/expense/cashflow_in/cashflow_out |
| confirm | boolean | 否 | true | true=确认当前映射（含自动映射结果），false=重新映射 |

**响应体：**
```json
{
    "code": 0,
    "message": "科目映射已更新",
    "data": {
        "item_id": 1050,
        "subject_name_raw": "其他权益工具投资",
        "subject_name_std": "其他非流动金融资产",
        "subject_category": "asset",
        "mapping_source": "manual",
        "mapping_confidence": 100.00,
        "updated_at": "2025-01-15T10:42:00Z"
    },
    "request_id": "req-k1l2m3n4",
    "timestamp": "2025-01-15T10:43:00Z"
}
```

---

### 4.4 规划中接口

> 以下接口为规划中功能，暂未实现，详细设计见 [05-规划功能清单.md](05-规划功能清单.md#21-解析模块2个接口)：
> - 确认/修正科目映射：`PUT /api/v1/parse/items/{item_id}/mapping`
> - 获取未映射科目列表：`GET /api/v1/parse/tasks/{task_id}/unmapped`
> - 重新解析：`POST /api/v1/parse/tasks/{task_id}/reparse`

---

## 五、分析模块 API

### 5.1 获取指标计算结果

- **接口名称：** 获取财务指标计算结果
- **请求方法：** `GET`
- **接口路径：** `/api/v1/analyze/tasks/{task_id}/metrics`
- **接口说明：** 获取指定任务的所有财务指标计算结果，按6大类别分组

**请求头：** `Authorization: Bearer <token>`（认证开启时）

**路径参数：**

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| task_id | path | integer | 是 | 任务ID |

**查询参数：**

| 参数名 | 位置 | 类型 | 必填 | 默认值 | 说明 |
|--------|------|------|------|--------|------|
| category | query | string | 否 | （全部） | 按指标类别筛选：solvency/profitability/operation/growth/cashflow/debt |
| is_key_metric | query | boolean | 否 | - | 是否只返回核心指标 |

**响应体：**
```json
{
    "code": 0,
    "message": "success",
    "data": {
        "task_id": 123,
        "total_metrics": 32,
        "categories": [
            {
                "category_code": "solvency",
                "category_name": "偿债能力",
                "metrics": [
                    {
                        "metric_code": "current_ratio",
                        "metric_name": "流动比率",
                        "metric_category": "solvency",
                        "metric_value": 2.1,
                        "metric_unit": "倍",
                        "display_value": "2.10",
                        "previous_value": 1.85,
                        "yoy_change": 13.51,
                        "industry_avg": 1.5,
                        "evaluation_level": "good",
                        "evaluation_text": "流动比率高于行业平均，短期偿债能力较强",
                        "formula_desc": "流动资产 / 流动负债",
                        "is_key_metric": true
                    }
                ]
            }
        ]
    },
    "request_id": "req-analyze-001",
    "timestamp": "2025-01-15T10:46:00Z"
}
```

---

### 5.2 获取单个指标详情

- **接口名称：** 获取单个指标详情
- **请求方法：** `GET`
- **接口路径：** `/api/v1/analyze/tasks/{task_id}/metrics/{metric_code}`
- **接口说明：** 获取单个财务指标的详细信息，包含计算过程、趋势对比

**路径参数：**

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| task_id | path | integer | 是 | 任务ID |
| metric_code | path | string | 是 | 指标编码（如roe、current_ratio） |

**响应体：**
```json
{
    "code": 0,
    "message": "success",
    "data": {
        "metric_code": "roe",
        "metric_name": "净资产收益率",
        "metric_category": "profitability",
        "metric_value": 18.5,
        "metric_unit": "%",
        "display_value": "18.50%",
        "previous_value": 15.2,
        "yoy_change": 21.71,
        "industry_avg": 12.0,
        "evaluation_level": "excellent",
        "evaluation_text": "ROE显著高于行业平均，盈利能力优秀",
        "formula_desc": "净利润 / 平均所有者权益 × 100%",
        "is_key_metric": true,
        "calculation_steps": [
            {
                "step_no": 1,
                "description": "计算平均所有者权益",
                "formula": "(期初 + 期末) / 2",
                "result": 2000000
            },
            {
                "step_no": 2,
                "description": "计算ROE",
                "formula": "净利润 / 平均所有者权益",
                "result": 18.5
            }
        ],
        "trend_comparison": {
            "current": 18.5,
            "previous": 15.2,
            "yoy_change": 21.71,
            "industry_avg": 12.0,
            "evaluation": "较上年提升3.3个百分点，显著高于行业平均"
        },
        "source_citations": [
            {"citation_id": 5001, "citation_no": "[1]", "description": "数据来源：利润表-净利润"}
        ]
    },
    "request_id": "req-analyze-002",
    "timestamp": "2025-01-15T10:49:00Z"
}
```

---

### 5.3 获取勾稽校验结果

- **接口名称：** 获取勾稽校验结果
- **请求方法：** `GET`
- **接口路径：** `/api/v1/analyze/tasks/{task_id}/audits`
- **接口说明：** 获取8条勾稽校验规则的执行结果（G01-G08）

**路径参数：**

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| task_id | path | integer | 是 | 任务ID |

**响应体：**
```json
{
    "code": 0,
    "message": "success",
    "data": {
        "task_id": 123,
        "summary": {
            "total_rules": 8,
            "passed": 5,
            "warning": 2,
            "failed": 1,
            "skipped": 0,
            "blocking_issues": 1
        },
        "results": [
            {
                "audit_id": 1,
                "rule_code": "G01",
                "rule_name": "资产负债表平衡校验",
                "rule_category": "identity",
                "check_status": "failed",
                "severity_level": "high",
                "expected_value": 12500000,
                "actual_value": 12520000,
                "deviation_amount": 20000,
                "deviation_rate": 0.16,
                "threshold_value": 0.5,
                "check_formula": "资产总计 = 负债合计 + 所有者权益合计",
                "is_blocking": true,
                "analysis_conclusion": "资产负债表不平衡，差异20,000元",
                "suggestion": "请核查资产负债表数据准确性",
                "related_items": ["资产总计", "负债合计", "所有者权益合计"],
                "checked_at": "2025-01-15T10:47:00Z"
            }
        ]
    },
    "request_id": "req-analyze-003",
    "timestamp": "2025-01-15T10:47:00Z"
}
```

---

## 六、报告模块 API

### 6.1 生成财务分析报告
                "metric_code": "roe",
                "metric_name": "净资产收益率",
                "metric_category": "profitability",
                "metric_category_name": "盈利能力",
                "metric_value": 18.5,
                "metric_unit": "%",
                "display_value": "18.50%",
                "previous_value": 15.2,
                "yoy_change": 21.71,
                "industry_avg": 12.0,
                "evaluation_level": "excellent",
                "evaluation_text": "ROE为18.5%，处于行业优秀水平，股东回报能力较强",
                "is_key_metric": true,
                "formula_desc": "净利润÷平均所有者权益×100%"
            }
        ]
    },
    "request_id": "req-o5p6q7r8",
    "timestamp": "2025-01-15T10:47:00Z"
}
```

**evaluation_level 等级与颜色对应：**

| 值 | 中文 | 颜色 |
|----|------|------|
| excellent | 优秀 | #10b981（绿色） |
| good | 良好 | #34d399（浅绿） |
| normal | 一般 | #fbbf24（黄色） |
| warning | 警告 | #f97316（橙色） |
| danger | 危险 | #ef4444（红色） |
| unknown | 无法评价 | #9ca3af（灰色） |

---

### 5.3 获取勾稽校验结果

- **接口名称：** 获取勾稽关系校验结果
- **请求方法：** `GET`
- **接口路径：** `/api/v1/analyze/tasks/{task_id}/audit`
- **接口说明：** 获取G01-G08勾稽校验结果及异常清单，用于"风险提示"页面

**路径参数：**

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| task_id | path | integer | 是 | 任务ID |

**查询参数：**

| 参数名 | 位置 | 类型 | 必填 | 默认值 | 说明 |
|--------|------|------|------|--------|------|
| severity | query | string | 否 | （全部） | 按严重程度筛选：severe/medium/mild |
| status | query | string | 否 | （全部） | 按校验状态筛选：passed/warning/failed/skipped |

**请求体：** 无

**响应体：**
```json
{
    "code": 0,
    "message": "success",
    "data": {
        "task_id": 123,
        "summary": {
            "total_rules": 8,
            "passed": 5,
            "warning": 2,
            "failed": 1,
            "skipped": 0,
            "blocking_issues": 0
        },
        "results": [
            {
                "audit_id": 3001,
                "rule_code": "G01",
                "rule_name": "资产负债表平衡校验",
                "rule_category": "balance",
                "check_status": "passed",
                "severity_level": "info",
                "expected_value": 5000000.00,
                "actual_value": 5000000.00,
                "deviation_amount": 0,
                "deviation_rate": 0,
                "check_formula": "资产总计 = 负债合计 + 所有者权益合计",
                "analysis_conclusion": "资产总计 = 负债 + 所有者权益，报表完全平衡",
                "suggestion": null,
                "related_items": []
            },
            {
                "audit_id": 3003,
                "rule_code": "G03",
                "rule_name": "未分配利润勾稽校验",
                "rule_category": "articulation",
                "check_status": "warning",
                "severity_level": "medium",
                "expected_value": 800000.00,
                "actual_value": 720000.00,
                "deviation_amount": 80000,
                "deviation_rate": 10.00,
                "check_formula": "期末未分配利润 = 期初 + 净利润 - 分红 - 提取公积",
                "analysis_conclusion": "未分配利润期末数与理论值偏差10%，可能存在分红或提取盈余公积未单独列示",
                "suggestion": "建议检查利润分配科目，确认是否存在利润分配方案；如已实施分红，属于正常情况",
                "related_items": [1030, 1031]
            }
        ]
    },
    "request_id": "req-p6q7r8s9",
    "timestamp": "2025-01-15T10:48:00Z"
}
```

---

### 5.4 获取单指标详情（含计算溯源）

- **接口名称：** 获取单个指标详细信息
- **请求方法：** `GET`
- **接口路径：** `/api/v1/analyze/metrics/{metric_id}`
- **接口说明：** 获取单个财务指标的详细信息，包括计算过程和数据来源，用于指标详情弹窗和溯源展示

**路径参数：**

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| metric_id | path | integer | 是 | 指标结果ID |

**请求体：** 无

**响应体：**
```json
{
    "code": 0,
    "message": "success",
    "data": {
        "metric_id": 2001,
        "metric_code": "roe",
        "metric_name": "净资产收益率",
        "metric_category": "profitability",
        "metric_value": 18.5,
        "metric_unit": "%",
        "display_value": "18.50%",
        "formula_desc": "净利润÷平均所有者权益×100%",
        "calculation_process": {
            "formula": "ROE = 净利润 / ((期初所有者权益 + 期末所有者权益) / 2) × 100%",
            "input_values": {
                "net_profit": {
                    "value": 370000,
                    "display": "370,000.00元",
                    "source": {"type": "financial_item", "subject": "净利润", "statement": "利润表", "cell": "C32", "line_no": "30"}
                },
                "beginning_equity": {
                    "value": 1800000,
                    "display": "1,800,000.00元",
                    "source": {"type": "financial_item", "subject": "所有者权益合计(期初)", "statement": "资产负债表", "cell": "B28", "line_no": "28"}
                },
                "ending_equity": {
                    "value": 2200000,
                    "display": "2,200,000.00元",
                    "source": {"type": "financial_item", "subject": "所有者权益合计(期末)", "statement": "资产负债表", "cell": "C28", "line_no": "28"}
                }
            },
            "calculation_steps": [
                {
                    "step_no": 1,
                    "description": "计算平均所有者权益",
                    "formula": "(1,800,000 + 2,200,000) / 2",
                    "result": 2000000
                },
                {
                    "step_no": 2,
                    "description": "计算ROE",
                    "formula": "370,000 / 2,000,000 × 100%",
                    "result": 18.5
                }
            ]
        },
        "trend_comparison": {
            "current": 18.5,
            "previous": 15.2,
            "yoy_change": 21.71,
            "industry_avg": 12.0,
            "evaluation": "较上年提升3.3个百分点，显著高于行业平均12%的水平"
        },
        "source_citations": [
            {"citation_id": 5001, "citation_no": "[1]", "description": "数据来源：利润表-净利润，第30行"}
        ]
    },
    "request_id": "req-q7r8s9t0",
    "timestamp": "2025-01-15T10:49:00Z"
}
```

---

## 六、报告模块 API

### 6.1 生成财务分析报告

- **接口名称：** 生成分析报告（Word）
- **请求方法：** `POST`
- **接口路径：** `/api/v1/report/tasks/{task_id}/generate`
- **接口说明：** 根据已完成的分析结果，使用Jinja2模板生成Word报告（.docx），支持自动生成引用编号和溯源标注。异步执行

**路径参数：**

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| task_id | path | integer | 是 | 任务ID |

**请求体：**
```json
{
    "report_type": "standard",
    "enable_llm_polish": true,
    "include_audit_section": true,
    "include_source_appendix": true,
    "selected_chapters": null
}
```

**请求体字段说明：**

| 字段名 | 类型 | 必填 | 默认值 | 说明 |
|--------|------|------|--------|------|
| report_type | string | 否 | "standard" | 报告类型：brief/standard/detailed |
| enable_llm_polish | boolean | 否 | true | 是否使用大模型润色报告文字 |
| include_audit_section | boolean | 否 | true | 是否包含勾稽校验与风险提示章节 |
| include_source_appendix | boolean | 否 | true | 是否包含数据溯源附录 |
| selected_chapters | array | 否 | 全部章节 | 指定生成的章节编号列表，如["1","2","3"]；不传则生成全部章节 |

**响应体（202 Accepted）：**
```json
{
    "code": 0,
    "message": "报告生成已开始",
    "data": {
        "task_id": 123,
        "report_id": 4001,
        "report_status": "generating",
        "progress_percent": 75
    },
    "request_id": "req-r8s9t0u1",
    "timestamp": "2025-01-15T10:50:00Z"
}
```

---

### 6.2 获取报告列表

- **接口名称：** 获取任务的报告列表
- **请求方法：** `GET`
- **接口路径：** `/api/v1/report/tasks/{task_id}/list`
- **接口说明：** 获取指定任务下生成的所有报告版本（支持多次生成不同版本）

**路径参数：**

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| task_id | path | integer | 是 | 任务ID |

**请求体：** 无

**响应体：**
```json
{
    "code": 0,
    "message": "success",
    "data": [
        {
            "report_id": 4001,
            "report_title": "XX科技有限公司2025年度财务分析报告",
            "report_type": "standard",
            "report_type_name": "标准报告",
            "version": 1,
            "report_status": "completed",
            "llm_polished": true,
            "total_chapters": 7,
            "total_citations": 45,
            "file_size": 256000,
            "generated_at": "2025-01-15T10:52:00Z",
            "preview_url": "/api/v1/report/4001/preview",
            "download_url": "/api/v1/report/4001/download"
        }
    ],
    "request_id": "req-s9t0u1v2",
    "timestamp": "2025-01-15T10:53:00Z"
}
```

---

### 6.3 报告预览（HTML）

- **接口名称：** 报告在线预览
- **请求方法：** `GET`
- **接口路径：** `/api/v1/report/{report_id}/preview`
- **接口说明：** 返回HTML格式的报告内容用于在线预览，报告中的溯源编号支持点击跳转至来源位置

**路径参数：**

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| report_id | path | integer | 是 | 报告ID |

**请求体：** 无

**响应体：**
返回HTML页面（`Content-Type: text/html; charset=utf-8`），页面中包含完整报告内容，溯源编号以超链接形式呈现。

页面结构包含：
- 报告标题、企业信息、报告日期
- 按章节组织的分析内容
- 可点击的溯源标注（`[1]`、`[2]`等），点击后弹出来源详情
- 数据溯源附录

---

### 6.4 下载报告（Word）

- **接口名称：** 下载Word报告文件
- **请求方法：** `GET`
- **接口路径：** `/api/v1/report/{report_id}/download`
- **接口说明：** 下载生成好的.docx格式报告文件，文件末尾包含完整的"数据溯源表"附录

**路径参数：**

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| report_id | path | integer | 是 | 报告ID |

**请求体：** 无

**响应体：**
返回二进制文件流，响应头信息：

```
Content-Type: application/vnd.openxmlformats-officedocument.wordprocessingml.document
Content-Disposition: attachment; filename="XX科技2025年度财务分析报告.docx"
Content-Length: 256000
```

**错误响应（报告尚未生成完成）：**
```json
{
    "code": 6003,
    "message": "报告尚未生成完成，当前状态：generating",
    "details": {
        "current_status": "generating",
        "progress_percent": 80
    },
    "request_id": "req-error-003",
    "timestamp": "2025-01-15T10:54:00Z"
}
```

---

## 七、溯源模块 API

### 7.1 获取溯源引用详情

- **接口名称：** 获取单个引用的完整溯源信息
- **请求方法：** `GET`
- **接口路径：** `/api/v1/source/citations/{citation_id}`
- **接口说明：** 根据引用编号或引用ID，获取完整的溯源链路信息，包括数据来源单元格位置、工作表、原始数值等。用于前端点击`[1]`标注时的弹窗展示

**路径参数：**

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| citation_id | path | integer | 是 | 引用记录ID |

**请求体：** 无

**响应体：**
```json
{
    "code": 0,
    "message": "success",
    "data": {
        "citation_id": 5001,
        "citation_no": "[1]",
        "chapter_no": "3.1",
        "chapter_title": "净资产收益率分析",
        "context_text": "公司2025年度净资产收益率（ROE）为18.5%[1]，较上年提升3.3个百分点",
        "target_value": 18.5,
        "target_display": "18.50%",
        "source_chain": [
            {
                "level": 1,
                "source_type": "metric",
                "description": "指标计算结果：净资产收益率(ROE)",
                "source_id": 2001,
                "calculation_formula": "净利润÷平均所有者权益×100%",
                "source_value": 18.5
            },
            {
                "level": 2,
                "source_type": "financial_item",
                "description": "净利润（利润表第30行）",
                "source_id": 1040,
                "statement_name": "利润表",
                "sheet_name": "利润表",
                "cell_address": "C32",
                "line_no": "30",
                "subject_name": "净利润",
                "source_value": 370000.00,
                "source_file": "利润表2025.xlsx"
            },
            {
                "level": 2,
                "source_type": "financial_item",
                "description": "所有者权益合计期末数（资产负债表第28行）",
                "source_id": 1028,
                "statement_name": "资产负债表",
                "sheet_name": "资产负债表",
                "cell_address": "C28",
                "line_no": "28",
                "subject_name": "所有者权益合计",
                "source_value": 2200000.00,
                "source_file": "资产负债表2025.xlsx"
            }
        ],
        "verification_status": "verified",
        "can_jump_to_source": true,
        "jump_info": {
            "file_id": 456,
            "sheet_name": "利润表",
            "cell": "C32"
        }
    },
    "request_id": "req-t0u1v2w3",
    "timestamp": "2025-01-15T10:55:00Z"
}
```

---

### 7.2 反向溯源（按数据点查找引用位置）

- **接口名称：** 查找数据点被哪些地方引用
- **请求方法：** `GET`
- **接口路径：** `/api/v1/source/trace-back`
- **接口说明：** 反向溯源：指定一个财务数据点（科目单元格），查询哪些指标计算使用了该数据、哪些报告段落引用了该指标。用于在报表数据页点击单元格时，高亮显示所有引用此数据的分析结论

**查询参数：**

| 参数名 | 位置 | 类型 | 必填 | 默认值 | 说明 |
|--------|------|------|------|--------|------|
| item_id | query | integer | 是* | - | 财务科目ID（与cell_address二选一） |
| file_id | query | integer | 否 | - | 文件ID（与cell_address配合使用） |
| sheet_name | query | string | 否 | - | 工作表名（与file_id、cell_address配合使用） |
| cell_address | query | string | 是* | - | 单元格地址（如"C32"，与item_id二选一） |

> item_id 和 cell_address 必须至少提供一个。

**请求体：** 无

**响应体：**
```json
{
    "code": 0,
    "message": "success",
    "data": {
        "source_point": {
            "item_id": 1040,
            "subject_name": "净利润",
            "statement_type": "income_statement",
            "cell_address": "C32",
            "sheet_name": "利润表",
            "value": 370000.00
        },
        "used_by_metrics": [
            {
                "metric_id": 2001,
                "metric_code": "roe",
                "metric_name": "净资产收益率",
                "metric_value": 18.5,
                "metric_unit": "%",
                "usage_role": "分子"
            },
            {
                "metric_id": 2005,
                "metric_code": "net_profit_margin",
                "metric_name": "销售净利率",
                "metric_value": 12.3,
                "metric_unit": "%",
                "usage_role": "分子"
            }
        ],
        "referenced_in_report": [
            {
                "citation_id": 5001,
                "citation_no": "[1]",
                "chapter_no": "3.1",
                "chapter_title": "净资产收益率分析",
                "context_excerpt": "ROE为18.5%[1]，处于行业优秀水平"
            },
            {
                "citation_id": 5015,
                "citation_no": "[15]",
                "chapter_no": "3.4",
                "chapter_title": "盈利能力综合评价",
                "context_excerpt": "净利润370,000元[15]，同比增长25%"
            }
        ],
        "total_usages": 2,
        "total_report_refs": 2
    },
    "request_id": "req-u1v2w3x4",
    "timestamp": "2025-01-15T10:56:00Z"
}
```

---

### 7.3 获取报告完整溯源表

- **接口名称：** 获取报告的全部溯源数据
- **请求方法：** `GET`
- **接口路径：** `/api/v1/source/report/{report_id}/citations`
- **接口说明：** 获取指定报告的全部溯源引用清单（按章节组织），用于报告附录"数据溯源表"展示及生成

**路径参数：**

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| report_id | path | integer | 是 | 报告ID |

**请求体：** 无

**响应体：**
```json
{
    "code": 0,
    "message": "success",
    "data": {
        "report_id": 4001,
        "total_citations": 45,
        "by_chapter": [
            {
                "chapter_no": "1",
                "chapter_title": "报告概述",
                "citations": [
                    {
                        "citation_id": 5001,
                        "citation_no": "[1]",
                        "target_type": "metric",
                        "target_value": "18.50%",
                        "source_summary": "利润表-净利润(C32) + 资产负债表-所有者权益合计(B28/C28)",
                        "context_excerpt": "2025年度净资产收益率为18.5%[1]"
                    }
                ]
            }
        ]
    },
    "request_id": "req-v2w3x4y5",
    "timestamp": "2025-01-15T10:57:00Z"
}
```

---

### 7.4 实时处理进度（SSE）

- **接口名称：** 任务处理进度实时推送
- **请求方法：** `GET`
- **接口路径：** `/api/v1/source/tasks/{task_id}/progress`
- **接口说明：** 使用Server-Sent Events (SSE) 推送任务处理进度，前端通过 `EventSource` 订阅，无需轮询。连接保持至任务完成或失败

**路径参数：**

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| task_id | path | integer | 是 | 任务ID |

**请求体：** 无

**SSE事件流格式：**

```
event: progress
data: {"stage":"parse","stage_name":"解析文件","progress_percent":25,"message":"正在识别资产负债表结构...","timestamp":"2025-01-15T10:38:30Z"}

event: progress
data: {"stage":"parse","stage_name":"解析文件","progress_percent":40,"message":"已识别资产负债表，开始解析利润表...","timestamp":"2025-01-15T10:38:45Z"}

event: progress
data: {"stage":"analyze","stage_name":"指标计算","progress_percent":60,"message":"正在计算盈利能力指标...","timestamp":"2025-01-15T10:39:00Z"}

event: progress
data: {"stage":"report","stage_name":"生成报告","progress_percent":85,"message":"正在执行勾稽校验...","timestamp":"2025-01-15T10:39:30Z"}

event: complete
data: {"stage":"complete","progress_percent":100,"message":"处理完成","report_id":4001,"download_url":"/api/v1/report/4001/download","timestamp":"2025-01-15T10:40:00Z"}
```

**SSE事件类型：**

| event名称 | 含义 | data字段说明 |
|-----------|------|-------------|
| progress | 进度更新 | stage/stage_name/progress_percent/message |
| warning | 警告（非阻断性异常） | stage/message/severity |
| error | 处理出错 | stage/message/error_code/error_detail |
| complete | 处理完成 | report_id/download_url/preview_url |
| stage_change | 阶段切换 | previous_stage/new_stage/new_stage_name |

**stage阶段枚举：**

| 值 | 阶段名称 | 进度范围 |
|----|---------|---------|
| parse | 文件解析 | 0%-50% |
| analyze | 指标分析 | 50%-75% |
| report | 报告生成 | 75%-95% |
| complete | 完成 | 100% |

---

## 八、认证模块 API

> MVP阶段认证为可选功能，通过配置`AUTH_ENABLED=false`（默认）可关闭认证，所有接口无需Token即可访问。开启认证后，除注册和登录接口外，所有接口需在请求头携带`Authorization: Bearer <token>`。

### 8.1 用户注册

- **接口名称：** 用户注册
- **请求方法：** `POST`
- **接口路径：** `/api/v1/auth/register`
- **接口说明：** 创建新用户账号，注册成功后自动登录返回JWT token

**请求参数：** 无

**请求体：**
```json
{
    "username": "张三",
    "email": "zhangsan@example.com",
    "company": "XX科技有限公司",
    "password": "123456"
}
```

**请求体字段说明：**

| 字段名 | 类型 | 必填 | 默认值 | 说明 |
|--------|------|------|--------|------|
| username | string | 是 | - | 用户名，2-50字符 |
| email | string | 是 | - | 邮箱地址，唯一，作为登录账号 |
| company | string | 否 | null | 所属公司/单位名称 |
| password | string | 是 | - | 密码，6-50字符 |

**响应体：**
```json
{
    "code": 0,
    "message": "注册成功",
    "data": {
        "user": {
            "id": 1,
            "username": "张三",
            "email": "zhangsan@example.com",
            "company": "XX科技有限公司",
            "avatar_url": null,
            "role": "user",
            "is_active": true,
            "created_at": "2025-01-15T10:00:00Z"
        },
        "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
        "expires_at": "2025-01-22T10:00:00Z"
    },
    "request_id": "req-auth-001",
    "timestamp": "2025-01-15T10:00:00Z"
}
```

**错误响应（邮箱已注册）：**
```json
{
    "code": 7003,
    "message": "该邮箱已被注册",
    "details": {"email": "zhangsan@example.com"},
    "request_id": "req-error-auth",
    "timestamp": "2025-01-15T10:00:01Z"
}
```

---

### 8.2 用户登录

- **接口名称：** 用户登录
- **请求方法：** `POST`
- **接口路径：** `/api/v1/auth/login`
- **接口说明：** 邮箱密码登录，返回JWT token用于后续接口认证

**请求体：**
```json
{
    "email": "zhangsan@example.com",
    "password": "123456"
}
```

**响应体：**
```json
{
    "code": 0,
    "message": "登录成功",
    "data": {
        "user": {
            "id": 1,
            "username": "张三",
            "email": "zhangsan@example.com",
            "company": "XX科技有限公司",
            "avatar_url": null,
            "role": "user",
            "created_at": "2025-01-15T10:00:00Z"
        },
        "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
        "expires_at": "2025-01-22T10:00:00Z"
    },
    "request_id": "req-auth-002",
    "timestamp": "2025-01-15T10:05:00Z"
}
```

**错误响应：**
- 错误码7001：邮箱或密码错误
- 错误码7002：账号已被禁用

---

### 8.3 获取当前用户信息

- **接口名称：** 获取当前登录用户信息
- **请求方法：** `GET`
- **接口路径：** `/api/v1/auth/me`
- **接口说明：** 根据请求头中的JWT token获取当前用户信息

**请求头：** `Authorization: Bearer <token>`

**响应体：**
```json
{
    "code": 0,
    "message": "success",
    "data": {
        "id": 1,
        "username": "张三",
        "email": "zhangsan@example.com",
        "company": "XX科技有限公司",
        "avatar_url": null,
        "role": "user",
        "last_login_at": "2025-01-15T10:05:00Z",
        "created_at": "2025-01-15T10:00:00Z"
    },
    "request_id": "req-auth-003",
    "timestamp": "2025-01-15T10:10:00Z"
}
```

**错误响应：**
- 错误码7004：Token无效或已过期（HTTP 401）

---

### 8.4 修改用户资料

- **接口名称：** 修改用户个人信息
- **请求方法：** `PUT`
- **接口路径：** `/api/v1/auth/profile`
- **接口说明：** 修改当前用户的用户名、公司、头像

**请求头：** `Authorization: Bearer <token>`

**请求体：**
```json
{
    "username": "张三丰",
    "company": "XX集团有限公司",
    "avatar_url": "https://example.com/avatar.jpg"
}
```

**响应体：** 返回更新后的用户信息（同8.3响应体data结构）

---

### 8.5 修改密码

- **接口名称：** 修改登录密码
- **请求方法：** `PUT`
- **接口路径：** `/api/v1/auth/password`
- **接口说明：** 修改当前用户密码，需验证原密码

**请求头：** `Authorization: Bearer <token>`

**请求体：**
```json
{
    "old_password": "123456",
    "new_password": "654321"
}
```

**响应体：**
```json
{
    "code": 0,
    "message": "密码修改成功",
    "data": null,
    "request_id": "req-auth-005",
    "timestamp": "2025-01-15T10:15:00Z"
}
```

---

## 九、冲突检测模块 API

> 冲突检测是勾稽校验的延伸和细化，记录更细粒度的数据不一致问题，支持用户审核和标记处理状态。

### 9.1 获取任务冲突检测结果

- **接口名称：** 获取冲突检测结果汇总
- **请求方法：** `GET`
- **接口路径：** `/api/v1/conflict/tasks/{task_id}/result`
- **接口说明：** 获取指定任务的冲突检测汇总结果，包含统计信息和冲突列表（对应ConflictResult类型）

**路径参数：**

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| task_id | path | integer | 是 | 任务ID |

**查询参数：**

| 参数名 | 位置 | 类型 | 必填 | 默认值 | 说明 |
|--------|------|------|------|--------|------|
| severity | query | string | 否 | （全部） | 按严重程度筛选：high/medium/low |
| conflict_type | query | string | 否 | （全部） | 按冲突类型筛选：arithmetic/identity/cross_statement/consistency |
| status | query | string | 否 | （全部） | 按处理状态筛选：pending/reviewing/resolved/ignored |

**响应体：**
```json
{
    "code": 0,
    "message": "success",
    "data": {
        "task_id": 123,
        "total_checked": 156,
        "total_conflicts": 8,
        "passed_checks": 148,
        "pass_rate": 94.87,
        "conflicts": [
            {
                "conflict_id": 1,
                "task_id": 123,
                "conflict_type": "arithmetic",
                "conflict_type_name": "算术勾稽不一致",
                "metric_name": "流动资产合计",
                "statement_source_a": "资产负债表",
                "value_a": 5236800.00,
                "value_a_display": "5,236,800.00",
                "check_type_name": "分项求和",
                "value_b": 5186800.00,
                "value_b_display": "5,186,800.00",
                "difference": 50000.00,
                "difference_display": "50,000.00",
                "difference_ratio": 0.0096,
                "severity": "high",
                "description": "流动资产合计与各分项之和存在50,000元差异，可能存在数据录入错误或遗漏科目",
                "status": "pending",
                "detected_at": "2025-01-15T10:30:00Z",
                "calc_process": "流动资产合计 = 货币资金 + 交易性金融资产 + 应收票据 + 应收账款 + 预付款项 + 其他应收款 + 存货 + ...",
                "related_metric_ids": [2001, 2005],
                "related_statement_items": ["资产负债表!C15", "资产负债表!C16"]
            }
        ]
    },
    "request_id": "req-conflict-001",
    "timestamp": "2025-01-15T10:35:00Z"
}
```

**响应字段说明：**

| 字段 | 类型 | 说明 |
|------|------|------|
| data.total_checked | integer | 本次检测的总数据点数 |
| data.pass_rate | float | 通过率（百分比） |
| data.conflicts | array | 冲突项列表，每个元素对应ConflictItem类型 |

---

### 9.2 获取冲突项详情

- **接口名称：** 获取单个冲突项详情
- **请求方法：** `GET`
- **接口路径：** `/api/v1/conflict/items/{conflict_id}`
- **接口说明：** 获取单个冲突项的完整信息，包含关联指标详情和涉及科目明细

**路径参数：**

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| conflict_id | path | integer | 是 | 冲突项ID |

**响应体：**
```json
{
    "code": 0,
    "message": "success",
    "data": {
        "conflict_id": 1,
        "task_id": 123,
        "conflict_type": "arithmetic",
        "conflict_type_name": "算术勾稽不一致",
        "metric_name": "流动资产合计",
        "statement_source_a": "资产负债表",
        "value_a": 5236800.00,
        "value_a_display": "5,236,800.00",
        "check_type_name": "分项求和",
        "value_b": 5186800.00,
        "value_b_display": "5,186,800.00",
        "difference": 50000.00,
        "difference_display": "50,000.00",
        "difference_ratio": 0.0096,
        "severity": "high",
        "description": "流动资产合计与各分项之和存在50,000元差异，可能存在数据录入错误或遗漏科目",
        "status": "pending",
        "detected_at": "2025-01-15T10:30:00Z",
        "calc_process": "流动资产合计 = 货币资金 + 交易性金融资产 + 应收票据 + 应收账款 + 预付款项 + 其他应收款 + 存货 + ...",
        "related_metric_ids": [2001, 2005],
        "related_statement_items": ["资产负债表!C15", "资产负债表!C16"],
        "resolved_at": null,
        "resolved_note": null,
        "related_metrics": [
            {
                "metric_id": 2001,
                "metric_code": "current_ratio",
                "metric_name": "流动比率",
                "metric_value": 1.12,
                "display_value": "1.12",
                "unit": "倍"
            }
        ],
        "related_items": [
            {
                "item_id": 1030,
                "subject_name": "流动资产合计",
                "statement_name": "资产负债表",
                "cell_address": "C15",
                "value": 5236800.00,
                "display_value": "5,236,800.00"
            }
        ]
    },
    "request_id": "req-conflict-002",
    "timestamp": "2025-01-15T10:35:00Z"
}
```

**扩展字段说明：**

| 字段 | 类型 | 说明 |
|------|------|------|
| related_metrics | array | 关联的指标结果列表，支持前端点击跳转到指标详情 |
| related_items | array | 涉及的原始科目数据列表，支持前端高亮对应单元格 |

---

### 9.3 更新冲突项状态

- **接口名称：** 更新冲突处理状态
- **请求方法：** `PUT`
- **接口路径：** `/api/v1/conflict/items/{conflict_id}/status`
- **接口说明：** 标记冲突项为审核中、已解决或已忽略

**路径参数：**

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| conflict_id | path | integer | 是 | 冲突项ID |

**请求体：**
```json
{
    "status": "resolved",
    "resolved_note": "经查为四舍五入差异，属于正常情况"
}
```

**请求体字段说明：**

| 字段名 | 类型 | 必填 | 默认值 | 说明 |
|--------|------|------|--------|------|
| status | string | 是 | - | 新状态：reviewing/resolved/ignored |
| resolved_note | string | 否 | null | 处理备注说明 |

**响应体：**
```json
{
    "code": 0,
    "message": "冲突状态已更新",
    "data": {
        "conflict_id": 1,
        "status": "resolved",
        "resolved_note": "经查为四舍五入差异，属于正常情况",
        "resolved_at": "2025-01-15T10:40:00Z"
    },
    "request_id": "req-conflict-003",
    "timestamp": "2025-01-15T10:40:00Z"
}
```

---

### 9.4 批量更新冲突状态

- **接口名称：** 批量处理冲突项
- **请求方法：** `PUT`
- **接口路径：** `/api/v1/conflict/tasks/{task_id}/batch-status`
- **接口说明：** 批量更新多个冲突项的状态（如批量忽略所有低风险项）

**路径参数：**

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| task_id | path | integer | 是 | 任务ID |

**请求体：**
```json
{
    "conflict_ids": [3, 6, 7, 9],
    "status": "ignored",
    "resolved_note": "确认为正常四舍五入差异，批量忽略"
}
```

**响应体：**
```json
{
    "code": 0,
    "message": "批量更新成功",
    "data": {
        "updated_count": 4
    },
    "request_id": "req-conflict-004",
    "timestamp": "2025-01-15T10:42:00Z"
}
```

---

### 9.5 触发冲突检测（重新检测）

- **接口名称：** 重新执行冲突检测
- **请求方法：** `POST`
- **接口路径：** `/api/v1/conflict/tasks/{task_id}/detect`
- **接口说明：** 在修正科目数据或映射后重新执行冲突检测，异步执行

**路径参数：** task_id (integer, 必填)

**响应体（202 Accepted）：**
```json
{
    "code": 0,
    "message": "冲突检测已开始",
    "data": {
        "task_id": 123,
        "detect_status": "detecting",
        "progress_percent": 0
    },
    "request_id": "req-conflict-005",
    "timestamp": "2025-01-15T10:45:00Z"
}
```

**错误响应：**
- 错误码8003：任务尚未完成分析，无法执行冲突检测（HTTP 409）

---

## 十、聊天对话模块 API

> AI财务助手支持流式对话（SSE），可关联到具体分析任务以引用该任务的财务数据进行问答。

### 10.1 创建对话会话

- **接口名称：** 创建新对话
- **请求方法：** `POST`
- **接口路径：** `/api/v1/chat/conversations`
- **接口说明：** 创建新的对话会话，可选择关联到具体分析任务

**请求头：** `Authorization: Bearer <token>`（认证开启时）

**请求体：**
```json
{
    "title": "新对话",
    "task_id": 123
}
```

| 字段名 | 类型 | 必填 | 默认值 | 说明 |
|--------|------|------|--------|------|
| title | string | 否 | "新对话" | 对话标题 |
| task_id | integer | 否 | null | 关联的分析任务ID（任务内对话时传入） |

**响应体：**
```json
{
    "code": 0,
    "message": "success",
    "data": {
        "id": 100,
        "title": "新对话",
        "last_message": "",
        "last_message_time": null,
        "message_count": 0,
        "task_id": 123,
        "created_at": "2025-01-15T11:00:00Z"
    },
    "request_id": "req-chat-001",
    "timestamp": "2025-01-15T11:00:00Z"
}
```

---

### 10.2 获取对话列表

- **接口名称：** 获取用户对话历史列表
- **请求方法：** `GET`
- **接口路径：** `/api/v1/chat/conversations`
- **接口说明：** 获取当前用户的所有对话会话，按最近更新时间倒序，置顶对话优先

**查询参数：**

| 参数名 | 位置 | 类型 | 必填 | 默认值 | 说明 |
|--------|------|------|------|--------|------|
| task_id | query | integer | 否 | - | 按关联任务筛选 |
| page | query | integer | 否 | 1 | 页码 |
| page_size | query | integer | 否 | 20 | 每页条数 |

**响应体：**
```json
{
    "code": 0,
    "message": "success",
    "data": {
        "items": [
            {
                "id": 100,
                "title": "盈利能力分析",
                "last_message": "ROE为18.5%，处于行业优秀水平",
                "last_message_time": "2025-01-15T11:05:00Z",
                "message_count": 6,
                "task_id": 123,
                "is_pinned": true,
                "created_at": "2025-01-15T11:00:00Z"
            }
        ],
        "pagination": {
            "page": 1,
            "page_size": 20,
            "total": 5,
            "total_pages": 1,
            "has_prev": false,
            "has_next": false
        }
    },
    "request_id": "req-chat-002",
    "timestamp": "2025-01-15T11:10:00Z"
}
```

---

### 10.3 获取对话消息历史

- **接口名称：** 获取对话消息列表
- **请求方法：** `GET`
- **接口路径：** `/api/v1/chat/conversations/{conversation_id}/messages`
- **接口说明：** 获取指定对话的消息历史，按时间正序排列

**路径参数：** conversation_id (integer, 必填)

**查询参数：**

| 参数名 | 位置 | 类型 | 必填 | 默认值 | 说明 |
|--------|------|------|------|--------|------|
| before_id | query | integer | 否 | - | 加载此ID之前的历史消息（分页加载更早消息） |
| limit | query | integer | 否 | 50 | 加载条数，最大100 |

**响应体：**
```json
{
    "code": 0,
    "message": "success",
    "data": [
        {
            "id": 1,
            "role": "system",
            "content": "您好！我是审报通财务分析助手，可以为您解答财务分析相关问题。当前已关联任务【XX科技2025年度财务分析】，您可以询问任何关于该企业财务数据的问题。",
            "timestamp": "2025-01-15T11:00:00Z",
            "citations": []
        },
        {
            "id": 2,
            "role": "user",
            "content": "这家公司的ROE是多少？",
            "timestamp": "2025-01-15T11:01:00Z",
            "citations": []
        },
        {
            "id": 3,
            "role": "assistant",
            "content": "根据财务数据分析，XX科技2025年度净资产收益率（ROE）为18.5%[1]，较上年15.2%提升3.3个百分点，显著高于行业平均12%的水平，股东回报能力较强。",
            "timestamp": "2025-01-15T11:01:05Z",
            "citations": [
                {
                    "citation_id": 5001,
                    "citation_no": "[1]",
                    "start_index": 46,
                    "end_index": 50
                }
            ]
        }
    ],
    "request_id": "req-chat-003",
    "timestamp": "2025-01-15T11:10:00Z"
}
```

---

### 10.4 发送消息（SSE流式回复）

- **接口名称：** 发送消息并获取AI回复（流式）
- **请求方法：** `POST`
- **接口路径：** `/api/v1/chat/conversations/{conversation_id}/messages`
- **接口说明：** 发送用户消息，通过SSE（Server-Sent Events）流式返回AI助手回复。这是聊天核心接口。

**路径参数：** conversation_id (integer, 必填)

**请求头：** `Content-Type: application/json`，`Accept: text/event-stream`（SSE流式），`Authorization: Bearer <token>`（认证开启时）

**请求体：**
```json
{
    "content": "资产负债率高吗？有什么风险？",
    "task_id": 123
}
```

| 字段名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| content | string | 是 | 用户消息内容，不能为空 |
| task_id | integer | 否 | 当前分析任务ID（提供财务数据上下文） |

**SSE响应流格式（Content-Type: text/event-stream）：**

```
event: message.created
data: {"id": 101, "role": "user", "content": "资产负债率高吗？有什么风险？", "timestamp": "2025-01-15T11:02:00Z"}

event: message.start
data: {"id": 102, "role": "assistant", "content": "", "timestamp": "2025-01-15T11:02:01Z"}

event: message.delta
data: {"id": 102, "delta": "根据", "content": "根据"}

event: message.delta
data: {"id": 102, "delta": "数据分析，", "content": "根据数据分析，"}

event: message.delta
data: {"id": 102, "delta": "该公司", "content": "根据数据分析，该公司"}

event: message.delta
data: {"id": 102, "delta": "资产负债率", "content": "根据数据分析，该公司资产负债率"}

event: message.delta
data: {"id": 102, "delta": "为68.5%[1]，", "content": "根据数据分析，该公司资产负债率为68.5%[1]，"}

event: message.citation
data: {"id": 102, "citation": {"citation_id": 5003, "citation_no": "[1]", "start_index": 21, "end_index": 28}}

event: message.delta
data: {"id": 102, "delta": "处于较高水平...", "content": "根据数据分析，该公司资产负债率为68.5%[1]，处于较高水平..."}

event: message.complete
data: {"id": 102, "content": "根据数据分析，该公司资产负债率为68.5%[1]，处于较高水平，存在一定的偿债风险。建议关注...", "citations": [{"citation_id": 5003, "citation_no": "[1]", "start_index": 21, "end_index": 28}], "tokens_used": 320, "response_time_ms": 2800}

event: conversation.updated
data: {"conversation_id": 100, "last_message": "资产负债率高吗？有什么风险？", "message_count": 8, "title": "资产负债率分析"}
```

**SSE事件类型说明：**

| event名称 | 说明 | data字段 |
|-----------|------|---------|
| message.created | 用户消息已创建入库 | 完整用户消息对象 |
| message.start | 助手开始生成回复 | 空的assistant消息对象（content为空） |
| message.delta | 回复内容增量片段 | delta（新增文本）、content（累积完整文本） |
| message.citation | 引用标记 | citation信息（citation_id、citation_no、位置索引） |
| message.complete | 回复生成完成 | 完整消息对象 + tokens_used、response_time_ms |
| message.error | 回复出错 | error_code、error_message |
| conversation.updated | 对话元数据更新 | conversation_id、last_message、message_count、title（自动更新） |

**message.error事件示例：**
```
event: message.error
data: {"error_code": 9003, "error_message": "AI助手服务暂时不可用，请稍后重试"}
```

**错误响应（SSE中返回）：**
- 错误码9003：AI助手服务暂时不可用（LLM服务异常）
- 错误码9004：消息内容不能为空

---

### 10.5 删除对话

- **接口名称：** 删除对话会话
- **请求方法：** `DELETE`
- **接口路径：** `/api/v1/chat/conversations/{conversation_id}`
- **接口说明：** 删除指定对话（软删除），其下所有消息一并标记删除

**路径参数：** conversation_id (integer, 必填)

**响应体：**
```json
{
    "code": 0,
    "message": "对话已删除",
    "data": null,
    "request_id": "req-chat-005",
    "timestamp": "2025-01-15T11:20:00Z"
}
```

**错误响应：**
- 错误码9002：无权访问此对话（HTTP 403）

---

### 10.6 修改对话标题

- **接口名称：** 修改对话标题
- **请求方法：** `PUT`
- **接口路径：** `/api/v1/chat/conversations/{conversation_id}/title`
- **接口说明：** 重命名对话（用户自定义标题，或首条消息后自动生成标题）

**路径参数：** conversation_id (integer, 必填)

**请求体：**
```json
{
    "title": "偿债能力与风险分析"
}
```

**响应体：**
```json
{
    "code": 0,
    "message": "标题已更新",
    "data": {
        "id": 100,
        "title": "偿债能力与风险分析"
    },
    "request_id": "req-chat-006",
    "timestamp": "2025-01-15T11:25:00Z"
}
```

---

### 10.7 获取快捷问题推荐

- **接口名称：** 获取快捷问题列表
- **请求方法：** `GET`
- **接口路径：** `/api/v1/chat/quick-questions`
- **接口说明：** 获取推荐的快捷问题，可按任务上下文动态推荐相关问题

**查询参数：**

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| task_id | query | integer | 否 | 关联任务ID（基于任务状态和数据动态推荐） |
| category | query | string | 否 | 问题分类筛选：盈利能力/偿债能力/营运能力/成长能力/现金流/风险提示/综合评价 |

**响应体：**
```json
{
    "code": 0,
    "message": "success",
    "data": [
        {"id": "q1", "text": "公司的ROE是多少？处于什么水平？", "category": "盈利能力"},
        {"id": "q2", "text": "资产负债率高吗？有什么风险？", "category": "偿债能力"},
        {"id": "q3", "text": "有哪些主要风险需要关注？", "category": "风险提示"},
        {"id": "q4", "text": "经营现金流情况如何？", "category": "现金流"},
        {"id": "q5", "text": "请给出综合评价和建议", "category": "综合评价"},
        {"id": "q6", "text": "应收账款周转情况怎么样？", "category": "营运能力"}
    ],
    "request_id": "req-chat-007",
    "timestamp": "2025-01-15T11:30:00Z"
}
```

---

## 十一、Agent 模块 API

> Agent模块提供智能分析任务的异步执行能力，支持任务提交、进度跟踪（SSE流式）和结果获取。

### 11.1 提交Agent任务

- **接口名称：** 提交Agent分析任务
- **请求方法：** `POST`
- **接口路径：** `/api/v1/agent/tasks`
- **接口说明：** 提交一个Agent分析任务，任务在后台异步执行

**请求头：** `Authorization: Bearer <token>`（认证开启时）

**查询参数：**

| 参数名 | 位置 | 类型 | 必填 | 默认值 | 说明 |
|--------|------|------|------|--------|------|
| task_type | query | string | 否 | analysis | 任务类型：analysis/risk/custom |

**响应体：**
```json
{
    "code": 0,
    "message": "Agent任务已提交",
    "data": {
        "task_id": 1001,
        "status": "submitted"
    },
    "request_id": "req-agent-001",
    "timestamp": "2025-01-15T11:00:00Z"
}
```

---

### 11.2 获取任务进度（SSE）

- **接口名称：** 获取Agent任务进度（SSE流式）
- **请求方法：** `GET`
- **接口路径：** `/api/v1/agent/tasks/{task_id}/progress`
- **接口说明：** 通过Server-Sent Events流式推送任务进度，包含阶段信息和百分比

**路径参数：**

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| task_id | path | integer | 是 | 任务ID |

**SSE事件格式：**

| 事件类型 | 触发时机 | data字段结构 |
|---------|---------|-------------|
| `progress` | 阶段切换/进度更新 | `{"task_id": 1001, "stage": "thinking", "progress": 10, "message": "正在理解任务需求..."}` |
| `complete` | 任务完成 | `{"task_id": 1001, "progress": 100, "result": {"summary": "分析完成", "report_id": 4001}}` |
| `error` | 任务失败 | `{"task_id": 1001, "error_code": "E5001", "error_message": "分析失败"}` |

**事件流示例：**
```
event: progress
data: {"task_id": 1001, "stage": "thinking", "progress": 10, "message": "正在理解任务需求..."}

event: progress
data: {"task_id": 1001, "stage": "planning", "progress": 25, "message": "正在制定分析计划..."}

event: progress
data: {"task_id": 1001, "stage": "executing", "progress": 50, "message": "正在执行分析..."}

event: complete
data: {"task_id": 1001, "progress": 100, "result": {"summary": "分析完成", "report_id": 4001}}
```

---

### 11.3 获取任务结果

- **接口名称：** 获取Agent任务结果
- **请求方法：** `GET`
- **接口路径：** `/api/v1/agent/tasks/{task_id}/result`
- **接口说明：** 获取已完成Agent任务的结果数据

**路径参数：**

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| task_id | path | integer | 是 | 任务ID |

**响应体：**
```json
{
    "code": 0,
    "message": "success",
    "data": {
        "task_id": 1001,
        "task_type": "analysis",
        "status": "completed",
        "result": {
            "summary": "分析完成",
            "report_id": 4001,
            "key_findings": ["盈利能力优秀", "现金流健康"]
        },
        "completed_at": "2025-01-15T11:05:00Z"
    },
    "request_id": "req-agent-003",
    "timestamp": "2025-01-15T11:05:00Z"
}
```

---

### 11.4 Agent健康检查

- **接口名称：** Agent健康检查
- **请求方法：** `GET`
- **接口路径：** `/api/v1/agent/health`
- **接口说明：** 检查Agent服务的健康状态
- **是否需要鉴权：** 否（可作为外部存活探针使用）

> 💡 **推荐做法**：外部系统存活监控建议使用统一的系统级健康检查接口 `/health` 或 `/health/detailed`（根路径，无需 `/api/v1` 前缀），其中 `/health/detailed` 已包含 `agent_engine` 组件状态。

**响应体：**
```json
{
    "code": 0,
    "message": "Agent服务正常",
    "data": {
        "status": "healthy",
        "version": "1.0.0",
        "active_tasks": 2
    },
    "request_id": "req-agent-004",
    "timestamp": "2025-01-15T11:00:00Z"
}
```

---

## 十二、风险报告模块 API

> 专项财务风险分析报告，独立于财务分析报告，通过4大风险分类、两级子分类、多个风险项组织成完整的风险评估体系。

### 11.1 生成风险分析报告

- **接口名称：** 生成风险分析报告
- **请求方法：** `POST`
- **接口路径：** `/api/v1/risk/tasks/{task_id}/generate`
- **接口说明：** 基于任务的财务指标计算结果、勾稽校验结果、冲突检测结果，综合生成专项风险分析报告。异步执行。

**路径参数：** task_id (integer, 必填)

**请求体：**
```json
{
    "include_categories": ["indicator", "articulation", "data_quality", "comprehensive"]
}
```

| 字段名 | 类型 | 必填 | 默认值 | 说明 |
|--------|------|------|--------|------|
| include_categories | array | 否 | 全部分类 | 指定要包含的风险分类编码列表 |

**响应体（202 Accepted）：**
```json
{
    "code": 0,
    "message": "风险报告生成已开始",
    "data": {
        "task_id": 123,
        "report_id": 200,
        "report_status": "generating",
        "progress_percent": 10,
        "progress_sse_url": "/api/v1/risk/reports/200/progress"
    },
    "request_id": "req-risk-001",
    "timestamp": "2025-01-15T12:00:00Z"
}
```

**错误响应：**
- 错误码10002：任务尚未完成分析，无法生成风险报告（HTTP 409）

---

### 11.2 获取风险报告列表

- **接口名称：** 获取风险报告列表
- **请求方法：** `GET`
- **接口路径：** `/api/v1/risk/reports`
- **接口说明：** 获取当前用户的风险报告列表，支持分页和筛选

**查询参数：**

| 参数名 | 位置 | 类型 | 必填 | 默认值 | 说明 |
|--------|------|------|------|--------|------|
| task_id | query | integer | 否 | - | 按关联任务筛选 |
| overall_level | query | string | 否 | - | 按风险等级筛选：high/medium/warning/normal |
| page | query | integer | 否 | 1 | 页码 |
| page_size | query | integer | 否 | 10 | 每页条数 |

**响应体：**
```json
{
    "code": 0,
    "message": "success",
    "data": {
        "items": [
            {
                "report_id": 200,
                "report_title": "XX科技有限公司2025年度财务风险分析报告",
                "report_type": "risk",
                "report_type_name": "风险分析报告",
                "enterprise_name": "XX科技有限公司",
                "report_period": "2025年度",
                "report_status": "completed",
                "total_risk_count": 12,
                "high_risk_count": 2,
                "category_count": 4,
                "overall_level": "medium",
                "summary": "经综合分析，该公司整体风险等级为中等...",
                "generated_at": "2025-01-15T12:05:00Z"
            }
        ],
        "pagination": {
            "page": 1,
            "page_size": 10,
            "total": 1,
            "total_pages": 1,
            "has_prev": false,
            "has_next": false
        }
    },
    "request_id": "req-risk-002",
    "timestamp": "2025-01-15T12:10:00Z"
}
```

---

### 11.3 获取风险报告概览

- **接口名称：** 获取风险报告概览信息
- **请求方法：** `GET`
- **接口路径：** `/api/v1/risk/reports/{report_id}/overview`
- **接口说明：** 获取风险报告概览（对应RiskReportOverview），用于报告首页摘要展示，包含企业信息、风险统计、关键风险点

**路径参数：** report_id (integer, 必填)

**响应体：**
```json
{
    "code": 0,
    "message": "success",
    "data": {
        "report_id": 200,
        "enterprise_info": {
            "enterprise_name": "XX科技有限公司",
            "enterprise_type": "有限责任公司",
            "industry": "信息技术服务业",
            "registered_capital": "5,000万元",
            "report_period": "2025年度",
            "currency_unit": "人民币元",
            "report_date": "2025-01-15"
        },
        "report_title": "XX科技有限公司2025年度财务风险分析报告",
        "generated_at": "2025-01-15T12:05:00Z",
        "total_risk_count": 12,
        "high_risk_count": 2,
        "medium_risk_count": 3,
        "warning_risk_count": 5,
        "overall_level": "medium",
        "risk_summary": [
            {
                "category_code": "indicator",
                "category_name": "财务指标风险",
                "total_count": 8,
                "high_count": 2,
                "medium_count": 2,
                "warning_count": 4,
                "normal_count": 0,
                "overall_level": "medium"
            },
            {
                "category_code": "articulation",
                "category_name": "勾稽校验风险",
                "total_count": 2,
                "high_count": 0,
                "medium_count": 1,
                "warning_count": 1,
                "normal_count": 0,
                "overall_level": "medium"
            },
            {
                "category_code": "data_quality",
                "category_name": "数据质量风险",
                "total_count": 1,
                "high_count": 0,
                "medium_count": 0,
                "warning_count": 0,
                "normal_count": 1,
                "overall_level": "normal"
            },
            {
                "category_code": "comprehensive",
                "category_name": "综合风险评估",
                "total_count": 1,
                "high_count": 0,
                "medium_count": 0,
                "warning_count": 0,
                "normal_count": 1,
                "overall_level": "normal"
            }
        ],
        "overall_analysis": "经综合分析，该公司2025年度整体财务风险等级为中等...",
        "key_risks": [
            "流动比率1.12，低于行业安全线1.5，短期偿债压力较大",
            "资产负债率68.5%，处于较高水平，财务杠杆偏大"
        ]
    },
    "request_id": "req-risk-003",
    "timestamp": "2025-01-15T12:10:00Z"
}
```

---

### 11.4 获取风险报告详情

- **接口名称：** 获取风险报告完整详情
- **请求方法：** `GET`
- **接口路径：** `/api/v1/risk/reports/{report_id}/detail`
- **接口说明：** 获取风险报告完整详情（对应RiskReportDetail），包含所有分类、子分类、风险项的树形结构

**路径参数：** report_id (integer, 必填)

**响应体：**
```json
{
    "code": 0,
    "message": "success",
    "data": {
        "report_id": 200,
        "enterprise_info": {
            "enterprise_name": "XX科技有限公司",
            "enterprise_type": "有限责任公司",
            "industry": "信息技术服务业",
            "registered_capital": "5,000万元",
            "report_period": "2025年度",
            "currency_unit": "人民币元",
            "report_date": "2025-01-15"
        },
        "report_title": "XX科技有限公司2025年度财务风险分析报告",
        "generated_at": "2025-01-15T12:05:00Z",
        "overall_level": "medium",
        "total_risk_count": 12,
        "categories": [
            {
                "category_code": "indicator",
                "category_no": "NO.1",
                "category_name": "财务指标风险",
                "description": "基于四大能力维度财务指标计算结果，识别异常指标和潜在风险...",
                "overall_level": "medium",
                "total_count": 8,
                "sub_categories": [
                    {
                        "sub_code": "solvency",
                        "sub_name": "偿债能力风险",
                        "risk_count": 3,
                        "overall_level": "high",
                        "items": [
                            {
                                "item_id": 1,
                                "item_code": "current_ratio_risk",
                                "item_name": "流动比率分析",
                                "sub_category_name": "偿债能力风险",
                                "risk_level": "high",
                                "description": "流动比率衡量企业短期偿债能力...",
                                "analysis_text": "该公司2025年末流动比率为1.12...",
                                "data_rows": [
                                    {
                                        "label": "本期流动比率",
                                        "value": "1.12",
                                        "reference": "≥1.5（安全线）",
                                        "unit": "倍",
                                        "level": "high",
                                        "deviation": "低于安全线25.3%"
                                    },
                                    {
                                        "label": "上期流动比率",
                                        "value": "1.35",
                                        "level": "warning"
                                    },
                                    {
                                        "label": "行业平均",
                                        "value": "1.68",
                                        "level": "normal"
                                    }
                                ],
                                "risk_tips": "流动比率持续低于安全线，短期偿债压力较大，存在流动性风险",
                                "suggestions": [
                                    "优化债务结构，增加长期负债比例",
                                    "加快应收账款回收，提升流动资产质量",
                                    "合理安排资金计划，确保短期债务偿付能力"
                                ]
                            }
                        ]
                    }
                ]
            }
        ],
        "overall_conclusion": "综合来看，XX科技有限公司2025年度财务状况整体处于中等风险水平...",
        "improvement_suggestions": [
            "优化债务结构，缓解短期偿债压力",
            "加强应收账款管理，缩短回款周期",
            "提升毛利率水平，增强盈利能力"
        ]
    },
    "request_id": "req-risk-004",
    "timestamp": "2025-01-15T12:10:00Z"
}
```

---

### 11.5 获取风险分类汇总统计

- **接口名称：** 获取风险分类汇总统计
- **请求方法：** `GET`
- **接口路径：** `/api/v1/risk/reports/{report_id}/summary`
- **接口说明：** 获取报告的风险分类汇总统计数据（RiskSummaryItem[]），用于概览页统计卡片和进度环展示

**路径参数：** report_id (integer, 必填)

**响应体：**
```json
{
    "code": 0,
    "message": "success",
    "data": {
        "report_id": 200,
        "total_risk_count": 12,
        "high_risk_count": 2,
        "medium_risk_count": 3,
        "warning_risk_count": 5,
        "normal_count": 2,
        "overall_level": "medium",
        "risk_summary": [
            {"category_code": "indicator", "category_name": "财务指标风险", "total_count": 8, "high_count": 2, "medium_count": 2, "warning_count": 4, "normal_count": 0, "overall_level": "medium"},
            {"category_code": "articulation", "category_name": "勾稽校验风险", "total_count": 2, "high_count": 0, "medium_count": 1, "warning_count": 1, "normal_count": 0, "overall_level": "medium"},
            {"category_code": "data_quality", "category_name": "数据质量风险", "total_count": 1, "high_count": 0, "medium_count": 0, "warning_count": 0, "normal_count": 1, "overall_level": "normal"},
            {"category_code": "comprehensive", "category_name": "综合风险评估", "total_count": 1, "high_count": 0, "medium_count": 0, "warning_count": 0, "normal_count": 1, "overall_level": "normal"}
        ]
    },
    "request_id": "req-risk-005",
    "timestamp": "2025-01-15T12:10:00Z"
}
```

---

### 11.6 获取风险项详情

- **接口名称：** 获取单个风险项详情
- **请求方法：** `GET`
- **接口路径：** `/api/v1/risk/items/{item_id}`
- **接口说明：** 获取单个风险检测项的完整详情，包含关联指标跳转信息

**路径参数：** item_id (integer, 必填)

**响应体：** 返回RiskItem对象（同11.4中items数组元素结构），额外包含`related_metric`字段（关联指标详情，支持跳转）。

---

### 11.7 风险报告生成进度（SSE）

- **接口名称：** 风险报告生成进度推送
- **请求方法：** `GET`
- **接口路径：** `/api/v1/risk/reports/{report_id}/progress`
- **接口说明：** 使用SSE推送风险报告生成进度，连接保持至报告生成完成或失败

**路径参数：** report_id (integer, 必填)

**SSE事件流格式：**
```
event: progress
data: {"stage": "collecting", "stage_name": "数据收集", "progress_percent": 10, "message": "正在收集财务指标数据...", "timestamp": "2025-01-15T12:00:10Z"}

event: progress
data: {"stage": "analyzing_indicators", "stage_name": "指标风险分析", "progress_percent": 35, "message": "正在分析盈利能力指标风险...", "timestamp": "2025-01-15T12:01:00Z"}

event: progress
data: {"stage": "checking_articulation", "stage_name": "勾稽风险检查", "progress_percent": 55, "message": "正在检查表间勾稽关系...", "timestamp": "2025-01-15T12:02:00Z"}

event: progress
data: {"stage": "assessing_quality", "stage_name": "数据质量评估", "progress_percent": 70, "message": "正在评估数据质量...", "timestamp": "2025-01-15T12:02:30Z"}

event: progress
data: {"stage": "generating_report", "stage_name": "生成报告", "progress_percent": 85, "message": "正在生成风险报告...", "timestamp": "2025-01-15T12:03:00Z"}

event: complete
data: {"stage": "complete", "progress_percent": 100, "message": "风险报告生成完成", "report_id": 200, "overall_level": "medium", "total_risk_count": 12, "high_risk_count": 2, "timestamp": "2025-01-15T12:05:00Z"}

event: error
data: {"error_code": 10005, "error_message": "风险分析过程异常，请重试", "timestamp": "2025-01-15T12:03:30Z"}
```

**SSE事件类型说明：**

| event名称 | 说明 | data字段 |
|-----------|------|---------|
| progress | 进度更新 | stage, stage_name, progress_percent, message, timestamp |
| complete | 生成完成 | report_id, overall_level, total_risk_count, high_risk_count, timestamp |
| error | 生成失败 | error_code, error_message, timestamp |

**SSE stage阶段枚举：**

| 值 | 阶段名称 | 进度范围 |
|----|---------|---------|
| collecting | 数据收集 | 0%-20% |
| analyzing_indicators | 指标风险分析 | 20%-50% |
| checking_articulation | 勾稽风险检查 | 50%-65% |
| assessing_quality | 数据质量评估 | 65%-75% |
| generating_report | 生成报告 | 75%-95% |
| complete | 完成 | 100% |

---

## 十三、报表模块 API

> 本模块提供财务报表数据查询接口，支持获取报表列表、报表详情和报表科目明细。

### 13.1 获取报表列表

- **接口名称：** 获取财务报表列表
- **请求方法：** `GET`
- **接口路径：** `/api/v1/statements`
- **接口说明：** 获取财务报表列表，可按任务ID筛选

**请求头：** `Authorization: Bearer <token>`

**查询参数：**

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| task_id | query | integer | 否 | 任务ID，按任务筛选报表 |

**响应体：**
```json
{
    "code": 0,
    "message": "success",
    "data": {
        "items": [
            {
                "statement_id": 1,
                "statement_type": "balance_sheet",
                "statement_type_name": "资产负债表",
                "statement_name": "资产负债表",
                "sheet_name": "Sheet1",
                "period_start": "2024-01-01",
                "period_end": "2024-12-31",
                "period_type": "annual",
                "currency_unit": "元",
                "total_items": 58,
                "is_balanced": true
            }
        ],
        "total": 3
    },
    "request_id": "req-xxxxxx",
    "timestamp": "2026-07-25T10:30:00Z"
}
```

---

### 13.2 获取报表详情

- **接口名称：** 获取单张报表详情
- **请求方法：** `GET`
- **接口路径：** `/api/v1/statements/{statement_id}`
- **接口说明：** 获取单张财务报表的详细信息

**请求头：** `Authorization: Bearer <token>`

**路径参数：**

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| statement_id | path | integer | 是 | 报表ID |

**响应体：**
```json
{
    "code": 0,
    "message": "success",
    "data": {
        "statement_id": 1,
        "statement_type": "balance_sheet",
        "statement_type_name": "资产负债表",
        "statement_name": "资产负债表",
        "sheet_name": "Sheet1",
        "period_start": "2024-01-01",
        "period_end": "2024-12-31",
        "period_type": "annual",
        "currency_unit": "元",
        "total_items": 58,
        "is_balanced": true,
        "data_start_row": 3,
        "data_end_row": 60,
        "file_id": 1
    },
    "request_id": "req-xxxxxx",
    "timestamp": "2026-07-25T10:30:00Z"
}
```

---

### 13.3 获取报表科目明细

- **接口名称：** 获取报表科目列表
- **请求方法：** `GET`
- **接口路径：** `/api/v1/statements/{statement_id}/items`
- **接口说明：** 获取报表的财务科目明细，支持关键词搜索、类别筛选和分页

**请求头：** `Authorization: Bearer <token>`

**路径参数：**

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| statement_id | path | integer | 是 | 报表ID |

**查询参数：**

| 参数名 | 位置 | 类型 | 必填 | 默认值 | 说明 |
|--------|------|------|------|--------|------|
| keyword | query | string | 否 | - | 按科目名称模糊搜索 |
| category | query | string | 否 | - | 按科目类别筛选 |
| period_value | query | string | 否 | - | 期间筛选：current/previous |
| page | query | integer | 否 | 1 | 页码 |
| page_size | query | integer | 否 | 50 | 每页条数 |

**响应体：**
```json
{
    "code": 0,
    "message": "success",
    "data": {
        "statement_id": 1,
        "statement_name": "资产负债表",
        "sheet_name": "Sheet1",
        "items": [
            {
                "item_id": 1,
                "subject_code": "1001",
                "subject_name_raw": "货币资金",
                "subject_name_std": "货币资金",
                "subject_category": "current_assets",
                "original_value": 1500000.00,
                "normalized_value": 1500000.00,
                "display_value": "1,500,000.00",
                "period_value": "current",
                "row_number": 5,
                "col_number": 3,
                "cell_address": "C5",
                "line_no": "1",
                "is_calculated": false,
                "formula_expr": null
            }
        ],
        "total": 58,
        "page": 1,
        "page_size": 50,
        "total_pages": 2
    },
    "request_id": "req-xxxxxx",
    "timestamp": "2026-07-25T10:30:00Z"
}
```

---

## 十四、溯源引用模块 API

> 本模块提供溯源引用查询接口，支持获取引用列表和单条引用的完整溯源详情。

### 14.1 获取引用列表

- **接口名称：** 获取溯源引用列表
- **请求方法：** `GET`
- **接口路径：** `/api/v1/citations`
- **接口说明：** 获取溯源引用列表，支持按报告ID或任务ID筛选，分页返回

**请求头：** `Authorization: Bearer <token>`

**查询参数：**

| 参数名 | 位置 | 类型 | 必填 | 默认值 | 说明 |
|--------|------|------|------|--------|------|
| report_id | query | integer | 否 | - | 报告ID |
| task_id | query | integer | 否 | - | 任务ID |
| page | query | integer | 否 | 1 | 页码 |
| page_size | query | integer | 否 | 20 | 每页条数 |

**响应体：**
```json
{
    "code": 0,
    "message": "success",
    "data": {
        "items": [
            {
                "citation_id": 1,
                "citation_no": "1",
                "target_type": "metric",
                "context_text": "流动比率为2.5，处于健康水平",
                "target_value": 2.5,
                "confidence_score": 0.95
            }
        ],
        "total": 45,
        "page": 1,
        "page_size": 20,
        "total_pages": 3
    },
    "request_id": "req-xxxxxx",
    "timestamp": "2026-07-25T10:30:00Z"
}
```

---

### 14.2 获取引用溯源详情

- **接口名称：** 获取单条引用的溯源详情
- **请求方法：** `GET`
- **接口路径：** `/api/v1/citations/{citation_id}`
- **接口说明：** 获取单条溯源引用的完整详情，包含来源链路、来源类型分组、跳转信息等，用于溯源弹窗展示

**请求头：** `Authorization: Bearer <token>`

**路径参数：**

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| citation_id | path | integer | 是 | 引用ID |

**响应体：**
```json
{
    "code": 0,
    "message": "success",
    "data": {
        "citation_id": 1,
        "citation_no": "1",
        "target_type": "metric",
        "target_id": 15,
        "chapter_no": "3.2",
        "context_text": "流动比率为2.5，处于健康水平",
        "target_value": 2.5,
        "target_display": "流动比率：2.50",
        "source_chain": [
            {
                "level": 1,
                "source_type": "financial_item",
                "description": "报表科目：流动资产合计",
                "source_id": 28,
                "source_value": 5000000.00,
                "statement_name": "资产负债表",
                "sheet_name": "Sheet1",
                "cell_address": "C15",
                "subject_name": "流动资产合计"
            }
        ],
        "verification_status": "verified",
        "can_jump_to_source": true,
        "jump_info": {
            "statement_id": 1,
            "sheet_name": "资产负债表",
            "cell": "C15",
            "file_id": 1
        },
        "confidence_score": 0.95,
        "source_types": {
            "parsed_value": {
                "count": 2,
                "items": []
            },
            "calculated_value": {
                "count": 1,
                "items": []
            }
        }
    },
    "request_id": "req-xxxxxx",
    "timestamp": "2026-07-25T10:30:00Z"
}
```

**响应字段说明：**

| 字段 | 类型 | 说明 |
|------|------|------|
| source_chain | array | 完整来源链路，按层级排列 |
| verification_status | string | 验证状态：verified（已验证）/unverified（未验证） |
| can_jump_to_source | boolean | 是否可跳转到原始数据位置 |
| jump_info | object | 跳转信息（报表ID、Sheet名、单元格地址） |
| source_types | object | 按来源类型分组的数据（解析值、计算值、LLM提取） |

---

## 十五、任务与统计模块 API

> 【规划中】本模块接口为规划设计，尚未在代码中实现。具体设计详见 [05-规划功能清单.md](05-规划功能清单.md)。

### 12.1 获取任务列表（增强版）

- **接口名称：** 获取用户任务列表（含统计信息）
- **请求方法：** `GET`
- **接口路径：** `/api/v1/tasks`
- **接口说明：** 获取当前用户的任务列表，相比原有列表接口新增了文件数、报告数、冲突数、风险等级等统计字段，用于首页任务列表展示

**查询参数：**

| 参数名 | 位置 | 类型 | 必填 | 默认值 | 说明 |
|--------|------|------|------|--------|------|
| task_status | query | string | 否 | - | 按状态筛选 |
| keyword | query | string | 否 | - | 按任务名/企业名模糊搜索 |
| page | query | integer | 否 | 1 | 页码 |
| page_size | query | integer | 否 | 10 | 每页条数 |

**响应体：**
```json
{
    "code": 0,
    "message": "success",
    "data": {
        "items": [
            {
                "task_id": 123,
                "task_no": "SBT20250115000001",
                "task_name": "XX科技2025年度财务分析",
                "task_status": "completed",
                "company_name": "XX科技有限公司",
                "report_period": "2025年度",
                "industry_type": "internet",
                "progress_percent": 100,
                "file_count": 3,
                "report_count": 1,
                "risk_report_count": 1,
                "conflict_count": 8,
                "high_conflict_count": 2,
                "composite_score": 78,
                "overall_risk_level": "medium",
                "created_at": "2025-01-15T10:30:00Z",
                "completed_at": "2025-01-15T10:45:00Z"
            }
        ],
        "pagination": {
            "page": 1,
            "page_size": 10,
            "total": 5,
            "total_pages": 1,
            "has_prev": false,
            "has_next": false
        }
    },
    "request_id": "req-task-001",
    "timestamp": "2025-01-15T13:00:00Z"
}
```

---

### 12.2 获取工作台统计数据

- **接口名称：** 获取Dashboard统计卡片数据
- **请求方法：** `GET`
- **接口路径：** `/api/v1/dashboard/stats`
- **接口说明：** 获取首页工作台的统计卡片数据，包含任务总数、完成数、风险统计等聚合数据

**查询参数：**

| 参数名 | 位置 | 类型 | 必填 | 默认值 | 说明 |
|--------|------|------|------|--------|------|
| period | query | string | 否 | "30d" | 统计周期：7d/30d/90d/all |

**响应体：**
```json
{
    "code": 0,
    "message": "success",
    "data": {
        "total_tasks": 25,
        "completed_tasks": 20,
        "failed_tasks": 2,
        "processing_tasks": 3,
        "tasks_last_7_days": 5,
        "total_reports": 22,
        "total_risk_reports": 18,
        "total_downloads": 156,
        "high_risk_reports": 3,
        "avg_process_seconds": 45.2,
        "avg_score": 76.5
    },
    "request_id": "req-dash-001",
    "timestamp": "2025-01-15T13:05:00Z"
}
```

**响应字段说明：**

| 字段 | 类型 | 说明 |
|------|------|------|
| total_tasks | integer | 统计周期内任务总数 |
| completed_tasks | integer | 已完成任务数 |
| failed_tasks | integer | 失败任务数 |
| processing_tasks | integer | 处理中任务数 |
| tasks_last_7_days | integer | 近7天新增任务数 |
| total_reports | integer | 累计生成财务报告数 |
| total_risk_reports | integer | 累计生成风险报告数 |
| total_downloads | integer | 报告累计下载次数 |
| high_risk_reports | integer | 高风险报告数量 |
| avg_process_seconds | float | 平均处理耗时（秒） |
| avg_score | float | 平均综合评分 |

---

### 12.3 获取风险分布统计

- **接口名称：** 获取风险等级分布数据
- **请求方法：** `GET`
- **接口路径：** `/api/v1/dashboard/risk-distribution`
- **接口说明：** 获取风险等级分布统计，用于饼图展示

**响应体：**
```json
{
    "code": 0,
    "message": "success",
    "data": {
        "high": 3,
        "medium": 8,
        "warning": 12,
        "normal": 25,
        "total": 48
    },
    "request_id": "req-dash-002",
    "timestamp": "2025-01-15T13:05:00Z"
}
```

---

### 12.4 获取近期任务趋势

- **接口名称：** 获取近期任务趋势数据
- **请求方法：** `GET`
- **接口路径：** `/api/v1/dashboard/trend`
- **接口说明：** 获取近N天的任务创建/完成趋势，用于折线图展示

**查询参数：**

| 参数名 | 位置 | 类型 | 必填 | 默认值 | 说明 |
|--------|------|------|------|--------|------|
| days | query | integer | 否 | 30 | 统计天数，最大90 |

**响应体：**
```json
{
    "code": 0,
    "message": "success",
    "data": [
        {"date": "2025-01-09", "created": 1, "completed": 1},
        {"date": "2025-01-10", "created": 0, "completed": 1},
        {"date": "2025-01-11", "created": 0, "completed": 0},
        {"date": "2025-01-12", "created": 2, "completed": 1},
        {"date": "2025-01-13", "created": 1, "completed": 2},
        {"date": "2025-01-14", "created": 1, "completed": 1},
        {"date": "2025-01-15", "created": 1, "completed": 0}
    ],
    "request_id": "req-dash-003",
    "timestamp": "2025-01-15T13:05:00Z"
}
```

---

## 十六、错误码定义

### 16.1 HTTP状态码

| HTTP状态码 | 含义 | 典型场景 |
|-----------|------|---------|
| 200 | 请求成功 | 正常GET/PUT/DELETE请求返回 |
| 202 | 已接受（异步处理中） | POST触发处理、生成报告等异步操作 |
| 400 | 请求参数错误 | 参数缺失、格式错误、类型不匹配 |
| 404 | 资源不存在 | task_id/file_id/metric_id等不存在 |
| 409 | 状态冲突 | 任务状态不允许当前操作（如处理中删除文件） |
| 413 | 文件过大 | 上传文件超过大小限制 |
| 415 | 不支持的媒体类型 | 上传文件格式不支持 |
| 422 | 请求体验证失败 | 请求体字段校验不通过（FastAPI自动返回） |
| 500 | 服务器内部错误 | 程序异常、数据库错误等 |
| 503 | 服务不可用 | LLM服务不可用、数据库连接失败等 |

### 16.2 业务错误码

业务错误码在响应体 `code` 字段中返回，规则如下：

| 码段 | 模块 | 说明 |
|------|------|------|
| 0 | 全局 | 成功 |
| 1000-1999 | 系统/上传模块 | 通用错误、文件上传相关错误 |
| 2000-2999 | 解析模块 | Excel解析、科目映射相关错误 |
| 3000-3999 | 分析模块 | 指标计算、勾稽校验相关错误 |
| 4000-4999 | LLM模块 | 大模型调用、文本生成相关错误 |
| 5000-5999 | 报告模块 | 报告生成、导出相关错误 |
| 6000-6999 | 溯源模块 | 引用溯源相关错误 |
| 7000-7999 | 认证模块 | 用户注册、登录、Token相关错误 |
| 8000-8999 | 冲突检测模块 | 冲突检测、状态更新相关错误 |
| 9000-9999 | 聊天模块 | 对话、消息、AI助手相关错误 |
| 10000-10999 | 风险报告模块 | 风险报告生成、查询相关错误 |
| 11000-11999 | 任务/统计模块 | 任务增强、Dashboard统计相关错误 |

**详细错误码表：**

| 错误码 | HTTP状态码 | 错误信息 | 原因与解决方案 |
|--------|-----------|---------|--------------|
| 0 | 200 | success | 请求成功 |
| 1001 | 415 | 不支持的文件格式 | 仅支持xlsx/xls/pdf格式，请检查文件扩展名 |
| 1002 | 413 | 文件大小超过限制 | 单文件最大50MB，请压缩或拆分文件 |
| 1003 | 400 | 任务不存在 | task_id无效，请检查任务ID是否正确 |
| 1004 | 400 | 文件不存在 | file_id无效，请检查文件ID是否正确 |
| 1005 | 409 | 任务已开始处理，无法删除文件 | 任务已进入解析/分析阶段，不允许删除文件；如需修改请创建新任务 |
| 1006 | 409 | 任务状态不允许当前操作 | 请检查任务当前状态，等待处理完成或重新创建任务 |
| 1007 | 400 | 文件数量超过限制 | 单任务最多上传10个文件 |
| 1008 | 400 | 缺少必要的报表文件 | 至少需要资产负债表和利润表才能进行分析 |
| 2001 | 500 | Excel文件解析失败 | 文件可能损坏或格式异常，请检查文件能否正常打开 |
| 2002 | 400 | 无法识别报表类型 | 系统无法自动判断报表类型，请在上传时指定statement_type_hint |
| 2003 | 400 | 科目映射失败 | 存在无法识别的科目，请通过未映射科目接口进行人工确认 |
| 2004 | 404 | 财务科目数据不存在 | item_id无效 |
| 2005 | 400 | 报表数据不完整 | 缺少必要的合计行或关键科目，请检查原始报表 |
| 3001 | 409 | 任务尚未完成解析，无法进行分析 | 请等待解析完成后再触发分析 |
| 3002 | 500 | 指标计算异常 | 数据异常导致公式计算失败，请检查原始数据 |
| 3003 | 404 | 指标结果不存在 | metric_id无效 |
| 4001 | 503 | 大模型服务调用失败 | 请检查API Key配置或网络连接；可关闭LLM润色重试 |
| 4002 | 504 | 大模型响应超时 | 请稍后重试，或关闭LLM润色 |
| 5001 | 409 | 任务尚未完成分析，无法生成报告 | 请等待分析完成后再生成报告 |
| 5002 | 500 | 报告生成失败 | Word模板渲染异常，请重试或联系管理员 |
| 5003 | 404 | 报告不存在或尚未生成完成 | 请检查report_id是否正确，或等待报告生成完成 |
| 5004 | 500 | 报告文件损坏 | 生成的Word文件异常，请重新生成 |
| 6001 | 404 | 溯源引用不存在 | citation_id无效 |
| **7001** | **401** | **邮箱或密码错误** | **请检查邮箱和密码是否输入正确** |
| **7002** | **403** | **账号已被禁用** | **请联系管理员启用账号** |
| **7003** | **409** | **该邮箱已被注册** | **请更换邮箱或直接登录** |
| **7004** | **401** | **Token无效或已过期** | **请重新登录获取新的Token** |
| **7005** | **400** | **原密码错误** | **请输入正确的原密码** |
| **8001** | **404** | **冲突项不存在** | **conflict_id无效，请检查冲突项ID** |
| **8002** | **400** | **无效的冲突状态** | **状态只能为pending/reviewing/resolved/ignored** |
| **8003** | **409** | **任务尚未完成分析，无法执行冲突检测** | **请等待指标分析完成后再检测冲突** |
| **8004** | **400** | **无权限修改该冲突项** | **冲突项不属于当前用户** |
| **9001** | **404** | **对话不存在** | **conversation_id无效** |
| **9002** | **403** | **无权访问此对话** | **对话不属于当前用户** |
| **9003** | **503** | **AI助手服务暂时不可用** | **LLM服务异常，请稍后重试** |
| **9004** | **400** | **消息内容不能为空** | **请输入消息内容后发送** |
| **9005** | **404** | **消息不存在** | **message_id无效** |
| **9006** | **409** | **对话已被删除，无法发送消息** | **请创建新对话** |
| **10001** | **404** | **风险报告不存在** | **report_id无效，请检查报告ID** |
| **10002** | **409** | **任务尚未完成分析，无法生成风险报告** | **请等待指标分析和冲突检测完成** |
| **10003** | **409** | **风险报告正在生成中，请勿重复触发** | **请等待当前生成任务完成** |
| **10004** | **404** | **风险项不存在** | **item_id无效** |
| **10005** | **500** | **风险报告生成失败** | **风险分析过程异常，请重试** |
| **10006** | **403** | **无权访问该风险报告** | **该风险报告不属于当前用户** |
| **11001** | **400** | **无效的统计周期参数** | **period参数仅支持7d/30d/90d/all** |

### 14.3 错误响应格式

错误响应统一格式如下：

```json
{
    "code": 1001,
    "message": "不支持的文件格式，仅支持xlsx、xls、pdf格式",
    "details": {
        "allowed_extensions": ["xlsx", "xls", "pdf"],
        "received_extension": "csv"
    },
    "request_id": "req-error-001",
    "timestamp": "2025-01-15T10:34:05Z"
}
```

| 字段 | 类型 | 说明 |
|------|------|------|
| code | integer | 业务错误码（非0） |
| message | string | 人类可读的错误描述 |
| details | object/null | 错误详细信息（可选），包含具体参数或上下文，便于前端展示和问题排查 |
| request_id | string | 请求唯一标识，排查问题时可提供此ID |

---

## 十七、通用分页格式

### 17.1 分页请求参数

所有列表类接口（如历史任务列表等扩展接口）统一使用以下分页参数：

| 参数名 | 位置 | 类型 | 必填 | 默认值 | 说明 |
|--------|------|------|------|--------|------|
| page | query | integer | 否 | 1 | 页码，从1开始 |
| page_size | query | integer | 否 | 20 | 每页条数，最大100 |
| sort_by | query | string | 否 | "created_at" | 排序字段 |
| sort_order | query | string | 否 | "desc" | 排序方向：asc/desc |

### 17.2 分页响应格式

分页响应统一包裹在 `data` 字段中，格式如下：

```json
{
    "code": 0,
    "message": "success",
    "data": {
        "items": [ ... ],
        "pagination": {
            "page": 1,
            "page_size": 20,
            "total": 156,
            "total_pages": 8,
            "has_prev": false,
            "has_next": true
        }
    },
    "request_id": "req-xxxxxx",
    "timestamp": "2025-01-15T10:30:00Z"
}
```

**pagination字段说明：**

| 字段 | 类型 | 说明 |
|------|------|------|
| page | integer | 当前页码 |
| page_size | integer | 每页条数 |
| total | integer | 总记录数 |
| total_pages | integer | 总页数 |
| has_prev | boolean | 是否有上一页 |
| has_next | boolean | 是否有下一页 |

---

## 附录：API调用示例（完整流程）

以下为一次完整的财务分析任务API调用流程：

```
1. GET  /api/v1/system/health                    # 检查服务状态
2. GET  /api/v1/system/config                    # 获取系统配置
3. POST /api/v1/upload/tasks                     # 创建任务，获取task_id=123
4. POST /api/v1/upload/tasks/123/files           # 上传资产负债表（file_id=456）
5. POST /api/v1/upload/tasks/123/files           # 上传利润表（file_id=457）
6. POST /api/v1/upload/tasks/123/files           # 上传现金流量表（file_id=458）
7. GET  /api/v1/source/tasks/123/progress (SSE)  # 订阅进度推送
8. POST /api/v1/upload/tasks/123/process         # 触发处理流水线
   # (SSE推送解析进度→分析进度→报告生成进度)
9. GET  /api/v1/parse/tasks/123/status           # （可选）查看解析状态
10. PUT /api/v1/parse/items/1050/mapping         # （可选）修正未映射科目
11. GET /api/v1/analyze/tasks/123/metrics        # 查看指标计算结果
12. GET /api/v1/analyze/tasks/123/audit          # 查看勾稽校验结果
13. GET /api/v1/report/tasks/123/list            # 查看报告列表，获取report_id=4001
14. GET /api/v1/report/4001/preview              # 在线预览报告
15. GET /api/v1/report/4001/download             # 下载Word报告
16. GET  /api/v1/citations/1                 # 点击[1]查看溯源详情
```

---

> **文档版本：** v1.2
> **最后更新：** 2026-07-29
> **维护团队：** 审报通开发团队
