"""
Google Trends scraper — zero API keys required.

Two sources tried in order:
  1. Realtime Trending Searches JSON endpoint (category-aware)
  2. Daily Trending Searches RSS feed (fallback, US-wide)

Both are undocumented but public Google endpoints.
"""
import json
import logging
import re
import xml.etree.ElementTree as ET

import requests
from bs4 import BeautifulSoup

from .base import BaseScraper
from . import cache as trend_cache

logger = logging.getLogger(__name__)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}

# Google Trends category codes for the realtime endpoint
CATEGORY_CODES = {
    "Technology":          "t",
    "Artificial Intelligence": "t",
    "Vibe Coding":         "t",
    "Cybersecurity":       "t",
    "Cryptocurrency":      "b",
    "Gaming":              "e",
    "Health":              "h",
    "Science":             "s",
    "Sports":              "m",
    "Business":            "b",
    "Finance":             "b",
    "Marketing":           "b",
    "Entrepreneurship":    "b",
    "Entertainment":       "e",
    "Lifestyle":           "e",
    "Productivity":        "t",
    "Politics":            "all",
}

# Keyword lists used to filter generic trending results to a specific category
CATEGORY_KEYWORDS = {
    "Technology":            ["tech", "software", "app", "digital", "robot",
                              "data", "cloud", "silicon", "gadget", "device", "code", "hardware"],
    "Artificial Intelligence": ["ai", "artificial intelligence", "machine learning", "llm",
                              "chatgpt", "gemini", "claude", "openai", "deepmind", "neural",
                              "gpt", "model", "prompt", "automation", "deep learning"],
    "Vibe Coding":           ["vibe coding", "vibecoding", "cursor", "copilot", "windsurf",
                              "bolt.new", "lovable", "replit", "no-code", "low-code",
                              "ai coding", "code generation", "devin", "claude code"],
    "Cybersecurity":         ["hack", "breach", "vulnerability", "malware", "ransomware",
                              "cyber", "security", "phishing", "data leak", "exploit", "firewall"],
    "Cryptocurrency":        ["bitcoin", "ethereum", "crypto", "btc", "eth", "defi",
                              "nft", "blockchain", "altcoin", "solana", "binance", "coinbase"],
    "Gaming":                ["game", "gaming", "playstation", "xbox", "nintendo", "steam",
                              "esports", "fps", "rpg", "mmo", "twitch", "fortnite"],
    "Health":                ["health", "medical", "disease", "vaccine", "hospital", "cancer",
                              "drug", "wellness", "fitness", "fda", "mental", "diet"],
    "Finance":               ["stock", "market", "bank", "economy", "invest", "trade",
                              "inflation", "dollar", "fed", "rate", "fund", "wall street"],
    "Sports":                ["nba", "nfl", "mlb", "nhl", "soccer", "football", "basketball",
                              "tennis", "golf", "olympic", "league", "match", "cup"],
    "Entertainment":         ["movie", "film", "music", "celebrity", "award", "netflix",
                              "streaming", "actor", "singer", "album", "series"],
    "Science":               ["nasa", "space", "climate", "research", "discovery",
                              "planet", "environment", "physics", "biology", "chemistry"],
    "Travel":                ["travel", "flight", "hotel", "tourism", "visa",
                              "vacation", "airport", "destination", "cruise"],
    "Food":                  ["food", "recipe", "restaurant", "diet", "nutrition",
                              "chef", "meal", "cooking", "ingredient"],
    "Business":              ["company", "ceo", "merger", "startup", "ipo",
                              "profit", "revenue", "acquisition", "earnings"],
    "Marketing":             ["marketing", "seo", "social media", "brand", "campaign",
                              "influencer", "ads", "content marketing", "viral", "growth"],
    "Entrepreneurship":      ["startup", "founder", "entrepreneur", "venture", "funding",
                              "pitch", "unicorn", "y combinator", "seed round"],
    "Education":             ["school", "college", "university", "student", "degree",
                              "learning", "exam", "tuition", "campus"],
    "Lifestyle":             ["lifestyle", "fashion", "wellness", "self-care", "mindset",
                              "minimalism", "habit", "routine", "home", "design"],
    "Productivity":          ["productivity", "time management", "focus", "workflow",
                              "task", "notion", "obsidian", "pomodoro", "deep work"],
    "Politics":              ["election", "president", "government", "congress", "senate",
                              "policy", "law", "vote", "democrat", "republican", "parliament"],
}


