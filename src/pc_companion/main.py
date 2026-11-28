import uvicorn

from src.pc_companion.config import get_config

if __name__ == "__main__":
    uvicorn.run(
        "src.pc_companion.server:app",
        host="0.0.0.0",
        port=int(get_config().get("port", 8000)),
        reload=False
    )
