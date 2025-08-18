import uvicorn
from api.infra import settings


if __name__ == '__main__':
    uvicorn.run(
        app='api.server:app',
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
    )
