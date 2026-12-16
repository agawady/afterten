"""Atomic question extraction from HTML, articles, lists, comments, transcripts, and RSS (EN + AR)."""

from __future__ import annotations

import re
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup
import trafilatura

from ..filters import ARABIC_CHAR_RE, normalize_whitespace

# Leading list numbers, bullets, and markdown/UI clutter
LEADING_NOISE_RE = re.compile(r"^\s*(?:[\d]{1,4}[\.\)\-\:]|[•●▪◦\-\*–—>]|Q\d*[\.\:]|س\d*[\.\:\-])\s*")
NAV_NOISE_RE = re.compile(
    r"\b(?:cookie|privacy policy|subscribe|sign up|log in|newsletter|terms of service|copyright|click here|read more|table of contents|advertisement|share this|leave a comment|related posts|shop now|add to cart)\b",
    re.I,
)
AR_NAV_NOISE_RE = re.compile(
    r"(?:سياسة الخصوصية|اشترك|تسجيل الدخول|اقرأ أيضاً|مقالات ذات صلة|جميع الحقوق محفوظة|اترك تعليقاً|شارك المقال)"
)

EN_QUESTION_STARTERS = (
    "what", "who", "when", "where", "why", "how", "which", "would", "could", "should",
    "have you", "do you", "did you", "are you", "is there", "was there", "if you",
    "can you", "has anyone", "have anyone", "be honest", "tell me", "what's", "who's",
    "where's", "when's", "why's", "how's",
)

AR_QUESTION_STARTERS = (
    "ما ", "ماذا", "من ", "متى", "أين", "لماذا", "كيف", "هل ", "أي ", "لو ", "إذا ",
    "بصراحة", "كم ", "وش ", "شنو ", "إيه ", "مين ",
)

SNOWBALL_KEYWORDS = (
    "question", "icebreaker", "conversation", "prompt", "would-you-rather", "deep",
    "party", "game", "debate", "unpopular", "confession", "couples", "friends",
    "dinner", "story", "talk", "get-to-know", "أسئلة", "نقاش", "صراحة", "تعارف",
)


def extract_root_domain(url: str) -> str:
    """Extract clean root domain (eTLD+1 approximation for common TLDs)."""
    host = (urlparse(url).netloc or "").lower().split(":")[0]
    if host.startswith("www."):
        host = host[4:]
    parts = [p for p in host.split(".") if p]
    if len(parts) <= 2:
        return host
    # Handle common two-part public suffixes (.co.uk, .com.au, .org.uk, .com.sa, .com.eg, .co.za)
    if parts[-2] in ("co", "com", "org", "net", "gov", "edu", "ac") and len(parts[-1]) == 2:
        return ".".join(parts[-3:])
    return ".".join(parts[-2:])


def detect_language(text: str) -> str:
    ar_chars = len(ARABIC_CHAR_RE.findall(text))
    if ar_chars >= 6 and ar_chars / max(1, len(text)) > 0.25:
        return "ar"
    return "en"


def clean_candidate_text(raw: str) -> str:
    txt = normalize_whitespace(raw)
    txt = LEADING_NOISE_RE.sub("", txt)
    txt = txt.strip(" \"'«»“”‘’()[]")
    txt = normalize_whitespace(txt)
    return txt


def is_valid_question_candidate(text: str) -> tuple[bool, str]:
    """Validate whether an extracted sentence is a clean EN or AR conversational question."""
    if not text or len(text) < 18 or len(text) > 320:
        return False, "en"
    if NAV_NOISE_RE.search(text) or AR_NAV_NOISE_RE.search(text):
        return False, "en"
    if "http://" in text or "https://" in text or "@" in text:
        return False, "en"

    lang = detect_language(text)
    if lang == "ar":
        if not (text.endswith("؟") or text.endswith("?")):
            return False, "ar"
        words = text.split()
        if len(words) < 4 or len(words) > 45:
            return False, "ar"
        return True, "ar"
    else:
        if not text.endswith("?"):
            return False, "en"
        words = text.split()
        if len(words) < 5 or len(words) > 48:
            return False, "en"
        low = text.lower()
        # Must either start with a natural question starter or contain "you"/"your"/"someone"/"room"/"friend"
        if not (
            low.startswith(EN_QUESTION_STARTERS)
            or any(tok in low for tok in (" you ", " your ", " someone ", " this room", " friend", " ever "))
        ):
            return False, "en"
        return True, "en"


