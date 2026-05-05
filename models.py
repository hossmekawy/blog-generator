from datetime import datetime
import json
from extensions import db


class Account(db.Model):
    __tablename__ = "accounts"

    id              = db.Column(db.Integer, primary_key=True)
    name            = db.Column(db.String(200), nullable=False)
    api_endpoint    = db.Column(db.String(500))
    api_token       = db.Column(db.String(500))
    author_name     = db.Column(db.String(200))
    author_role     = db.Column(db.String(200))
    category        = db.Column(db.String(100), default="Technology")   # legacy / first category
    categories_json = db.Column(db.Text, default='["Technology"]')       # JSON array
    language        = db.Column(db.String(20),  default="en")
    ai_provider     = db.Column(db.String(50),  default="gemini")
    ai_model        = db.Column(db.String(100), default="gemini-2.5-flash-lite")
    active          = db.Column(db.Boolean, default=True)
    created_at      = db.Column(db.DateTime, default=datetime.utcnow)

    posts = db.relationship("BlogPost",     backref="account", lazy="dynamic", cascade="all, delete-orphan")
    logs  = db.relationship("Log",          backref="account", lazy="dynamic", cascade="all, delete-orphan")
    slots = db.relationship("ScheduleSlot", backref="account", lazy="dynamic",
                            cascade="all, delete-orphan", order_by="ScheduleSlot.id")

    # ── category helpers ─────────────────────────────────────────────────────
    @property
    def category_list(self) -> list[str]:
        try:
            cats = json.loads(self.categories_json or "[]")
            return cats if cats else [self.category or "Technology"]
        except Exception:
            return [self.category or "Technology"]

    @category_list.setter
    def category_list(self, value: list[str]):
        self.categories_json = json.dumps(value)
        self.category = value[0] if value else "Technology"

    def to_dict(self):
        return {
            "id":           self.id,
            "name":         self.name,
            "api_endpoint": self.api_endpoint,
            "author_name":  self.author_name,
            "author_role":  self.author_role,
            "categories":   self.category_list,
            "language":     self.language,
            "ai_provider":  self.ai_provider,
            "ai_model":     self.ai_model,
            "active":       self.active,
        }


class ScheduleSlot(db.Model):
    """
    One row = one independent scheduled generation task inside an account.

    category   — blank → rotates through account.category_list automatically
    language   — blank → inherits account.language
    topic_hint — optional keyword / phrase passed to the AI prompt as a focus guide
    """
    __tablename__ = "schedule_slots"

    id              = db.Column(db.Integer, primary_key=True)
    account_id      = db.Column(db.Integer, db.ForeignKey("accounts.id"), nullable=False)
    label           = db.Column(db.String(200), default="")   # e.g. "Morning AI Roundup"
    category        = db.Column(db.String(100), default="")   # "" = auto-rotate
    language        = db.Column(db.String(20),  default="")   # "" = inherit from account
    topic_hint      = db.Column(db.String(300), default="")   # e.g. "focus on ChatGPT news"
    schedule_config = db.Column(db.Text, default="{}")
    active          = db.Column(db.Boolean, default=True)
    created_at      = db.Column(db.DateTime, default=datetime.utcnow)

    @property
    def schedule_dict(self) -> dict:
        try:
            return json.loads(self.schedule_config or "{}")
        except Exception:
            return {}

    @schedule_dict.setter
    def schedule_dict(self, value: dict):
        self.schedule_config = json.dumps(value)

    @property
    def effective_category(self) -> str:
        return self.category or "Auto-rotate"

    @property
    def effective_language(self) -> str:
        if self.language:
            return self.language
        return self.account.language if self.account else "en"

    def schedule_summary(self) -> str:
        s = self.schedule_dict
        t = s.get("type", "disabled")
        if t == "disabled":
            return "Disabled"
        if t in ("every_15m","every_30m","every_1h","every_2h","every_3h",
                 "every_4h","every_6h","every_8h","every_12h"):
            return t.replace("_", " ")
        if t == "interval":
            return f"every {s.get('value',1)} {s.get('unit','hours')}"
        if t == "daily":
            times = s.get("times", ["08:00"])
            return "daily @ " + ", ".join(times)
        if t == "weekdays":
            return f"weekdays @ {s.get('time','08:00')}"
        if t == "weekends":
            return f"weekends @ {s.get('time','09:00')}"
        if t == "weekly":
            days = ", ".join(s.get("days", ["sun"]))
            return f"{days} @ {s.get('time','08:00')}"
        if t == "monthly":
            return f"day {s.get('day',1)} @ {s.get('time','08:00')}"
        if t == "custom":
            return s.get("cron", "custom cron")
        return t


