# MAIN: starts the app and connects everything.
# Run from the backend folder:   uvicorn app.main:app --reload

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from .database import create_db_and_tables
from .routers import auth, posts, users
from .security import limiter

FRONTEND_DIR = Path(__file__).resolve().parent.parent.parent   # the folder with index.html


@asynccontextmanager
async def lifespan(app: FastAPI):
    create_db_and_tables()   # runs once when the server starts
    yield


app = FastAPI(
    title="AlaWabalo API",
    description="API for the AlaWabalo community site. "
                "Register or log in, copy the access_token, press **Authorize** and paste it.",
    lifespan=lifespan,
)

# Rate limiting needs the limiter saved on the app, plus a handler for the 429 error.
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# CORS (from the slides): which websites may call this API from the browser.
origins = [
    "http://127.0.0.1:8000", "http://localhost:8000",
    "http://127.0.0.1:5500", "http://localhost:5500",   # VS Code Live Server
]
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_credentials=True,
                   allow_methods=["*"], allow_headers=["*"])

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(posts.router)


# Also serve the website, so http://127.0.0.1:8000 opens the app.
@app.get("/", include_in_schema=False)
def home():
    return FileResponse(FRONTEND_DIR / "index.html")


for folder in ("src", "pages", "assets"):
    app.mount(f"/{folder}", StaticFiles(directory=FRONTEND_DIR / folder), name=folder)
