# URL Shortener & Click Analytics API

Backend REST API for URL shortening and click analytics built with FastAPI, PostgreSQL, and Redis, featuring Base62 short link generation, cache-aside redirects, per-IP rate limiting. Includes Swagger API documentation, automated testing with Pytest, Docker Compose setup, and production deployment on Render.

## Features

* Base62 collision-checked short code generation (`POST /shorten`)
* Redis cache-aside caching with 1-hour TTL for low-latency `307` redirects (`GET /{short_code}`)
* Redis fixed-window per-IP rate limiting (10 requests/minute, returning `HTTP 429`)
* Persistent click analytics and UTC creation timestamps (`GET /analytics/{short_code}`)
* PostgreSQL database with SQLAlchemy ORM
* Pydantic URL and request payload validation (`HTTP 422` on malformed URLs)
* Interactive OpenAPI / Swagger UI documentation (`/docs`)
* Isolated automated test suite with `pytest`, in-memory SQLite, and `FakeRedis`
* Multi-container orchestration with Docker and Docker Compose
* Deployed PostgreSQL database on Neon and Redis store on Render
* Production deployment with Uvicorn on Render

## Tech Stack

* Python
* FastAPI
* PostgreSQL
* Neon
* Redis
* SQLAlchemy ORM
* Pydantic
* Psycopg (v3)
* OpenAPI / Swagger UI
* Uvicorn
* Docker & Docker Compose
* Pytest & HTTPX
* Render

## Project Structure

```text
url_shortener_api/
  - config/
    - database.py
    - redis_client.py
  - models/
    - url_model.py
  - routes/
    - url_routes.py
  - schemas/
    - url_schema.py
  - services/
    - url_service.py
  - tests/
    - test_shortener.py
  - .dockerignore
  - .env.example
  - .gitignore
  - Dockerfile
  - README.md
  - docker-compose.yml
  - main.py
  - requirements.txt
```


## Redis Cache-Aside Caching

The API uses a cache-aside pattern to minimize PostgreSQL read load during redirects:

* Newly shortened URLs are immediately cached in Redis (`url:{short_code}`) with a `3600s` (1-hour) TTL.
* Incoming `GET /{short_code}` requests check Redis first; on a cache hit, the target URL is resolved directly from memory without querying PostgreSQL.
* On a cache miss, the service falls back to PostgreSQL, repopulates the Redis cache.
* Every valid `GET /{short_code}` redirects (both cache hits and cache misses) increments the persistent PostgreSQL click counter before issuing an `HTTP 307`      redirect.

## Rate Limiting

The `POST /shorten` endpoint is protected by a Redis fixed-window rate limiter:

* Requests are tracked per client IP (`rate_limit:{client_ip}`) using atomic Redis `INCR` and `EXPIRE` operations,
* Clients are limited to **10 requests per 60-second window**.
* Requests exceeding the threshold receive an `HTTP 429 Too Many Requests` response until the window resets.

## API Documentation

Swagger documentation is available at:

```text
/docs
```
You can use Swagger UI to create short URLs, test redirects, and inspect click analytics directly in the browser.

## Database

The application uses PostgreSQL with SQLAlchmey ORM to persist short URL mappings, click counters, and UTC creation timestamps, paired with Redis for in-memory caching and rate limiting.

The production PostgreSQL database is hosted on Neon, and the Redis instance is hosted on Render.

## Deployment

The application is deployed on Render using Uvicorn and containerized locally using Docker and Docker Compose, orchestrating three isolated services (`web`, `db`, and `redis`) with healthchecks and persistent storage.

Production start command:

```bash
uvicorn main:app --host 0.0.0.0 --port $PORT
```

## Running Locally

### Option 1: Using Docker Compose

1. Clone the repository and create your environment file:
   ```bash
   git clone https://github.com/danishmirza-dev/url-shortener-api.git
   cd url-shortener-api
   cp .env.example .env
   ```
2. Start all services with Docker Compose:
   ```bash
   docker compose up --build -d
   ```
3. To stop and remove containers:
   ```bash
   docker compose down
   ```

### Option 2: Manual Local Setup

1. Clone the repository and create a virtual environment:
   ```bash
   git clone https://github.com/danishmirza-dev/url-shortener-api.git
   cd url-shortener-api
   python3 -m venv venv
   ```

2. Activate the virtual environment:

- Windows:
  ```bash
  venv\Scripts\activate
  ```

- Linux / WSL:
  ```bash
  source venv/bin/activate
  ```

3. Install the dependencies:
   ```bash
   pip install -r requirements.txt
   ```

4. Set the required environment variables:

- Linux / WSL:
  ```bash
  export DATABASE_URL="your_postgresql_database_url"
  export REDIS_URL="redis://localhost:6379/0"
  ```

- Windows (PowerShell):
  ```bash
  $env:DATABASE_URL="your_postgresql_database_url"
  $env:REDIS_URL="redis://localhost:6379/0"
  ```

5. Run the application:
   ```bash
   uvicorn main:app --reload
   ```

The API will then be available locally at `http://localhost:8000/`

Swagger Documentation: `http://localhost:8000/docs`

## Running Tests

```bash
python -m pytest -v
```

## Live API

* Open the deployed API: https://url-shortener-api-ac1u.onrender.com/
* Swagger documentation: https://url-shortener-api-ac1u.onrender.com/docs

> **Note:** Hosted on Render's free tier; the first request after inactivity may take ~20-30 seconds to wake up.

## Author

Danish Beg























