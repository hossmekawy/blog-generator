"""
Category-specific RSS feed scraper.
Reads from major publications per category — no API key required.
"""
import logging
import xml.etree.ElementTree as ET

import requests

from .base import BaseScraper
from . import cache as trend_cache

logger = logging.getLogger(__name__)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; ContentAgent/1.0; RSS reader +https://example.com)",
    "Accept": "application/rss+xml, application/atom+xml, application/xml, text/xml, */*",
}

# RSS/Atom feeds per category — all are free and publicly accessible
CATEGORY_FEEDS: dict[str, list[str]] = {
    "Technology": [
        "https://techcrunch.com/feed/",
        "https://feeds.wired.com/wired/index",
        "https://feeds.arstechnica.com/arstechnica/index",
        "https://www.theverge.com/rss/index.xml",
        "https://www.zdnet.com/news/rss.xml",
    ],
    "Artificial Intelligence": [
        "https://techcrunch.com/category/artificial-intelligence/feed/",
        "https://feeds.feedburner.com/AIWeekly",
        "https://www.artificialintelligence-news.com/feed/",
        "https://venturebeat.com/category/ai/feed/",
        "https://www.marktechpost.com/feed/",
    ],
    "Vibe Coding": [
        "https://techcrunch.com/category/developer/feed/",
        "https://feeds.feedburner.com/TheDailyWtf",
        "https://dev.to/feed",
        "https://feeds.hashnode.dev/trending",
    ],
    "Cybersecurity": [
        "https://feeds.feedburner.com/TheHackersNews",
        "https://krebsonsecurity.com/feed/",
        "https://www.darkreading.com/rss.xml",
        "https://www.bleepingcomputer.com/feed/",
    ],
    "Cryptocurrency": [
        "https://cointelegraph.com/rss",
        "https://coindesk.com/arc/outboundfeeds/rss/",
        "https://decrypt.co/feed",
        "https://bitcoinmagazine.com/.rss/full/",
    ],
    "Gaming": [
        "https://kotaku.com/feed/rss",
        "https://www.ign.com/articles?format=rss",
        "https://www.pcgamer.com/rss/",
        "https://www.eurogamer.net/?format=rss",
    ],
    "Health": [
        "https://rss.medicalnewstoday.com/",
        "https://feeds.webmd.com/rss/rss.aspx?RSSSource=RSS_PUBLIC",
        "https://www.healthline.com/rss/health-news",
        "https://www.who.int/rss-feeds/news-english.xml",
    ],
    "Finance": [
        "https://finance.yahoo.com/news/rssindex",
        "https://feeds.a.dj.com/rss/RSSMarketsMain.xml",
        "https://feeds.marketwatch.com/marketwatch/topstories/",
        "https://feeds.bloomberg.com/markets/news.rss",
    ],
    "Sports": [
        "https://www.espn.com/espn/rss/news",
        "https://feeds.bbci.co.uk/sport/rss.xml",
        "https://api.foxsports.com/v1/rss?partnerKey=zBaFxRyqKx9QGqkh8d9J0Q",
        "https://rss.nytimes.com/services/xml/rss/nyt/Sports.xml",
    ],
    "Entertainment": [
        "https://variety.com/feed/",
        "https://www.hollywoodreporter.com/feed/",
        "https://deadline.com/feed/",
        "https://ew.com/feed/",
    ],
    "Science": [
        "https://www.sciencedaily.com/rss/all.xml",
        "https://rss.nytimes.com/services/xml/rss/nyt/Science.xml",
        "https://www.newscientist.com/feed/home/",
        "https://www.nasa.gov/rss/dyn/breaking_news.rss",
    ],
    "Travel": [
        "https://www.cntraveler.com/feed/rss",
        "https://feeds.feedburner.com/travelleisure/articles",
        "https://www.lonelyplanet.com/news/feed.rss",
        "https://rss.nytimes.com/services/xml/rss/nyt/Travel.xml",
    ],
    "Food": [
        "https://www.seriouseats.com/atom.xml",
        "https://www.bonappetit.com/feed/rss",
        "https://feeds.feedburner.com/Epicurious",
        "https://www.foodnetwork.com/fn-dish/feed.rss",
    ],
    "Business": [
        "https://fortune.com/feed/",
        "https://feeds.a.dj.com/rss/WSJcomUSBusiness.xml",
        "https://rss.nytimes.com/services/xml/rss/nyt/Business.xml",
    ],
    "Marketing": [
        "https://feeds.feedburner.com/MarketingLand",
        "https://feeds.feedburner.com/searchengineland",
        "https://www.searchenginejournal.com/feed/",
        "https://neilpatel.com/blog/feed/",
    ],
    "Entrepreneurship": [
        "https://www.entrepreneur.com/feed/articles/latest.rss",
        "https://feeds.feedburner.com/entrepreneur/latest",
        "https://techcrunch.com/category/startups/feed/",
        "https://venturebeat.com/feed/",
    ],
    "Education": [
        "https://feeds.edweek.org/edweek/news",
        "https://rss.nytimes.com/services/xml/rss/nyt/Education.xml",
        "https://www.insidehighered.com/rss.xml",
    ],
    "Lifestyle": [
        "https://www.huffpost.com/section/lifestyle/feed",
        "https://www.mindbodygreen.com/rss.xml",
        "https://feeds.feedburner.com/TheAtlantic",
    ],
    "Productivity": [
        "https://lifehacker.com/rss",
        "https://feeds.feedburner.com/asidesfrombeing",
        "https://zenhabits.net/feed/",
        "https://www.fastcompany.com/technology/rss",
    ],
    "Politics": [
        "https://rss.politico.com/politics-news.xml",
        "https://feeds.bbci.co.uk/news/politics/rss.xml",
        "https://rss.nytimes.com/services/xml/rss/nyt/Politics.xml",
    ],
}


class RSSFeedsScraper(BaseScraper):
    name = "rss_feeds"
    label = "RSS Feeds"
    supported_categories = list(CATEGORY_FEEDS.keys())


    def get_trends(self, category: str, limit: int = 10) -> list[str]:
        cached = trend_cache.get(self.name, category)
        if cached:
            return cached[:limit]

        feeds = CATEGORY_FEEDS.get(category, [])
        topics: list[str] = []
        seen: set[str] = set()

        for feed_url in feeds:
            if len(topics) >= limit:
                break
            for title in self._parse_feed(feed_url):
                key = title.lower().strip()
                if key not in seen and len(title) > 10:
                    seen.add(key)
                    topics.append(title)

        if topics:
            trend_cache.set(self.name, category, topics)
        return topics[:limit]

    def _parse_feed(self, url: str) -> list[str]:
        try:
            resp = requests.get(url, headers=HEADERS, timeout=12)
            resp.raise_for_status()
            root = ET.fromstring(resp.content)

            # Standard RSS 2.0: ./channel/item/title
            titles = [
                item.find("title").text.strip()
                for item in root.findall("./channel/item")
                if item.find("title") is not None and item.find("title").text
            ]
            if titles:
                return titles[:6]

            # Atom: entry/title (with namespace)
            ns = {"atom": "http://www.w3.org/2005/Atom"}
            titles = [
                entry.find("atom:title", ns).text.strip()
                for entry in root.findall("atom:entry", ns)
                if entry.find("atom:title", ns) is not None
                and entry.find("atom:title", ns).text
            ]
            return titles[:6]

        except Exception as exc:
            logger.debug(f"[rss_feeds] {url} failed: {exc}")
            return []
