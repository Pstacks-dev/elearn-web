#!/usr/bin/env python3
"""
NERDC 2025/2026 Curriculum Turbo Builder & Cross-Course Comparator (v10 multi-source)

- Researches Wikipedia plus 20 open-education/curriculum websites using domain-scoped search
- Fetches pages concurrently with resumable caches and records source URLs/licence status
- No article / lesson topic is used twice anywhere in the library
- 150+ distinct question types (calculation + text-based); run --list-types to see them
- A question type never repeats inside a module test or final exam; across a course the
  least-used types are picked first
- Never pads with filler: shortfalls are reported instead

Expects course skeletons at <out-dir>/*/*.json (same layout as before).
"""

import argparse
import concurrent.futures as cf
import gzip
import http.client
import json
import math
import os
import random
import re
import shutil
import ssl
import threading
import time
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from urllib.error import URLError, HTTPError
from collections import Counter
from fractions import Fraction
from pathlib import Path
from statistics import median

DEFAULT_OUT_DIR = Path("output/nerdc_2026")
CACHE_DIR = Path(".nerdc_multisource_cache_v3")
SOURCE_CACHE_VERSION = 3
USER_AGENT = "NERDCTurboBuilder/10.0 (educational research; contact: admin@example.org) Python/3"

# Open educational / curriculum sources searched in addition to Wikipedia.
# Search is performed domain-by-domain so all listed providers are eligible.
OPEN_EDU_SOURCES = [
    ("OpenStax", "openstax.org"),
    ("LibreTexts", "libretexts.org"),
    ("Wikibooks", "wikibooks.org"),
    ("OER Commons", "oercommons.org"),
    ("Open Textbook Library", "open.umn.edu/opentextbooks"),
    ("BCcampus OpenEd", "opentextbc.ca"),
    ("Pressbooks Directory", "pressbooks.pub"),
    ("Saylor Academy", "saylor.org"),
    ("OpenLearn", "open.edu/openlearn"),
    ("CK-12", "ck12.org"),
    ("MERLOT", "merlot.org"),
    ("SkillsCommons", "skillscommons.org"),
    ("Noba Project", "nobaproject.com"),
    ("MIT OpenCourseWare", "ocw.mit.edu"),
    ("Carnegie Mellon OLI", "oli.cmu.edu"),
    ("Open SUNY", "opensuny.org"),
    ("OpenStax CNX", "cnx.org"),
    ("NERDC", "nerdc.gov.ng"),
    ("WAEC", "waeconline.org.ng"),
    ("Khan Academy", "khanacademy.org"),
]
MIN_EXTERNAL_WORDS = 220
MAX_EXTERNAL_BYTES = 2_500_000
EXTERNAL_SEARCH_TIMEOUT = 18


MIN_PER_MODULE = 12
TARGET_WORDS = 1600
MIN_ARTICLE_WORDS = 350
TEST_Q_COUNT = 25
EXAM_Q_COUNT = 50

BAD_TITLES = (
    "quebec", "hampton roads", "content scramble system", "african-american vernacular",
    "list of", "index of", "outline of", "disambiguation", "table of contents",
    "template:", "category:", "bibliography of", "timeline of", "glossary of"
)

JSS_BLOCKED_TERMS = (
    "conformal", "bootstrapping", "topology", "manifold", "homotopy", "cohomology",
    "banach", "hilbert space", "differential geometry", "lie group", "stochastic",
    "tensor", "quantum field", "renormalization", "eigenvector", "laplacian"
)

SUBJECT_QUERIES = {
    "ENG": ["Noun", "Verb", "Adjective", "Adverb", "Pronoun", "Preposition", "Punctuation", "Reading comprehension", "Essay", "Phonetics", "Figure of speech", "Sentence (linguistics)"],
    "MTH": ["Arithmetic", "Fraction", "Decimal", "Percentage", "Elementary algebra", "Linear equation", "Quadratic equation", "Euclidean geometry", "Triangle", "Circle", "Area", "Statistics"],
    "ISC": ["Scientific method", "Matter", "Energy", "Force", "Human body", "Ecology", "Solar System", "Water cycle", "Air pollution", "Nutrition", "Magnetism", "Light"],
    "DGT": ["Computer hardware", "Operating system", "Software", "Computer network", "Internet", "Cybersecurity", "Database", "Algorithm", "Spreadsheet", "Word processor", "Programming language", "Data"],
    "PHE": ["Physical fitness", "First aid", "Athletics", "Football", "Basketball", "Personal hygiene", "Human nutrition", "Communicable disease", "Drug abuse", "Posture", "Swimming", "Gymnastics"],
    "HIS": ["History of Nigeria", "Benin Empire", "Oyo Empire", "Kanem–Bornu Empire", "Sokoto Caliphate", "Hausa Kingdoms", "Igbo people", "Colonial Nigeria", "Nigerian Civil War", "West Africa", "Nok culture", "Trans-Saharan trade"],
    "SCS": ["Socialization", "Culture of Nigeria", "Family", "Marriage", "Community", "Conflict resolution", "Leadership", "Nationalism", "Transportation", "Communication", "Civic virtue", "Corruption"],
    "CHS": ["Civic education", "Human rights", "Rule of law", "Democracy", "Constitution of Nigeria", "Citizenship", "Election", "National symbols of Nigeria", "Federalism", "Separation of powers", "Political party", "Public service"],
    "CCA": ["Visual arts", "Nigerian art", "Music of Nigeria", "Drama", "Sculpture", "Painting", "Pottery", "Textile design", "Dance", "Color theory", "Drawing", "Theatre"],
    "BUS": ["Bookkeeping", "Commerce", "Entrepreneurship", "Office management", "Consumer protection", "Trade", "Banking", "Insurance", "Advertising", "Communication", "Typewriting", "Ledger"],
    "CRS": ["Life of Jesus", "New Testament", "Old Testament", "Acts of the Apostles", "Sermon on the Mount", "Parables of Jesus", "Ten Commandments", "Paul the Apostle", "Creation narrative", "Abraham", "Moses", "Christian ethics"],
    "ISL": ["Five Pillars of Islam", "Quran", "Hadith", "Muhammad", "Islamic jurisprudence", "Salah", "Zakat", "Sawm", "Hajj", "Caliphate", "Islamic ethics", "Tawhid"],
    "HAU": ["Hausa language", "Hausa people", "Hausa Kingdoms", "Culture of Northern Nigeria", "Kano", "Sokoto", "Hausa literature", "Chadic languages", "Zaria", "Katsina", "Ajami script", "Northern Region, Nigeria"],
    "IGB": ["Igbo language", "Igbo people", "Igbo culture", "Kingdom of Nri", "Aro Confederacy", "Igbo mythology", "New Yam Festival of the Igbo", "Onitsha", "Enugu", "Nsibidi", "Igbo music", "Southeastern Nigeria"],
    "YOR": ["Yoruba language", "Yoruba people", "Yoruba culture", "Oyo Empire", "Ife", "Yoruba religion", "Orisha", "Oduduwa", "Ibadan", "Yoruba literature", "Talking drum", "Yoruba art"],
    "FRE": ["French language", "French grammar", "French vocabulary", "French phonology", "Francophone Africa", "French literature", "French verbs", "French pronouns", "French articles", "France", "West Africa", "Translation"],
    "ARB": ["Arabic", "Modern Standard Arabic", "Arabic grammar", "Arabic alphabet", "Arabic phonology", "Arabic literature", "Classical Arabic", "Semitic languages", "Arabic numerals", "Calligraphy", "Middle East", "North Africa"],
    "SPV": ["Photovoltaic system", "Solar panel", "Solar inverter", "Electrical wiring", "Renewable energy", "Solar energy", "Electric battery", "Charge controller", "Direct current", "Alternating current", "Electric circuit", "Electrical safety"],
    "FDG": ["Fashion design", "Sewing", "Textile", "Pattern (sewing)", "Garment", "Weaving", "Embroidery", "Tailor", "Fabric", "Clothing", "Dyeing", "Fashion illustration"],
    "LVS": ["Animal husbandry", "Poultry farming", "Cattle", "Goat", "Sheep", "Animal nutrition", "Veterinary medicine", "Fish farming", "Pig farming", "Rabbit", "Livestock", "Pasture"],
    "BTY": ["Cosmetology", "Skin care", "Hair care", "Personal hygiene", "Cosmetics", "Manicure", "Pedicure", "Hairstyle", "Dermatology", "Soap", "Perfume", "Makeup"],
    "CHG": ["Mobile phone", "Computer repair", "Electronic circuit", "Battery (electricity)", "Microprocessor", "Soldering", "Motherboard", "Printed circuit board", "Semiconductor", "Multimeter", "Power supply", "Smartphone"],
    "HRT": ["Horticulture", "Crop", "Soil fertility", "Plant propagation", "Pest control", "Vegetable", "Fruit", "Fertilizer", "Compost", "Greenhouse", "Ornamental plant", "Irrigation"],
    "BIO": ["Cell (biology)", "Genetics", "Ecology", "Human anatomy", "Photosynthesis", "Cellular respiration", "Evolution", "Microorganism", "Circulatory system", "Digestive system", "Nervous system", "Reproduction"],
    "CHM": ["Chemical reaction", "Periodic table", "Acids and bases", "Organic chemistry", "Stoichiometry", "Atom", "Chemical bond", "Electrolysis", "States of matter", "Hydrocarbon", "Solution (chemistry)", "Oxidation"],
    "PHY": ["Classical mechanics", "Electromagnetism", "Thermodynamics", "Optics", "Wave", "Newton's laws of motion", "Electricity", "Magnetism", "Heat", "Sound", "Radioactivity", "Energy"],
    "AGR": ["Agriculture in Nigeria", "Agronomy", "Soil science", "Crop rotation", "Irrigation", "Fertilizer", "Agricultural economics", "Pest (organism)", "Storage of grain", "Farm", "Cocoa production in Nigeria", "Cassava"],
    "FMT": ["Calculus", "Linear algebra", "Probability", "Coordinate geometry", "Matrix (mathematics)", "Vector space", "Trigonometry", "Logarithm", "Sequence", "Differential equation", "Complex number", "Binomial theorem"],
    "PED": ["Exercise physiology", "Sports science", "Kinesiology", "Track and field", "Sports injury", "Physical education", "Skeletal muscle", "Cardiovascular fitness", "Biomechanics", "First aid", "Athletics", "Sports nutrition"],
    "HED": ["Preventive healthcare", "Epidemiology", "Sanitation", "Mental health", "Communicable disease", "Public health", "Immunization", "Waterborne diseases", "Environmental health", "First aid", "Maternal health", "Hygiene"],
    "FDN": ["Human nutrition", "Food science", "Food preservation", "Macronutrient", "Malnutrition", "Vitamin", "Dietary mineral", "Food safety", "Cooking", "Carbohydrate", "Protein", "Lipid"],
    "GEO": ["Geography of Nigeria", "Physical geography", "Climatology", "Geomorphology", "Population geography", "Weather", "Climate", "Soil", "River", "Map", "Urbanization", "Natural resource"],
    "TDR": ["Technical drawing", "Engineering drawing", "Orthographic projection", "Isometric projection", "Computer-aided design", "Descriptive geometry", "Scale (ratio)", "Polygon", "Ellipse", "Blueprint", "Cross section (geometry)", "Dimensioning"],
    "LIT": ["Nigerian literature", "African literature", "Poetry", "Drama", "Prose", "Wole Soyinka", "Chinua Achebe", "Chimamanda Ngozi Adichie", "Literary device", "Plot (narrative)", "Characterization", "Tragedy"],
    "GOV": ["Politics of Nigeria", "Constitution of Nigeria", "Separation of powers", "Federalism", "Public administration", "Democracy", "Legislature", "Executive (government)", "Judiciary", "Civil service", "Foreign policy of Nigeria", "Local government in Nigeria"],
    "VAR": ["Painting", "Sculpture", "Nigerian art", "Color theory", "Printmaking", "Drawing", "Perspective (graphical)", "Ceramics", "Art history", "Benin Bronzes", "Nok culture", "Composition (visual arts)"],
    "MUS": ["Music theory", "Musical notation", "Musical instrument", "Music of Nigeria", "Rhythm", "Melody", "Harmony", "Scale (music)", "Chord (music)", "Afrobeat", "Percussion instrument", "Choir"],
    "HMG": ["Home economics", "Personal finance", "Interior design", "Child development", "Textiles", "Consumer education", "Housekeeping", "Family", "Budget", "Food storage", "Laundry", "Clothing"],
    "CAT": ["Catering", "Culinary arts", "Food safety", "Hospitality industry", "Menu", "Baking", "Food preservation", "Kitchen", "Hygiene", "Nutrition", "Restaurant", "Beverage"],
    "ACC": ["Financial accounting", "Double-entry bookkeeping", "Financial statement", "Depreciation", "Balance sheet", "Income statement", "Cash flow statement", "Trial balance", "Auditing", "Inventory", "Petty cash", "Partnership"],
    "COM": ["International trade", "Banking", "Insurance", "Warehousing", "Transport", "Commerce", "Retail", "Wholesaling", "Money", "Central Bank of Nigeria", "Stock exchange", "E-commerce"],
    "MKT": ["Marketing", "Market research", "Advertising", "Consumer behaviour", "Distribution (marketing)", "Pricing", "Brand", "Sales", "Product (business)", "Promotion (marketing)", "Market segmentation", "Public relations"],
    "ECO": ["Economy of Nigeria", "Macroeconomics", "Microeconomics", "Supply and demand", "Inflation", "Gross domestic product", "Money", "Tax", "International trade", "Unemployment", "Economic growth", "Central bank"],
}


# ─────────────────────── Multi-source open-web research ───────────────────────

class ResearchHTMLParser(HTMLParser):
    """Extract readable page text while excluding navigation, scripts and boilerplate."""
    SKIP_TAGS = {"script", "style", "noscript", "svg", "nav", "footer", "header",
                 "aside", "form", "button", "iframe", "template"}
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.skip = 0
        self.parts = []
        self.in_title = False
        self.title_parts = []
    def handle_starttag(self, tag, attrs):
        if tag in self.SKIP_TAGS:
            self.skip += 1
        if tag == "title":
            self.in_title = True
        if tag in {"p", "h1", "h2", "h3", "li", "blockquote"} and not self.skip:
            self.parts.append("\n")
    def handle_endtag(self, tag):
        if tag in self.SKIP_TAGS and self.skip:
            self.skip -= 1
        if tag == "title":
            self.in_title = False
        if tag in {"p", "h1", "h2", "h3", "li", "blockquote"} and not self.skip:
            self.parts.append("\n")
    def handle_data(self, data):
        if self.in_title:
            self.title_parts.append(data)
        if not self.skip:
            value = re.sub(r"\s+", " ", data).strip()
            if value:
                self.parts.append(value + " ")


