"""Aggregate developer-tool listings while keeping each source independently queued."""

from __future__ import annotations

import json
import os
import time
import uuid
from dataclasses import dataclass
from typing import Any
from urllib import error, request


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int):
        super().__init__(f"Infrai request rejected ({status}): {code}")
        self.code = code
        self.detail = detail
        self.status = status


class InfraiClient:
    def __init__(self, key: str, base_url: str = "https://api.infrai.cc"):
        self.key = key
        self.base_url = base_url.rstrip("/")

    def _post(self, path: str, body: dict[str, Any]) -> dict[str, Any]:
        for attempt in range(3):
            req = request.Request(
                self.base_url + path,
                data=json.dumps(body).encode(),
                headers={"Authorization": f"Bearer {self.key}", "Content-Type": "application/json"},
                method="POST",
            )
            try:
                with request.urlopen(req, timeout=30) as response:
                    status = response.status
                    raw = response.read()
            except error.HTTPError as exc:
                status = exc.code
                raw = exc.read()
            except Exception as exc:
                if attempt == 2:
                    raise RuntimeError("transport request failed") from exc
                time.sleep(2**attempt)
                continue
            envelope = json.loads(raw)
            if not envelope.get("ok"):
                api_error = envelope.get("error", {})
                raise InfraiError(api_error.get("code", "REQUEST_REJECTED"), api_error, status)
            if status == 429:
                time.sleep(2**attempt)
                continue
            return envelope.get("data", {})
        raise RuntimeError("request retry limit reached")

    def search(self, query: str, domains: list[str]) -> list[dict[str, Any]]:
        return self._post("/v1/web/search", {"query": query, "max_results": 5, "include_domains": domains, "exclude_domains": []}).get("results", [])

    def scrape(self, url: str) -> dict[str, Any]:
        return self._post("/v1/web/scrape", {"url": url, "format": "markdown"})

    def publish(self, queue: str, payload: dict[str, Any]) -> dict[str, Any]:
        return self._post("/v1/queue/publish", {"queue": queue, "payload": payload})


@dataclass(frozen=True)
class Listing:
    name: str
    url: str
    source: str
    summary: str


def choose_listing(title: str, url: str, source: str, summary: str) -> Listing | None:
    """Keep entries that identify a developer tool, rather than generic articles."""
    text = f"{title} {summary}".lower()
    if not any(word in text for word in ("sdk", "api", "developer", "cli", "observability")):
        return None
    return Listing(title.strip(), url, source, summary.strip())


def aggregate(client: InfraiClient, query: str, domains: list[str], queue: str) -> list[Listing]:
    listings: list[Listing] = []
    for result in client.search(query, domains):
        url = result.get("url", "")
        if not url:
            continue
        source = url.split("/")[2]
        page = client.scrape(url)
        item = choose_listing(page.get("title", result.get("title", "")), url, source, page.get("content", ""))
        if item is not None:
            listings.append(item)
            client.publish(queue, {"event_id": str(uuid.uuid4()), "listing": item.__dict__})
    return listings


def main() -> None:
    key = os.environ["INFRAI_API_KEY"]
    results = aggregate(InfraiClient(key), "developer tools SDK API", ["github.com", "pypi.org"], "devtools-listings")
    print(json.dumps([item.__dict__ for item in results], indent=2))


# The executable flow uses the environment value for its bearer credential.
ENV_KEY_NAME = "INFRAI_API_KEY"


if __name__ == "__main__":
    main()
