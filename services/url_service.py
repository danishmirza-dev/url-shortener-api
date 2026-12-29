import string
import random
from sqlalchemy.orm import Session
from fastapi import HTTPException
from models.url_model import URLItem
from config.redis_client import redis_client

ALPHABET = string.ascii_letters + string.digits
CACHE_TTL_SECONDS = 3600
RATE_LIMIT_MAX_REQUESTS = 10
RATE_LIMIT_WINDOW_SECONDS = 60

def generate_short_code(length: int = 6) -> str:
    return "".join(random.choices(ALPHABET, k=length))

def check_rate_limit(client_ip: str) -> None:
    key = f"rate_limit:{client_ip}"
    current_count = redis_client.incr(key)
    if current_count == 1:
        redis_client.expire(key, RATE_LIMIT_WINDOW_SECONDS)
    if current_count > RATE_LIMIT_MAX_REQUESTS:
        raise HTTPException(
            status_code=429,
            detail="Rate limit exceeded. Try again in 1 minute."
        )

def create_short_url(db: Session, target_url: str) -> URLItem:
    while True:
        code = generate_short_code()
        existing = db.query(URLItem).filter(URLItem.short_code == code).first()
        if not existing:
            break

    new_url = URLItem(short_code=code, target_url=target_url)
    db.add(new_url)
    db.commit()
    db.refresh(new_url)

    redis_client.set(f"url:{code}", target_url, ex=CACHE_TTL_SECONDS)
    return new_url

def resolve_short_url(db: Session, short_code: str) -> str:
    cache_key = f"url:{short_code}"
    cached_url = redis_client.get(cache_key)

    url_item = db.query(URLItem).filter(URLItem.short_code == short_code).first()
    if not url_item:
        raise HTTPException(status_code=404, detail="Short URL not found")

    url_item.clicks += 1
    db.commit()

    if not cached_url:
        redis_client.set(cache_key, url_item.target_url, ex=CACHE_TTL_SECONDS)
        return url_item.target_url

    return cached_url

def get_url_analytics(db: Session, short_code: str) -> URLItem:
    url_item = db.query(URLItem).filter(URLItem.short_code == short_code).first()
    if not url_item:
        raise HTTPException(status_code=404, detail="Short URL not found")
    return url_item
