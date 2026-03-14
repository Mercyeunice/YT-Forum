import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from routers import posts, comments, upload, profiles

app = FastAPI(
    title="YT Forum API",
    description="Reddit-style forum backend for a YouTube channel",
    version="1.0.0",
)

# CORS — allow local dev + Netlify production
allowed_origins = [
    "http://localhost:5173",
    "http://localhost:3000",
]
# Add your Netlify URL from env (set in Vercel dashboard)
netlify_url = os.getenv("FRONTEND_URL", "")
if netlify_url:
    allowed_origins.append(netlify_url)

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(posts.router)
app.include_router(comments.router)
app.include_router(upload.router)
app.include_router(profiles.router)


@app.get("/")
def root():
    return {"message": "YT Forum API is running 🚀"}


@app.get("/health")
def health():
    return {"status": "ok"}
