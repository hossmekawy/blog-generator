"""
Google Search scraper (DuckDuckGo HTML as fallback).

Searches for trending topics per category by scraping search result titles.
No API key required.
"""
import logging

import requests
from bs4 import BeautifulSoup

from .base import BaseScraper
from . import cache as trend_cache

logger = logging.getLogger(__name__)

# Realistic browser headers to avoid soft-blocks
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "Accept-Encoding": "gzip, deflate",
    "DNT": "1",
    "Connection": "keep-alive",
    "Upgrade-Insecure-Requests": "1",
}

CATEGORY_QUERIES = {
    "Technology":            "trending technology software gadgets news today 2025",
    "Artificial Intelligence": "trending artificial intelligence AI news tools models 2025",
    "Vibe Coding":           "vibe coding AI coding tools cursor copilot news 2025",
    "Cybersecurity":         "trending cybersecurity hacking data breach news 2025",
    "Cryptocurrency":        "trending cryptocurrency bitcoin ethereum crypto news today 2025",
    "Gaming":                "trending video games gaming news releases 2025",
    "Health":                "trending health medical wellness news today 2025",
    "Finance":               "trending finance stock market economy news today 2025",
    "Sports":                "trending sports news results highlights today 2025",
    "Entertainment":         "trending entertainment celebrity movies music news today 2025",
    "Science":               "trending science discovery research space news 2025",
    "Travel":                "trending travel destinations tips news 2025",
    "Food":                  "trending food recipes restaurants culinary 2025",
    "Business":              "trending business startups entrepreneurship news today 2025",
    "Marketing":             "trending digital marketing SEO social media strategy 2025",
    "Entrepreneurship":      "trending startup founder venture capital funding news 2025",
    "Education":             "trending education elearning college university news 2025",
    "Lifestyle":             "trending lifestyle wellness fashion self-improvement 2025",
    "Productivity":          "trending productivity tools workflow tips time management 2025",
    "Politics":              "trending politics news government election policy 2025",
}


class GoogleSearchScraper(BaseScraper):
    name = "google_search"
    label = "Google Search"
    supported_categories = list(CATEGORY_QUERIES.keys())


    def get_trends(self, category: str, limit: int = 10) -> list[str]:
        cached = trend_cache.get(self.name, category)
        if cached:
            return cached[:limit]

        query = CATEGORY_QUERIES.get(category, f"trending {category.lower()} topics 2025")

        topics = (
            self._scrape_google(query, limit)
            or self._scrape_duckduckgo(query, limit)
        )

        if topics:
            trend_cache.set(self.name, category, topics)
        return topics[:limit]

    # ------------------------------------------------------------------
    # Google Search
    # ------------------------------------------------------------------

    def _scrape_google(self, query: str, limit: int) -> list[str]:
        try:
            resp = requests.get(
                "https://www.google.com/search",
                params={"q": query, "num": 20, "hl": "en", "gl": "us"},
                headers=HEADERS,
                timeout=15,
            )
            if resp.status_code != 200:
                logger.debug(f"[google_search] Google returned HTTP {resp.status_code}")
                return []

            soup = BeautifulSoup(resp.content, "lxml")
            topics: list[str] = []

            # Extract h3 headlines from organic search results
            for h3 in soup.find_all("h3"):
                text = h3.get_text(strip=True)
                if self._is_valid_topic(text) and text not in topics:
                    topics.append(text)
                if len(topics) >= limit:
                    break

            return topics
        except Exception as exc:
            logger.debug(f"[google_search] Google scrape failed: {exc}")
            return []

    # ------------------------------------------------------------------
    # DuckDuckGo HTML fallback (more scraping-friendly)
    # ------------------------------------------------------------------

    def _scrape_duckduckgo(self, query: str, limit: int) -> list[str]:
        try:
            resp = requests.post(
                "https://html.duckduckgo.com/html/",
                data={"q": query, "kl": "us-en"},
                headers={
                    **HEADERS,
                    "Content-Type": "application/x-www-form-urlencoded",
                    "Origin": "https://html.duckduckgo.com",
                    "Referer": "https://html.duckduckgo.com/",
                },
                timeout=15,
            )
            soup = BeautifulSoup(resp.content, "lxml")
            topics: list[str] = []

            # DuckDuckGo HTML results use <a class="result__a">
            for a in soup.find_all("a", class_="result__a"):
                text = a.get_text(strip=True)
                if self._is_valid_topic(text) and text not in topics:
                    topics.append(text)
                if len(topics) >= limit:
                    break

            # Fallback: any <h2> or <h3> on the page
            if not topics:
                for tag in soup.find_all(["h2", "h3"]):
                    text = tag.get_text(strip=True)
                    if self._is_valid_topic(text) and text not in topics:
                        topics.append(text)
                    if len(topics) >= limit:
                        break

            return topics
        except Exception as exc:
            logger.debug(f"[google_search] DuckDuckGo fallback failed: {exc}")
            return []

    # ------------------------------------------------------------------

    @staticmethod
    def _is_valid_topic(text: str) -> bool:
        """Reject obviously bad strings: too short, navigation links, etc."""
        if not text or len(text) < 15:
            return False
        skip = {"google search", "sign in", "images", "maps", "more", "settings",
                 "privacy", "terms", "next", "previous", "web results"}
        return text.lower() not in skip
