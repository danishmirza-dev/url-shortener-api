from fastapi import FastAPI
from config.database import Base, engine
from routes.url_routes import router as url_router

Base.metadata.create_all(bind=engine)

app = FastAPI(title="URL Shortener & Click Analytics API")

app.include_router(url_router)

@app.get("/")
def health_check():
    return {"message": "URL Shortener API is running"}
