import base64
import json
import os
from pathlib import Path
from time import time

import httpx

_client: httpx.AsyncClient | None = None
_data_dir: Path | None = None
_base_url: str = "https://sekai-world.github.io/sekai-master-db-diff"


def set_data_dir(path: Path) -> None:
    global _data_dir
    _data_dir = path


def get_data_dir() -> Path:
    if _data_dir is None:
        raise RuntimeError("data_dir 未初始化，请先调用 set_data_dir()")
    return _data_dir


def set_base_url(url: str) -> None:
    global _base_url
    _base_url = url.rstrip("/")


def get_base_url() -> str:
    return _base_url


def set_proxy(proxy: str) -> None:
    global _client
    _client = httpx.AsyncClient(proxy=proxy if proxy else None)


async def get_client() -> httpx.AsyncClient:
    global _client
    if _client is None:
        _client = httpx.AsyncClient()
    return _client


async def close_client() -> None:
    global _client
    if _client:
        await _client.aclose()
        _client = None


async def fetch_img(url: str) -> bytes:
    client = await get_client()
    resp = await client.get(url)
    return resp.content


async def fetch_img_base64(url: str) -> str:
    client = await get_client()
    resp = await client.get(url)
    b64_str = base64.b64encode(resp.content).decode()
    return "base64://" + b64_str


async def fetch_json(url: str) -> dict:
    client = await get_client()
    resp = await client.get(url)
    return resp.json()


async def save_json(url: str, filename: str) -> dict:
    data_dir = get_data_dir()
    filepath = data_dir / filename
    filepath.parent.mkdir(parents=True, exist_ok=True)
    resp = await fetch_json(url)
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(resp, f, ensure_ascii=False, indent=4)
    return resp


async def load_json(filename: str) -> list | dict:
    data_dir = get_data_dir()
    filepath = data_dir / filename
    if not filepath.exists():
        return []
    filepath.parent.mkdir(parents=True, exist_ok=True)
    with open(filepath, "r", encoding="utf-8") as f:
        return json.load(f)


def current_time_millis() -> int:
    return int(time() * 1000)
