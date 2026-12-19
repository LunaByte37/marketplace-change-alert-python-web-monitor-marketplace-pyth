"""Watch one marketplace listing and notify a buyer when its content changes."""

from __future__ import annotations

import hashlib
import json
import os
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int):
        super().__init__(f"Infrai request failed: {code}")
        self.code = code
        self.detail = detail
        self.status = status


@dataclass(frozen=True)
class SellerAsset:
    listing_url: str
    page_hash: str


@dataclass(frozen=True)
class BuyerUpdate:
    recipient: str
    subject: str
    body: str


@dataclass(frozen=True)
class OrderHandoff:
    asset: SellerAsset
    update: BuyerUpdate
    changed: bool


def page_digest(page: str) -> str:
    normalized = " ".join(page.split())
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def decide_handoff(previous: SellerAsset | None, current: SellerAsset, update: BuyerUpdate) -> OrderHandoff:
    return OrderHandoff(asset=current, update=update, changed=previous is None or previous.page_hash != current.page_hash)


class InfraiClient:
    base_url = "https://api.infrai.cc/v1"

    def __init__(self, key: str, transport: Callable[..., Any] | None = None):
        self.key = key
        self.transport = transport or urlopen

    def _post(self, path: str, payload: dict[str, Any], request_id: str) -> dict[str, Any]:
        data = json.dumps(payload).encode("utf-8")
        request = Request(
            f"{self.base_url}{path}",
            data=data,
            method="POST",
            headers={
                "Authorization": f"Bearer {self.key}",
                "Content-Type": "application/json",
                "Idempotency-Key": request_id,
            },
        )
        for attempt in range(4):
            try:
                response = self.transport(request, timeout=20)
                raw = response.read().decode("utf-8")
                envelope = json.loads(raw)
                if not envelope.get("ok"):
                    error = envelope.get("error") or {}
                    raise InfraiError(error.get("code", "REQUEST_REJECTED"), error, response.status)
                if response.status >= 500:
                    raise InfraiError("SERVER_RESPONSE", envelope, response.status)
                return envelope
            except HTTPError as exc:
                raw = exc.read().decode("utf-8")
                envelope = json.loads(raw)
                if not envelope.get("ok"):
                    error = envelope.get("error") or {}
                    if exc.code == 429 and attempt < 3:
                        retry_after = float(exc.headers.get("Retry-After", "0"))
                        time.sleep(retry_after or 2**attempt)
                        continue
                    raise InfraiError(error.get("code", "REQUEST_REJECTED"), error, exc.code) from exc
                raise InfraiError("SERVER_RESPONSE", envelope, exc.code) from exc
            except (URLError, TimeoutError) as exc:
                if attempt == 3:
                    raise RuntimeError("transport failure") from exc
                time.sleep(2**attempt)
        raise RuntimeError("request did not complete")

    def scrape(self, url: str) -> str:
        envelope = self._post("/web/scrape", {"url": url, "format": "text"}, "scrape-" + hashlib.sha256(url.encode()).hexdigest())
        return str(envelope["data"])

    def send_alert(self, update: BuyerUpdate, request_id: str) -> str:
        envelope = self._post(
            "/email/send",
            {"to": update.recipient, "subject": update.subject, "body": update.body},
            request_id,
        )
        return str(envelope["data"]["message_id"])


def run_once(client: InfraiClient, url: str, recipient: str, state_path: Path) -> OrderHandoff:
    page = client.scrape(url)
    current = SellerAsset(url, page_digest(page))
    previous = None
    if state_path.exists():
        previous = SellerAsset(url, json.loads(state_path.read_text())["page_hash"])
    update = BuyerUpdate(recipient, "Marketplace listing changed", f"The listing changed: {url}")
    handoff = decide_handoff(previous, current, update)
    if handoff.changed:
        client.send_alert(update, "alert-" + current.page_hash)
        state_path.write_text(json.dumps({"page_hash": current.page_hash}) + "\n")
    return handoff


def configured_client() -> InfraiClient:
    key = os.environ.get("INFRAI_API_KEY")
    if not key:
        raise RuntimeError("INFRAI_API_KEY is required")
    return InfraiClient(key)
