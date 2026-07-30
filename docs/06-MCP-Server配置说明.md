# 审报通 MCP Server 配置说明

## 快速开始

在 TRAE CN 版中配置 MCP：

1. 打开 设置 → MCP → 添加 → 手动配置
2. 复制 `mcp-config-cmd.json` 的全部内容
3. 粘贴到配置框中，保存
4. 等待状态灯变绿即表示连接成功

---

## 配置模板

```json
{
  "mcpServers": {
    "shenbaotong_mcp": {
      "command": "d:/Codeproject/AuditReportPass/mcp-server/venv/Scripts/python.exe",
      "args": [
        "d:/Codeproject/AuditReportPass/mcp-server/server.py"
      ],
      "env": {
        "DATABASE_PATH": "d:/Codeproject/AuditReportPass/backend/data/shenbaotong.db"
      }
    }
  }
}
```

**注意**：请根据你的实际项目路径修改。

---

## 验证方法

1. 配置保存后，观察 MCP 列表中的状态灯
   - 🟢 绿色 = 连接成功
   - 🔴 红色 = 启动失败（查看日志排查）

2. 手动测试工具调用
   - 在对话中打开工具面板
   - 选择一个工具（如 get_task_progress）
   - 填入参数（task_id: 1）
   - 点击调用，查看返回结果

---

## 可用工具列表

| 工具名 | 功能 |
|--------|------|
| parse_statement | 解析财务报表文件 |
| calculate_metrics | 计算六大类财务指标 |
| check_articulation | G01-G08 勾稽关系校验 |
| generate_report | 生成财务分析报告 |
| get_task_progress | 获取任务处理进度 |
| get_financial_metrics | 查询财务指标详情 |
| get_conflict_list | 获取勾稽冲突列表 |
| get_report_preview | 获取报告预览 |

---

## 常见问题

### MCP Server 启动失败怎么办？

1. **检查虚拟环境**：确保 venv 已创建并安装了依赖
   ```bash
   cd mcp-server
   venv\Scripts\activate
   pip install -r requirements.txt
   ```

2. **手动测试**：直接运行看是否报错
   ```bash
   venv\Scripts\python.exe server.py --help
   ```

3. **查看日志**：TRAE CN 的日志位置
   - `C:\Users\你的用户名\AppData\Roaming\Trae CN\logs`

### 路径包含空格导致失败？

如果你的项目路径包含空格，请使用以下方式之一：

1. **移动项目到无空格路径**（推荐，一劳永逸）
2. **使用 cmd /c 包装**：
   ```json
   {
     "command": "cmd",
     "args": ["/c", "带空格的路径/python.exe", "带空格的路径/server.py"]
   }
   ```