class ApiKey(db.Model):
    __tablename__ = "api_keys"

    id         = db.Column(db.Integer, primary_key=True)
    provider   = db.Column(db.String(50),  nullable=False)
    key_value  = db.Column(db.String(500), nullable=False)
    label      = db.Column(db.String(200), default="")
    is_active  = db.Column(db.Boolean, default=True)
    last_used  = db.Column(db.DateTime)
    fail_count = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def masked_key(self):
        k = self.key_value
        if len(k) <= 8:
            return "****"
        return k[:4] + "****" + k[-4:]

    def to_dict(self):
        return {
            "id":         self.id,
            "provider":   self.provider,
            "label":      self.label,
            "masked_key": self.masked_key(),
            "is_active":  self.is_active,
            "fail_count": self.fail_count,
            "last_used":  self.last_used.isoformat() if self.last_used else None,
        }


class BlogPost(db.Model):
    __tablename__ = "blog_posts"

    id            = db.Column(db.Integer, primary_key=True)
    account_id    = db.Column(db.Integer, db.ForeignKey("accounts.id"), nullable=False)
    slot_id       = db.Column(db.Integer, db.ForeignKey("schedule_slots.id"), nullable=True)
    title         = db.Column(db.String(500))
    slug          = db.Column(db.String(500))
    category      = db.Column(db.String(100))
    read_time     = db.Column(db.String(50))
    summary       = db.Column(db.Text)
    content       = db.Column(db.Text)
    author_name   = db.Column(db.String(200))
    author_role   = db.Column(db.String(200))
    image_base64  = db.Column(db.Text)
    language      = db.Column(db.String(20), default="en")
    status        = db.Column(db.String(50), default="draft")
    trend_topic   = db.Column(db.String(500))
    error_message = db.Column(db.Text)
    created_at    = db.Column(db.DateTime, default=datetime.utcnow)
    published_at  = db.Column(db.DateTime)

    logs = db.relationship("Log", backref="post", lazy="dynamic", foreign_keys="Log.post_id")

    def to_publish_payload(self):
        return {
            "title":                 self.title,
            "slug":                  self.slug,
            "category":              self.category,
            "read_time":             self.read_time,
            "summary":               self.summary,
            "content":               self.content,
            "author_name":           self.author_name,
            "author_role":           self.author_role,
            "language":              self.language,
            "featured_image_base64": self.image_base64 or "",
        }


class Log(db.Model):
    __tablename__ = "logs"

    id         = db.Column(db.Integer, primary_key=True)
    account_id = db.Column(db.Integer, db.ForeignKey("accounts.id"))
    post_id    = db.Column(db.Integer, db.ForeignKey("blog_posts.id"), nullable=True)
    slot_id    = db.Column(db.Integer, nullable=True)
    action     = db.Column(db.String(100))
    status     = db.Column(db.String(50))
    message    = db.Column(db.Text)
    timestamp  = db.Column(db.DateTime, default=datetime.utcnow)


class Setting(db.Model):
    __tablename__ = "settings"

    id    = db.Column(db.Integer, primary_key=True)
    key   = db.Column(db.String(100), unique=True, nullable=False)
    value = db.Column(db.Text)

    @classmethod
    def get(cls, key, default=None):
        row = cls.query.filter_by(key=key).first()
        return row.value if row else default

    @classmethod
    def set(cls, key, value):
        row = cls.query.filter_by(key=key).first()
        if row:
            row.value = str(value)
        else:
            db.session.add(cls(key=key, value=str(value)))
        db.session.commit()