def strip_watermarks_and_boilerplate(text: str) -> str:
    """Remove visible export/demo watermarks and repeated site boilerplate, not attribution."""
    patterns = [
        r"(?im)^\s*(?:downloaded from|created with|powered by)\s+.{0,100}(?:\n|$)",
        r"(?im)^\s*(?:sample copy|preview only|draft watermark|watermark)\s*(?:\n|$)",
        r"(?im)^\s*(?:cookie preferences|accept all cookies).*$",
        r"(?im)^\s*(?:sign in|log in|subscribe now|advertisement)\s*$",
    ]
    for pattern in patterns:
        text = re.sub(pattern, "", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _http_get(url: str, timeout=EXTERNAL_SEARCH_TIMEOUT):
    req = urllib.request.Request(url, headers={
        "User-Agent": USER_AGENT,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.8",
    })
    with urllib.request.urlopen(req, timeout=timeout) as response:
        raw = response.read(MAX_EXTERNAL_BYTES + 1)
        if len(raw) > MAX_EXTERNAL_BYTES:
            raw = raw[:MAX_EXTERNAL_BYTES]
        charset = response.headers.get_content_charset() or "utf-8"
        return raw.decode(charset, errors="replace"), response.geturl()


def search_external_domain(query: str, source_name: str, domain: str):
    """Use DuckDuckGo HTML results for one named provider; no API key required."""
    q = f"site:{domain} {query}"
    url = "https://html.duckduckgo.com/html/?" + urllib.parse.urlencode({"q": q})
    try:
        html, _ = _http_get(url)
    except Exception as exc:
        ERRORS[f"search:{source_name}:{type(exc).__name__}"] += 1
        return []
    class ResultParser(HTMLParser):
        def __init__(self):
            super().__init__()
            self.links, self.capture = [], False
        def handle_starttag(self, tag, attrs):
            attrs = dict(attrs)
            if tag == "a" and ("result__a" in attrs.get("class", "") or "uddg" in attrs.get("class", "")):
                href = attrs.get("href", "")
                parsed = urllib.parse.urlparse(href)
                if "duckduckgo.com" in parsed.netloc:
                    href = urllib.parse.parse_qs(parsed.query).get("uddg", [href])[0]
                if href.startswith("http"):
                    self.links.append(href)
    parser = ResultParser()
    parser.feed(html)
    allowed_host = domain.split("/", 1)[0].lower()
    found, seen = [], set()
    for link in parser.links:
        host = (urllib.parse.urlparse(link).hostname or "").lower()
        if (host == allowed_host or host.endswith("." + allowed_host)) and link not in seen:
            seen.add(link)
            found.append(link)
        if len(found) >= 5:
            break
    return found


def fetch_external_page(url: str, source_name: str):
    try:
        html, final_url = _http_get(url)
        # Only reuse pages that explicitly expose an open licence or public-domain status.
        # Search results from other sites are still discovered, but are not copied into lessons.
        licence_match = re.search(
            r"(?:creativecommons\.org/licenses|creativecommons\.org/publicdomain|"
            r"CC\s*BY(?:-SA|-NC|-ND)?|Creative Commons|public domain|open educational resource)",
            html, re.IGNORECASE)
        if not licence_match:
            return {}
        parser = ResearchHTMLParser()
        parser.feed(html)
        title = re.sub(r"\s+", " ", " ".join(parser.title_parts)).strip()
        content = strip_watermarks_and_boilerplate(" ".join(parser.parts))
        content = re.sub(r"\s+", " ", content)
        words = len(content.split())
        if words < MIN_EXTERNAL_WORDS:
            return {}
        licence = re.sub(r"\s+", " ", licence_match.group(0))
        return {"title": title or source_name, "word_count": words,
                "content": content, "source_url": final_url,
                "source_name": source_name, "licence": licence + "; verify page-level terms"}
    except Exception as exc:
        ERRORS[f"fetch:{source_name}:{type(exc).__name__}"] += 1
        return {}


def search_and_fetch_open_sources(query: str, workers: int):
    """Search all 20 configured educational providers, then fetch usable result pages."""
    links = []
    with cf.ThreadPoolExecutor(max_workers=min(workers, len(OPEN_EDU_SOURCES))) as ex:
        tasks = [(name, domain) for name, domain in OPEN_EDU_SOURCES]
        for (name, domain), results in zip(tasks, ex.map(
                lambda item: search_external_domain(query, item[0], item[1]), tasks)):
            links.extend((url, name) for url in results)
    # Deduplicate URLs; fetch concurrently, retaining provider provenance.
    unique, seen = [], set()
    for url, name in links:
        if url not in seen:
            seen.add(url)
            unique.append((url, name))
    articles = []
    with cf.ThreadPoolExecutor(max_workers=workers) as ex:
        for item in ex.map(lambda pair: fetch_external_page(pair[0], pair[1]), unique):
            if item:
                articles.append(item)
    return articles


# ───────────────────────────── multi-source research and Wikipedia fallback ─────────────────────────────

_local = threading.local()
_ssl = ssl.create_default_context()


class RateLimiter:
    """Spaces request starts evenly across all threads; backs everyone off on HTTP 429."""

    def __init__(self, per_second):
        self.gap = 1.0 / max(0.1, per_second)
        self.next_at = 0.0
        self.lock = threading.Lock()

    def wait(self):
        with self.lock:
            now = time.monotonic()
            at = max(now, self.next_at)
            self.next_at = at + self.gap
        time.sleep(max(0.0, at - now))

    def penalise(self, seconds):
        with self.lock:
            self.next_at = max(self.next_at, time.monotonic() + seconds)


LIMITER = RateLimiter(3.0)
ERRORS = Counter()


def api_get(params: dict):
    path = "/w/api.php?" + urllib.parse.urlencode(
        dict(params, format="json", formatversion="2", maxlag="5"))
    for attempt in range(5):
        LIMITER.wait()
        try:
            conn = getattr(_local, "conn", None)
            if conn is None:
                conn = _local.conn = http.client.HTTPSConnection(
                    "en.wikipedia.org", timeout=20, context=_ssl)
            conn.request("GET", path, headers={"User-Agent": USER_AGENT, "Accept-Encoding": "gzip"})
            resp = conn.getresponse()
            raw = resp.read()
            if resp.headers.get("Content-Encoding") == "gzip":
                raw = gzip.decompress(raw)
            if resp.status == 200:
                data = json.loads(raw)
                if data.get("error", {}).get("code") not in ("maxlag", "ratelimited"):
                    return data
            retry = resp.headers.get("Retry-After", "")
            ERRORS[f"HTTP {resp.status}"] += 1
            LIMITER.penalise(float(retry) if retry.isdigit() else 2.0 * (attempt + 1))
        except (OSError, http.client.HTTPException, ValueError) as exc:
            ERRORS[type(exc).__name__] += 1
            _local.conn = None
            time.sleep(0.5 * (attempt + 1))
    return None


CUTOFF_RE = re.compile(
    r"\n==+\s*(?:See also|References|Further reading|External links|Notes|Bibliography|Citations)\s*==+",
    re.IGNORECASE)


def clean_wiki_extract(raw: str) -> str:
    return re.sub(r"\n{3,}", "\n\n", CUTOFF_RE.split(raw)[0]).strip()


def usable_title(title: str) -> bool:
    low = title.lower()
    return len(title) >= 3 and not any(b in low for b in BAD_TITLES)


def search_titles(query: str):
    data = api_get({"action": "query", "list": "search", "srsearch": query,
                    "srnamespace": 0, "srlimit": 50, "srprop": "wordcount"})
    if data is None:
        return None
    return [h["title"] for h in data.get("query", {}).get("search", [])
            if h.get("wordcount", 0) >= MIN_ARTICLE_WORDS and usable_title(h["title"])]


def fetch_article(title: str):
    """One full plain-text extract per request: the API does not batch full extracts."""
    data = api_get({"action": "query", "prop": "extracts|info", "explaintext": 1,
                    "inprop": "url", "titles": title, "redirects": 1})
    if data is None:
        return None
    pages = data.get("query", {}).get("pages", [])
    if not pages or pages[0].get("missing"):
        return {}
    page = pages[0]
    text = clean_wiki_extract(page.get("extract") or "")
    words = len(text.split())
    if words < MIN_ARTICLE_WORDS:
        return {}
    return {"title": page["title"], "word_count": words, "content": text,
            "source_url": page.get("fullurl", ""), "licence": "CC BY-SA 4.0"}


def title_key(title: str) -> str:
    base = re.sub(r"\s*\((?:JSS|SS)\d[^)]*\)\s*$", "", title)
    return re.sub(r"\W+", "", base.lower())


def load_json(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def safe_write_json(path: Path, data, indent=2):
    payload = json.dumps(data, indent=indent, ensure_ascii=False)
    tmp = path.with_suffix(".tmp")
    for attempt in range(6):
        try:
            tmp.write_text(payload, encoding="utf-8")
            os.replace(tmp, path)
            return
        except PermissionError:  # Windows: file briefly locked
            time.sleep(0.15 * (attempt + 1))
    path.write_text(payload, encoding="utf-8")
    tmp.unlink(missing_ok=True)


def build_pools(needs: dict, queries: dict, taken: set, workers: int, refetch: bool, target_words: int):
    """needs: {code: lessons wanted}. Fetches until there is enough material for them (a short
    article counts as half or less, since it gets combined). `taken` is never reused."""
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    pools, claimed = {}, set(taken)
    with cf.ThreadPoolExecutor(max_workers=workers) as ex:
        for code, need in needs.items():
            cache_file = CACHE_DIR / f"{code}.json"
            cache = {} if refetch else load_json(cache_file, {})
            cache.setdefault("searches", {})
            cache.setdefault("articles", {})
            pool = []
            units = 0.0

            def enough():
                return units >= need + 3

            def claim(article):
                nonlocal units
                if article:
                    key = title_key(article["title"])
                    if key not in claimed:
                        claimed.add(key)
                        pool.append(article)
                        n = len(article["content"].split())
                        units += 1.0 if n >= target_words - 150 else min(0.5, n / target_words)

            for art in cache["articles"].values():
                if enough():
                    break
                claim(art)

            if not enough():
                todo = [q for q in queries[code] if q not in cache["searches"]]
                for q, titles in zip(todo, ex.map(search_titles, todo)):
                    if titles is not None:
                        cache["searches"][q] = titles
                # interleave results so every query contributes early
                lists = [cache["searches"].get(q, []) for q in queries[code]]
                ordered, seen = [], set()
                for rank in range(50):
                    for titles in lists:
                        if rank < len(titles):
                            t = titles[rank]
                            if t not in seen and t not in cache["articles"] and title_key(t) not in claimed:
                                seen.add(t)
                                ordered.append(t)
                pos = 0
                while not enough() and pos < len(ordered):
                    batch = ordered[pos:pos + min(40, max(8, need + 3 - len(pool)))]
                    pos += len(batch)
                    for t, art in zip(batch, ex.map(fetch_article, batch)):
                        if art is not None:
                            cache["articles"][t] = art
                            claim(art)
                    safe_write_json(cache_file, cache, indent=None)  # resumable
            # If Wikipedia/cache did not supply enough unique material, research all
            # 20 configured educational providers. Each provider is queried by domain.
            if need > 0:
                external_cache_file = CACHE_DIR / f"{code}_external.json"
                external_cache = load_json(external_cache_file, {"articles": {}, "queries": []})
                external_cache.setdefault("articles", {})
                external_cache.setdefault("queries", [])
                for query in queries[code]:
                    if len(pool) >= need + 3:
                        break
                    if query not in external_cache["queries"]:
                        found = search_and_fetch_open_sources(query, workers)
                        external_cache["queries"].append(query)
                        for art in found:
                            cache_key = art["source_url"]
                            external_cache["articles"][cache_key] = art
                        safe_write_json(external_cache_file, external_cache, indent=None)
                    # Claim only unique articles; keep one lesson/source URL once.
                    for art in external_cache["articles"].values():
                        if len(pool) >= need + 3:
                            break
                        claim(art)
            pools[code] = pool
            print(f"  {code}: {len(pool)} unique articles for {need} lessons "
                  f"(20 external providers configured)", flush=True)
    return pools


# ───────────────────────────── Lesson building ─────────────────────────────

def take_words(text: str, limit: int) -> str:
    out, count = [], 0
    for para in text.split("\n\n"):
        n = len(para.split())
        if out and count + n > limit:
            break
        out.append(para)
        count += n
    return "\n\n".join(out)


def tokens(text: str) -> set:
    return {w[:6] for w in re.findall(r"[a-z]{4,}", text.lower())}


def pick_article(pool: list, topic: str):
    want = tokens(topic)
    best = max(range(min(len(pool), 400)),
               key=lambda i: (3 * len(want & tokens(pool[i]["title"])), -i))
    return pool.pop(best)


def format_lesson(course, class_level, stream, term, topic, title, body):
    paras = [p.strip() for p in body.split("\n\n") if len(p.strip()) > 60 and not p.startswith(("#", "=="))]
    summary = paras[-1][:550] if paras else body[:550]
    return f"""## NERDC 2025/2026 Curriculum Lesson Note
- **Curriculum Standard:** Nigerian Educational Research and Development Council (NERDC 2025/2026)
- **Class Level & Stream:** {class_level} ({stream})
- **Course:** {course}
- **Academic Term:** {term}
- **NERDC Scheme Topic:** {topic}
- **Sub-Topic / Lesson Focus:** {title}
- **Estimated Reading Depth:** ~{len(body.split())} words

### Specific Performance Objectives
At the end of this lesson, students should be able to:
1. Define and explain the fundamental concepts of **{title}**.
2. Identify key principles, classifications, and practical applications relevant to Nigeria.
3. Solve structured continuous assessment and examination problems on **{title}**.

### Instructional Materials & Prerequisites
- NERDC 2025/2026 Curriculum Guide, approved textbooks, charts, and worked examples.

### Comprehensive Lesson Notes
{body}

### Lesson Summary & Key Revision Takeaways
{summary}

### Continuous Assessment / Evaluation Questions
1. State the core definition and scope of **{title}**.
2. Explain three major principles or applications of **{title}** discussed in this lesson."""


def build_lessons(course: dict, pool: list, min_lessons: int, target_words: int) -> int:
    added = 0
    class_level, stream = course.get("class", "JSS1"), course.get("stream", "General")
    used_topics = {l.get("topic", "").lower() for m in course["modules"] for l in m["lessons"]}
    for m in course["modules"]:
        scheme = [t for t in (m.get("topics") or [m["title"]]) if t.lower() not in used_topics]
        while len(m["lessons"]) < min_lessons and pool:
            scheme_topic = scheme.pop(0) if scheme else None
            art = pick_article(pool, scheme_topic or m["title"])
            topic = scheme_topic or art["title"]
            used_topics.add(topic.lower())
            body = strip_watermarks_and_boilerplate(take_words(art["content"], target_words + 150))
            # Short article: extend with another article that is then retired for good
            while len(body.split()) < target_words - 150 and len(pool) > min_lessons - len(m["lessons"]) - 1:
                extra = pick_article(pool, art["title"])
                body += (f"\n\n### Extended Curriculum Context: {extra['title']}\n\n"
                         + strip_watermarks_and_boilerplate(
                             take_words(extra["content"], target_words - len(body.split()))))
            notes = format_lesson(course["course_title"], class_level, stream,
                                  m.get("term", ""), topic, art["title"], body)
            m["lessons"].append({
                "course_title": course["course_title"], "module_title": m["title"],
                "topic": topic, "title": art["title"], "word_count": len(notes.split()),
                "lesson_notes": notes, "content": body,
                "source_url": art["source_url"], "licence": art["licence"],
            })
            added += 1
    return added

# ───────────────────────────── Calculation question types ─────────────────────────────
# Each returns (question, answer, wrong_candidates, explanation).

CALC = []  # (type_id, subject_tags, senior_only, function)


def calc(tags, senior=False):
    def deco(fn):
        CALC.append((fn.__name__, frozenset(tags.split()), senior, fn))
        return fn
    return deco


def num(x) -> str:
    if isinstance(x, Fraction):
        return str(x.numerator) if x.denominator == 1 else f"{x.numerator}/{x.denominator}"
    x = round(float(x), 2)
    return f"{int(x):,}" if x == int(x) else f"{x:,.2f}".rstrip("0")


def out(q, value, expl, unit="", pre="", extra=()):
    """Numeric answer with plausible distractors; `extra` are common-mistake values."""
    show = lambda v: f"{pre}{num(v)}{unit}"
    step = 1 if abs(value) < 20 else max(1, round(abs(value) * 0.1))
    near = [value + step, value - step, value + 2 * step, value * 2, value - 2 * step, value + 3 * step]
    wrong = [show(v) for v in list(extra) + near if value < 0 or v > 0 or (v == 0 and value < 3)]
    return q, show(value), wrong, expl


R = random.Random  # type alias for readability
ni = lambda r, a, b: r.randint(a, b)


# Number and arithmetic
@calc("math")
def lcm(r):
    a, b = r.sample(range(4, 31), 2); v = math.lcm(a, b)
    return out(f"Find the lowest common multiple (LCM) of {a} and {b}.", v, f"LCM = {v}.", extra=[a * b, math.gcd(a, b)])

@calc("math")
def hcf(r):
    g = ni(r, 2, 12); a, b = r.sample([2, 3, 5, 7, 11, 13], 2); x, y = g * a, g * b
    return out(f"What is the highest common factor (HCF) of {x} and {y}?", g, f"{x} = {g}×{a}, {y} = {g}×{b}.", extra=[x * b, a])

@calc("math")
def fraction_add(r):
    a, b = Fraction(1, ni(r, 2, 9)), Fraction(ni(r, 1, 3), ni(r, 4, 11)); v = a + b
    return out(f"Evaluate {num(a)} + {num(b)} as a fraction in its lowest terms.", v, f"Using a common denominator gives {num(v)}.",
               extra=[Fraction(a.numerator + b.numerator, a.denominator + b.denominator), a * b])

@calc("math")
def fraction_divide(r):
    a, b = Fraction(ni(r, 1, 7), ni(r, 8, 13)), Fraction(ni(r, 1, 5), ni(r, 6, 9)); v = a / b
    return out(f"Simplify {num(a)} ÷ {num(b)}.", v, f"Multiply by the reciprocal: {num(a)} × {num(1 / b)} = {num(v)}.", extra=[a * b, b / a])

@calc("math")
def decimal_product(r):
    a, b = ni(r, 11, 99), ni(r, 2, 9); v = Fraction(a * b, 100)
    return out(f"Calculate {a / 10} × {b / 10}.", float(v), f"{a}×{b} = {a * b}, then place two decimal places.", extra=[a * b / 10, a * b / 1000])

@calc("math com acc")
def percent_of(r):
    p, base = r.choice([5, 10, 15, 20, 25, 35, 40, 60, 75]), ni(r, 4, 90) * 20; v = p * base / 100
    return out(f"What is {p}% of ₦{base:,}?", v, f"{p}/100 × {base:,} = {num(v)}.", pre="₦", extra=[base - v])

@calc("math eco")
def percent_increase(r):
    a, p = ni(r, 4, 60) * 20, r.choice([5, 10, 20, 25, 50]); b = a + a * p // 100
    return out(f"A price rose from ₦{a:,} to ₦{b:,}. What is the percentage increase?", p, f"({b}−{a})/{a} × 100 = {p}%.", unit="%", extra=[(b - a) * 100 / b])

@calc("math com acc mkt")
def profit_percent(r):
    c, p = ni(r, 2, 50) * 100, r.choice([10, 20, 25, 40, 50]); s = c * (100 + p) // 100
    return out(f"An article bought for ₦{c:,} was sold for ₦{s:,}. Find the percentage profit.", p, f"Profit ÷ cost × 100 = {p}%.", unit="%", extra=[(s - c) * 100 / s])

@calc("math com mkt")
def discount_price(r):
    m, d = ni(r, 5, 90) * 100, r.choice([5, 10, 15, 20, 30]); v = m * (100 - d) / 100
    return out(f"A shop gives a {d}% discount on an item marked ₦{m:,}. What does the customer pay?", v, f"{100 - d}% of {m:,} = {num(v)}.", pre="₦", extra=[m * d / 100, m])

@calc("math com acc")
def simple_interest(r):
    p, rate, t = ni(r, 2, 50) * 1000, ni(r, 2, 12), ni(r, 2, 5); v = p * rate * t / 100
    return out(f"Find the simple interest on ₦{p:,} at {rate}% per annum for {t} years.", v, f"I = PRT/100 = {num(v)}.", pre="₦", extra=[p + v, p * rate / 100])

@calc("math com", True)
def compound_amount(r):
    p, rate = ni(r, 1, 20) * 10000, r.choice([5, 10, 20]); v = p * (100 + rate) ** 2 / 10000
    return out(f"₦{p:,} is invested at {rate}% compound interest per annum. What is the amount after 2 years?", v, f"A = P(1+r)² = {num(v)}.", pre="₦", extra=[p + 2 * p * rate / 100])

@calc("math")
def ratio_share(r):
    a, b = r.sample(range(2, 10), 2); k = ni(r, 3, 40) * 10; total = (a + b) * k
    return out(f"₦{total:,} is shared between Ada and Bola in the ratio {a}:{b}. How much does Ada get?", a * k, f"Ada gets {a}/{a + b} of the total.", pre="₦", extra=[b * k, total / a])

@calc("math")
def direct_proportion(r):
    n, c, m = ni(r, 3, 9), ni(r, 20, 90) * 5, ni(r, 10, 25)
    return out(f"If {n} exercise books cost ₦{n * c:,}, what will {m} of the same books cost?", m * c, f"One book costs ₦{c}; {m} cost ₦{m * c:,}.", pre="₦")

@calc("math")
def inverse_proportion(r):
    w, k = r.sample(range(3, 13), 2); d = k * ni(r, 2, 6); total = w * d
    w2 = r.choice([x for x in range(2, 41) if total % x == 0 and x != w])
    return out(f"{w} workers finish a job in {d} days. At the same rate, how many days will {w2} workers take?", total // w2, f"Worker-days = {total}; {total}/{w2}.", unit=" days")

@calc("math phy geo")
def average_speed(r):
    s, t = ni(r, 8, 30) * 5, ni(r, 2, 6)
    return out(f"A bus travels {s * t} km in {t} hours. What is its average speed?", s, f"Speed = distance/time = {s} km/h.", unit=" km/h", extra=[s * t * t])

@calc("math dgt")
def to_binary(r):
    n = ni(r, 9, 120)
    return (f"Convert the denary number {n} to base two.", bin(n)[2:],
            [bin(n + d)[2:] for d in (1, -1, 2, -2, 4)], f"{n} in base two is {bin(n)[2:]}.")

@calc("math dgt")
def from_binary(r):
    n = ni(r, 9, 200)
    return out(f"Convert {bin(n)[2:]} (base two) to base ten.", n, f"Sum the place values to get {n}.")

@calc("dgt")
def binary_add(r):
    a, b = ni(r, 5, 60), ni(r, 5, 60); v = bin(a + b)[2:]
    return (f"Add the binary numbers {bin(a)[2:]} and {bin(b)[2:]}.", v,
            [bin(a + b + d)[2:] for d in (1, -1, 2, -2, 4)], f"{a} + {b} = {a + b} = {v} in binary.")

@calc("dgt", True)
def to_hex(r):
    n = ni(r, 26, 255)
    return (f"Express the denary number {n} in hexadecimal.", f"{n:X}", [f"{n + d:X}" for d in (1, -1, 16, -16, 6)], f"{n} = {n:X} in base 16.")

@calc("math")
def standard_form(r):
    m, e = ni(r, 11, 99), ni(r, 3, 6); n = m * 10 ** e
    return (f"Write {n:,} in standard form.", f"{m / 10} × 10^{e + 1}",
            [f"{m / 10} × 10^{e}", f"{m} × 10^{e + 1}", f"{m / 10} × 10^{e + 2}", f"{m / 100} × 10^{e + 1}"], "Standard form is A × 10ⁿ with 1 ≤ A < 10.")

@calc("math")
def significant_figures(r):
    n = ni(r, 10001, 99999); v = round(n, -3)
    return out(f"Round {n:,} to 2 significant figures.", v, f"Look at the third digit: {v:,}.", extra=[round(n, -2), round(n, -4)])

@calc("math")
def index_law(r):
    a, m, n = r.choice("abxy"), ni(r, 3, 9), ni(r, 2, 8)
    return (f"Simplify {a}^{m} × {a}^{n}.", f"{a}^{m + n}", [f"{a}^{m * n}", f"{a}^{abs(m - n)}", f"2{a}^{m + n}", f"{a}^{m + n + 1}"], "Add the indices when bases are equal.")

@calc("math", True)
def fractional_index(r):
    b, p = r.choice([2, 3, 4, 5]), r.choice([2, 3]); n = b ** 3
    return out(f"Evaluate {n}^({p}/3).", b ** p, f"Cube root of {n} is {b}; {b}^{p} = {b ** p}.", extra=[n * p / 3])

@calc("math", True)
def logarithm_value(r):
    b, e = r.choice([2, 3, 5, 10]), ni(r, 2, 6)
    return out(f"Evaluate log base {b} of {b ** e:,}.", e, f"{b}^{e} = {b ** e:,}.", extra=[b ** e / b])

@calc("math", True)
def surd_simplify(r):
    k, p = ni(r, 2, 9), r.choice([2, 3, 5, 6, 7, 11])
    return (f"Simplify √{k * k * p}.", f"{k}√{p}", [f"{p}√{k}", f"{k * k}√{p}", f"{k + 1}√{p}", f"{k}√{p + 1}"], f"√({k * k}×{p}) = {k}√{p}.")

@calc("math")
def modular(r):
    n, m = ni(r, 30, 200), ni(r, 4, 12)
    return out(f"Find {n} modulo {m}.", n % m, f"{n} = {m}×{n // m} + {n % m}.", extra=[n // m, m - n % m])

# Algebra
@calc("math")
def linear_equation(r):
    x, a, b = ni(r, 2, 15), ni(r, 2, 9), ni(r, 3, 30)
    return out(f"Solve {a}x + {b} = {a * x + b}.", x, f"{a}x = {a * x}, so x = {x}.", pre="x = ")

@calc("math")
def equation_both_sides(r):
    x, a, c = ni(r, 2, 12), ni(r, 5, 11), ni(r, 2, 4); d = (a - c) * x
    return out(f"If {a}x = {c}x + {d}, find x.", x, f"{a - c}x = {d}.", pre="x = ", extra=[d / (a + c)])

@calc("math")
def like_terms(r):
    a, b, c = ni(r, 5, 12), ni(r, 2, 9), ni(r, 1, 6); v = a + b - c
    return (f"Simplify {a}y + {b}y − {c}y.", f"{v}y", [f"{a + b + c}y", f"{v}y²", f"{v + 2}y", f"{v - 1}y"], "Combine the coefficients.")

@calc("math")
def expand_brackets(r):
    a, b = ni(r, 2, 9), ni(r, 2, 9)
    return (f"Expand (x + {a})(x + {b}).", f"x² + {a + b}x + {a * b}",
            [f"x² + {a * b}x + {a + b}", f"x² + {a + b}x + {a + b}", f"x² + {a * b}", f"x² + {a + b + 1}x + {a * b}", f"x² + {a + b}x + {a * b + 1}"], "Multiply every term in each bracket.")

@calc("math")
def substitution(r):
    x, a, b = ni(r, 2, 9), ni(r, 2, 6), ni(r, 1, 9); v = a * x * x - b
    return out(f"Find the value of {a}x² − {b} when x = {x}.", v, f"{a}×{x * x} − {b} = {v}.", extra=[(a * x) ** 2 - b])

@calc("math", True)
def quadratic_roots(r):
    p, q = sorted(r.sample(range(1, 10), 2))
    return (f"Solve x² − {p + q}x + {p * q} = 0.", f"x = {p} or {q}",
            [f"x = −{p} or −{q}", f"x = {p} or −{q}", f"x = {p + 1} or {q}", f"x = {p} or {q + 1}"], f"(x−{p})(x−{q}) = 0.")

@calc("math", True)
def simultaneous(r):
    x, y = ni(r, 3, 15), ni(r, 1, 9)
    return out(f"If x + y = {x + y} and x − y = {x - y}, find x.", x, f"Adding gives 2x = {2 * x}.", pre="x = ", extra=[y])

@calc("math", True)
def inequality(r):
    a, x, b = ni(r, 2, 8), ni(r, 2, 12), ni(r, 1, 20)
    return (f"Solve the inequality {a}x + {b} > {a * x + b}.", f"x > {x}", [f"x < {x}", f"x > {x + 1}", f"x ≥ {x}", f"x < {x + a}"], f"{a}x > {a * x}.")

@calc("math", True)
def function_value(r):
    a, b, k = ni(r, 2, 7), ni(r, 1, 12), ni(r, 2, 9); v = a * k + b
    return out(f"Given f(x) = {a}x + {b}, evaluate f({k}).", v, f"{a}×{k} + {b} = {v}.")

@calc("math", True)
def ap_term(r):
    a, d, n = ni(r, 2, 12), ni(r, 2, 9), ni(r, 8, 30); v = a + (n - 1) * d
    return out(f"Find the {n}th term of the A.P. {a}, {a + d}, {a + 2 * d}, …", v, f"a + (n−1)d = {v}.", extra=[a + n * d])

@calc("math", True)
def ap_sum(r):
    a, d, n = ni(r, 1, 9), ni(r, 2, 6), ni(r, 6, 20); v = n * (2 * a + (n - 1) * d) // 2
    return out(f"An A.P. has first term {a} and common difference {d}. Find the sum of its first {n} terms.", v, f"S = n/2(2a+(n−1)d) = {v}.")

@calc("math", True)
def gp_term(r):
    a, q, n = ni(r, 2, 6), r.choice([2, 3]), ni(r, 4, 7); v = a * q ** (n - 1)
    return out(f"Find the {n}th term of the G.P. {a}, {a * q}, {a * q * q}, …", v, f"ar^(n−1) = {v}.", extra=[a * q ** n])

@calc("math")
def number_pattern(r):
    a, d = ni(r, 3, 20), ni(r, 3, 11); seq = ", ".join(str(a + i * d) for i in range(4))
    return out(f"What number comes next: {seq}, …?", a + 4 * d, f"The common difference is {d}.")

# Mensuration, geometry, trigonometry
@calc("math tdr")
def rect_area(r):
    l = ni(r, 8, 30); w = ni(r, 3, l - 1)
    return out(f"A rectangular floor measures {l} m by {w} m. What is its area?", l * w, "Area = length × breadth.", unit=" m²", extra=[2 * (l + w)])

@calc("math tdr")
def rect_perimeter(r):
    l = ni(r, 8, 40); w = ni(r, 3, l - 1)
    return out(f"Find the perimeter of a rectangle {l} cm long and {w} cm wide.", 2 * (l + w), "Perimeter = 2(l+b).", unit=" cm", extra=[l * w, l + w])

@calc("math tdr")
def triangle_area(r):
    b, h = ni(r, 3, 20) * 2, ni(r, 3, 25)
    return out(f"A triangle has base {b} cm and height {h} cm. Find its area.", b * h // 2, "Area = ½bh.", unit=" cm²", extra=[b * h])

@calc("math tdr")
def circle_circumference(r):
    rad = 7 * ni(r, 1, 9)
    return out(f"Find the circumference of a circle of radius {rad} cm. (π = 22/7)", 44 * rad // 7, "C = 2πr.", unit=" cm", extra=[22 * rad * rad // 7])

@calc("math tdr")
def circle_area(r):
    rad = 7 * ni(r, 1, 6)
    return out(f"What is the area of a circle with radius {rad} cm? (π = 22/7)", 22 * rad * rad // 7, "A = πr².", unit=" cm²", extra=[44 * rad // 7])

@calc("math")
def trapezium_area(r):
    a, b, h = ni(r, 4, 15), ni(r, 16, 30), ni(r, 2, 10) * 2
    return out(f"A trapezium has parallel sides {a} cm and {b} cm and height {h} cm. Find its area.", (a + b) * h // 2, "A = ½(a+b)h.", unit=" cm²", extra=[(a + b) * h])

@calc("math tdr")
def cuboid_volume(r):
    a, b, c = ni(r, 3, 15), ni(r, 2, 12), ni(r, 2, 10)
    return out(f"Calculate the volume of a cuboid {a} cm × {b} cm × {c} cm.", a * b * c, "V = lbh.", unit=" cm³", extra=[2 * (a * b + b * c + a * c)])

@calc("math", True)
def cylinder_volume(r):
    rad, h = 7 * ni(r, 1, 3), ni(r, 2, 20)
    return out(f"Find the volume of a cylinder of radius {rad} cm and height {h} cm. (π = 22/7)", 22 * rad * rad * h // 7, "V = πr²h.", unit=" cm³", extra=[44 * rad * h // 7])

@calc("math")
def triangle_angle(r):
    a, b = ni(r, 25, 85), ni(r, 25, 85)
    return out(f"Two angles of a triangle are {a}° and {b}°. Find the third angle.", 180 - a - b, "Angles in a triangle sum to 180°.", unit="°", extra=[360 - a - b, a + b])

@calc("math tdr")
def polygon_interior(r):
    n = r.choice([5, 6, 8, 9, 10, 12, 15, 18, 20])
    return out(f"What is the size of each interior angle of a regular polygon with {n} sides?", (n - 2) * 180 / n, "(n−2)×180/n.", unit="°", extra=[360 / n])

@calc("math tdr")
def polygon_sides(r):
    n = r.choice([5, 6, 8, 9, 10, 12, 15, 18, 20, 24, 30])
    return out(f"Each exterior angle of a regular polygon is {num(360 / n)}°. How many sides has it?", n, "n = 360 ÷ exterior angle.", unit=" sides")

@calc("math")
def pythagoras(r):
    a, b, c = r.choice([(3, 4, 5), (5, 12, 13), (8, 15, 17), (7, 24, 25), (20, 21, 29)]); k = ni(r, 1, 4)
    return out(f"A right-angled triangle has shorter sides {a * k} cm and {b * k} cm. Find the hypotenuse.", c * k, "c² = a² + b².", unit=" cm", extra=[(a + b) * k])

@calc("math", True)
def trig_ratio(r):
    a, b, c = r.choice([(3, 4, 5), (5, 12, 13), (8, 15, 17), (7, 24, 25), (9, 40, 41), (20, 21, 29)])
    name, v = r.choice([("sin θ", Fraction(a, c)), ("cos θ", Fraction(b, c)), ("tan θ", Fraction(a, b))])
    return (f"In a right-angled triangle, the side opposite θ is {a}, the adjacent side is {b} and the hypotenuse is {c}. Find {name}.", num(v),
            [num(x) for x in (Fraction(a, c), Fraction(b, c), Fraction(a, b), Fraction(b, a), Fraction(c, a))], "Use SOH-CAH-TOA.")

@calc("math geo")
def bearing_back(r):
    b = ni(r, 10, 350)
    if b == 180: b = 185
    v = (b + 180) % 360
    return (f"The bearing of Q from P is {b:03d}°. What is the bearing of P from Q?", f"{v:03d}°",
            [f"{(360 - b) % 360:03d}°", f"{(b + 90) % 360:03d}°", f"{(v + 10) % 360:03d}°", f"{(v - 20) % 360:03d}°"], "Add or subtract 180°.")

@calc("math", True)
def gradient(r):
    x1, y1, m, d = ni(r, 0, 6), ni(r, 0, 9), ni(r, 2, 7), ni(r, 1, 5)
    return out(f"Find the gradient of the line through ({x1}, {y1}) and ({x1 + d}, {y1 + m * d}).", m, "Gradient = change in y ÷ change in x.", extra=[Fraction(1, m)])

@calc("math", True)
def midpoint(r):
    a, b, c, d = [2 * ni(r, 0, 9) for _ in range(4)]
    f = lambda x, y: f"({x}, {y})"; x, y = (a + c) // 2, (b + d) // 2
    return (f"Find the midpoint of the line joining ({a}, {b}) and ({c}, {d}).", f(x, y), [f(x + 1, y), f(x, y + 1), f(a + c, b + d), f(y, x), f(x + 2, y + 2)], "Average the coordinates.")

@calc("math", True)
def derivative(r):
    a, n = ni(r, 2, 9), ni(r, 3, 7)
    return (f"Differentiate y = {a}x^{n} with respect to x.", f"{a * n}x^{n - 1}",
            [f"{a}x^{n - 1}", f"{a * n}x^{n}", f"{a * (n - 1)}x^{n - 1}", f"{a * n}x^{n + 1}"], "Multiply by the power, then reduce it by one.")

@calc("math", True)
def definite_integral(r):
    b, k = ni(r, 2, 9), ni(r, 1, 6) * 2
    return out(f"Evaluate the integral of {k}x from x = 0 to x = {b}.", k * b * b // 2, f"[{k // 2}x²] from 0 to {b}.", extra=[k * b])

@calc("math", True)
def determinant(r):
    a, b, c, d = ni(r, 3, 9), ni(r, 1, 5), ni(r, 1, 5), ni(r, 3, 9); v = a * d - b * c
    return out(f"Find the determinant of the 2×2 matrix with rows ({a}, {b}) and ({c}, {d}).", v, "det = ad − bc.", extra=[a * d + b * c])

@calc("math", True)
def vector_magnitude(r):
    a, b, c = r.choice([(3, 4, 5), (6, 8, 10), (5, 12, 13), (8, 15, 17), (7, 24, 25), (9, 12, 15)]); s = r.choice(["", "−"])
    return out(f"Find the magnitude of the vector {s}{a}i + {b}j.", c, "√(x²+y²).", extra=[a + b])

# Statistics, probability, sets
@calc("math eco geo")
def mean(r):
    xs = [ni(r, 4, 40) for _ in range(5)]; xs[4] += (-sum(xs)) % 5
    return out(f"Find the mean of {', '.join(map(str, xs))}.", sum(xs) // 5, f"Total {sum(xs)} ÷ 5.", extra=[median(xs), sum(xs)])

@calc("math")
def median_value(r):
    xs = r.sample(range(2, 60), 7)
    return out(f"What is the median of {', '.join(map(str, xs))}?", median(xs), "Arrange in order and take the middle value.", extra=[xs[3]])

@calc("math")
def mode_value(r):
    xs = r.sample(range(2, 30), 4); m = xs[0]; data = xs + [m, m]; r.shuffle(data)
    return (f"State the mode of {', '.join(map(str, data))}.", str(m), [str(x) for x in xs[1:]] + ["3"], f"{m} occurs most often.")

@calc("math geo")
def data_range(r):
    xs = r.sample(range(5, 90), 6)
    return out(f"Determine the range of {', '.join(map(str, xs))}.", max(xs) - min(xs), "Range = highest − lowest.", extra=[max(xs) + min(xs)])

@calc("math")
def probability(r):
    a, b, c = ni(r, 2, 9), ni(r, 2, 9), ni(r, 2, 9); v = Fraction(a, a + b + c)
    return out(f"A bag holds {a} red, {b} blue and {c} green balls. What is the probability of picking a red ball?", v, f"{a}/{a + b + c}.", extra=[Fraction(a, b + c), 1 - v])

@calc("math")
def pie_angle(r):
    total = r.choice([36, 40, 60, 72, 90, 120, 180]); n = ni(r, 3, total // 2); v = n * 360 / total
    return out(f"In a class of {total}, {n} students walk to school. What angle represents them on a pie chart?", v, f"{n}/{total} × 360°.", unit="°", extra=[n * 100 / total])

@calc("math", True)
def permutations(r):
    n = ni(r, 4, 10); k = ni(r, 2, 3)
    return out(f"In how many ways can {k} different posts be filled from {n} candidates, one person per post?", math.perm(n, k), f"{n}P{k}.", extra=[math.comb(n, k), n ** k])

@calc("math", True)
def combinations(r):
    n = ni(r, 5, 12); k = ni(r, 2, 4)
    return out(f"How many committees of {k} can be chosen from {n} people?", math.comb(n, k), f"{n}C{k}.", extra=[math.perm(n, k)])

@calc("math")
def set_union(r):
    a, b, both = ni(r, 15, 40), ni(r, 15, 40), ni(r, 3, 12)
    return out(f"{a} students offer Biology, {b} offer Chemistry and {both} offer both. How many offer at least one of the two?", a + b - both, "n(A∪B) = n(A)+n(B)−n(A∩B).", extra=[a + b, a + b + both])

# Physics / basic science
@calc("phy sci")
def density(r):
    d, v = ni(r, 2, 19), ni(r, 4, 50)
    return out(f"A solid of mass {d * v} g has a volume of {v} cm³. Find its density.", d, "Density = mass/volume.", unit=" g/cm³", extra=[d * v * v])

@calc("phy sci spv")
def ohms_voltage(r):
    i, res = ni(r, 2, 12), ni(r, 3, 40)
    return out(f"A current of {i} A flows through a {res} Ω resistor. What is the potential difference across it?", i * res, "V = IR.", unit=" V", extra=[i + res])

@calc("phy spv")
def ohms_current(r):
    i, res = ni(r, 2, 15), ni(r, 4, 50)
    return out(f"What current flows when {i * res} V is applied across a {res} Ω resistor?", i, "I = V/R.", unit=" A")

@calc("phy spv")
def series_resistance(r):
    a, b, c = ni(r, 2, 30), ni(r, 2, 30), ni(r, 2, 30)
    return out(f"Resistors of {a} Ω, {b} Ω and {c} Ω are joined in series. Find the total resistance.", a + b + c, "Series resistances add.", unit=" Ω")

@calc("phy spv", True)
def parallel_resistance(r):
    a, b = r.choice([(3, 6), (4, 12), (6, 12), (10, 15), (20, 30), (12, 24), (5, 20), (30, 60)]); k = ni(r, 1, 3); a, b = a * k, b * k
    return out(f"Find the effective resistance of {a} Ω and {b} Ω connected in parallel.", a * b / (a + b), "R = ab/(a+b).", unit=" Ω", extra=[a + b])

@calc("phy sci spv chg")
def electric_power(r):
    v, i = r.choice([5, 12, 24, 48, 220, 240]), ni(r, 2, 10)
    return out(f"A device draws {i} A from a {v} V supply. What is its power?", v * i, "P = IV.", unit=" W", extra=[v / i])

@calc("spv phy")
def energy_kwh(r):
    p, h, n = r.choice([40, 60, 100, 200, 500, 1500]), ni(r, 2, 12), ni(r, 2, 8)
    return out(f"{n} appliances rated {p} W each run for {h} hours. How many kWh of energy do they use?", n * p * h / 1000, "kWh = W × h / 1000.", unit=" kWh", extra=[n * p * h])

@calc("spv")
def battery_runtime(r):
    load, h = r.choice([60, 100, 120, 200]), ni(r, 3, 12); e = load * h
    return out(f"Ignoring losses, a battery bank storing {e:,} Wh supplies a {load} W load for how long?", h, "Time = energy/power.", unit=" hours")

@calc("spv")
def panel_count(r):
    w, n = r.choice([200, 250, 300, 400, 450]), ni(r, 3, 16)
    return out(f"How many {w} W solar panels are needed to give a {w * n:,} W array?", n, "Array power ÷ panel power.", unit=" panels")

@calc("phy sci")
def newton_force(r):
    m, a = ni(r, 2, 40), ni(r, 2, 12)
    return out(f"What force gives a {m} kg mass an acceleration of {a} m/s²?", m * a, "F = ma.", unit=" N", extra=[m + a])

@calc("phy sci")
def weight(r):
    m = ni(r, 4, 95)
    return out(f"Find the weight of a {m} kg body. (g = 10 m/s²)", 10 * m, "W = mg.", unit=" N", extra=[m])

@calc("phy sci ped")
def work_done(r):
    f, d = ni(r, 5, 90), ni(r, 2, 30)
    return out(f"A force of {f} N moves a load {d} m in its direction. How much work is done?", f * d, "W = Fd.", unit=" J", extra=[f / d])

@calc("phy sci ped")
def power_output(r):
    p, t = ni(r, 5, 90), ni(r, 2, 20)
    return out(f"A machine does {p * t} J of work in {t} s. What is its power?", p, "P = W/t.", unit=" W", extra=[p * t * t])

@calc("phy", True)
def kinetic_energy(r):
    m, v = ni(r, 2, 20) * 2, ni(r, 2, 20)
    return out(f"Calculate the kinetic energy of a {m} kg object moving at {v} m/s.", m * v * v // 2, "KE = ½mv².", unit=" J", extra=[m * v * v])

@calc("phy sci")
def potential_energy(r):
    m, h = ni(r, 2, 40), ni(r, 2, 30)
    return out(f"A {m} kg block is raised {h} m. Find the potential energy gained. (g = 10 m/s²)", 10 * m * h, "PE = mgh.", unit=" J", extra=[m * h])

@calc("phy", True)
def momentum(r):
    m, v = ni(r, 2, 90), ni(r, 2, 30)
    return out(f"What is the momentum of a {m} kg body travelling at {v} m/s?", m * v, "p = mv.", unit=" kg m/s", extra=[m * v * v / 2])

@calc("phy", True)
def final_velocity(r):
    u, a, t = ni(r, 0, 20), ni(r, 2, 9), ni(r, 2, 12)
    return out(f"A car starting at {u} m/s accelerates at {a} m/s² for {t} s. Find its final velocity.", u + a * t, "v = u + at.", unit=" m/s", extra=[a * t * t])

@calc("phy sci")
def pressure(r):
    p, a = ni(r, 20, 400), ni(r, 2, 15)
    return out(f"A force of {p * a:,} N acts on an area of {a} m². What pressure results?", p, "P = F/A.", unit=" Pa", extra=[p * a * a])

@calc("phy sci mus")
def wave_speed(r):
    f, w = ni(r, 5, 60) * 10, ni(r, 2, 12)
    return out(f"A wave has frequency {f} Hz and wavelength {w} m. Find its speed.", f * w, "v = fλ.", unit=" m/s", extra=[f / w])

@calc("phy")
def wave_period(r):
    f = r.choice([2, 4, 5, 8, 10, 20, 25, 40, 50, 100])
    return out(f"What is the period of a wave of frequency {f} Hz?", 1 / f, "T = 1/f.", unit=" s", extra=[f])

@calc("phy", True)
def heat_energy(r):
    m, c, t = ni(r, 2, 10), r.choice([400, 900, 4200]), ni(r, 5, 50)
    return out(f"How much heat raises the temperature of {m} kg of a substance (c = {c:,} J/kg K) by {t} K?", m * c * t, "Q = mcΔθ.", unit=" J", extra=[m * c])

@calc("phy sci geo fdn cat")
def celsius_to_f(r):
    c = 5 * ni(r, 1, 40)
    return out(f"Convert {c}°C to degrees Fahrenheit.", c * 9 // 5 + 32, "F = 9C/5 + 32.", unit="°F", extra=[c + 32, c * 9 / 5])

@calc("phy sci chm")
def to_kelvin(r):
    c = ni(r, -50, 300)
    return out(f"Express {c}°C in kelvin. (Use 273)", c + 273, "K = °C + 273.", unit=" K", extra=[abs(c - 273)])

@calc("phy", True)
def moment(r):
    f, d = ni(r, 5, 80), ni(r, 2, 9)
    return out(f"A force of {f} N acts {d} m from a pivot at right angles. Find its moment.", f * d, "Moment = force × perpendicular distance.", unit=" Nm", extra=[f / d])

@calc("phy")
def mechanical_advantage(r):
    e, ma = ni(r, 10, 80), ni(r, 2, 8)
    return out(f"An effort of {e} N lifts a load of {e * ma} N. What is the mechanical advantage?", ma, "MA = load/effort.", extra=[e * ma - e])

@calc("phy", True)
def efficiency(r):
    eff = r.choice([40, 50, 60, 70, 75, 80, 90]); i = ni(r, 2, 40) * 100
    return out(f"A machine takes in {i:,} J and gives out {i * eff // 100:,} J of useful work. Find its efficiency.", eff, "Output/input × 100.", unit="%", extra=[100 - eff])

@calc("phy", True)
def half_life(r):
    n, k, h = ni(r, 2, 20) * 64, ni(r, 2, 5), ni(r, 2, 15)
    return out(f"A {n:,} g radioactive sample has a half-life of {h} days. What mass remains after {h * k} days?", n / 2 ** k, f"{k} half-lives.", unit=" g", extra=[n / k])

# Chemistry
@calc("chm", True)
def moles_from_mass(r):
    name, mm = r.choice([("water (H₂O)", 18), ("carbon(IV) oxide (CO₂)", 44), ("sodium hydroxide (NaOH)", 40), ("calcium carbonate (CaCO₃)", 100), ("glucose (C₆H₁₂O₆)", 180)]); n = ni(r, 2, 9)
    return out(f"How many moles are in {mm * n} g of {name}? (molar mass {mm} g/mol)", n, "n = mass/molar mass.", unit=" mol")

@calc("chm", True)
def molar_mass(r):
    f, v, w = r.choice([("H₂SO₄", 98, "2(1)+32+4(16)"), ("CaCO₃", 100, "40+12+3(16)"), ("NaOH", 40, "23+16+1"), ("NH₃", 17, "14+3(1)"), ("CO₂", 44, "12+2(16)"), ("C₆H₁₂O₆", 180, "6(12)+12(1)+6(16)"), ("MgO", 40, "24+16"), ("HNO₃", 63, "1+14+3(16)")])
    return out(f"Calculate the molar mass of {f}. (H=1, C=12, N=14, O=16, Na=23, Mg=24, S=32, Ca=40)", v, f"{w} = {v}.", unit=" g/mol")

@calc("chm", True)
def concentration(r):
    c, v = ni(r, 2, 8), r.choice([2, 4, 5, 10])
    return out(f"{c * v} mol of solute is dissolved to make {v} dm³ of solution. Find the concentration.", c, "C = n/V.", unit=" mol/dm³", extra=[c * v * v])

@calc("chm", True)
def gas_volume(r):
    n = ni(r, 2, 15)
    return out(f"What volume does {n} mol of a gas occupy at s.t.p.? (molar volume 22.4 dm³)", n * 22.4, "V = n × 22.4.", unit=" dm³")

@calc("chm sci")
def neutrons(r):
    el, z, a = r.choice([("carbon", 6, 12), ("sodium", 11, 23), ("aluminium", 13, 27), ("chlorine", 17, 35), ("potassium", 19, 39), ("iron", 26, 56), ("fluorine", 9, 19), ("phosphorus", 15, 31), ("magnesium", 12, 24), ("nitrogen", 7, 14)])
    return out(f"An atom of {el} has mass number {a} and atomic number {z}. How many neutrons does it have?", a - z, "Neutrons = A − Z.", extra=[a, z, a + z])

@calc("chm", True)
def boyle(r):
    p, v, k = ni(r, 1, 9) * 100, ni(r, 2, 20), ni(r, 2, 5)
    return out(f"A gas occupies {v * k} dm³ at {p} kPa. At constant temperature, what is its volume at {p * k} kPa?", v, "P₁V₁ = P₂V₂.", unit=" dm³", extra=[v * k * k])

@calc("chm", True)
def charles(r):
    v, t, k = ni(r, 2, 20), r.choice([100, 150, 200, 300]), ni(r, 2, 4)
    return out(f"A gas has volume {v} dm³ at {t} K. At constant pressure, find its volume at {t * k} K.", v * k, "V₁/T₁ = V₂/T₂.", unit=" dm³", extra=[v / k])

@calc("chm", True)
def percent_composition(r):
    f, e, part, mm = r.choice([("H₂O", "oxygen", 16, 18), ("CO₂", "carbon", 12, 44), ("CaCO₃", "calcium", 40, 100), ("NaOH", "sodium", 23, 40), ("MgO", "magnesium", 24, 40), ("NH₃", "nitrogen", 14, 17), ("SO₂", "sulphur", 32, 64), ("CH₄", "carbon", 12, 16)])
    return out(f"Find the percentage by mass of {e} in {f}, to 2 decimal places.", round(part * 100 / mm, 2), f"{part}/{mm} × 100.", unit="%", extra=[round((mm - part) * 100 / mm, 2)])

# Biology, health, agriculture, home economics, PE
@calc("bio sci agr")
def magnification(r):
    m, a = r.choice([10, 40, 100, 400]), ni(r, 2, 9)
    return out(f"A specimen {a} µm long appears {a * m:,} µm long in a drawing. What is the magnification?", m, "Image size ÷ actual size.", pre="×", extra=[a * m * a])

@calc("bio hed ped sci")
def heart_rate(r):
    b, s = ni(r, 15, 45), r.choice([10, 15, 20, 30])
    return out(f"A student counts {b} heartbeats in {s} seconds. What is the heart rate per minute?", b * 60 // s, "Scale to 60 seconds.", unit=" bpm", extra=[b * s])

@calc("ped hed fdn")
def bmi(r):
    h, v = r.choice([1.5, 1.6, 2.0]), ni(r, 18, 30); w = round(v * h * h, 2)
    return out(f"Calculate the body mass index of an adult weighing {num(w)} kg with height {h} m.", v, "BMI = mass/height².", unit=" kg/m²", extra=[round(w / h, 2)])

@calc("fdn cat bio")
def food_energy(r):
    c, p, f = ni(r, 10, 60), ni(r, 5, 30), ni(r, 2, 20); v = 4 * c + 4 * p + 9 * f
    return out(f"A meal has {c} g carbohydrate, {p} g protein and {f} g fat. Estimate its energy. (4, 4 and 9 kcal/g)", v, "4C + 4P + 9F.", unit=" kcal", extra=[4 * (c + p + f)])

@calc("cat fdn hmg")
def recipe_scale(r):
    s, g, k = r.choice([4, 5, 6]), ni(r, 2, 12) * 50, ni(r, 3, 8)
    return out(f"A recipe for {s} people uses {g} g of rice. How much rice is needed for {s * k} people?", g * k, f"Multiply by {k}.", unit=" g", extra=[g * s])

@calc("agr lvs hrt")
def germination(r):
    n = r.choice([50, 100, 200, 400]); p = r.choice([60, 70, 75, 80, 85, 90, 95]); g = n * p // 100
    return out(f"{g} out of {n} seeds germinated. What is the germination percentage?", g * 100 / n, "Germinated/total × 100.", unit="%", extra=[100 - g * 100 / n])

@calc("agr hrt")
def plant_population(r):
    l, w, sx, sy = ni(r, 2, 10) * 10, ni(r, 1, 6) * 10, r.choice([0.5, 1, 2]), r.choice([1, 2])
    return out(f"How many plants fit on a {l} m × {w} m plot at {sx} m × {sy} m spacing?", l * w / (sx * sy), "Plot area ÷ area per plant.", unit=" plants", extra=[l * w])

@calc("agr lvs")
def feed_conversion(r):
    gain, fcr = ni(r, 2, 40), r.choice([2, 3, 4, 5])
    return out(f"Animals ate {gain * fcr} kg of feed and gained {gain} kg. What is the feed conversion ratio?", fcr, "Feed ÷ weight gain.")

@calc("agr lvs")
def mortality(r):
    n, d = r.choice([100, 200, 400, 500]), ni(r, 4, 40)
    return out(f"A farm stocked {n} birds and {d} died. Find the mortality rate.", d * 100 / n, "Deaths/stock × 100.", unit="%", extra=[d])

@calc("ped")
def running_speed(r):
    v, t = r.choice([4, 5, 6, 7, 8]), r.choice([25, 50, 100])
    return out(f"An athlete runs {v * t} m in {t} s. What is the average speed?", v, "Distance ÷ time.", unit=" m/s")

# Computing
@calc("dgt chg")
def kb_convert(r):
    n = ni(r, 2, 64)
    return out(f"How many kilobytes are in {n} MB? (1 MB = 1024 KB)", n * 1024, "Multiply by 1024.", unit=" KB", extra=[n * 1000, n * 8])

@calc("dgt")
def bits_in_bytes(r):
    n = ni(r, 12, 512)
    return out(f"How many bits make up {n} bytes?", n * 8, "1 byte = 8 bits.", unit=" bits", extra=[n / 8, n * 4])

@calc("dgt")
def download_time(r):
    speed, t = r.choice([2, 4, 8, 16]), ni(r, 5, 90)
    return out(f"A {speed * t} megabit file is downloaded at {speed} megabits per second. How long does it take?", t, "Size ÷ speed.", unit=" s", extra=[t * 8])

@calc("dgt")
def spreadsheet_sum(r):
    xs = [ni(r, 2, 60) for _ in range(4)]
    return out(f"Cells A1 to A4 hold {', '.join(map(str, xs))}. What does =SUM(A1:A4) return?", sum(xs), "SUM adds the range.", extra=[sum(xs) / 4, max(xs)])

@calc("dgt")
def spreadsheet_formula(r):
    a, b, c = ni(r, 2, 30), ni(r, 2, 12), ni(r, 2, 9)
    return out(f"If A1 = {a}, B1 = {b} and C1 = {c}, what does =A1+B1*C1 return?", a + b * c, "Multiplication is done first.", extra=[(a + b) * c])

@calc("dgt")
def loop_trace(r):
    s, n, k = ni(r, 0, 10), ni(r, 3, 9), ni(r, 2, 8)
    return out(f"total starts at {s}. A loop runs {n} times, adding {k} each time. What is total afterwards?", s + n * k, f"{s} + {n}×{k}.", extra=[n * k, s + k])

@calc("dgt", True)
def colour_count(r):
    n = ni(r, 2, 10)
    return out(f"How many different values can {n} bits represent?", 2 ** n, f"2^{n}.", extra=[2 * n, 2 ** n - 1])

# Accounting, commerce, economics, marketing
@calc("acc bus com")
def gross_profit(r):
    s = ni(r, 50, 250) * 1000; c = s - ni(r, 10, 45) * 1000
    return out(f"Net sales are ₦{s:,} and cost of goods sold is ₦{c:,}. What is the gross profit?", s - c, "Sales − COGS.", pre="₦", extra=[s + c])

@calc("acc bus")
def net_profit(r):
    g, e, i = ni(r, 60, 200) * 1000, ni(r, 10, 50) * 1000, ni(r, 2, 20) * 1000
    return out(f"Gross profit is ₦{g:,}, other income ₦{i:,} and expenses ₦{e:,}. Find the net profit.", g + i - e, "GP + income − expenses.", pre="₦", extra=[g - e - i])

@calc("acc bus com")
def owners_capital(r):
    a, l = ni(r, 80, 400) * 1000, ni(r, 20, 70) * 1000
    return out(f"Total assets are ₦{a:,} and liabilities ₦{l:,}. What is the owner's capital?", a - l, "Capital = Assets − Liabilities.", pre="₦", extra=[a + l])

@calc("acc")
def cost_of_sales(r):
    o, p, c = ni(r, 10, 40) * 1000, ni(r, 60, 150) * 1000, ni(r, 5, 30) * 1000
    return out(f"Opening stock ₦{o:,}, purchases ₦{p:,}, closing stock ₦{c:,}. Find the cost of goods sold.", o + p - c, "Opening + purchases − closing.", pre="₦", extra=[o + p + c])

@calc("acc", True)
def straight_line_dep(r):
    life, d, res = ni(r, 4, 10), ni(r, 5, 40) * 1000, ni(r, 2, 20) * 1000; cost = res + life * d
    return out(f"A machine costing ₦{cost:,} has a scrap value of ₦{res:,} and a life of {life} years. Find the annual straight-line depreciation.", d, "(Cost − scrap)/life.", pre="₦", extra=[cost / life])

@calc("acc", True)
def reducing_balance(r):
    c, p = ni(r, 1, 30) * 10000, r.choice([10, 20, 25]); v = c * (100 - p) ** 2 / 10000
    return out(f"An asset costing ₦{c:,} is depreciated at {p}% reducing balance. What is its book value after 2 years?", v, "Apply the rate to each year's opening value.", pre="₦", extra=[c - 2 * c * p / 100])

@calc("acc")
def petty_cash(r):
    fl, spent = ni(r, 5, 50) * 1000, ni(r, 10, 45) * 100
    return out(f"Under the imprest system the float is ₦{fl:,}. If ₦{spent:,} was spent, how much is reimbursed?", spent, "Reimbursement equals the amount spent.", pre="₦", extra=[fl - spent, fl])

@calc("acc", True)
def working_capital(r):
    cl, k = ni(r, 10, 80) * 1000, r.choice([2, 3, 4]); ca = cl * k
    return out(f"Current assets are ₦{ca:,} and current liabilities ₦{cl:,}. What is the working capital?", ca - cl, "CA − CL.", pre="₦", extra=[ca + cl])

@calc("acc", True)
def current_ratio(r):
    cl, k = ni(r, 10, 80) * 1000, r.choice([1.5, 2, 2.5, 3, 4]); ca = int(cl * k)
    return out(f"Find the current ratio when current assets are ₦{ca:,} and current liabilities ₦{cl:,}.", k, "CA ÷ CL.", unit=" : 1")

@calc("acc", True)
def partnership_share(r):
    a, b = r.sample(range(1, 6), 2); k = ni(r, 5, 60) * 1000
    return out(f"Partners X and Y share profits {a}:{b}. What is Y's share of ₦{(a + b) * k:,}?", b * k, f"{b}/{a + b} of the profit.", pre="₦", extra=[a * k])

@calc("com mkt bus eco acc")
def total_revenue(r):
    q, p = ni(r, 10, 90), ni(r, 15, 90) * 10
    return out(f"A firm sells {q} units at ₦{p:,} each. What is its total revenue?", q * p, "TR = P × Q.", pre="₦", extra=[q + p])

@calc("eco bus mkt acc", True)
def break_even(r):
    cm, units, v = ni(r, 2, 20) * 50, ni(r, 5, 50) * 10, ni(r, 2, 20) * 50
    return out(f"Fixed cost is ₦{cm * units:,}, price ₦{cm + v:,} and variable cost per unit ₦{v:,}. Find the break-even output.", units, "FC ÷ (P − VC).", unit=" units", extra=[cm * units / (cm + v)])

@calc("eco", True)
def average_cost(r):
    q, ac = ni(r, 5, 60), ni(r, 5, 90) * 10
    return out(f"The total cost of producing {q} units is ₦{q * ac:,}. What is the average cost?", ac, "AC = TC/Q.", pre="₦", extra=[q * ac - q])

@calc("eco", True)
def marginal_cost(r):
    t, mc, q = ni(r, 20, 90) * 100, ni(r, 2, 30) * 50, ni(r, 5, 30)
    return out(f"Total cost rises from ₦{t:,} to ₦{t + mc:,} when output rises from {q} to {q + 1} units. Find the marginal cost.", mc, "Change in TC per extra unit.", pre="₦", extra=[t + mc])

@calc("eco", True)
def price_elasticity(r):
    p, k = r.choice([5, 10, 20, 25]), r.choice([0.5, 1.5, 2, 3])
    return out(f"A {p}% price rise cuts quantity demanded by {num(p * k)}%. What is the price elasticity of demand (absolute value)?", k, "%ΔQ ÷ %ΔP.", extra=[round(1 / k, 2), p * k - p])

@calc("eco geo", True)
def population_density(r):
    d, a = ni(r, 20, 600), ni(r, 2, 50) * 10
    return out(f"{d * a:,} people live in an area of {a} km². Find the population density.", d, "Population ÷ area.", unit=" per km²")

@calc("eco geo", True)
def natural_increase(r):
    b, d = ni(r, 25, 48), ni(r, 6, 20)
    return out(f"A country's birth rate is {b} and death rate {d} per 1,000. What is the rate of natural increase per 1,000?", b - d, "Births − deaths.", extra=[b + d])

@calc("eco gov", True)
def labour_unemployment(r):
    lf, p = ni(r, 2, 80) * 100, r.choice([4, 5, 8, 10, 12, 20, 25])
    return out(f"A labour force of {lf:,} includes {lf * p // 100:,} unemployed people. Find the unemployment rate.", p, "Unemployed/labour force × 100.", unit="%", extra=[100 - p])

@calc("eco", True)
def trade_balance(r):
    x, m = ni(r, 200, 900), ni(r, 50, 190)
    return out(f"Visible exports are ₦{x} billion and visible imports ₦{m} billion. What is the balance of trade surplus?", x - m, "Exports − imports.", pre="₦", unit=" billion", extra=[x + m])

@calc("mkt bus com")
def commission(r):
    s, p = ni(r, 10, 200) * 1000, r.choice([2, 3, 5, 8, 10])
    return out(f"A sales agent earns {p}% commission. What does she earn on sales of ₦{s:,}?", s * p / 100, "Rate × sales.", pre="₦", extra=[s - s * p / 100])

@calc("com bus hmg")
def insurance_premium(r):
    v, p = ni(r, 2, 90) * 100000, r.choice([1, 2, 3, 5])
    return out(f"What annual premium is paid on property insured for ₦{v:,} at {p}%?", v * p / 100, "Sum insured × rate.", pre="₦")

@calc("mkt", True)
def market_share(r):
    t, p = ni(r, 2, 50) * 100, r.choice([5, 10, 15, 20, 25, 40])
    return out(f"A brand sells {t * p // 100:,} of the {t:,} units sold in a market. Find its market share.", p, "Brand sales/market sales × 100.", unit="%", extra=[100 - p])

@calc("hmg bus")
def budget_savings(r):
    inc, a, b = ni(r, 60, 200) * 1000, ni(r, 15, 35) * 1000, ni(r, 5, 20) * 1000
    return out(f"A family earns ₦{inc:,}, spends ₦{a:,} on food and ₦{b:,} on rent. How much remains?", inc - a - b, "Income − expenses.", pre="₦", extra=[inc - a, inc + a + b])

# Geography, technical drawing, music, textiles
@calc("geo tdr math")
def map_distance(r):
    s, cm = r.choice([25000, 50000, 100000, 200000]), ni(r, 2, 20)
    return out(f"On a 1:{s:,} map two towns are {cm} cm apart. What is the actual distance?", cm * s / 100000, "Multiply by the scale, then convert cm to km.", unit=" km", extra=[cm * s / 1000])

@calc("geo", True)
def local_time(r):
    lon, h = 15 * ni(r, 1, 9), ni(r, 1, 11)
    t = (h + lon // 15) % 24
    return (f"It is {h:02d}:00 at longitude 0°. What is the local time at {lon}°E?", f"{t:02d}:00",
            [f"{(h - lon // 15) % 24:02d}:00", f"{(t + 1) % 24:02d}:00", f"{(t - 1) % 24:02d}:00", f"{(t + 2) % 24:02d}:00"], "15° of longitude = 1 hour; east is ahead.")

@calc("geo")
def temperature_range(r):
    hi, lo = ni(r, 28, 42), ni(r, 12, 26)
    return out(f"A station records a maximum of {hi}°C and a minimum of {lo}°C. What is the daily temperature range?", hi - lo, "Max − min.", unit="°C", extra=[(hi + lo) / 2])

@calc("tdr")
def drawing_scale(r):
    s, mm = r.choice([2, 5, 10, 20, 50]), ni(r, 3, 60)
    return out(f"At a scale of 1:{s}, what length represents an actual dimension of {mm * s} mm?", mm, "Divide by the scale factor.", unit=" mm", extra=[mm * s * s])

@calc("mus")
def note_beats(r):
    name, b = r.choice([("semibreves", 4), ("minims", 2), ("crotchets", 1)]); n = ni(r, 2, 12)
    return out(f"How many crotchet beats are equal to {n} {name}?", n * b, f"Each is worth {b} crotchet beat(s).", unit=" beats", extra=[n * 8])

@calc("mus")
def tempo_time(r):
    bpm, mins = r.choice([60, 72, 90, 120, 144]), ni(r, 2, 8)
    return out(f"At a tempo of {bpm} beats per minute, how many beats occur in {mins} minutes?", bpm * mins, "Tempo × time.", unit=" beats")

@calc("fdg hmg")
def fabric_needed(r):
    m, n = r.choice([1.5, 2, 2.5, 3, 3.5]), ni(r, 3, 24)
    return out(f"One gown needs {m} m of fabric. How much fabric is needed for {n} gowns?", m * n, "Multiply.", unit=" m", extra=[m + n])

@calc("bty chm hmg")
def dilution(r):
    parts, ml = ni(r, 2, 9), ni(r, 2, 12) * 10
    return out(f"A product is mixed with water in the ratio 1:{parts}. How much water goes with {ml} ml of product?", ml * parts, "Water = parts × product.", unit=" ml", extra=[ml / parts])


# Which calculation tags each subject may draw on. Subjects not listed use text types only.
SUBJECT_TAGS = {
    "MTH": "math", "FMT": "math", "PHY": "phy", "CHM": "chm", "BIO": "bio", "ISC": "sci",
    "AGR": "agr", "LVS": "lvs agr", "HRT": "hrt agr", "DGT": "dgt", "CHG": "chg dgt", "SPV": "spv",
    "ACC": "acc", "BUS": "bus", "COM": "com", "ECO": "eco", "MKT": "mkt", "GEO": "geo", "TDR": "tdr",
    "PHE": "ped hed", "PED": "ped", "HED": "hed", "FDN": "fdn", "CAT": "cat", "HMG": "hmg",
    "MUS": "mus", "FDG": "fdg", "BTY": "bty", "GOV": "gov",
}

# ───────────────────────────── Text-based question types ─────────────────────────────
# Each takes (ctx, rng) and returns (question, answer, wrong_candidates, explanation, facts_used, url)
# or None when the lesson text cannot support it.

TEXT = []


def text_type(fn):
    TEXT.append((fn.__name__, fn))
    return fn


YEAR_RE = re.compile(r"\b(1[0-9]{3}|20[0-2][0-9])\b")
NUMBER_RE = re.compile(r"(?<![\w.,])(\d{1,3}(?:,\d{3})+|\d{1,3})(?![\w,]|\.\d)")
PROPER_RE = re.compile(r"(?<![.!?]\s)(?<=\s)([A-Z][a-z]{3,}(?:\s[A-Z][a-z]{3,})*)")
DEF_RE = re.compile(
    r"^(?:(?:A|An|The)\s+)?([A-Za-z][A-Za-z\- ]{2,40}?)\s+(?:is|are|refers to|means)\s+"
    r"((?:a|an|the|any|one of)\s.{25,170}?)\.$")
ACRO_RE = re.compile(r"\b((?:[A-Z][a-z]+[ \-](?:(?:of|and|for|the)\s)?){1,5}[A-Z][a-z]+)\s\(([A-Z]{2,6})\)")
LIST_RE = re.compile(r"\b([a-z]{4,})\ssuch as\s([A-Za-z\-]{3,}),\s([A-Za-z\-]{3,}),?\s(?:and|or)\s([A-Za-z\-]{3,})")
PRONOUNS = ("this", "these", "those", "it", "they", "he", "she", "there", "which", "its", "their", "his", "her",
            "such", "however", "therefore", "moreover", "furthermore", "also", "but", "and", "for example")
SKIP = ("isbn", "retrieved", "archived", "doi:", "http", "et al", "this article", "wikipedia", "chapter", "[", "{", "\\")
STOP = {"which", "their", "there", "these", "those", "other", "about", "between", "through", "because", "during",
        "including", "however", "several", "called", "within", "without", "although", "usually", "often", "became"}


class Sent:
    __slots__ = ("title", "text", "key", "url", "prev", "next")

    def __init__(self, title, text, url):
        self.title, self.text, self.url = title, text, url
        self.key = re.sub(r"\W+", "", text.lower())
        self.prev = self.next = None


def lesson_sentences(lesson: dict) -> list:
    title = re.sub(r"\s*\([^)]*\)\s*$", "", lesson.get("title", "")).strip()
    url = lesson.get("source_url", "")
    sents, prev = [], None
    for line in lesson.get("content", "").split("\n"):
        line = line.strip()
        if line.startswith("### Extended Curriculum Context:"):
            title = line.split(":", 1)[1].strip()
        if not line or line[0] in "=#":
            prev = None
            continue
        line = re.sub(r"\s*\([^()]*(?:[;/ˈː]|listen|born)[^()]*\)", "", line)  # pronunciation clutter
        prev = None
        for raw in re.split(r"(?<=[a-z0-9\)\"'][.!?])\s+(?=[A-Z\"])", line):
            s = raw.strip()
            low = s.lower()
            if (not 60 <= len(s) <= 220 or not s.endswith(".") or not s[0].isupper()
                    or any(x in low for x in SKIP) or s.count("(") != s.count(")")):
                prev = None
                continue
            obj = Sent(title, s, url)
            if prev:
                prev.next, obj.prev = obj, prev
            sents.append(obj)
            prev = obj
    return sents


def mask(sentence: str, title: str) -> str:
    out_ = re.sub(re.escape(title), "this subject", sentence, flags=re.I)
    return out_[0].upper() + out_[1:]


def standalone(s: str) -> bool:
    return not s.lower().startswith(PRONOUNS)


def keywords(s: str) -> list:
    return [w for w in re.findall(r"(?<![\w\-'])[a-z]{6,}(?![\w\-'])", s) if w not in STOP]


class Ctx:
    def __init__(self, sentences, used: set, rng):
        self.used = used
        self.all = sentences
        self.free = [s for s in sentences if s.key not in used and standalone(s.text)]
        rng.shuffle(self.free)
        self.by_title = {}
        for s in self.free:
            self.by_title.setdefault(s.title, []).append(s)
        self.defs = {}
        for s in sentences:
            m = DEF_RE.match(s.text)
            if m and standalone(s.text):
                term = m.group(1).strip()
                d = re.sub(re.escape(term), "it", m.group(2), flags=re.I)
                if len(term.split()) <= 4:
                    self.defs.setdefault(term.lower(), (term[0].upper() + term[1:], d, s))
        self.defs = list(self.defs.values())
        self.dated = [(s, int(m[0])) for s in self.free if len(m := YEAR_RE.findall(s.text)) == 1]
        self.vocab = list(dict.fromkeys(w for s in sentences for w in keywords(s.text)))
        self.names = list(dict.fromkeys(n for s in sentences for n in PROPER_RE.findall(s.text)))
        self.acros = list({a: (full, a, s) for s in sentences for raw, a in ACRO_RE.findall(s.text)
                           for full in [raw.removeprefix("The ")]
                           if "".join(w[0] for w in re.split(r"[ \-]", full) if w[0].isupper()) == a}.values())
        self.lists = [(m, s) for s in sentences for m in LIST_RE.findall(s.text)]

    # helpers
    def fresh_defs(self, rng, n):
        pool = [d for d in self.defs if d[2].key not in self.used]
        return rng.sample(pool, n) if len(pool) >= n and len(self.defs) >= max(4, n) else None

    def sibling(self, rng, n):
        groups = [g for g in self.by_title.values() if len(g) >= n]
        return rng.sample(rng.choice(groups), n) if groups else None

    def foreign(self, rng, title, n):
        pool = [s for s in self.free if s.title != title]
        return rng.sample(pool, n) if len(pool) >= n else None

    def one_per_year(self, rng, n):
        years = {}
        for s, y in rng.sample(self.dated, len(self.dated)):
            years.setdefault(y, s)
        return [(years[y], y) for y in rng.sample(list(years), n)] if len(years) >= n else None


def listing(items):
    return "\n".join(f"{label}. {item}" for label, item in zip(["I", "II", "III", "IV"], items))


COMBOS = ["I only", "II only", "Both I and II", "Neither I nor II"]


def combo(a, b):
    return "Both I and II" if a and b else "I only" if a else "II only" if b else "Neither I nor II"


def redated(rng, y):
    return str(y + rng.choice([-1, 1]) * rng.randint(7, 40))


def pairings(ctx, rng, n_pairs, n_wrong):
    """n_pairs (term, definition, sentence) triples, n_wrong of them given another term's definition."""
    chosen = ctx.fresh_defs(rng, n_pairs)
    if not chosen:
        return None
    bad = set(rng.sample(range(n_pairs), n_wrong))
    others = [d for d in ctx.defs if d[0] not in {c[0] for c in chosen}]
    if len(others) < n_wrong:
        return None
    swaps = iter(rng.sample(others, n_wrong))
    return [(t, next(swaps)[1] if i in bad else d, s, i not in bad) for i, (t, d, s) in enumerate(chosen)]


# ── Definitions ──
@text_type
def define_term(ctx, rng):
    if c := ctx.fresh_defs(rng, 1):
        t, d, s = c[0]
        return (f"Which of these best defines '{t}'?", d, [x[1] for x in ctx.defs if x[0] != t], f"{t}: {d}.", [s], s.url)

@text_type
def name_the_term(ctx, rng):
    if c := ctx.fresh_defs(rng, 1):
        t, d, s = c[0]
        return (f"Which term is described as {d}?", t, [x[0] for x in ctx.defs if x[0] != t], f"The term is {t}.", [s], s.url)

@text_type
def correct_pairing(ctx, rng):
    p = pairings(ctx, rng, 4, 3)
    if p:
        good = next(x for x in p if x[3])
        return ("Which term is correctly matched with its meaning?", f"{good[0]} – {good[1]}",
                [f"{t} – {d}" for t, d, _, ok in p if not ok], f"{good[0]} means {good[1]}.", [good[2]], good[2].url)

@text_type
def wrong_pairing(ctx, rng):
    p = pairings(ctx, rng, 4, 1)
    if p:
        bad = next(x for x in p if not x[3])
        return ("Which term is WRONGLY matched with its meaning?", f"{bad[0]} – {bad[1]}",
                [f"{t} – {d}" for t, d, _, ok in p if ok], f"That meaning does not belong to {bad[0]}.", [bad[2]], bad[2].url)

@text_type
def two_definitions(ctx, rng):
    p = pairings(ctx, rng, 2, rng.randint(0, 2))
    if p:
        body = listing([f"{t} is {d}." for t, d, _, _ in p])
        ans = combo(p[0][3], p[1][3])
        return (f"Consider these statements:\n{body}\nWhich is correct?", ans, COMBOS, f"Correct choice: {ans}.", [p[0][2], p[1][2]], p[0][2].url)

@text_type
def count_correct_definitions(ctx, rng):
    p = pairings(ctx, rng, 3, rng.randint(0, 3))
    if p:
        body = listing([f"{t} is {d}." for t, d, _, _ in p]); n = sum(x[3] for x in p)
        names = ["None", "Only one", "Only two", "All three"]
        return (f"How many of these definitions are correct?\n{body}", names[n], names, f"{names[n]} correct.", [x[2] for x in p], p[0][2].url)

@text_type
def match_three(ctx, rng):
    c = ctx.fresh_defs(rng, 3)
    if c:
        order = rng.sample(range(3), 3)
        left = "\n".join(f"{i + 1}. {c[i][0]}" for i in range(3))
        right = "\n".join(f"{'PQR'[j]}. {c[order[j]][1]}" for j in range(3))
        key = lambda perm: ", ".join(f"{i + 1}-{'PQR'[perm.index(i)]}" for i in range(3))
        perms = [[0, 1, 2], [0, 2, 1], [1, 0, 2], [1, 2, 0], [2, 0, 1], [2, 1, 0]]
        return (f"Match each term with its meaning:\n{left}\n{right}", key(order), [key(p) for p in perms],
                "; ".join(f"{t}: {d}" for t, d, _ in c), [x[2] for x in c], c[0][2].url)

def _term_puzzle(ctx, rng, clue_fn, prompt):
    if c := ctx.fresh_defs(rng, 1):
        t, d, s = c[0]
        clue = clue_fn(t, rng)
        if clue:
            return (prompt.format(clue=clue, d=d), t, [x[0] for x in ctx.defs if x[0] != t], f"The term is {t}.", [s], s.url)

@text_type
def first_letter_term(ctx, rng):
    return _term_puzzle(ctx, rng, lambda t, r: t[0], "A term beginning with '{clue}' means {d}. What is it?")

@text_type
def missing_vowels(ctx, rng):
    return _term_puzzle(ctx, rng, lambda t, r: re.sub(r"[aeiouAEIOU]", "_", t), "Complete the term '{clue}', which means {d}.")

@text_type
def anagram_term(ctx, rng):
    def scramble(t, r):
        if " " in t or len(t) < 5:
            return None
        letters = list(t.upper()); r.shuffle(letters)
        return "".join(letters)
    return _term_puzzle(ctx, rng, scramble, "Unscramble '{clue}' to get the term meaning {d}.")

@text_type
def letter_count_term(ctx, rng):
    return _term_puzzle(ctx, rng, lambda t, r: str(len(t.replace(" ", "").replace("-", ""))), "Which {clue}-letter term means {d}?")

@text_type
def blank_in_definition(ctx, rng):
    if c := ctx.fresh_defs(rng, 1):
        t, d, s = c[0]
        words = keywords(d)
        if words:
            w = rng.choice(words)
            return (f"Fill the gap in this definition: {t} is {d.replace(w, '________', 1)}.", w,
                    [v for v in ctx.vocab if v != w and v not in d], f"The missing word is '{w}'.", [s], s.url)

# ── Cloze ──
def _cloze(ctx, rng, pick, fmt):
    for s in ctx.free[:40]:
        words = [w for w in keywords(s.text) if s.text.count(w) == 1]
        got = pick(words, s)
        if got:
            blanked, ans, wrong = got
            return (fmt.format(s=blanked), ans, wrong, f"Original: {s.text}", [s], s.url)

@text_type
def cloze_keyword(ctx, rng):
    def pick(words, s):
        if words:
            w = rng.choice(words)
            return s.text.replace(w, "________", 1), w, [v for v in ctx.vocab if v not in s.text]
    return _cloze(ctx, rng, pick, "Complete the statement: {s}")

@text_type
def cloze_two_blanks(ctx, rng):
    def pick(words, s):
        if len(words) >= 2:
            a, b = sorted(rng.sample(words, 2), key=s.text.index)
            pool = [v for v in ctx.vocab if v not in s.text]
            if len(pool) >= 8:
                x, y, z, w = rng.sample(pool, 4)
                return (s.text.replace(a, "________", 1).replace(b, "________", 1), f"{a} … {b}",
                        [f"{b} … {a}", f"{a} … {x}", f"{y} … {b}", f"{z} … {w}"])
    return _cloze(ctx, rng, pick, "Which pair of words fills the two gaps in order? {s}")

@text_type
def cloze_first_letter(ctx, rng):
    def pick(words, s):
        if words:
            w = rng.choice(words)
            same = [v for v in ctx.vocab if v[0] == w[0] and v not in s.text]
            if len(same) >= 3:
                return s.text.replace(w, w[0] + "______", 1), w, same
    return _cloze(ctx, rng, pick, "Every option starts with the same letter. Which completes the sentence? {s}")

@text_type
def cloze_name(ctx, rng):
    for s in ctx.free:
        found = [n for n in PROPER_RE.findall(s.text) if n != s.title and s.text.count(n) == 1]
        if found:
            n = rng.choice(found)
            return (f"Which proper name belongs in the gap? {s.text.replace(n, '________', 1)}", n,
                    [x for x in ctx.names if x not in s.text], f"The name is {n}.", [s], s.url)

@text_type
def cloze_number(ctx, rng):
    for s in ctx.free:
        found = [n for n in NUMBER_RE.findall(s.text) if s.text.count(n) == 1 and int(n.replace(",", "")) > 1]
        if found:
            n = found[0]; v = int(n.replace(",", ""))
            return (f"Supply the missing figure: {NUMBER_RE.sub(lambda m: '____' if m[0] == n else m[0], s.text)}", n,
                    [f"{x:,}" for x in (v * 2, v + max(1, v // 4), max(0, v - max(1, v // 3)), v * 3)], f"The figure is {n}.", [s], s.url)

@text_type
def cloze_topic(ctx, rng):
    for s in ctx.free:
        if s.title.lower() in s.text.lower():
            others = [t for t in ctx.by_title if t != s.title]
            if len(others) >= 3:
                return (f"What is being referred to by the blank? {re.sub(re.escape(s.title), '________', s.text, flags=re.I)}",
                        s.title, others, f"The statement is about {s.title}.", [s], s.url)

# ── Topic recognition ──
@text_type
def topic_of_statement(ctx, rng):
    others = list(ctx.by_title)
    if len(others) >= 4 and ctx.free:
        s = ctx.free[0]
        return (f"Which topic is this statement about? \"{mask(s.text, s.title)}\"", s.title,
                [t for t in others if t != s.title], f"It comes from the lesson on {s.title}.", [s], s.url)

@text_type
def statement_for_topic(ctx, rng):
    if ctx.free:
        s = ctx.free[0]; f = ctx.foreign(rng, s.title, 3)
        if f:
            return (f"Which statement relates to {s.title}?", mask(s.text, s.title), [mask(x.text, x.title) for x in f],
                    f"The correct statement is from the lesson on {s.title}.", [s], s.url)

@text_type
def odd_statement(ctx, rng):
    g = ctx.sibling(rng, 3)
    if g and (f := ctx.foreign(rng, g[0].title, 1)):
        return (f"Three of these statements concern {g[0].title}. Which one does not?", mask(f[0].text, f[0].title),
                [mask(x.text, x.title) for x in g], f"It belongs to {f[0].title}.", f + g[:1], f[0].url)

@text_type
def common_topic(ctx, rng):
    g = ctx.sibling(rng, 2)
    if g and len(ctx.by_title) >= 4:
        t = g[0].title
        return (f"What do these two statements have in common?\n{listing([mask(x.text, t) for x in g])}", f"Both are about {t}",
                [f"Both are about {x}" for x in ctx.by_title if x != t], f"Both come from {t}.", g, g[0].url)

@text_type
def same_topic_pair(ctx, rng):
    g = ctx.sibling(rng, 2)
    f = ctx.foreign(rng, g[0].title, 2) if g else None
    if f:
        t = g[0].title
        body = "\n".join(f"{i}. {mask(x.text, x.title)}" for i, x in zip((1, 2, 3, 4), [g[0], f[0], g[1], f[1]]))
        if f[0].title != f[1].title:
            return (f"Which two statements are on {t}?\n{body}", "1 and 3", ["1 and 2", "2 and 4", "3 and 4", "1 and 4", "2 and 3"],
                    f"Statements 1 and 3 are from {t}.", g, g[0].url)

@text_type
def two_topic_claims(ctx, rng):
    if len(ctx.by_title) >= 3 and len(ctx.free) >= 2:
        a, b = ctx.free[0], ctx.free[1]
        truth = [rng.random() < .5, rng.random() < .5]
        labels = [s.title if ok else rng.choice([t for t in ctx.by_title if t != s.title]) for s, ok in zip((a, b), truth)]
        body = listing([f"\"{mask(s.text, s.title)}\" is about {l}." for s, l in zip((a, b), labels)])
        ans = combo(*truth)
        return (f"Which of these claims is correct?\n{body}", ans, COMBOS, f"Sources: {a.title}; {b.title}.", [a, b], a.url)

@text_type
def passage_title(ctx, rng):
    g = ctx.sibling(rng, 3)
    others = [t for t in ctx.by_title if g and t != g[0].title]
    if len(others) >= 3:
        passage = " ".join(mask(x.text, x.title) for x in g)
        return (f"Read the passage and choose the best title.\n\"{passage}\"", g[0].title, others, f"The passage is on {g[0].title}.", g, g[0].url)

def _passage(ctx, rng, ask, in_passage):
    g = ctx.sibling(rng, 5 if in_passage is False else 4)
    if not g:
        return None
    t = g[0].title
    if in_passage:
        f = ctx.foreign(rng, t, 3)
        if f:
            return (f"Passage: \"{g[0].text} {g[1].text}\"\n{ask}", g[1].text, [x.text for x in f], "Only this idea appears in the passage.", g[:2], g[0].url)
    else:
        f = ctx.foreign(rng, t, 1)
        if f:
            return (f"Passage: \"{' '.join(x.text for x in g[:3])}\"\n{ask}", f[0].text, [x.text for x in g[:3]], "This statement is not in the passage.", g[:3] + f, g[0].url)

@text_type
def passage_stated(ctx, rng):
    return _passage(ctx, rng, "Which point is stated in the passage?", True)

@text_type
def passage_not_stated(ctx, rng):
    return _passage(ctx, rng, "Which point is NOT stated in the passage?", False)

@text_type
def passage_frequent_word(ctx, rng):
    g = ctx.sibling(rng, 3)
    if g:
        counts = Counter(w for x in g for w in keywords(x.text.lower())).most_common()
        if len(counts) >= 4 and counts[0][1] > counts[1][1] and counts[0][1] >= 3:
            return (f"Which of these words occurs most often in the passage?\n\"{' '.join(x.text for x in g)}\"", counts[0][0],
                    [w for w, _ in counts[1:]], f"'{counts[0][0]}' appears {counts[0][1]} times.", g, g[0].url)

# ── Sentence structure ──
def _halves(s):
    parts = s.split(", ", 1) if ", " in s else None
    if not parts:
        w = s.split(); parts = [" ".join(w[:len(w) // 2]), " ".join(w[len(w) // 2:])]
    return parts if min(len(p) for p in parts) >= 25 else None

def _half(ctx, rng, first):
    cands = [(s, h) for s in ctx.free[:60] if (h := _halves(s.text))]
    if len(cands) >= 4:
        s, h = cands[0]
        keep, ans = (0, 1) if first else (1, 0)
        ask = "Choose the ending that completes this sentence" if first else "Choose the beginning that fits this ending"
        return (f"{ask}: \"{h[keep]} …\"" if first else f"{ask}: \"… {h[keep]}\"", h[ans], [c[1][ans] for c in cands[1:8]], f"Full sentence: {s.text}", [s], s.url)

@text_type
def sentence_ending(ctx, rng):
    return _half(ctx, rng, True)

@text_type
def sentence_beginning(ctx, rng):
    return _half(ctx, rng, False)

def _neighbour(ctx, rng, attr, ask):
    for s in ctx.free[:60]:
        n = getattr(s, attr)
        if n and n.key not in ctx.used:
            f = ctx.foreign(rng, s.title, 3)
            if f:
                return (f"{ask} \"{s.text}\"", n.text, [x.text for x in f], "These two sentences are consecutive in the lesson notes.", [s, n], s.url)

@text_type
def next_sentence(ctx, rng):
    return _neighbour(ctx, rng, "next", "In the lesson notes, which sentence comes immediately AFTER:")

@text_type
def previous_sentence(ctx, rng):
    return _neighbour(ctx, rng, "prev", "In the lesson notes, which sentence comes immediately BEFORE:")

@text_type
def reorder_sentences(ctx, rng):
    for s in ctx.free[:80]:
        if s.next and s.next.next:
            trio = [s, s.next, s.next.next]
            order = rng.sample(range(3), 3)
            body = "\n".join(f"{'PQR'[j]}. {trio[order[j]].text}" for j in range(3))
            ans = "".join("PQR"[order.index(i)] for i in range(3))
            return (f"Arrange these sentences as they appear in the lesson notes:\n{body}", ans,
                    ["PQR", "PRQ", "QPR", "QRP", "RPQ", "RQP"], f"Correct order: {ans}.", trio, s.url)

@text_type
def jumbled_words(ctx, rng):
    for s in ctx.free[:60]:
        head = s.text.split(",")[0].rstrip(".").split()[:8]
        if len(head) == 8:
            chunks = [" ".join(head[i:i + 2]) for i in range(0, 8, 2)]
            perms = [chunks[1:] + chunks[:1], chunks[::-1], [chunks[0], chunks[2], chunks[1], chunks[3]], chunks[2:] + chunks[:2]]
            shown = rng.sample(chunks, 4)
            return (f"Which arrangement of these phrases opens a sentence from the {s.title} notes correctly? {' / '.join(shown)}",
                    " ".join(chunks), [" ".join(p) for p in perms], f"Original: {s.text}", [s], s.url)

# ── Years and chronology ──
@text_type
def year_of_event(ctx, rng):
    if ctx.dated:
        s, y = rng.choice(ctx.dated)
        return (f"In what year? {s.text.replace(str(y), '____')}", str(y), [str(y + d) for d in (-12, -5, 6, 15)], f"The year is {y}.", [s], s.url)

@text_type
def event_in_year(ctx, rng):
    c = ctx.one_per_year(rng, 4)
    if c:
        f = lambda s, y: mask(s.text, s.title).replace(str(y), "[that year]")
        s, y = c[0]
        return (f"Which of these is associated with the year {y}?", f(s, y), [f(*x) for x in c[1:]], s.text, [s], s.url)

def _extreme(ctx, rng, fn, word):
    c = ctx.one_per_year(rng, 4)
    if c:
        hide = lambda s, y: s.text.replace(str(y), "____")
        s, y = fn(c, key=lambda x: x[1])
        return (f"Which of these events happened {word}?", hide(s, y), [hide(*x) for x in c if x[1] != y],
                "Years: " + ", ".join(str(x[1]) for x in c) + ".", [x[0] for x in c], s.url)

@text_type
def earliest_event(ctx, rng):
    return _extreme(ctx, rng, min, "EARLIEST")

@text_type
def latest_event(ctx, rng):
    return _extreme(ctx, rng, max, "MOST RECENTLY")

@text_type
def chronological_order(ctx, rng):
    c = ctx.one_per_year(rng, 3)
    if c:
        body = "\n".join(f"{'PQR'[i]}. {s.text.replace(str(y), '____')}" for i, (s, y) in enumerate(c))
        ans = "".join("PQR"[i] for i in sorted(range(3), key=lambda i: c[i][1]))
        return (f"Arrange from earliest to latest:\n{body}", ans, ["PQR", "PRQ", "QPR", "QRP", "RPQ", "RQP"],
                "Years: " + ", ".join(f"{'PQR'[i]} = {y}" for i, (_, y) in enumerate(c)), [s for s, _ in c], c[0][0].url)

@text_type
def years_between(ctx, rng):
    c = ctx.one_per_year(rng, 2)
    if c:
        (a, x), (b, y) = sorted(c, key=lambda t: t[1]); gap = y - x
        return (f"How many years separate these two events?\n{listing([a.text, b.text])}", str(gap),
                [str(v) for v in (gap + 5, gap + 10, abs(gap - 3), gap * 2, gap + 1)], f"{y} − {x} = {gap}.", [a, b], a.url)

def _ordinal(n):
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"

@text_type
def century_of_event(ctx, rng):
    if ctx.dated:
        s, y = rng.choice(ctx.dated); c = (y - 1) // 100 + 1
        return (f"In which century did this occur? {s.text.replace(str(y), '____')}", f"{_ordinal(c)} century",
                [f"{_ordinal(c + d)} century" for d in (-2, -1, 1, 2)], f"The year was {y}.", [s], s.url)

@text_type
def decade_of_event(ctx, rng):
    if ctx.dated:
        s, y = rng.choice(ctx.dated); d = y // 10 * 10
        return (f"In which decade does this fall? {s.text.replace(str(y), '____')}", f"{d}s",
                [f"{d + k}s" for k in (-30, -10, 10, 20)], f"The year was {y}.", [s], s.url)

@text_type
def before_or_after(ctx, rng):
    c = ctx.one_per_year(rng, 2)
    if c:
        pivot = rng.choice([1800, 1900, 1914, 1945, 1960, 1999])
        truth = [c[0][1] < pivot, c[1][1] < pivot]
        body = listing([f"{s.text.replace(str(y), '____')} (before {pivot})" for s, y in c])
        ans = combo(*truth)
        return (f"Which events happened before {pivot}?\n{body}", ans, COMBOS, f"Years: {c[0][1]} and {c[1][1]}.", [s for s, _ in c], c[0][0].url)

# ── Accuracy checking (altered figures) ──
def _alter(rng, s, y):
    new = redated(rng, y)
    return s.text.replace(str(y), new), new

@text_type
def spot_false_statement(ctx, rng):
    c = ctx.one_per_year(rng, 4)
    if c:
        s, y = c[0]; bad, _ = _alter(rng, s, y)
        return ("According to the lesson notes, which statement is FALSE?", bad, [x.text for x, _ in c[1:]], f"Correct version: {s.text}", [x for x, _ in c], s.url)

@text_type
def spot_true_statement(ctx, rng):
    c = ctx.one_per_year(rng, 4)
    if c:
        return ("According to the lesson notes, which statement is TRUE?", c[0][0].text, [_alter(rng, s, y)[0] for s, y in c[1:]],
                "The other statements carry altered years.", [x for x, _ in c], c[0][0].url)

@text_type
def correct_the_error(ctx, rng):
    if ctx.dated:
        s, y = rng.choice(ctx.dated); bad, new = _alter(rng, s, y)
        return (f"The year {new} below is incorrect. What should it be? \"{bad}\"", str(y), [str(y + d) for d in (-9, -4, 5, 11)], s.text, [s], s.url)

@text_type
def two_dated_claims(ctx, rng):
    c = ctx.one_per_year(rng, 2)
    if c:
        truth = [rng.random() < .5, rng.random() < .5]
        body = listing([s.text if ok else _alter(rng, s, y)[0] for (s, y), ok in zip(c, truth)])
        ans = combo(*truth)
        return (f"According to the lesson notes, which is accurate?\n{body}", ans, COMBOS, f"Correct years: {c[0][1]}, {c[1][1]}.", [s for s, _ in c], c[0][0].url)

@text_type
def count_accurate_claims(ctx, rng):
    c = ctx.one_per_year(rng, 3)
    if c:
        truth = [rng.random() < .5 for _ in c]
        body = listing([s.text if ok else _alter(rng, s, y)[0] for (s, y), ok in zip(c, truth)])
        names = ["None", "Only one", "Only two", "All three"]
        return (f"How many of these statements are accurate?\n{body}", names[sum(truth)], names,
                "Correct years: " + ", ".join(str(y) for _, y in c), [s for s, _ in c], c[0][0].url)

# ── Lists and abbreviations ──
def _from_list(ctx, rng):
    pool = [x for x in ctx.lists if x[1].key not in ctx.used]
    return rng.choice(pool) if pool else None

@text_type
def listed_example(ctx, rng):
    if x := _from_list(ctx, rng):
        (cat, *items), s = x
        return (f"Which of these is given as an example of {cat} in the {s.title} notes?", rng.choice(items),
                [v for v in ctx.vocab if v not in s.text], s.text, [s], s.url)

@text_type
def unlisted_example(ctx, rng):
    if x := _from_list(ctx, rng):
        (cat, *items), s = x
        other = [v for v in ctx.vocab if v not in s.text]
        if other:
            odd = rng.choice(other)
            return (f"The {s.title} notes list examples of {cat}. Which of these is NOT in that list?", odd, items, s.text, [s], s.url)

@text_type
def category_of_examples(ctx, rng):
    if x := _from_list(ctx, rng):
        (cat, *items), s = x
        return (f"{', '.join(items)} are mentioned together as examples of what?", cat,
                [v for v in ctx.vocab if v != cat and v.endswith("s") and v not in s.text], s.text, [s], s.url)

@text_type
def complete_the_series(ctx, rng):
    if x := _from_list(ctx, rng):
        (cat, a, b, c), s = x
        return (f"Complete the list from the notes: {cat} such as {a}, {b} and ________.", c,
                [v for v in ctx.vocab if v not in s.text], s.text, [s], s.url)

@text_type
def expand_abbreviation(ctx, rng):
    if len(ctx.acros) >= 4:
        full, a, s = rng.choice(ctx.acros)
        if s.key not in ctx.used:
            return (f"What does the abbreviation {a} stand for?", full, [f for f, b, _ in ctx.acros if b != a], f"{a} = {full}.", [s], s.url)

@text_type
def abbreviate_name(ctx, rng):
    if len(ctx.acros) >= 4:
        full, a, s = rng.choice(ctx.acros)
        if s.key not in ctx.used:
            return (f"Which abbreviation is used for '{full}'?", a, [b for _, b, _ in ctx.acros if b != a], f"{full} = {a}.", [s], s.url)

@text_type
def name_in_context(ctx, rng):
    for s in ctx.free:
        found = [n for n in PROPER_RE.findall(s.text) if n != s.title]
        if found:
            outside = [n for n in ctx.names if n not in s.text]
            return (f"Which name is mentioned together with this idea in the {s.title} notes? \"{PROPER_RE.sub('____', s.text)}\"",
                    found[0], outside, s.text, [s], s.url)

@text_type
def word_not_in_sentence(ctx, rng):
    for s in ctx.free:
        words = list(dict.fromkeys(keywords(s.text)))
        outside = [v for v in ctx.vocab if v not in s.text.lower()]
        if len(words) >= 3 and outside:
            w = rng.choice(outside)
            shown = s.text
            for x in rng.sample(words, 3):
                shown = shown.replace(x, "____", 1)
            kept = [x for x in words if x not in shown]
            if len(kept) >= 3:
                return (f"Three of these words fill the gaps below. Which one does NOT? \"{shown}\"", w, kept[:3], s.text, [s], s.url)

# ───────────────────────────── Assessment assembly ─────────────────────────────

def norm(text: str) -> str:
    return re.sub(r"\W+", "", text.lower())


def make_question(type_id, q, answer, wrongs, explanation, url, rng, used_q):
    wrongs = [w for w in dict.fromkeys(wrongs) if w and w.strip().lower() != answer.strip().lower()]
    if len(wrongs) < 3:
        return None
    opts = [answer] + rng.sample(wrongs, 3)
    if len({o.strip().lower() for o in opts}) != 4:
        return None
    # calculations are unique by wording; text stems can be generic, so include the answer
    key = norm(q) if not url else norm(q) + "|" + norm(answer)
    if key in used_q:
        return None
    used_q.add(key)
    rng.shuffle(opts)
    return {"type": type_id, "question": q, "options": opts, "answer": answer,
            "explanation": explanation, "source_url": url}


def build_assessment(sentences, code, class_level, count, used_q, used_facts, type_usage, seed):
    """At most one question per type. Types least used in this course are tried first."""
    rng = random.Random(f"{seed}|{code}|{class_level}")
    junior = class_level.upper().startswith("JSS")
    tags = set(SUBJECT_TAGS.get(code, "").split())
    calcs = [(tid, "calc", fn) for tid, t, senior, fn in CALC if t & tags and not (junior and senior)]
    texts = [(tid, "text", fn) for tid, fn in TEXT]
    for group in (calcs, texts):
        rng.shuffle(group)
        group.sort(key=lambda x: type_usage[x[0]])

    # Quantitative subjects lead with calculations (about 70%); others lead with text types
    calc_share = 0.7 if code in ("MTH", "FMT") else 0.4 if calcs else 0.0
    n_calc = min(len(calcs), round(count * calc_share))
    order = calcs[:n_calc] + texts + calcs[n_calc:]

    ctx = Ctx(sentences, used_facts, rng)
    questions = []
    for tid, kind, fn in order:
        if len(questions) >= count:
            break
        made = None
        for _ in range(8):
            if kind == "calc":
                q, a, wrongs, expl = fn(rng)
                made = make_question(tid, q, a, wrongs, expl, "", rng, used_q)
            else:
                got = fn(ctx, rng)
                if got:
                    q, a, wrongs, expl, facts, url = got
                    made = make_question(tid, q, a, wrongs, expl, url, rng, used_q)
                    if made:
                        keys = {s.key for s in facts}
                        used_facts.update(keys)
                        ctx.free = [s for s in ctx.free if s.key not in keys]
                        ctx.dated = [d for d in ctx.dated if d[0].key not in keys]
                        ctx.by_title = {}
                        for s in ctx.free:
                            ctx.by_title.setdefault(s.title, []).append(s)
                rng.shuffle(ctx.free)
            if made:
                break
        if made:
            type_usage[tid] += 1
            questions.append(made)
    rng.shuffle(questions)
    return questions


def build_course_assessments(course, used_q, used_facts, shortfalls):
    """Append-only assessment recovery. Existing questions are never replaced."""
    code, level = course["subject_code"], course.get("class", "JSS1")
    usage = Counter()
    per_module = [[s for l in m.get("lessons", []) for s in lesson_sentences(l)] for m in course.get("modules", [])]
    total_added = 0

    def append_missing(container, sentences, want, seed, label):
        nonlocal total_added
        existing = container.get("questions")
        if not isinstance(existing, list):
            existing = []
            container["questions"] = existing
        missing = max(0, want - len(existing))
        if missing:
            additions = build_assessment(sentences, code, level, missing, used_q, used_facts, usage, seed)
            # Guard against any collision with the already-present array.
            existing_keys = {norm(q.get("question", "")) + "|" + norm(q.get("answer", "")) for q in existing}
            fresh = []
            for q in additions:
                key = norm(q.get("question", "")) + "|" + norm(q.get("answer", ""))
                if key not in existing_keys:
                    fresh.append(q)
                    existing_keys.add(key)
            existing.extend(fresh)
            total_added += len(fresh)
        if len(existing) < want:
            shortfalls.append(f"{course['course_title']} ({level}) {label}: {len(existing)}/{want}")

    for i, (m, sents) in enumerate(zip(course.get("modules", []), per_module), 1):
        test = m.setdefault("test", {})
        append_missing(test, sents, TEST_Q_COUNT, f"recover-m{m.get('number', i)}", f"module {i}")

    exam = course.setdefault("final_exam", {})
    all_sents = [s for group in per_module for s in group]
    append_missing(exam, all_sents, EXAM_Q_COUNT, "recover-exam", "final exam")
    return total_added, set(usage)


def compare_all_courses(courses: list, out_dir: Path):
    rows, topic_counter = [], Counter()
    for c in courses:
        mods = c.get("modules", [])
        lessons = [l for m in mods for l in m.get("lessons", [])]
        words = sum(len((l.get("lesson_notes") or l.get("content") or "").split()) for l in lessons)
        avg = round(words / len(lessons), 1) if lessons else 0.0
        test_qs = sum(len(m.get("test", {}).get("questions", [])) for m in mods)
        exam_qs = len(c.get("final_exam", {}).get("questions", []))
        topic_counter.update(t for m in mods for t in m.get("topics", []))
        score = (min(40.0, len(lessons) / 36 * 40) + min(35.0, avg / TARGET_WORDS * 35)
                 + min(25.0, (test_qs + exam_qs) / 125 * 25))
        rows.append({"class": c.get("class", ""), "subject_code": c.get("subject_code", ""),
                     "course_title": c.get("course_title", ""), "lessons": len(lessons), "total_words": words,
                     "avg_words_per_lesson": avg, "module_test_questions": test_qs,
                     "final_exam_questions": exam_qs, "nerdc_compliance_score": round(score, 1)})
    rows.sort(key=lambda r: (-r["nerdc_compliance_score"], r["class"], r["course_title"]))
    n_lessons = sum(r["lessons"] for r in rows)
    report = {"total_courses": len(rows), "total_lessons": n_lessons,
              "total_words": sum(r["total_words"] for r in rows),
              "overall_avg_words": round(sum(r["total_words"] for r in rows) / max(1, n_lessons), 1),
              "total_questions": sum(r["module_test_questions"] + r["final_exam_questions"] for r in rows),
              "top_shared_nerdc_topics": topic_counter.most_common(20), "courses": rows}
    safe_write_json(out_dir / "course_comparison_report.json", report)
    md = ["# NERDC 2025/2026 Cross-Course Comparison Report",
          f"- **Total Courses Evaluated:** {len(rows)}", f"- **Total Lessons:** {n_lessons:,}",
          f"- **Overall Average Depth:** {report['overall_avg_words']} words/lesson",
          f"- **Total Assessment Questions:** {report['total_questions']:,}", "",
          "| Class | Code | Course Title | Lessons | Avg Words | Test Qs | Exam Qs | NERDC Score |",
          "| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: |"]
    md += [f"| {r['class']} | {r['subject_code']} | {r['course_title']} | {r['lessons']} | {r['avg_words_per_lesson']} | "
           f"{r['module_test_questions']} | {r['final_exam_questions']} | {r['nerdc_compliance_score']}% |" for r in rows]
    (out_dir / "course_comparison_report.md").write_text("\n".join(md), encoding="utf-8")


def main():
    global LIMITER
    p = argparse.ArgumentParser(description="NERDC 2025/2026 Turbo Builder & Comparator")
    p.add_argument("--workers", type=int, default=8, help="Concurrent download threads")
    p.add_argument("--rate", type=float, default=2.0, help="Wikipedia request rate per second")
    p.add_argument("--max-external-workers", type=int, default=6,
                   help="Concurrent workers used for open educational source research")
    p.add_argument("--refresh", action="store_true", help="Rebuild all lessons (originals are backed up)")
    p.add_argument("--refetch-wiki", action="store_true", help="Ignore the local Wikipedia cache and re-download")
    p.add_argument("--target-words", type=int, default=TARGET_WORDS)
    p.add_argument("--min-lessons", type=int, default=MIN_PER_MODULE, help="Lessons per module")
    p.add_argument("--out-dir", default=str(DEFAULT_OUT_DIR))
    p.add_argument("--compare-only", action="store_true")
    p.add_argument("--recover-shortfalls", action="store_true", help="Safely top up missing lessons/tests/exams without replacing existing content")
    p.add_argument("--recover-lessons-only", action="store_true", help="In recovery mode, add only missing lessons; leave all assessment data untouched")
    p.add_argument("--list-types", action="store_true", help="Print every question type and exit")
    args = p.parse_args()

    if args.list_types:
        for tid, tags, senior, _ in CALC:
            print(f"calc  {tid:28} {','.join(sorted(tags))}{'  (SS only)' if senior else ''}")
        for tid, _ in TEXT:
            print(f"text  {tid}")
        print(f"TOTAL: {len(CALC) + len(TEXT)} question types ({len(CALC)} calculation, {len(TEXT)} text)")
        return

    t0 = time.time()
    LIMITER = RateLimiter(args.rate)
    out_dir = Path(args.out_dir)
    files = sorted(out_dir.glob("*/*.json"))
    if not files:
        print(f"No course JSON files found in {out_dir}/")
        return
    courses = [json.loads(f.read_text(encoding="utf-8")) for f in files]
    if args.compare_only:
        compare_all_courses(courses, out_dir)
        print(f"Comparison reports updated in {time.time() - t0:.2f}s")
        return

    if args.recover_shortfalls:
        backup = out_dir.parent / f"{out_dir.name}_recovery_backup_{time.strftime('%Y%m%d_%H%M%S')}"
        shutil.copytree(out_dir, backup)
        print(f"Recovery backup: {backup}")

        needs, queries = Counter(), {}
        for c in courses:
            code = c["subject_code"]
            missing = sum(max(0, args.min_lessons - len(m.get("lessons", []))) for m in c.get("modules", []))
            needs[code] += missing
            qs = queries.setdefault(code, list(SUBJECT_QUERIES.get(code, [c["subject"]])))
            qs += [t for m in c.get("modules", []) for t in m.get("topics", []) if t not in qs]

        print(f"Preparing recovery research ({args.workers} threads; {len(OPEN_EDU_SOURCES)} external providers)...", flush=True)
        pools = build_pools({k: v for k, v in needs.items() if v}, queries, set(), args.workers, args.refetch_wiki, args.target_words)
        t_fetch = time.time() - t0

        # Lesson-only recovery deliberately does not inspect or mutate assessments.
        used_q, used_facts, shortfalls, used_types = set(), set(), [], set()
        if not args.recover_lessons_only:
            # Seed duplicate detection from every existing assessment question.
            for c in courses:
                for m in c.get("modules", []):
                    for q in m.get("test", {}).get("questions", []):
                        qkey = norm(q.get("question", "")) + ("|" + norm(q.get("answer", "")) if q.get("source_url") else "")
                        used_q.add(qkey)
                for q in c.get("final_exam", {}).get("questions", []):
                    qkey = norm(q.get("question", "")) + ("|" + norm(q.get("answer", "")) if q.get("source_url") else "")
                    used_q.add(qkey)

        total_added_q = total_added_l = 0
        for idx, c in enumerate(courses):
            pool = pools.get(c["subject_code"], [])
            junior = c.get("class", "JSS1").upper().startswith("JSS")
            usable = [a for a in pool if not (junior and any(b in a["title"].lower() for b in JSS_BLOCKED_TERMS))]
            before_ids = {id(a) for a in usable}
            added = build_lessons(c, usable, args.min_lessons, args.target_words)
            consumed = before_ids - {id(a) for a in usable}
            pool[:] = [a for a in pool if id(a) not in consumed]
            total_added_l += added

            # Default recovery can append missing assessment questions. Lesson-only mode
            # leaves every assessment object byte-for-byte represented in the loaded JSON.
            if not args.recover_lessons_only:
                n, types = build_course_assessments(c, used_q, used_facts, shortfalls)
                total_added_q += n
                used_types |= types
            safe_write_json(files[idx], c)

            for mi, m in enumerate(c.get("modules", []), 1):
                if len(m.get("lessons", [])) < args.min_lessons:
                    shortfalls.append(f"{c['course_title']} ({c.get('class','')}) module {mi}: {len(m.get('lessons', []))}/{args.min_lessons} lessons")

        compare_all_courses(courses, out_dir)
        report = out_dir / "shortfalls.txt"
        if shortfalls:
            report.write_text("\n".join(shortfalls), encoding="utf-8")
        elif report.exists():
            report.unlink()
        if args.recover_lessons_only:
            print(f"\nLESSON RECOVERY DONE in {time.time()-t0:.1f}s (research {t_fetch:.1f}s) | {len(files)} courses | +{total_added_l} lessons")
        else:
            print(f"\nRECOVERY DONE in {time.time()-t0:.1f}s (research {t_fetch:.1f}s) | {len(files)} courses | +{total_added_l} lessons | +{total_added_q} questions | {len(used_types)} question types used")
        print(f"Remaining shortfalls: {len(shortfalls)} (see {report})")
        if args.recover_lessons_only:
            print("Assessment data was not modified. Existing lessons were retained; only missing lessons were added.")
        else:
            print("Existing lessons and assessment questions were retained; recovery mode does not run the full rebuild/deduplication pass.")
        return

    backup = out_dir.parent / f"{out_dir.name}_backup_{time.strftime('%Y%m%d_%H%M%S')}"
    shutil.copytree(out_dir, backup)
    print(f"Backup of current courses: {backup}")

    # Strip old lessons (--refresh) or de-duplicate the ones we keep
    old_modules = [[list(m.get("lessons", [])) for m in c["modules"]] for c in courses]
    taken, dropped = set(), 0
    for c in courses:
        for m in c["modules"]:
            keep = []
            for l in ([] if args.refresh else m.get("lessons", [])):
                key = title_key(l["title"])
                if key in taken:
                    dropped += 1
                else:
                    taken.add(key)
                    keep.append(l)
            m["lessons"] = keep
    if dropped:
        print(f"Removed {dropped} repeated lessons; replacing them with new topics")

    needs, queries = Counter(), {}
    for c in courses:
        code = c["subject_code"]
        short = sum(max(0, args.min_lessons - len(m["lessons"])) for m in c["modules"])
        needs[code] += short
        qs = queries.setdefault(code, list(SUBJECT_QUERIES.get(code, [c["subject"]])))
        qs += [t for m in c["modules"] for t in m.get("topics", []) if t not in qs]

    print(f"Preparing research ({args.workers} threads; Wikipedia ≤{args.rate} req/s; "
          f"{len(OPEN_EDU_SOURCES)} external providers)...", flush=True)
    pools = build_pools({k: v for k, v in needs.items() if v}, queries, taken, args.workers, args.refetch_wiki, args.target_words)
    t_fetch = time.time() - t0

    junior_blocked = lambda a: any(b in a["title"].lower() for b in JSS_BLOCKED_TERMS)
    used_q, used_facts, shortfalls, used_types = set(), set(), [], set()
    total_qs = total_lessons = 0
    assigned = {title_key(l["title"]) for c in courses for m in c["modules"] for l in m["lessons"]}
    # Junior classes pick first so they get the gentler articles
    for idx in sorted(range(len(courses)), key=lambda i: courses[i].get("class", "")):
        c = courses[idx]
        pool = pools.get(c["subject_code"], [])
        junior = c.get("class", "JSS1").upper().startswith("JSS")
        usable = [a for a in pool if not (junior and junior_blocked(a))]
        before = {id(a) for a in usable}
        build_lessons(c, usable, args.min_lessons, args.target_words)
        consumed = before - {id(a) for a in usable}
        pool[:] = [a for a in pool if id(a) not in consumed]

        assigned |= {title_key(l["title"]) for m in c["modules"] for l in m["lessons"]}
        for mi, m in enumerate(c["modules"]):
            if len(m["lessons"]) < args.min_lessons:
                shortfalls.append(f"{c['course_title']} module {mi + 1}: {len(m['lessons'])}/{args.min_lessons} lessons")
                if args.refresh:  # top up from the originals, still without repeating a topic
                    for old in old_modules[idx][mi]:
                        key = title_key(old["title"])
                        if len(m["lessons"]) < args.min_lessons and key not in assigned:
                            m["lessons"].append(old)
                            assigned.add(key)
                            for other in pools.values():
                                other[:] = [a for a in other if title_key(a["title"]) != key]

        n, types = build_course_assessments(c, used_q, used_facts, shortfalls)
        total_qs += n
        used_types |= types
        total_lessons += sum(len(m["lessons"]) for m in c["modules"])
        safe_write_json(files[idx], c)

    compare_all_courses(courses, out_dir)
    print(f"\nDONE in {time.time() - t0:.1f}s (downloads {t_fetch:.1f}s) | {len(files)} courses | "
          f"{total_lessons} lessons | {total_qs} questions | {len(used_types)} question types used")
    if ERRORS:
        print("Network retries:", dict(ERRORS))
    report = out_dir / "shortfalls.txt"
    if shortfalls:
        report.write_text("\n".join(shortfalls), encoding="utf-8")
        print(f"{len(shortfalls)} shortfall notes remain (nothing was padded with repeats): {report}")
    elif report.exists():
        report.unlink()
        print("All previously reported shortfalls are resolved; removed stale shortfalls.txt")


if __name__ == "__main__":
    main()
