"""
Blog generation pipeline.

Steps:
  1. Pick a category (rotates through account's selected categories)
  2. Collect trends for that category
  3. Pick a fresh topic not used recently
  4. Acquire a rotating API key
  5. Build language-aware prompt
  6. Call AI provider
  7. Parse JSON response
  8. Fetch image
  9. Persist BlogPost
"""
import json
import logging
import random
import re
from datetime import datetime, timedelta

from extensions import db
from models import Account, BlogPost, Log
from providers import get_provider
from providers.key_manager import get_next_key, mark_key_used, mark_key_failed
from scrapers import get_all_trends
from services.image_service import ImageService

logger = logging.getLogger(__name__)


# ── Language prompt fragments ──────────────────────────────────────────────────

_LANG_INSTRUCTIONS = {
    "en": (
        "Write the entire blog post in English."
    ),
    "ar": (
        "Write the entire blog post in Arabic (اللغة العربية). "
        "Use proper Modern Standard Arabic (الفصحى). "
        "Wrap the content HTML in <div dir=\"rtl\"> ... </div>. "
        "The 'slug' field must still be a URL-safe ASCII string (romanize the title)."
    ),
    "en_ar": (
        "Write a BILINGUAL blog post — full English first, then a complete Arabic translation.\n"
        "Structure the 'content' field exactly like this:\n"
        "<div class=\"post-en\">\n"
        "  [complete English HTML: h2/h3/p/ul/strong]\n"
        "</div>\n"
        "<hr class=\"lang-divider\">\n"
        "<div class=\"post-ar\" dir=\"rtl\">\n"
        "  [complete Arabic translation HTML]\n"
        "</div>\n"
        "Title and summary should be in English. Slug must be ASCII."
    ),
    "fr": "Write the entire blog post in French (Français).",
    "es": "Write the entire blog post in Spanish (Español).",
    "de": "Write the entire blog post in German (Deutsch).",
    "tr": "Write the entire blog post in Turkish (Türkçe).",
    "id": "Write the entire blog post in Indonesian (Bahasa Indonesia).",
}


def _build_prompt(topic: str, category: str, author_name: str, author_role: str,
                  language: str = "en") -> str:
    lang_note = _LANG_INSTRUCTIONS.get(language, _LANG_INSTRUCTIONS["en"])

    return f"""You are an expert SEO content writer. Generate a complete, high-quality blog post.

TRENDING TOPIC: "{topic}"
CATEGORY: {category}
AUTHOR: {author_name} ({author_role})
LANGUAGE INSTRUCTION: {lang_note}

Return ONLY a valid JSON object — no markdown fences, no extra text — with these exact keys:

{{
  "title": "SEO-optimized headline that includes the main keyword naturally",
  "slug": "url-friendly-ascii-slug-from-title",
  "category": "{category}",
  "read_time": "X min read",
  "summary": "2-3 sentence meta description, SEO-ready, same language as post",
  "content": "<h2>Section</h2><p>Body HTML here...</p>"
}}

Content requirements:
- Word count: 800–1500 words
- Keyword in title, first paragraph, and at least 2 headings
- Semantic HTML only: <h2>, <h3>, <p>, <ul>, <li>, <strong>, <em> — NO inline styles
- Add [INTERNAL_LINK: related_topic] placeholders for internal links
- Structure: intro → 3-5 H2 sections → conclusion
- For bilingual posts: both language sections must be equally complete

The "content" value must be a single valid JSON string (escape all inner quotes and newlines).
Calculate "read_time" as ~1 min per 200 words."""


def _parse_response(raw: str) -> dict:
    cleaned = re.sub(r"^```(?:json)?\s*", "", raw.strip(), flags=re.MULTILINE)
    cleaned = re.sub(r"```\s*$", "", cleaned, flags=re.MULTILINE).strip()
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        pass
    match = re.search(r"\{.*\}", cleaned, re.DOTALL)
    if match:
        try:
            return json.loads(match.group())
        except json.JSONDecodeError:
            pass
    raise ValueError(f"Could not parse JSON from AI response. First 500 chars: {raw[:500]}")


