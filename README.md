# Deep Agents Chat - Agent-Song 🐉

基于 DeepSeek + LangGraph 的智能 AI 聊天助手，支持多模型切换、联网搜索、持久化记忆。

## ✨ 功能

| 功能 | 说明 |
|------|------|
| **多模型切换** | DeepSeek V4 Flash（快速） / V4 Pro（深度推理）自由切换 |
| **联网搜索** | 集成 Tavily API，Agent 可实时搜索最新信息 |
| **网页抓取** | 支持 `fetch_url` 工具，抓取网页内容并转为 Markdown |
| **持久化记忆** | Agent 自动记录用户偏好，重启不丢失 |
| **深色/浅色主题** | 侧边栏底部一键切换，保存偏好到 localStorage |
| **侧边栏折叠** | 可收起/展开左侧导航栏 |
| **会话管理** | 多对话管理，本地持久化存储 |
| **流式响应** | SSE 流式输出，实时显示 Token |
| **Agent 主动提问** | Agent 可通过 `ask_user` 工具主动向你确认信息 |
| **PM2 部署** | 生产环境 PM2 托管，开机自启 |

## 🚀 快速启动

### 环境要求

- Python 3.12+
- DeepSeek API Key

### 安装

```bash
# 1. 克隆项目
git clone https://github.com/songduo/Agent-Song.git
cd Agent-Song

# 2. 创建虚拟环境
python3 -m venv venv
source venv/bin/activate

# 3. 安装依赖
pip install -r requirements.txt

# 4. 配置环境变量
cp .env.example .env
# 编辑 .env 填入你的 DEEPSEEK_API_KEY
```

### 启动

```bash
# 本地开发
python3 chat_server.py

# 浏览器打开
# http://127.0.0.1:8000
```

## 🏗 生产部署

```bash
# 服务器上运行
nohup python3 chat_server.py > server.log 2>&1 &

# 或用 PM2 托管（推荐）
pm2 start chat_server.py --interpreter python3 --name agentchat
pm2 save
pm2 startup
```

## 🔧 配置说明

| 环境变量 | 说明 | 必填 |
|----------|------|------|
| `DEEPSEEK_API_KEY` | DeepSeek API 密钥 | ✅ |
| `DEEPAGENTS_MODEL` | 默认模型（默认 `deepseek-v4-flash`） | ❌ |
| `DEEPSEEK_API_BASE` | API 地址（默认 `https://api.deepseek.com`） | ❌ |
| `TAVILY_API_KEY` | Tavily 联网搜索密钥 | ❌ |
| `PORT` | 服务端口（默认 8000） | ❌ |
| `HOST` | 监听地址（默认 `0.0.0.0`） | ❌ |

## 📁 项目结构

```
Agent-Song/
├── chat_server.py       # 后端 FastAPI 服务
├── chat_ui.html         # 前端界面
├── chat_start.command   # macOS 启动脚本
├── requirements.txt     # Python 依赖
├── .env.example         # 环境变量模板
└── .gitignore           # Git 排除规则
```

## 🧰 技术栈

- **后端**: FastAPI + LangGraph + DeepSeek
- **前端**: Vanilla JS + Marked (Markdown)
- **数据库**: SQLite (对话持久化)
- **搜索**: Tavily API
- **部署**: PM2 / systemd
