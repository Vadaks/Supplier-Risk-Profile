"""
Supplier Risk Profile - simple news UI

Run:
  streamlit run test.py
"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass
from typing import Iterable
from urllib.parse import quote_plus

import feedparser
import requests
import streamlit as st


@dataclass(frozen=True)
class NewsItem:
    title: str
    link: str
    source: str | None
    published: dt.datetime | None


def _parse_datetime(value: str | None) -> dt.datetime | None:
    if not value:
        return None
    # feedparser normalizes many feeds into a structured time tuple
    return None


def fetch_google_news_rss(query: str, *, limit: int = 30, timeout_s: int = 15) -> list[NewsItem]:
    """
    Fetch news results from Google News RSS for a query.

    This avoids API keys and works with a simple RSS feed.
    """
    q = quote_plus(query.strip())
    url = f"https://news.google.com/rss/search?q={q}+when:30d&hl=en-US&gl=US&ceid=US:en"

    headers = {
        "User-Agent": "SupplierRiskProfile/1.0 (+https://localhost)",
        "Accept": "application/rss+xml,application/xml;q=0.9,*/*;q=0.8",
    }
    resp = requests.get(url, headers=headers, timeout=timeout_s)
    resp.raise_for_status()

    feed = feedparser.parse(resp.text)

    items: list[NewsItem] = []
    for entry in feed.entries[: max(1, limit)]:
        title = (entry.get("title") or "").strip()
        link = (entry.get("link") or "").strip()

        source = None
        if isinstance(entry.get("source"), dict):
            source = (entry["source"].get("title") or "").strip() or None
        else:
            # Some entries include "source" as a string or omit it
            source = (entry.get("source") or "").strip() or None

        published_dt: dt.datetime | None = None
        published_parsed = entry.get("published_parsed") or entry.get("updated_parsed")
        if published_parsed:
            published_dt = dt.datetime(*published_parsed[:6], tzinfo=dt.timezone.utc).astimezone()

        if title and link:
            items.append(NewsItem(title=title, link=link, source=source, published=published_dt))

    return items


def render_news(items: Iterable[NewsItem]) -> None:
    rows = list(items)
    if not rows:
        st.info("No results found. Try a different name or add keywords like “earnings”, “debt”, or “bankruptcy”.")
        return

    st.caption(f"Showing {len(rows)} result(s).")

    # Scrollable container via fixed-height wrapper
    st.markdown(
        """
        <style>
          .news-scroll {
            height: 520px;
            overflow-y: auto;
            border: 1px solid rgba(49, 51, 63, 0.2);
            border-radius: 10px;
            padding: 0.75rem 0.9rem;
          }
          .news-item { margin-bottom: 0.9rem; }
          .news-meta { color: rgba(49, 51, 63, 0.7); font-size: 0.85rem; }
          .news-title a { text-decoration: none; }
          .news-title a:hover { text-decoration: underline; }
        </style>
        """,
        unsafe_allow_html=True,
    )

    parts: list[str] = ['<div class="news-scroll">']
    for it in rows:
        meta_bits = []
        if it.source:
            meta_bits.append(it.source)
        if it.published:
            meta_bits.append(it.published.strftime("%Y-%m-%d %H:%M"))
        meta = " • ".join(meta_bits) if meta_bits else ""

        parts.append('<div class="news-item">')
        parts.append(f'<div class="news-title"><a href="{it.link}" target="_blank">{it.title}</a></div>')
        if meta:
            parts.append(f'<div class="news-meta">{meta}</div>')
        parts.append("</div>")
    parts.append("</div>")

    st.markdown("\n".join(parts), unsafe_allow_html=True)


def main() -> None:
    st.set_page_config(page_title="Supplier News Finder", page_icon="📰", layout="centered")
    st.title("Supplier financial news")
    st.write("Enter a supplier name to search for recent financial news mentions and headlines.")

    with st.form("search"):
        supplier = st.text_input("Supplier name", placeholder="e.g., Boeing, Siemens, Tata Steel")
        col1, col2 = st.columns([1, 1])
        with col1:
            limit = st.number_input("Max results", min_value=5, max_value=100, value=30, step=5)
        with col2:
            add_keywords = st.text_input("Optional keywords", placeholder="e.g., earnings OR debt OR downgrade")
        submitted = st.form_submit_button("Search")

    if not submitted:
        return

    supplier = supplier.strip()
    if not supplier:
        st.warning("Please enter a supplier name.")
        return

    query = supplier
    if add_keywords.strip():
        query = f'{supplier} ({add_keywords.strip()})'

    try:
        with st.spinner("Searching the web for relevant news..."):
            items = fetch_google_news_rss(query, limit=int(limit))
    except requests.HTTPError as e:
        st.error(f"Request failed: {e}")
        return
    except requests.RequestException as e:
        st.error(f"Network error: {e}")
        return
    except Exception as e:  # noqa: BLE001
        st.error(f"Unexpected error: {e}")
        return

    render_news(items)


if __name__ == "__main__":
    main()
