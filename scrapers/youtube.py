import logging
import requests
from .base import BaseScraper
from . import cache as trend_cache

logger = logging.getLogger(__name__)

CATEGORY_SEARCH = {
    "Technology": "tech news 2025",
    "Health": "health wellness tips",
    "Finance": "finance investing 2025",
    "Sports": "sports highlights",
    "Entertainment": "entertainment trending",
    "Science": "science discovery",
    "Travel": "travel destinations",
    "Food": "food recipes trending",
    "Business": "business entrepreneurship",
    "Education": "education learning",
}


class YouTubeScraper(BaseScraper):
    name = "youtube"
    label = "YouTube Trending"
    supported_categories = list(CATEGORY_SEARCH.keys())

    def get_trends(self, category: str, limit: int = 10) -> list[str]:
        cached = trend_cache.get(self.name, category)
        if cached:
            return cached[:limit]

        try:
            query = CATEGORY_SEARCH.get(category, category)
            # YouTube Data API v3 — public endpoint, no key required for trending
            # We use the RSS feed as a keyless fallback
            topics = self._fetch_rss(query, limit)
            if topics:
                trend_cache.set(self.name, category, topics)
            return topics
        except Exception as exc:
            logger.warning(f"YouTubeScraper failed for {category}: {exc}")
            return []

    def _fetch_rss(self, query: str, limit: int) -> list[str]:
        import xml.etree.ElementTree as ET

        url = "https://www.youtube.com/feeds/videos.xml"
        params = {"search_query": query}
        headers = {"User-Agent": "ContentAgent/1.0"}
        resp = requests.get(url, params=params, headers=headers, timeout=10)
        resp.raise_for_status()
        root = ET.fromstring(resp.content)
        ns = {"atom": "http://www.w3.org/2005/Atom"}
        titles = [
            entry.find("atom:title", ns).text
            for entry in root.findall("atom:entry", ns)
            if entry.find("atom:title", ns) is not None
        ]
        return titles[:limit]
