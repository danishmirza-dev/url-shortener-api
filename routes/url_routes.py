from fastapi import APIRouter, Depends, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session
from config.database import get_db
from schemas.url_schema import URLCreate, URLResponse, URLAnalytics
from services import url_service

router = APIRouter(tags=["URL Shortener"])

@router.post(
    "/shorten",
    response_model=URLResponse,
    status_code=201,
    summary="Create a shortened URL",
    responses={
        201: {"description": "Short URL created and cached in Redis"},
        422: {"description": "Invalid URL format"},
        429: {"description": "Rate limit exceeded (max 10 requests per 60 seconds)"},
    },

)
def shorten_url(payload: URLCreate, request: Request, db: Session = Depends(get_db)):
    """
    Accept a valid HTTP/HTTPS `target_url`, enforces a per-ID Redis rate limit
    (10 requests/minute), generates a unique 6-character Base62 `short_code`,
    saves the record in PostgreSQL, and caches it in Redis for 1 hour.
    """
    client_ip = request.client.host if request.client else "127.0.0.1"
    url_service.check_rate_limit(client_ip)

    url_item = url_service.create_short_url(db, str(payload.target_url))
    base_url = str(request.base_url).rstrip("/")

    return URLResponse(
        short_code=url_item.short_code,
        short_url=f"{base_url}/{url_item.short_code}",
        target_url=url_item.target_url,
    )

@router.get(
    "/analytics/{short_code}",
    response_model=URLAnalytics,
    summary="Get click analytics for a short URL",
    responses={
        200: {"description": "Click count and creation metadata returned"},
        404: {"description": "Short URL not found"},
    },
)
def url_analytics(short_code: str, db: Session = Depends(get_db)):
    """
    Retrieves the original target URL, total redirect click counts, and UTC
    creation timestamp for a given `short_code` without incrementing clicks.
    """
    return url_service.get_url_analytics(db, short_code)

@router.get(
    "/{short_code}",
    status_code=307,
    summary="Redirect to original target URL",
    responses={
        307: {"description": "Temporary redirect to the destination URL"},
        404: {"description": "Short URL not found"},
    },
)
def redirect_to_target(short_code: str, db: Session = Depends(get_db)):
    """
    Resolve `short_code` using Redis cache with PostgreSQL fallback, increments
    the clicks counter by 1, and issues an HTTP 307 redirect to `target_url`.
    """
    target_url = url_service.resolve_short_url(db, short_code)
    return RedirectResponse(url=target_url, status_code=307)
