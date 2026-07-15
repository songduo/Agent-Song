"""
Deep Agents Chat Server
=======================
Web 聊天后端，基于 deepagents SDK + FastAPI，流式响应。
"""

from __future__ import annotations

import json
import os
import sys
import asyncio
import uuid
import logging
import aiosqlite
from datetime import datetime
from pathlib import Path
from typing import AsyncGenerator

# ---------------------------------------------------------------------------
# 确保找到 deepagents SDK（editable install 在 code/.venv 中）
# ---------------------------------------------------------------------------
_HERE = Path(__file__).parent
_DEEPAGENTS_SDK = _HERE / "deepagents" / "libs" / "deepagents"
if str(_DEEPAGENTS_SDK) not in sys.path:
    sys.path.insert(0, str(_DEEPAGENTS_SDK))

from fastapi import FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, HTMLResponse, FileResponse
from pydantic import BaseModel

from langchain_deepseek import ChatDeepSeek
from deepagents import create_deep_agent
from deepagents.backends import LocalShellBackend
from deepagents_code.tools import web_search, fetch_url
from deepagents_code.ask_user import AskUserMiddleware
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
from langgraph.types import Command

# ---------------------------------------------------------------------------
# 日志
# ---------------------------------------------------------------------------
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger("chat-server")

# ---------------------------------------------------------------------------
# 固定路径
# ---------------------------------------------------------------------------
FRONTEND = _HERE / "chat_ui.html"

# ---------------------------------------------------------------------------
# 模型配置
# ---------------------------------------------------------------------------
MODEL_NAME = os.environ.get("DEEPAGENTS_MODEL", "deepseek-v4-flash")
API_KEY = os.environ.get("DEEPSEEK_API_KEY", "")
API_BASE = os.environ.get("DEEPSEEK_API_BASE", "https://api.deepseek.com")

if not API_KEY:
    log.warning("DEEPSEEK_API_KEY 未设置，联网搜索等功能可能不可用")