def extract_questions_from_text_block(text: str) -> list[tuple[str, str]]:
    """Split a text block into individual clean question candidates (text, language)."""
    found: list[tuple[str, str]] = []
    seen: set[str] = set()
    # Split on newlines first, then split multi-sentence lines preserving ? and ؟
    for line in re.split(r"[\r\n]+", text or ""):
        line = normalize_whitespace(line)
        if not line or ("?" not in line and "؟" not in line):
            continue
        # Extract individual question sentences ending in ? or ؟
        parts = re.findall(r"[^.!?\n؟]{15,320}[?؟]", line)
        for p in parts:
            cleaned = clean_candidate_text(p)
            ok, lang = is_valid_question_candidate(cleaned)
            if ok:
                key = cleaned.lower()
                if key not in seen:
                    seen.add(key)
                    found.append((cleaned, lang))
    return found


def extract_from_html(html: str, page_url: str, max_candidates: int = 120) -> tuple[list[dict], list[str]]:
    """Extract clean atomic questions AND snowball outbound links from an HTML page."""
    soup = BeautifulSoup(html, "lxml")

    # Remove boilerplate tags
    for tag in soup(["script", "style", "nav", "footer", "header", "aside", "noscript", "form"]):
        tag.decompose()

    candidates: list[dict] = []
    seen_lower: set[str] = set()

    def _add(txt: str, lang: str, snippet: str = "") -> None:
        if len(candidates) >= max_candidates:
            return
        key = txt.lower()
        if key in seen_lower:
            return
        seen_lower.add(key)
        candidates.append(
            {
                "raw_text": txt,
                "language": lang,
                "context_snippet": snippet[:300],
            }
        )

    # 1. High-signal list items, headings, blockquotes, paragraphs
    for el in soup.find_all(["li", "p", "h2", "h3", "h4", "blockquote", "td"]):
        raw = el.get_text(" ", strip=True)
        if "?" not in raw and "؟" not in raw:
            continue
        for qtxt, lang in extract_questions_from_text_block(raw):
            _add(qtxt, lang, raw[:200])

    # 2. Fallback via trafilatura main text if HTML structure was sparse
    if len(candidates) < 5:
        extracted = trafilatura.extract(html, include_comments=True, include_tables=True) or ""
        for qtxt, lang in extract_questions_from_text_block(extracted):
            _add(qtxt, lang, extracted[:200])

    # 3. Snowball outbound links (relevant editorial/discussion URLs)
    outbound: list[str] = []
    seen_links: set[str] = set()
    page_domain = extract_root_domain(page_url)
    for a in soup.find_all("a", href=True):
        href = (a.get("href") or "").strip()
        if not href or href.startswith(("#", "mailto:", "javascript:", "tel:")):
            continue
        full = urljoin(page_url, href).split("#")[0]
        parsed = urlparse(full)
        if parsed.scheme not in ("http", "https") or not parsed.netloc:
            continue
        if any(full.lower().endswith(ext) for ext in (".jpg", ".jpeg", ".png", ".gif", ".pdf", ".mp4", ".mp3", ".zip", ".svg", ".css", ".js")):
            continue
        anchor_text = (a.get_text(" ", strip=True) or "").lower()
        url_low = full.lower()
        link_domain = extract_root_domain(full)
        if link_domain in ("facebook.com", "twitter.com", "x.com", "instagram.com", "pinterest.com", "linkedin.com", "tiktok.com", "youtube.com", "amazon.com", "google.com", "apple.com"):
            continue
        if any(kw in url_low or kw in anchor_text for kw in SNOWBALL_KEYWORDS):
            if full not in seen_links and (link_domain != page_domain or len(outbound) < 8):
                seen_links.add(full)
                outbound.append(full)
                if len(outbound) >= 20:
                    break

    return candidates, outbound
