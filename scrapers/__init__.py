from .google_trends import GoogleTrendsScraper
from .google_search import GoogleSearchScraper
from .reddit import RedditScraper
from .rss_feeds import RSSFeedsScraper
from .youtube import YouTubeScraper

SCRAPER_REGISTRY = {
    "google_trends": GoogleTrendsScraper,
    "google_search": GoogleSearchScraper,
    "reddit":        RedditScraper,
    "rss_feeds":     RSSFeedsScraper,
    "youtube":       YouTubeScraper,
}


def get_all_trends(category: str, limit_per_source: int = 10) -> list[dict]:
    """
    Aggregate trends from all scrapers for a given category.
    Each item: {"source": "<label>", "topic": "<title>"}
    Deduplicates across sources.
    """
    seen: set[str] = set()
    results: list[dict] = []

    for scraper_cls in SCRAPER_REGISTRY.values():
        scraper = scraper_cls()
        if category not in scraper.supported_categories:
            continue
        for topic in scraper.get_trends(category, limit=limit_per_source):
            key = topic.lower().strip()
            if key not in seen:
                seen.add(key)
                results.append({"source": scraper.label, "topic": topic})

    return results
