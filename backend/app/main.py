from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .database import Base, engine
from .routers import auth, dream, records, zodiac

Base.metadata.create_all(bind=engine)

app = FastAPI(title="星梦智能助手")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(zodiac.router)
app.include_router(dream.router)
app.include_router(records.router)
