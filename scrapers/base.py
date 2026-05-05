from abc import ABC, abstractmethod


class BaseScraper(ABC):
    name: str = "base"
    label: str = "Base Scraper"
    supported_categories: list = []

    @abstractmethod
    def get_trends(self, category: str, limit: int = 10) -> list[str]:
        """
        Return up to *limit* trending topic strings for the given category.
        Should never raise — return [] on failure.
        """
