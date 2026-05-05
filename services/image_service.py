"""
Fetches a royalty-free image for a given topic.
Priority: Unsplash → Pexels → Pixabay → generated placeholder.
All images are resized to 1280×720 and returned as a base64 data URI.
"""
import base64
import io
import logging
import requests

logger = logging.getLogger(__name__)

TARGET_W = 1280
TARGET_H = 720


class ImageService:
    def fetch_image(self, query: str) -> str:
        """Return a base64-encoded data URI for the best matching image."""
        for fetcher in (self._unsplash, self._pexels, self._pixabay):
            try:
                image_bytes = fetcher(query)
                if image_bytes:
                    return self._process(image_bytes)
            except Exception as exc:
                logger.debug(f"{fetcher.__name__} failed: {exc}")

        # Final fallback — generated placeholder
        return self._placeholder(query)

    # ------------------------------------------------------------------
    # Source fetchers
    # ------------------------------------------------------------------

    def _unsplash(self, query: str) -> bytes | None:
        from config import Config

        if not Config.UNSPLASH_ACCESS_KEY:
            return None
        resp = requests.get(
            "https://api.unsplash.com/search/photos",
            params={"query": query, "per_page": 1, "orientation": "landscape"},
            headers={"Authorization": f"Client-ID {Config.UNSPLASH_ACCESS_KEY}"},
            timeout=10,
        )
        resp.raise_for_status()
        results = resp.json().get("results", [])
        if not results:
            return None
        img_url = results[0]["urls"].get("regular") or results[0]["urls"]["raw"]
        return requests.get(img_url, timeout=15).content

    def _pexels(self, query: str) -> bytes | None:
        from config import Config

        if not Config.PEXELS_API_KEY:
            return None
        resp = requests.get(
            "https://api.pexels.com/v1/search",
            params={"query": query, "per_page": 1, "orientation": "landscape"},
            headers={"Authorization": Config.PEXELS_API_KEY},
            timeout=10,
        )
        resp.raise_for_status()
        photos = resp.json().get("photos", [])
        if not photos:
            return None
        img_url = photos[0]["src"]["large2x"] or photos[0]["src"]["original"]
        return requests.get(img_url, timeout=15).content

    def _pixabay(self, query: str) -> bytes | None:
        from config import Config

        if not Config.PIXABAY_API_KEY:
            return None
        resp = requests.get(
            "https://pixabay.com/api/",
            params={
                "key": Config.PIXABAY_API_KEY,
                "q": query,
                "image_type": "photo",
                "orientation": "horizontal",
                "per_page": 3,
            },
            timeout=10,
        )
        resp.raise_for_status()
        hits = resp.json().get("hits", [])
        if not hits:
            return None
        img_url = hits[0].get("largeImageURL", "")
        if not img_url:
            return None
        return requests.get(img_url, timeout=15).content

    # ------------------------------------------------------------------
    # Image processing
    # ------------------------------------------------------------------

    def _process(self, image_bytes: bytes) -> str:
        from PIL import Image

        img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
        img = img.resize((TARGET_W, TARGET_H), Image.LANCZOS)
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=85, optimize=True)
        b64 = base64.b64encode(buf.getvalue()).decode()
        return f"data:image/jpeg;base64,{b64}"

    def _placeholder(self, text: str) -> str:
        from PIL import Image, ImageDraw

        # Dark gradient placeholder
        img = Image.new("RGB", (TARGET_W, TARGET_H))
        draw = ImageDraw.Draw(img)

        # Background gradient simulation
        for y in range(TARGET_H):
            r = int(30 + (y / TARGET_H) * 20)
            g = int(35 + (y / TARGET_H) * 15)
            b = int(80 + (y / TARGET_H) * 40)
            draw.line([(0, y), (TARGET_W, y)], fill=(r, g, b))

        # Centered label
        label = text[:60]
        font_size = 48
        text_x = TARGET_W // 2
        text_y = TARGET_H // 2

        try:
            from PIL import ImageFont
            font = ImageFont.truetype("arial.ttf", font_size)
        except Exception:
            font = None

        # Draw shadow then text
        draw.text((text_x + 2, text_y + 2), label, fill=(0, 0, 0), font=font, anchor="mm")
        draw.text((text_x, text_y), label, fill=(255, 255, 255), font=font, anchor="mm")

        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=85)
        b64 = base64.b64encode(buf.getvalue()).decode()
        return f"data:image/jpeg;base64,{b64}"
