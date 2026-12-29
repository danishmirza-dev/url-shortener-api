import os

os.environ["DATABASE_URL"] = "sqlite://"

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from config.database import Base, get_db
from config.redis_client import redis_client
from main import app

engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db

class FakeRedis:
    def __init__(self):
        self.store = {}

    def get(self, key):
        return self.store.get(key)

    def set(self, key, value, ex=None):
        self.store[key] = value

    def incr(self, key):
        current = self.store.get(key, 0)
        self.store[key] = current + 1
        return self.store[key]

    def expire(self, key, seconds):
        return True

@pytest.fixture(autouse=True)
def setup_and_teardown():
    Base.metadata.create_all(bind=engine)
    fake = FakeRedis()
    redis_client.get = fake.get
    redis_client.set = fake.set
    redis_client.incr = fake.incr
    redis_client.expire = fake.expire
    yield
    Base.metadata.drop_all(bind=engine)

client = TestClient(app)

def test_health_check():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"message": "URL Shortener API is running"}

def test_shorten_redirect_and_analytics():
    create_res = client.post("/shorten", json={"target_url": "https://example.com"})
    assert create_res.status_code == 201
    code = create_res.json()["short_code"]

    redirect_res = client.get(f"/{code}", follow_redirects=False)
    assert redirect_res.status_code == 307
    assert redirect_res.headers["location"] == "https://example.com/"

    analytics_res = client.get(f"/analytics/{code}")
    assert analytics_res.status_code == 200
    assert analytics_res.json()["clicks"] == 1

def test_invalid_url_returns_422():
    response = client.post("/shorten", json={"target_url": "not-a-valid-url"})
    assert response.status_code == 422

def test_rate_limit_blocks_after_10_requests():
    for _ in range(10):
        res = client.post("/shorten", json={"target_url": "https://example.com"})
        assert res.status_code == 201

    blocked_res = client.post("/shorten", json={"target_url": "https://example.com"})
    assert blocked_res.status_code == 429
