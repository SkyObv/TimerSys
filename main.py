from master.run import app

if __name__ == "__main__":
    import uvicorn

    import settings

    uvicorn.run("main:app", host=settings.MASTER_HOST, port=settings.MASTER_PORT, reload=True)