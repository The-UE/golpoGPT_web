from contextlib import asynccontextmanager 

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import generation, model_info  
from app.core.config import settings               
from app.core.logging_config import get_logger, setup_logging
from app.services.model_loader_service import model_loader

# Initialize structured logging once before anything else runs
setup_logging()
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    FastAPI lifespan manager:
      - Code BEFORE `yield` runs ONCE when Uvicorn starts the server
      - Code AFTER `yield` runs ONCE when the server stops
    """
    logger.info("Starting %s v%s (%s)", settings.APP_NAME, settings.APP_VERSION, settings.ENVIRONMENT)
    model_loader.load_engine() 

    yield  # FastAPI serves all HTTP requests while paused here

    model_loader.unload_engine()  
    logger.info("Shutting down %s", settings.APP_NAME)


# Create the FastAPI app using metadata from config.py
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="GolpoGPT story generation & token probability visualization API.",
    lifespan=lifespan,
)

# Allow the Streamlit frontend (http://localhost:8501) to call this API from a browser
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(model_info.router)
app.include_router(generation.router)