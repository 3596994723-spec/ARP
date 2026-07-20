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

MVP阶段采用简化认证策略，方便本地演示和比赛答辩：

| 认证方式 | 说明 | 适用场景 |
|---------|------|---------|
| 无认证（默认） | 默认不开启认证，所有接口可直接访问 | MVP演示模式 |
| API Key（预留） | 请求头携带 `X-API-Key: <your-key>`，配置文件中设置固定Key | 开启认证模式时使用 |

> MVP版本默认不启用认证机制，所有接口可直接调用。预留认证中间件位置，生产环境可通过配置开启API Key认证。

**通用请求头：**

```
Content-Type: application/json
Accept: application/json
X-Request-ID: <uuid>（可选，用于链路追踪）
```

**通用响应头：**

```
Content-Type: application/json; charset=utf-8
X-Request-ID: <uuid>（与请求头一致或自动生成）
X-Response-Time: <毫秒数>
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

本系统API分为 **6大模块**，共 **25个** 接口：

| 模块 | 路径前缀 | 核心职责 | 接口数 |
|------|---------|---------|--------|
| 系统模块 | `/api/v1/system/*` | 健康检查、系统配置、指标字典 | 3 |
| 上传模块 | `/api/v1/upload/*` | 任务创建、文件上传、处理触发 | 5 |
| 解析模块 | `/api/v1/parse/*` | 解析状态、数据查看、科目映射修正 | 5 |
| 分析模块 | `/api/v1/analyze/*` | 指标计算、勾稽校验、指标详情 | 4 |
| 报告模块 | `/api/v1/report/*` | 报告生成、列表、预览、下载 | 4 |
| 溯源模块 | `/api/v1/source/*` | 引用详情、反向溯源、SSE进度 | 4 |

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

### 4.2 获取解析后的财务数据

- **接口名称：** 获取结构化财务数据
- **请求方法：** `GET`
- **接口路径：** `/api/v1/parse/tasks/{task_id}/data`
- **接口说明：** 获取解析完成后的结构化财务报表数据，用于前端表格展示、编辑和核对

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
    "timestamp": "2025-01-15T10:42:00Z"
}
```

---

### 4.4 获取未映射科目列表

- **接口名称：** 获取待确认科目列表
- **请求方法：** `GET`
- **接口路径：** `/api/v1/parse/tasks/{task_id}/unmapped`
- **接口说明：** 获取系统无法自动映射（置信度<70）的科目列表，供用户批量确认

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
        "total_unmapped": 2,
        "items": [
            {
                "item_id": 1050,
                "subject_name_raw": "其他权益工具投资",
                "statement_type": "balance_sheet",
                "statement_name": "资产负债表",
                "original_value": 50000.00,
                "mapping_confidence": 45.0,
                "suggested_mappings": [
                    {"subject_name_std": "其他非流动金融资产", "subject_category": "asset", "confidence": 45},
                    {"subject_name_std": "长期股权投资", "subject_category": "asset", "confidence": 30}
                ],
                "source_location": {"row": 22, "cell": "C24", "line_no": "18"}
            }
        ]
    },
    "request_id": "req-l2m3n4o5",
    "timestamp": "2025-01-15T10:43:00Z"
}
```

---

### 4.5 重新解析

- **接口名称：** 触发重新解析
- **请求方法：** `POST`
- **接口路径：** `/api/v1/parse/tasks/{task_id}/reparse`
- **接口说明：** 在人工修正科目映射或补充上传文件后，触发重新解析。可选择指定文件或全部文件重新解析

**路径参数：**

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| task_id | path | integer | 是 | 任务ID |

**请求体：**
```json
{
    "file_ids": [456, 457],
    "force_remap": true
}
```

**请求体字段说明：**

| 字段名 | 类型 | 必填 | 默认值 | 说明 |
|--------|------|------|--------|------|
| file_ids | array | 否 | 全部文件 | 指定要重新解析的文件ID列表；不传则重新解析所有文件 |
| force_remap | boolean | 否 | false | 是否强制重新映射所有科目（包括已人工确认的科目） |

**响应体：**
```json
{
    "code": 0,
    "message": "重新解析已开始",
    "data": {
        "task_id": 123,
        "parse_status": "parsing",
        "started_at": "2025-01-15T10:45:00Z"
    },
    "request_id": "req-m3n4o5p6",
    "timestamp": "2025-01-15T10:45:00Z"
}
```

---

## 五、分析模块 API

### 5.1 开始财务分析

- **接口名称：** 执行财务指标计算与勾稽校验
- **请求方法：** `POST`
- **接口路径：** `/api/v1/analyze/tasks/{task_id}/run`
- **接口说明：** 触发财务分析流程：计算四大能力指标、执行G01-G08勾稽校验、生成评价结论。通常由处理流水线自动调用，也可手动触发重新分析

**路径参数：**

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| task_id | path | integer | 是 | 任务ID |

**请求体：**
```json
{
    "recalculate_metrics": true,
    "run_audit_checks": true,
    "selected_metrics": null
}
```

**请求体字段说明：**

| 字段名 | 类型 | 必填 | 默认值 | 说明 |
|--------|------|------|--------|------|
| recalculate_metrics | boolean | 否 | true | 是否重新计算所有指标 |
| run_audit_checks | boolean | 否 | true | 是否执行勾稽校验 |
| selected_metrics | array | 否 | 全部 | 指定计算的指标编码列表，如["roe","current_ratio"]；不传则计算全部指标 |

**响应体（202 Accepted）：**
```json
{
    "code": 0,
    "message": "分析已开始",
    "data": {
        "task_id": 123,
        "analysis_status": "analyzing",
        "progress_percent": 50
    },
    "request_id": "req-n4o5p6q7",
    "timestamp": "2025-01-15T10:46:00Z"
}
```

---

### 5.2 获取指标计算结果

- **接口名称：** 获取财务指标结果
- **请求方法：** `GET`
- **接口路径：** `/api/v1/analyze/tasks/{task_id}/metrics`
- **接口说明：** 获取四大能力维度的所有指标计算结果，用于前端指标看板展示

**路径参数：**

| 参数名 | 位置 | 类型 | 必填 | 说明 |
|--------|------|------|------|------|
| task_id | path | integer | 是 | 任务ID |

**查询参数：**

| 参数名 | 位置 | 类型 | 必填 | 默认值 | 说明 |
|--------|------|------|------|--------|------|
| category | query | string | 否 | （全部） | 按指标大类筛选：profitability/solvency/operation/growth/cashflow/structure |
| key_only | query | boolean | 否 | false | 仅返回核心看板指标（is_key_metric=true） |

**请求体：** 无

**响应体：**
```json
{
    "code": 0,
    "message": "success",
    "data": {
        "task_id": 123,
        "composite_score": 78,
        "composite_grade": "good",
        "category_scores": {
            "profitability": {"score": 82, "grade": "good", "label": "盈利能力"},
            "solvency": {"score": 75, "grade": "good", "label": "偿债能力"},
            "operation": {"score": 70, "grade": "normal", "label": "营运能力"},
            "growth": {"score": 85, "grade": "excellent", "label": "成长能力"},
            "cashflow": {"score": 72, "grade": "normal", "label": "现金流"}
        },
        "metrics": [
            {
                "metric_id": 2001,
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

## 八、错误码定义

### 8.1 HTTP状态码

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

### 8.2 业务错误码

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

### 8.3 错误响应格式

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

## 九、通用分页格式

### 9.1 分页请求参数

所有列表类接口（如历史任务列表等扩展接口）统一使用以下分页参数：

| 参数名 | 位置 | 类型 | 必填 | 默认值 | 说明 |
|--------|------|------|------|--------|------|
| page | query | integer | 否 | 1 | 页码，从1开始 |
| page_size | query | integer | 否 | 20 | 每页条数，最大100 |
| sort_by | query | string | 否 | "created_at" | 排序字段 |
| sort_order | query | string | 否 | "desc" | 排序方向：asc/desc |

### 9.2 分页响应格式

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
16. GET /api/v1/source/citations/5001            # 点击[1]查看溯源详情
```

---

> **文档版本：** v1.0
> **最后更新：** 2025-01-15
> **维护团队：** 审报通开发团队
