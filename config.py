import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key-change-in-production")
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL", "sqlite:///content_agent.db")
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    SCHEDULER_API_ENABLED = True

    IMAGE_WIDTH = 1280
    IMAGE_HEIGHT = 720

    TREND_CACHE_TTL = 1800
    MAX_KEY_FAIL_COUNT = 3
    PUBLISH_RETRY_COUNT = 3
    PUBLISH_RETRY_DELAY = 2

    UNSPLASH_ACCESS_KEY = os.environ.get("UNSPLASH_ACCESS_KEY", "")
    PEXELS_API_KEY      = os.environ.get("PEXELS_API_KEY", "")
    PIXABAY_API_KEY     = os.environ.get("PIXABAY_API_KEY", "")

    NEWS_API_KEY  = os.environ.get("NEWS_API_KEY", "")
    GNEWS_API_KEY = os.environ.get("GNEWS_API_KEY", "")

    REDDIT_CLIENT_ID     = os.environ.get("REDDIT_CLIENT_ID", "")
    REDDIT_CLIENT_SECRET = os.environ.get("REDDIT_CLIENT_SECRET", "")
    REDDIT_USER_AGENT    = os.environ.get("REDDIT_USER_AGENT", "ContentAgent/1.0")

    AI_PROVIDERS = {
        "gemini": {
            "label": "Google Gemini",
            "models": [
                "gemini-2.5-flash-lite",   # 15 RPM / 1,000 RPD
                "gemini-2.5-flash",        # 10 RPM / 250 RPD
                "gemini-2.5-pro",          #  5 RPM / 100 RPD
                "gemini-3.1-flash-lite",   # 15 RPM / 1,000 RPD
                "gemini-2.0-flash",
                "gemini-1.5-flash",
                "gemini-1.5-pro",
            ],
        },
        "openai": {
            "label": "OpenAI ChatGPT",
            "models": ["gpt-4o", "gpt-4o-mini", "gpt-3.5-turbo"],
        },
        "claude": {
            "label": "Anthropic Claude",
            "models": ["claude-haiku-4-5", "claude-sonnet-4-6", "claude-opus-4-7"],
        },
    }

    CONTENT_CATEGORIES = [
        # Tech & Digital
        "Technology",
        "Artificial Intelligence",
        "Vibe Coding",
        "Cybersecurity",
        "Cryptocurrency",
        "Gaming",
        # Business & Finance
        "Business",
        "Finance",
        "Marketing",
        "Entrepreneurship",
        # Life & Society
        "Health",
        "Science",
        "Education",
        "Sports",
        "Entertainment",
        "Travel",
        "Food",
        "Lifestyle",
        "Productivity",
        "Politics",
    ]

    # Language options for blog generation
    LANGUAGES = {
        "en":    {"label": "English",              "flag": "🇺🇸"},
        "ar":    {"label": "Arabic (العربية)",      "flag": "🇸🇦"},
        "en_ar": {"label": "Bilingual (EN + AR)",   "flag": "🌐"},
        "fr":    {"label": "French (Français)",     "flag": "🇫🇷"},
        "es":    {"label": "Spanish (Español)",     "flag": "🇪🇸"},
        "de":    {"label": "German (Deutsch)",      "flag": "🇩🇪"},
        "tr":    {"label": "Turkish (Türkçe)",      "flag": "🇹🇷"},
        "id":    {"label": "Indonesian (Bahasa)",   "flag": "🇮🇩"},
    }

    # Schedule type definitions (used in UI + scheduler)
    SCHEDULE_TYPES = [
        {"value": "disabled",    "label": "Disabled"},
        # ── Interval ──────────────────────────────────────────
        {"value": "every_15m",   "label": "Every 15 minutes",  "group": "Interval"},
        {"value": "every_30m",   "label": "Every 30 minutes",  "group": "Interval"},
        {"value": "every_1h",    "label": "Every 1 hour",      "group": "Interval"},
        {"value": "every_2h",    "label": "Every 2 hours",     "group": "Interval"},
        {"value": "every_3h",    "label": "Every 3 hours",     "group": "Interval"},
        {"value": "every_4h",    "label": "Every 4 hours",     "group": "Interval"},
        {"value": "every_6h",    "label": "Every 6 hours",     "group": "Interval"},
        {"value": "every_8h",    "label": "Every 8 hours",     "group": "Interval"},
        {"value": "every_12h",   "label": "Every 12 hours",    "group": "Interval"},
        {"value": "interval",    "label": "Custom interval…",  "group": "Interval"},
        # ── Daily ─────────────────────────────────────────────
        {"value": "daily",       "label": "Daily (pick times)", "group": "Daily"},
        {"value": "weekdays",    "label": "Weekdays only",      "group": "Daily"},
        {"value": "weekends",    "label": "Weekends only",      "group": "Daily"},
        # ── Weekly ────────────────────────────────────────────
        {"value": "weekly",      "label": "Pick days of week",  "group": "Weekly"},
        # ── Monthly ───────────────────────────────────────────
        {"value": "monthly",     "label": "Monthly (pick day)", "group": "Monthly"},
        # ── Custom ────────────────────────────────────────────
        {"value": "custom",      "label": "Custom cron expression", "group": "Custom"},
    ]
