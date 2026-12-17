from io import BytesIO
from zipfile import ZIP_DEFLATED, ZipFile

from fastapi import APIRouter, HTTPException, Response

from .auth import Admin, auth_errors
from .content import canonical
from .db import DB

router = APIRouter(tags=["Экспорт"], responses=auth_errors)


@router.get(
    "/api/export",
    summary="Скачать все страницы в ZIP (admin)",
    response_class=Response,
    responses={
        200: {
            "description": "ZIP с исходными Markdown-файлами в UTF-8",
            "content": {
                "application/zip": {"schema": {"type": "string", "format": "binary"}}
            },
        },
        409: {"description": "Небезопасный путь в базе"},
    },
)
def export(db: DB, admin: Admin) -> Response:
    """Например, /docs/nlp сохраняется как docs/nlp.md, включая закрытые страницы."""
    buffer = BytesIO()
    with ZipFile(buffer, "w", compression=ZIP_DEFLATED) as archive:
        for path, text in db.execute("SELECT path, markdown FROM pages ORDER BY path"):
            try:
                safe_path = canonical(path)
            except ValueError as exc:
                raise HTTPException(409, "Недопустимый путь в базе") from exc
            if safe_path != path:
                raise HTTPException(409, "Путь требует нормализации")
            archive.writestr(safe_path[1:] + ".md", text.encode("utf-8"))
    return Response(
        buffer.getvalue(),
        media_type="application/zip",
        headers={"Content-Disposition": 'attachment; filename="miniwiki.zip"'},
    )
