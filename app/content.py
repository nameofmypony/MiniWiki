import json
import re
import unicodedata

import nh3
from markdown_it import MarkdownIt
from pydantic import BaseModel, ConfigDict, Field, field_validator

markdown = MarkdownIt("commonmark", {"html": False}).enable("table")
cleaner = nh3.Cleaner(
    tags=set(
        "h1 h2 h3 h4 h5 h6 p br hr em strong blockquote ol ul li pre code a "
        "table thead tbody tr th td".split()
    ),
    attributes={"a": {"href", "title"}},
    url_schemes={"https", "http", "mailto"},
)


def render(text: str) -> str:
    return cleaner.clean(markdown.render(text))


def canonical(path: str) -> str:
    path = unicodedata.normalize("NFC", path.strip()).lower()
    if not path.startswith("/") or len(path) > 200:
        raise ValueError("Начните путь с /, максимум 200 символов")
    for part in path[1:].split("/"):
        if not re.fullmatch(r"[a-zа-яё0-9_-]{1,60}", part):
            raise ValueError("Используйте буквы, цифры, дефис или подчёркивание")
        if re.fullmatch(r"con|prn|aux|nul|com[0-9]|lpt[0-9]", part):
            raise ValueError("Зарезервированное имя файла")
    return path


class Draft(BaseModel):
    model_config = ConfigDict(extra="forbid")
    markdown: str = Field(max_length=100_000)


class PageInput(Draft):
    title: str = Field(min_length=1, max_length=150)
    path: str = Field(examples=["/docs/nlp"])
    tags: list[str] = Field(default_factory=list, max_length=20)

    @field_validator("tags")
    @classmethod
    def valid_tags(cls, values: list[str]) -> list[str]:
        tags = {tag.strip().casefold() for tag in values}
        if any(not re.fullmatch(r"[\w-]{1,32}", t) for t in tags):
            raise ValueError("Тег: 1–32 буквы, цифры, дефис или подчёркивание")
        return sorted(tags)

    @field_validator("path")
    @classmethod
    def valid_path(cls, value: str) -> str:
        return canonical(value)

    @field_validator("title")
    @classmethod
    def valid_title(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Введите заголовок")
        return value.strip()


class Summary(BaseModel):
    id: int
    title: str
    path: str
    updated: str
    tags: list[str]

    @field_validator("tags", mode="before")
    @classmethod
    def parse_tags(cls, tags):
        return sorted(json.loads(tags)) if isinstance(tags, str) else tags


class Page(Summary):
    markdown: str
    html: str