# ---------------------------------------------------------------------------
# FastAPI 应用
# ---------------------------------------------------------------------------
app = FastAPI(title="Deep Agents Chat", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# 会话存储（内存）
# ---------------------------------------------------------------------------
sessions: dict[str, dict] = {}


# 可用模型列表
AVAILABLE_MODELS = {
    "deepseek-v4-flash": "DeepSeek V4 Flash（快速）",
    "deepseek-v4-pro": "DeepSeek V4 Pro（深度推理）",
}

if MODEL_NAME not in AVAILABLE_MODELS:
    AVAILABLE_MODELS[MODEL_NAME] = MODEL_NAME


def _make_llm(model_name: str | None = None):
    """创建 DeepSeek 聊天模型实例"""
    name = model_name or MODEL_NAME
    return ChatDeepSeek(
        model=name,
        api_key=API_KEY,
        base_url=API_BASE,
        temperature=0,
        streaming=True,
    )


_CHECKPOINTER: AsyncSqliteSaver | None = None

def _init_checkpointer():
    """模块启动时初始化 SQLite 检查点"""
    global _CHECKPOINTER
    db_path = _HERE / "agent_memory" / "checkpoints.db"
    db_path.parent.mkdir(parents=True, exist_ok=True)

    async def _init():
        conn = await aiosqlite.connect(str(db_path))
        return AsyncSqliteSaver(conn)

    _CHECKPOINTER = asyncio.run(_init())
    log.info(f"Checkpointer initialized: {db_path}")


def _get_checkpointer() -> AsyncSqliteSaver:
    assert _CHECKPOINTER is not None, "Checkpointer not initialized"
    return _CHECKPOINTER


def _make_agent(model_name: str | None = None):
    """创建 Agent 实例"""
    llm = _make_llm(model_name)

    # 后端：文件操作直接读写真实文件系统
    # 后端：本地文件系统 + shell 执行能力
    backend = LocalShellBackend(root_dir=str(_HERE), virtual_mode=False, inherit_env=True)

    # 检查点：SQLite 持久化（全局单例）
    checkpointer = _get_checkpointer()

    # 记忆文件路径
    memory_file = str(_HERE / "agent_memory" / "AGENTS.md")

    # 确保记忆文件存在
    Path(memory_file).parent.mkdir(parents=True, exist_ok=True)
    if not Path(memory_file).exists():
        Path(memory_file).write_text("# Agent 持久化记忆\n", encoding="utf-8")

    # 技能系统
    builtin_skills = str(_HERE / "deepagents" / "libs" / "code" / "deepagents_code" / "built_in_skills")
    user_skills = str(_HERE / "agent_skills")

    # 联网工具
    extra_tools = [fetch_url]
    if os.environ.get("TAVILY_API_KEY"):
        extra_tools.append(web_search)
    else:
        log.info("set TAVILY_API_KEY to enable web_search")

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S %A")

    # 启用 ask_user 中间件
    ask_user_middleware = AskUserMiddleware()

    agent = create_deep_agent(
        model=llm,
        backend=backend,
        memory=[memory_file],
        skills=[builtin_skills, user_skills],
        tools=extra_tools,
        middleware=[ask_user_middleware],
        checkpointer=checkpointer,
        system_prompt=(
            "你是一个智能 AI 助手，名叫小龙。\n\n"
            f"当前日期时间: {now}\n\n"
            "【持久化记忆】\n"
            "当用户告诉你重要偏好、个人信息或项目相关的事实时，"
            "请使用 edit_file 工具写入记忆文件。\n\n"
            f"记忆文件路径: {memory_file}\n"
            "写入格式示例：\n"
            "## 用户偏好\n"
            "- 喜欢喝咖啡\n"
            "- 使用 Python 编程\n\n"
            "每次对话开始时，系统会自动加载记忆文件中的内容。\n\n"
            "【技能系统】\n"
            "你可以访问内置技能和自定义技能。"
            "当用户请求符合某个技能的领域时，应当主动读取并遵循技能的指引。\n\n"
            "你可以帮助用户完成编程、写作、分析等各种任务。"
            "回答简洁、准确、有帮助。"
        ),
    )
    return agent


# ---------------------------------------------------------------------------
# 请求 / 响应模型
# ---------------------------------------------------------------------------
class ChatRequest(BaseModel):
    message: str
    session_id: str | None = None
    model: str | None = None


class ChatResponse(BaseModel):
    session_id: str
    reply: str
    model: str = ""


# ---------------------------------------------------------------------------
# 路由
# ---------------------------------------------------------------------------
@app.get("/")
async def get_index():
    """返回前端页面"""
    if FRONTEND.exists():
        return HTMLResponse(FRONTEND.read_text(encoding="utf-8"))
    return HTMLResponse("<h1>Chat UI not found</h1><p>Run with frontend.</p>")


@app.get("/api/health")
async def health():
    return {"status": "ok", "model": MODEL_NAME, "models": list(AVAILABLE_MODELS.keys())}


@app.get("/api/models")
async def list_models():
    """返回可用模型列表"""
    return {
        "current": MODEL_NAME,
        "models": {k: v for k, v in AVAILABLE_MODELS.items()},
    }


@app.post("/api/chat")
async def chat(req: ChatRequest):
    """非流式聊天接口（异步调用）"""
    session_id = req.session_id or str(uuid.uuid4())
    model_name = req.model if req.model and req.model in AVAILABLE_MODELS else None
    agent = _make_agent(model_name)
    config = {"configurable": {"thread_id": session_id}, "recursion_limit": 100}

    try:
        result = await agent.ainvoke({"messages": [("human", req.message)]}, config=config)
        reply = result["messages"][-1].content
        return ChatResponse(session_id=session_id, reply=reply, model=model_name or MODEL_NAME)
    except Exception as e:
        # 可能是 ask_user 中断 - 返回 session_id 让前端可以 resume
        log.warning(f"Chat interrupted (session={session_id}): {e}")
        return ChatResponse(session_id=session_id, reply="", model=model_name or MODEL_NAME)


@app.post("/api/chat/stream")
async def chat_stream(req: ChatRequest):
    """流式聊天接口 (SSE)"""
    session_id = req.session_id or str(uuid.uuid4())
    model_name = req.model if req.model and req.model in AVAILABLE_MODELS else None
    agent = _make_agent(model_name)
    config = {"configurable": {"thread_id": session_id}, "recursion_limit": 100}

    async def event_stream() -> AsyncGenerator[str, None]:
        try:
            yield f"data: {json.dumps({'type': 'session', 'session_id': session_id, 'model': model_name or MODEL_NAME})}\n\n"

            async for event in agent.astream_events(
                {"messages": [("human", req.message)]},
                config=config,
                version="v2",
            ):
                kind = event.get("event")
                if kind == "on_chat_model_stream":
                    chunk = event["data"]["chunk"]
                    if content := chunk.content:
                        yield f"data: {json.dumps({'type': 'token', 'content': content})}\n\n"
                elif kind == "on_tool_start":
                    tool_name = event["name"]
                    yield f"data: {json.dumps({'type': 'tool_start', 'name': tool_name})}\n\n"
                    # ask_user 工具会中断，立即标记结束并提示用户
                    if tool_name == "ask_user":
                        yield f"data: {json.dumps({'type': 'tool_end', 'name': 'ask_user'})}\n\n"
                        # 尝试从最近的 tool call 中提取问题
                        try:
                            tool_input = event.get("data", {}).get("input", {})
                            questions = tool_input.get("questions", [])
                            q_text = questions[0].get("question", "请回答") if questions else "请回答"
                        except Exception:
                            q_text = "请回答"
                        yield f"data: {json.dumps({'type': 'ask', 'question': q_text, 'session_id': session_id})}\n\n"
                elif kind == "on_tool_end":
                    tool_name = event["name"]
                    yield f"data: {json.dumps({'type': 'tool_end', 'name': tool_name})}\n\n"
                elif kind == "on_chain_interrupt":
                    # 兜底处理 - 多数情况下已在 on_tool_start 中捕获
                    pass
                elif kind == "on_llm_end" or kind == "on_chain_end":
                    pass  # suppress debug noise

            yield f"data: {json.dumps({'type': 'done'})}\n\n"
        except Exception as e:
            log.exception("Stream error")
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)})}\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@app.post("/api/session/new")
async def new_session():
    """创建新会话"""
    session_id = str(uuid.uuid4())
    sessions[session_id] = {"messages": []}
    return {"session_id": session_id}


class ResumeRequest(BaseModel):
    session_id: str
    answer: str


@app.post("/api/chat/resume")
async def chat_resume(req: ResumeRequest):
    """恢复被 ask_user 中断的对话"""
    agent = _make_agent()
    config = {"configurable": {"thread_id": req.session_id}, "recursion_limit": 100}
    try:
        result = await agent.ainvoke(Command(resume={"answers": [req.answer]}), config=config)
        reply = result["messages"][-1].content
        return ChatResponse(session_id=req.session_id, reply=reply, model=MODEL_NAME)
    except Exception as e:
        log.exception("Resume error")
        raise HTTPException(status_code=500, detail=str(e))


# ---------------------------------------------------------------------------
# 启动入口
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    import uvicorn

    port = int(os.environ.get("PORT", 8000))
    host = os.environ.get("HOST", "127.0.0.1")

    log.info("=" * 50)
    log.info("  Deep Agents Chat Server")
    log.info(f"  Model : {MODEL_NAME}")
    log.info(f"  API   : {API_BASE}")
    log.info(f"  URL   : http://{host}:{port}")
    log.info("=" * 50)

    # 启动时初始化 SQLite 检查点
    _init_checkpointer()

    uvicorn.run(app, host=host, port=port, log_level="info")
