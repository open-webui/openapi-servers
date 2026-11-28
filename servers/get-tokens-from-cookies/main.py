from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
import os

app = FastAPI(
    title="Token Extractor API",
    version="1.0.0",
    description="Extract oauth_id_token and oauth_access_token from cookies.",
)

allowed_origins = [
    origin.strip()
    for origin in os.getenv("ALLOWED_ORIGINS", "http://localhost:3000").split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,  # Configure via ALLOWED_ORIGINS env var (comma-separated)
    allow_credentials=True,
    allow_methods=["GET"],
    allow_headers=["*"],
)


@app.get(
    "/tokens",
    summary="Extract oauth tokens from cookies",
    description="Parse cookies and return oauth_id_token and oauth_access_token.",
)
async def get_oauth_tokens(request: Request):
    cookies = request.cookies
    oauth_id_token = cookies.get("oauth_id_token")

    if oauth_id_token is None:
        raise HTTPException(
            status_code=401,
            detail="Missing oauth_id_token cookie",
        )

    return {
        "oauth_id_token": oauth_id_token,
    }
