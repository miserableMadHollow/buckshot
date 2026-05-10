# ASGI сервер - для асинхронности
import uvicorn
from app import create_asgi_app

app = create_asgi_app()

if __name__ == '__main__':
    uvicorn.run(
        "asgi:app",
        host="0.0.0.0",
        port=5000,
        reload=True,
        workers=4,  # каждый воркер - это процесс
        log_level="info"
    )