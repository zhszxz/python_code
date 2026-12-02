import asyncio
import sys
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

import uvicorn

from app.agents.insurance_advisor import init_insurance_agent
from app.agents.orchestrator import init_insurance_orchestrator
from app.core.config import settings
from app.core.exceptions import ApplicationError
from app.core.logging import configure_logging, get_logger
from app.infra.checkpointer import (
    close_checkpointer,
    init_checkpointer,
)

configure_logging(settings.logging.level)

logger = get_logger(__name__)

""" 生命周期管理 """


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info(f"【{settings.app.name}】应用启动中...")

    from app.infra.database import check_database, close_database
    from app.rag import close_rag  # 导入模块就会初始化

    try:
        # 1.检查业务数据库连接
        await check_database()
        # 2.初始化Checkpointer
        checkpointer = await init_checkpointer()
        # 3.初始化主Graph
        app.state.agent = init_insurance_orchestrator(checkpointer)
        yield
    finally:
        logger.info("应用关闭中... ")
        close_rag()
        # 关闭Checkpointer连接池
        await close_checkpointer()
        # 关闭SQLAlchemy连接池
        await close_database()


app = FastAPI(
    title=settings.app.name,
    debug=settings.app.debug,
    lifespan=lifespan
)

# 注册路由
from app.modules.product.router import router as product_router
from app.modules.chat_thread.router import router as chat_thread_router
from app.modules.chat.router import router as chat_router

app.include_router(product_router)
app.include_router(chat_thread_router)
app.include_router(chat_router)


@app.exception_handler(ApplicationError)
async def handle_application_error(
        request: Request,
        exc: ApplicationError,
) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "code": exc.code,
            "message": exc.message,
        },
    )


@app.get("/healthy", summary="健康检查")
def healthy() -> dict[str, str]:
    logger.info("进入健康检查接口...")
    return {"status": "ok"}


def run() -> None:
    """启动服务。

    Windows 上必须跑在 SelectorEventLoop 上：psycopg 的异步连接依赖 add_reader，
    而 uvicorn 在 Windows 默认用 ProactorEventLoop，会导致 checkpointer 的连接池
    一直建连失败、wait() 超时（PoolTimeout）。Linux/macOS 默认就是 Selector，不用处理。
    """
    server = uvicorn.Server(
        uvicorn.Config(
            "app.main:app",
            host=settings.app.host,
            port=settings.app.port,
            reload=False,
        )
    )
    asyncio.run(
        server.serve(),
        loop_factory=asyncio.SelectorEventLoop if sys.platform == "win32" else None,
    )


if __name__ == "__main__":
    run()
