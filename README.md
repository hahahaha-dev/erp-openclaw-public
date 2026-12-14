# ERP OpenClaw · 摩托车零部件采购助手

ERP OpenClaw 把摩托车零部件采购接入对话界面。可以用自然语言查库存、供应商和历史订单，也可以生成采购分析，或者在确认订单内容后将变更写入 ERP。

## 功能

- **采购查询**：按零件名称或型号查库存、供应商和采购订单。
- **采购分析**：汇总采购和库存数据，生成对比图表或 Markdown 报告。
- **订单操作**：创建或更新采购订单时，先提示补齐缺失字段，再等待人工确认。确认后继续执行，拒绝则取消操作。
- **对话界面**：流式显示回答、工具调用和待确认操作，支持查看历史会话。

例如，可以先问「查一下 NGK 火花塞的库存和历史采购记录」，再继续问「对比几家供应商的采购价」。

## 架构

Vue 3 前端通过 FastAPI 发起对话。LangGraph 主 Agent 将任务交给采购分析或采购订单子 Agent，再由 FastMCP 调用 Spring Boot ERP 接口。业务数据存放在 MySQL，对话历史和 Agent 检查点使用 MongoDB。

| 目录 | 内容 |
| --- | --- |
| [frontend/](frontend/) | Vue 3 聊天界面、图表展示和订单确认 |
| [src/agent/](src/agent/) | 主 Agent、子 Agent、工具编排和人工确认 |
| [src/api_view/](src/api_view/) | FastAPI 对话、历史记录和流式响应 |
| [src/mcp_server/](src/mcp_server/) | 库存、配件、供应商和订单的 ERP 工具 |
| [ERP-Java/](ERP-Java/) | Spring Boot ERP 服务和数据库脚本 |

## 本地运行

需要 Python 3.12、Node.js、Java 17、Maven、MySQL 和 MongoDB。

1. 将项目根目录的 [.env.example](.env.example) 复制为本机的环境配置文件 .env，填入模型、MongoDB、OpenSandbox 和分析 MCP 服务的连接信息。
2. 在 MySQL 创建数据库 motorparts_db，修改 [Java 数据库连接配置](ERP-Java/src/main/resources/application.yml)，然后在 ERP-Java 目录运行：

   ~~~sh
   mvn spring-boot:run
   ~~~

3. 在项目根目录激活 Python 虚拟环境，安装依赖：

   ~~~sh
   python -m pip install -r requirements.txt fastapi langgraph-checkpoint-mongodb
   ~~~

4. 在项目根目录启动 ERP MCP 服务。Windows PowerShell 命令如下：

   ~~~powershell
   $env:PYTHONPATH = "src"
   python -m mcp_server.server_main
   ~~~

5. 保持 Java 和 MCP 服务运行，在另一个终端从项目根目录运行下方命令，然后打开 [聊天界面](http://localhost:3000/)。

   ~~~sh
   python start_web.py
   ~~~
