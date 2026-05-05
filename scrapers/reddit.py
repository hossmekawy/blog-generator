import logging
from .base import BaseScraper
from . import cache as trend_cache

logger = logging.getLogger(__name__)

CATEGORY_SUBREDDITS = {
    "Technology": ["technology", "tech", "gadgets"],
    "Health": ["health", "fitness", "medicine"],
    "Finance": ["personalfinance", "investing", "economics"],
    "Sports": ["sports", "nfl", "nba"],
    "Entertainment": ["movies", "television", "music"],
    "Science": ["science", "askscience", "space"],
    "Travel": ["travel", "solotravel", "backpacking"],
    "Food": ["food", "cooking", "recipes"],
    "Business": ["business", "entrepreneur", "startups"],
    "Education": ["education", "learnprogramming", "college"],
}


class RedditScraper(BaseScraper):
    name = "reddit"
    label = "Reddit Hot Posts"
    supported_categories = list(CATEGORY_SUBREDDITS.keys())

    def get_trends(self, category: str, limit: int = 10) -> list[str]:
        cached = trend_cache.get(self.name, category)
        if cached:
            return cached[:limit]

        subreddits = CATEGORY_SUBREDDITS.get(category, ["popular"])
        topics = []

        for sub in subreddits:
            if len(topics) >= limit:
                break
            topics.extend(self._fetch_subreddit(sub, limit))

        topics = list(dict.fromkeys(topics))[:limit]
        if topics:
            trend_cache.set(self.name, category, topics)
        return topics

    def _fetch_subreddit(self, subreddit: str, limit: int) -> list[str]:
        try:
            from config import Config
            if Config.REDDIT_CLIENT_ID and Config.REDDIT_CLIENT_SECRET:
                return self._fetch_via_praw(subreddit, limit)
            return self._fetch_via_api(subreddit, limit)
        except Exception as exc:
            logger.warning(f"Reddit scraper failed for r/{subreddit}: {exc}")
            return []

    def _fetch_via_praw(self, subreddit: str, limit: int) -> list[str]:
        import praw
        from config import Config

        reddit = praw.Reddit(
            client_id=Config.REDDIT_CLIENT_ID,
            client_secret=Config.REDDIT_CLIENT_SECRET,
            user_agent=Config.REDDIT_USER_AGENT,
        )
        posts = reddit.subreddit(subreddit).hot(limit=limit)
        return [post.title for post in posts if not post.stickied]

    def _fetch_via_api(self, subreddit: str, limit: int) -> list[str]:
        import requests

        headers = {"User-Agent": "ContentAgent/1.0"}
        url = f"https://www.reddit.com/r/{subreddit}/hot.json?limit={limit}"
        resp = requests.get(url, headers=headers, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        children = data.get("data", {}).get("children", [])
        return [c["data"]["title"] for c in children if not c["data"].get("stickied")]
