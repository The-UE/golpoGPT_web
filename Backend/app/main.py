from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import generation, model_info, tokenizer
from app.core.config import settings
from app.core.logging_config import get_logger, setup_logging
from app.services.model_loader_service import model_loader

# Initialize structured logging once before anything else runs
setup_logging()
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info(
        "Starting %s v%s (%s)",
        settings.APP_NAME,
        settings.APP_VERSION,
        settings.ENVIRONMENT,
    )
    model_loader.load_engine()

    yield  # FastAPI serves all HTTP requests while paused here

    model_loader.unload_engine()
    logger.info("Shutting down %s", settings.APP_NAME)


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="GolpoGPT story generation & token probability inference API.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Request-Id"],
)

app.include_router(model_info.router)
app.include_router(generation.router)
app.include_router(tokenizer.router)