def _pick_category(account: Account) -> str:
    """Round-robin across the account's selected categories."""
    cats = account.category_list
    if len(cats) == 1:
        return cats[0]
    # Count recent posts per category and pick the least-used one
    from sqlalchemy import func
    counts = {c: 0 for c in cats}
    rows = (
        db.session.query(BlogPost.category, func.count(BlogPost.id))
        .filter(
            BlogPost.account_id == account.id,
            BlogPost.created_at >= datetime.utcnow() - timedelta(days=7),
        )
        .group_by(BlogPost.category)
        .all()
    )
    for cat, cnt in rows:
        if cat in counts:
            counts[cat] = cnt
    return min(counts, key=counts.get)


def _pick_topic(account_id: int, category: str, trends: list[dict]) -> str | None:
    recent = {
        p.trend_topic.lower()
        for p in BlogPost.query.filter(
            BlogPost.account_id == account_id,
            BlogPost.created_at >= datetime.utcnow() - timedelta(days=7),
        ).all()
        if p.trend_topic
    }
    for item in trends:
        if item["topic"].lower() not in recent:
            return item["topic"]
    return trends[0]["topic"] if trends else None


def _add_log(account_id, post_id, action, status, message):
    db.session.add(Log(
        account_id=account_id,
        post_id=post_id,
        action=action,
        status=status,
        message=str(message)[:2000],
    ))
    db.session.commit()


# ── Main generator ─────────────────────────────────────────────────────────────

class BlogGenerator:
    def generate_for_account(self, account: Account, topic_override: str | None = None) -> BlogPost | None:
        aid = account.id

        # 1. Pick category
        category = _pick_category(account)

        # 2. Collect trends (skip if topic provided)
        if topic_override:
            topic = topic_override
        else:
            trends = get_all_trends(category, limit_per_source=10)
            if not trends:
                _add_log(aid, None, "generate", "error", f"No trends for '{category}'")
                return None
            topic = _pick_topic(aid, category, trends)
            if not topic:
                _add_log(aid, None, "generate", "error", "No fresh topic available")
                return None

        _add_log(aid, None, "generate", "info", f"Topic: {topic} | Category: {category} | Lang: {account.language}")

        # 3. Get API key
        key_obj = get_next_key(account.ai_provider)
        if not key_obj:
            _add_log(aid, None, "generate", "error", f"No usable API key for '{account.ai_provider}'")
            return None

        # 4. Build prompt
        prompt = _build_prompt(
            topic, category,
            account.author_name or "Staff Writer",
            account.author_role or "Editor",
            account.language or "en",
        )

        # 5. Call AI
        try:
            provider = get_provider(account.ai_provider)
            raw = provider.generate(prompt, account.ai_model, key_obj.key_value)
            mark_key_used(key_obj.id)
        except Exception as exc:
            mark_key_failed(key_obj.id)
            _add_log(aid, None, "generate", "error", f"AI call failed: {exc}")
            return None

        # 6. Parse
        try:
            data = _parse_response(raw)
        except ValueError as exc:
            _add_log(aid, None, "generate", "error", str(exc))
            return None

        # 7. Image
        image_b64 = ""
        try:
            image_b64 = ImageService().fetch_image(topic)
        except Exception as exc:
            _add_log(aid, None, "generate", "warning", f"Image fetch failed: {exc}")

        # 8. Persist
        post = BlogPost(
            account_id=aid,
            title=data.get("title", topic),
            slug=data.get("slug", ""),
            category=data.get("category", category),
            read_time=data.get("read_time", "5 min read"),
            summary=data.get("summary", ""),
            content=data.get("content", ""),
            author_name=account.author_name or "Staff Writer",
            author_role=account.author_role or "Editor",
            image_base64=image_b64,
            language=account.language or "en",
            status="draft",
            trend_topic=topic,
        )
        db.session.add(post)
        db.session.commit()

        _add_log(aid, post.id, "generate", "success", f"Generated: '{post.title}'")
        return post


def generate_and_publish(account_id: int):
    account = Account.query.get(account_id)
    if not account or not account.active:
        return
    from services.publisher import Publisher
    post = BlogGenerator().generate_for_account(account)
    if post:
        Publisher().publish(post, account)
