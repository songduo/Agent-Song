#!/bin/bash
# Deep Agents Chat Server 启动脚本
# 启动 Web 聊天界面后端

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# 加载 .env 文件（优先项目根目录，备选 deepagents 子目录）
if [ -f "$SCRIPT_DIR/.env" ]; then
    set -a
    source "$SCRIPT_DIR/.env"
    set +a
elif [ -f "$SCRIPT_DIR/deepagents/.env" ]; then
    set -a
    source "$SCRIPT_DIR/deepagents/.env"
    set +a
fi

# 默认配置
PORT=${PORT:-8000}
HOST=${HOST:-127.0.0.1}
MODEL=${DEEPAGENTS_MODEL:-deepseek-v4-flash}

export DEEPAGENTS_MODEL="$MODEL"
export DEEPSEEK_API_KEY="${DEEPSEEK_API_KEY:-}"
export DEEPSEEK_API_BASE="${DEEPSEEK_API_BASE:-https://api.deepseek.com}"

echo "🐉 Deep Agents Chat Server"
echo "━━━━━━━━━━━━━━━━━━━━━━━━"
echo " Model : $MODEL"
echo " Port  : $PORT"
echo " URL   : http://$HOST:$PORT"
echo "━━━━━━━━━━━━━━━━━━━━━━━━"

# 使用 code 包的 venv 启动
"$SCRIPT_DIR/deepagents/libs/code/.venv/bin/python" "$SCRIPT_DIR/chat_server.py"