class GoogleTrendsScraper(BaseScraper):
    name = "google_trends"
    label = "Google Trends"
    supported_categories = list(CATEGORY_KEYWORDS.keys())

    _REALTIME_URL = "https://trends.google.com/trends/api/realtimetrends"
    _RSS_URL      = "https://trends.google.com/trending/rss"
    _DAILY_URL    = "https://trends.google.com/trends/api/dailytrends"

    def get_trends(self, category: str, limit: int = 10) -> list[str]:
        cached = trend_cache.get(self.name, category)
        if cached:
            return cached[:limit]

        topics = (
            self._fetch_realtime(category, limit * 3)
            or self._fetch_daily(limit * 3)
            or self._fetch_rss(limit * 3)
        )

        # Filter to category when we got a broad result set
        if topics and category in CATEGORY_KEYWORDS:
            filtered = self._filter_by_category(topics, category)
            if filtered:
                topics = filtered

        result = list(dict.fromkeys(topics))[:limit]
        if result:
            trend_cache.set(self.name, category, result)
        return result

    # ------------------------------------------------------------------
    # Fetchers
    # ------------------------------------------------------------------

    def _fetch_realtime(self, category: str, limit: int) -> list[str]:
        """Category-aware realtime trending stories endpoint."""
        try:
            cat_code = CATEGORY_CODES.get(category, "all")
            params = {
                "hl": "en-US",
                "tz": -480,
                "geo": "US",
                "cat": cat_code,
                "fi": 0,
                "fs": 0,
                "ri": min(limit, 300),
                "rs": min(limit, 20),
                "sort": 0,
            }
            resp = requests.get(self._REALTIME_URL, params=params, headers=HEADERS, timeout=15)
            resp.raise_for_status()

            # Strip Google's anti-JSON-hijacking prefix: )]}'\n
            text = re.sub(r"^\)\]\}'\s*\n?", "", resp.text)
            data = json.loads(text)

            topics: list[str] = []
            for story in data.get("storySummaries", {}).get("trendingStories", []):
                title = story.get("title", "").strip()
                if title and title not in topics:
                    topics.append(title)
                for entity in story.get("entityNames", []):
                    if entity and entity not in topics:
                        topics.append(entity)

            return topics
        except Exception as exc:
            logger.debug(f"[google_trends] realtime endpoint failed: {exc}")
            return []

    def _fetch_daily(self, limit: int) -> list[str]:
        """Daily trending searches JSON endpoint."""
        try:
            params = {"hl": "en-US", "tz": -480, "geo": "US", "ns": 15}
            resp = requests.get(self._DAILY_URL, params=params, headers=HEADERS, timeout=15)
            resp.raise_for_status()

            text = re.sub(r"^\)\]\}'\s*\n?", "", resp.text)
            data = json.loads(text)

            topics: list[str] = []
            for day in data.get("default", {}).get("trendingSearchesDays", []):
                for search in day.get("trendingSearches", []):
                    q = search.get("title", {}).get("query", "").strip()
                    if q and q not in topics:
                        topics.append(q)
                    for article in search.get("articles", []):
                        t = article.get("title", "").strip()
                        if t and t not in topics:
                            topics.append(t)
                    if len(topics) >= limit:
                        break
                if len(topics) >= limit:
                    break

            return topics
        except Exception as exc:
            logger.debug(f"[google_trends] daily endpoint failed: {exc}")
            return []

    def _fetch_rss(self, limit: int) -> list[str]:
        """Public RSS feed — least specific but most reliable fallback."""
        try:
            resp = requests.get(self._RSS_URL, params={"geo": "US"}, headers=HEADERS, timeout=15)
            resp.raise_for_status()

            root = ET.fromstring(resp.content)
            topics = [
                item.find("title").text.strip()
                for item in root.findall("./channel/item")
                if item.find("title") is not None and item.find("title").text
            ]
            return topics[:limit]
        except Exception as exc:
            logger.debug(f"[google_trends] RSS failed: {exc}")
            return []

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _filter_by_category(self, topics: list[str], category: str) -> list[str]:
        keywords = CATEGORY_KEYWORDS.get(category, [])
        return [t for t in topics if any(kw in t.lower() for kw in keywords)]
