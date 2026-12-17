from fastapi import FastAPI

app = FastAPI(title="MiniWiki", version="1.0", description="База знаний в Markdown")


@app.get("/health", tags=["Сервис"], summary="Проверить состояние сервиса")
def health() -> dict[str, str]:
    return {"status": "ok"}
