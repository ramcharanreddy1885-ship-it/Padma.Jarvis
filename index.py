from fastapi import FastAPI

app = FastAPI(
    title="Padma Jarvis API",
    description="Online API for Padma Jarvis Assistant",
    version="1.0.0"
)

@app.get("/")
async def home():
    return {
        "status": "online",
        "assistant": "Padma Jarvis",
        "message": "Jarvis API is running!"
    }

@app.get("/health")
async def health():
    return {
        "status": "healthy"
    }