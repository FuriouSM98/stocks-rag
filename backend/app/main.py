from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.context import router as context_router
from app.api.news import router as news_router
from app.api.prices import router as prices_router
from app.api.search import router as search_router

load_dotenv()

app = FastAPI(title="Stock RAG")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:3000"],
                   allow_methods=["GET"])
app.include_router(search_router)
app.include_router(prices_router)
app.include_router(news_router)
app.include_router(context_router)
