"""
core/serper_client.py
─────────────────────
Thin, stateless HTTP client for the Serper.dev Google Search API.

Responsibilities
----------------
* Send POST requests to the Serper endpoint.
* Retry on transient errors with exponential-style back-off.
* Handle HTTP 429 (rate-limited) with a longer pause.
* Pick the best product-page URL from the returned result list.
* Return a typed ``SearchResult``; never raise to callers.
"""

from __future__ import annotations

import time
from typing import Any

import requests

import config.settings as cfg
from core.models import SearchResult
from utils.logger import get_logger

log = get_logger()

# Best Buy URL patterns that signal a genuine product listing
_PRODUCT_URL_PATTERNS = ("/product/",)
_ACCEPTABLE_URL_PATTERNS = ("/site/", "/product/")


class SerperClient:
    """Wraps the Serper.dev /search endpoint."""

    def __init__(self, api_key: str | None = None) -> None:
        self._api_key = api_key or cfg.SERPER_API_KEY
        self._session = requests.Session()
        self._session.headers.update({
            "X-API-KEY": self._api_key,
            "Content-Type": "application/json",
        })

    # ── Public API ────────────────────────────────────────────────────────────

    def search(self, query: str) -> SearchResult:
        """
        Execute a search query and return the best matching Best Buy result.

        Parameters
        ----------
        query:
            A ready-to-send query string, e.g. ``"site:bestbuy.com Vantrue N4"``.

        Returns
        -------
        SearchResult
            Populated on success; all fields are empty strings on failure.
        """
        raw = self._fetch_with_retry(query)
        if raw is None:
            return SearchResult(query=query)
        return self._extract_best_result(raw, query)

    def close(self) -> None:
        """Release the underlying connection pool."""
        self._session.close()

    # Context-manager support ─────────────────────────────────────────────────

    def __enter__(self) -> "SerperClient":
        return self

    def __exit__(self, *_: Any) -> None:
        self.close()

    # ── Private helpers ───────────────────────────────────────────────────────

    def _fetch_with_retry(self, query: str) -> dict | None:
        """
        POST to Serper with retry logic.

        Returns
        -------
        dict | None
            Parsed JSON on success, or ``None`` after all retries are exhausted.
        """
        payload = {
            "q":   query,
            "num": cfg.SERPER_NUM_RESULTS,
            "gl":  cfg.SERPER_COUNTRY,
            "hl":  cfg.SERPER_LANGUAGE,
        }

        for attempt, backoff in enumerate(cfg.RETRY_BACKOFF, start=1):
            try:
                resp = self._session.post(
                    cfg.SERPER_ENDPOINT,
                    json=payload,
                    timeout=cfg.REQUEST_TIMEOUT,
                )

                if resp.status_code == 200:
                    return resp.json()

                if resp.status_code == 429:
                    log.warning(
                        "Rate-limited by Serper (attempt %d/%d). "
                        "Waiting %ds…",
                        attempt, cfg.MAX_RETRIES, cfg.RATE_LIMIT_WAIT,
                    )
                    time.sleep(cfg.RATE_LIMIT_WAIT)
                    continue

                log.warning(
                    "HTTP %d on attempt %d/%d for query '%s': %s",
                    resp.status_code, attempt, cfg.MAX_RETRIES,
                    query[:60], resp.text[:120],
                )

            except requests.exceptions.Timeout:
                log.warning("Timeout on attempt %d/%d for '%s'", attempt, cfg.MAX_RETRIES, query[:60])
            except requests.exceptions.RequestException as exc:
                log.warning("Request error on attempt %d/%d: %s", attempt, cfg.MAX_RETRIES, exc)

            if attempt < cfg.MAX_RETRIES:
                log.debug("Retrying in %ds…", backoff)
                time.sleep(backoff)

        log.error("All %d attempts failed for query: %s", cfg.MAX_RETRIES, query[:60])
        return None

    @staticmethod
    def _extract_best_result(data: dict, query: str) -> SearchResult:
        """
        Pick the highest-quality Best Buy product URL from an API response.

        Priority
        --------
        1. First result whose URL contains ``/product/``
        2. First result whose URL contains ``/site/``  (fallback)
        3. Empty SearchResult if nothing matches
        """
        organic: list[dict] = data.get("organic", [])

        # Prefer /product/ links (actual PDP pages)
        for pattern in _PRODUCT_URL_PATTERNS:
            for item in organic:
                link = item.get("link", "")
                if pattern in link:
                    return SearchResult(
                        bb_url=link,
                        bb_title=item.get("title", ""),
                        bb_snippet=item.get("snippet", "")[:300],
                        query=query,
                    )

        # Fallback: any bestbuy.com /site/ page
        for item in organic:
            link = item.get("link", "")
            if any(p in link for p in _ACCEPTABLE_URL_PATTERNS):
                return SearchResult(
                    bb_url=link,
                    bb_title=item.get("title", ""),
                    bb_snippet=item.get("snippet", "")[:300],
                    query=query,
                )

        return SearchResult(query=query)
