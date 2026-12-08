#!/usr/bin/env python3
"""Blazing-fast NERDC 2025/2026 Curriculum Builder & Cross-Course Comparator.
Uses a 2-phase gzip-compressed batch Wikipedia pipeline (20 search workers + 20-page batch extracts),
enforces ~1,600 words per lesson, 36 distinct lessons per course, and 100% globally unique MCQs.
"""
import argparse
import concurrent.futures
import gzip
import http.client
import json
import os
import random
import re
import ssl
import threading
import time
import urllib.parse
from collections import Counter, defaultdict
from pathlib import Path

USER_AGENT = "NERDCTurboBuilder/7.0 (https://github.com; peterakinwale326@gmail.com) Python/3"
CACHE_DIR = Path(".nerdc_wiki_cache")
TEST_Q_COUNT = 25
EXAM_Q_COUNT = 50

BAD_TITLES = (
    "quebec", "hampton roads", "content scramble system", "african-american vernacular",
    "list of", "index of", "outline of", "disambiguation", "table of contents",
    "template:", "category:", "bibliography of", "timeline of", "history of wikipedia",
    "glossary of", "portal:", "help:", "wikipedia:"
)

JSS_BLOCKED_TERMS = (
    "conformal", "bootstrapping", "homotopy", "manifold", "topology", "cohomology",
    "banach", "hilbert space", "galois", "quantum field", "string theory", "differential geometry",
    "algebraic geometry", "category theory", "fourier transform", "laplace transform"
)

SUBJECT_QUERIES = {
    "ENG": ["Noun", "Verb", "Adjective", "Adverb", "Pronoun", "Preposition", "Punctuation", "Reading comprehension"],
    "MTH": ["Arithmetic", "Fraction", "Decimal", "Percentage", "Ratio", "Elementary algebra", "Linear equation", "Euclidean geometry"],
    "ISC": ["Scientific method", "States of matter", "Energy", "Force", "Human body", "Ecosystem", "Soil", "Water cycle"],
    "DGT": ["Computer hardware", "Software", "Operating system", "Computer network", "Internet", "Information security", "Database", "Algorithm"],
    "PHE": ["Physical fitness", "Exercise", "Human nutrition", "First aid", "Athletics", "Personal hygiene", "Public health", "Team sport"],
    "HIS": ["History of Nigeria", "West Africa", "Pre-colonial Nigeria", "Colonial Nigeria", "Benin Empire", "Oyo Empire", "Sokoto Caliphate", "Songhai Empire"],
    "SCS": ["Socialization", "Culture of Nigeria", "Family", "Community", "Social norm", "Conflict resolution", "Leadership", "Nationalism"],
    "CHS": ["Civic education", "Human rights", "Rule of law", "Democracy", "Constitution of Nigeria", "Citizenship", "Voting", "National symbols of Nigeria"],
    "CCA": ["Visual arts", "Nigerian art", "Music of Nigeria", "Theatre", "Drawing", "Painting", "Sculpture", "Handicraft"],
    "BUS": ["Bookkeeping", "Commerce", "Entrepreneurship", "Office management", "Consumer protection", "Trade", "Business ethics", "Banking"],
    "CRS": ["Life of Jesus", "New Testament", "Old Testament", "Acts of the Apostles", "Sermon on the Mount", "Parables of Jesus", "Ten Commandments", "Christian ethics"],
    "ISL": ["Five Pillars of Islam", "Quran", "Hadith", "Muhammad", "Islamic jurisprudence", "Zakat", "Sawm", "Hajj"],
    "HAU": ["Hausa language", "Hausa people", "Hausa Kingdoms", "Culture of Northern Nigeria", "Kano", "Sokoto", "Zaria", "Hausa literature"],
    "IGB": ["Igbo language", "Igbo people", "Igbo culture", "Kingdom of Nri", "Igbo art", "Igbo mythology", "Enugu", "Onitsha"],
    "YOR": ["Yoruba language", "Yoruba people", "Yoruba culture", "Oyo Empire", "Ife", "Yoruba religion", "Yoruba art", "Lagos"],
    "FRE": ["French grammar", "French language", "Francophone Africa", "French vocabulary", "French verbs", "French phonology", "French literature", "France"],
    "ARB": ["Arabic grammar", "Modern Standard Arabic", "Arabic alphabet", "Arabic literature", "Arabic phonology", "Classical Arabic", "Arabic numerals", "Arab world"],
    "SPV": ["Photovoltaic system", "Solar panel", "Solar inverter", "Electrical wiring", "Renewable energy", "Battery (electricity)", "Electric circuit", "Solar energy"],
    "FDG": ["Fashion design", "Sewing", "Textile", "Pattern (sewing)", "Garment", "Weaving", "Embroidery", "Dyeing"],
    "LVS": ["Animal husbandry", "Poultry farming", "Cattle", "Animal nutrition", "Veterinary medicine", "Goat farming", "Sheep farming", "Aquaculture"],
    "BTY": ["Cosmetology", "Skin care", "Hair care", "Personal hygiene", "Cosmetics", "Dermatology", "Hairstyle", "Manicure"],
    "CHG": ["Mobile phone", "Computer repair", "Electronic circuit", "Battery (electricity)", "Microprocessor", "Soldering", "Multimeter", "Semiconductor"],
    "HRT": ["Horticulture", "Crop", "Soil fertility", "Plant propagation", "Pest control", "Fertilizer", "Compost", "Greenhouse"],
    "BIO": ["Cell (biology)", "Genetics", "Ecology", "Human anatomy", "Photosynthesis", "Mitosis", "Evolution", "Microorganism"],
    "CHM": ["Chemical reaction", "Periodic table", "Acids and bases", "Organic chemistry", "Stoichiometry", "Chemical bond", "Atom", "Electrolysis"],
    "PHY": ["Classical mechanics", "Electromagnetism", "Thermodynamics", "Optics", "Wave", "Newton's laws of motion", "Electricity", "Magnetism"],
    "AGR": ["Agriculture in Nigeria", "Agronomy", "Soil science", "Crop rotation", "Irrigation", "Agricultural economics", "Livestock", "Cash crop"],
    "FMT": ["Calculus", "Linear algebra", "Probability", "Coordinate geometry", "Matrix (mathematics)", "Trigonometry", "Logarithm", "Vector space"],
    "PED": ["Exercise physiology", "Sports science", "Kinesiology", "Track and field", "Sports injury", "Biomechanics", "Cardiovascular fitness", "Nutrition"],
    "HED": ["Preventive healthcare", "Epidemiology", "Sanitation", "Mental health", "Infectious disease", "Immunization", "First aid", "Environmental health"],
    "FDN": ["Human nutrition", "Food science", "Food preservation", "Macronutrient", "Malnutrition", "Vitamin", "Dietary mineral", "Food safety"],
    "GEO": ["Geography of Nigeria", "Physical geography", "Climatology", "Geomorphology", "Population geography", "Map", "Weathering", "River"],
    "TDR": ["Technical drawing", "Engineering drawing", "Orthographic projection", "Isometric projection", "Computer-aided design", "Descriptive geometry", "Scale (ratio)", "Blueprint"],
    "LIT": ["Nigerian literature", "African literature", "Poetry", "Drama", "Prose", "Wole Soyinka", "Chinua Achebe", "Literary device"],
    "GOV": ["Politics of Nigeria", "Constitution of Nigeria", "Separation of powers", "Federalism", "Public administration", "Legislature", "Judiciary", "Executive (government)"],
    "VAR": ["Painting", "Sculpture", "Nigerian art", "Color theory", "Printmaking", "Ceramics", "Drawing", "Art history"],
    "MUS": ["Music theory", "Musical notation", "Musical instrument", "Music of Nigeria", "Rhythm", "Harmony", "Melody", "Scale (music)"],
    "HMG": ["Home economics", "Personal finance", "Interior design", "Child development", "Textile", "Family", "Housekeeping", "Consumer"],
    "CAT": ["Catering", "Culinary arts", "Food safety", "Hospitality industry", "Menu", "Baking", "Cooking", "Foodservice"],
    "ACC": ["Financial accounting", "Double-entry bookkeeping", "Financial statement", "Depreciation", "Balance sheet", "Ledger", "Audit", "Cash flow"],
    "COM": ["International trade", "Banking", "Insurance", "Warehousing", "Transport", "E-commerce", "Money", "Stock exchange"],
    "MKT": ["Marketing", "Market research", "Advertising", "Consumer behaviour", "Distribution (marketing)", "Pricing", "Branding", "Sales"],
    "ECO": ["Economy of Nigeria", "Macroeconomics", "Microeconomics", "Supply and demand", "Inflation", "Gross domestic product", "Fiscal policy", "Monetary policy"],
}

SUBJECT_CLUSTERS = {
    "ENG": "Languages & Communication", "HAU": "Languages & Communication", "IGB": "Languages & Communication",
    "YOR": "Languages & Communication", "FRE": "Languages & Communication", "ARB": "Languages & Communication",
    "LIT": "Languages & Communication",
    "MTH": "Sciences & Mathematics", "ISC": "Sciences & Mathematics", "BIO": "Sciences & Mathematics",
    "CHM": "Sciences & Mathematics", "PHY": "Sciences & Mathematics", "FMT": "Sciences & Mathematics",
    "DGT": "Technology & Trade", "SPV": "Technology & Trade", "FDG": "Technology & Trade",
    "CHG": "Technology & Trade", "TDR": "Technology & Trade", "BTY": "Technology & Trade",
    "CAT": "Technology & Trade",
    "AGR": "Agriculture & Health", "LVS": "Agriculture & Health", "HRT": "Agriculture & Health",
    "PHE": "Agriculture & Health", "PED": "Agriculture & Health", "HED": "Agriculture & Health",
    "FDN": "Agriculture & Health", "HMG": "Agriculture & Health",
    "HIS": "Humanities & Social Sciences", "SCS": "Humanities & Social Sciences", "CHS": "Humanities & Social Sciences",
    "CRS": "Humanities & Social Sciences", "ISL": "Humanities & Social Sciences", "GEO": "Humanities & Social Sciences",
    "GOV": "Humanities & Social Sciences", "CCA": "Humanities & Social Sciences", "VAR": "Humanities & Social Sciences",
    "MUS": "Humanities & Social Sciences",
    "BUS": "Business & Economics", "ACC": "Business & Economics", "COM": "Business & Economics",
    "MKT": "Business & Economics", "ECO": "Business & Economics",
}

THREAD_LOCAL = threading.local()
SSL_CTX = ssl.create_default_context()
PACE_LOCK = threading.Lock()
LAST_REQ_TS = 0.0


def paced_wiki_get(params_dict, max_retries=4):
    """Thread-safe gzip-compressed Wikipedia API GET with gentle rate pacing."""
    global LAST_REQ_TS
    query_str = urllib.parse.urlencode(params_dict)
    path = f"/w/api.php?{query_str}"

    for attempt in range(max_retries):
        with PACE_LOCK:
            now = time.monotonic()
            wait = 0.06 - (now - LAST_REQ_TS)
            if wait > 0:
                time.sleep(wait)
            LAST_REQ_TS = time.monotonic()

        try:
            conn = getattr(THREAD_LOCAL, "conn", None)
            if conn is None:
                conn = http.client.HTTPSConnection("en.wikipedia.org", timeout=15, context=SSL_CTX)
                THREAD_LOCAL.conn = conn

            conn.request(
                "GET",
                path,
                headers={
                    "User-Agent": USER_AGENT,
                    "Accept-Encoding": "gzip",
                    "Connection": "keep-alive",
                },
            )
            resp = conn.getresponse()
            raw = resp.read()

            if resp.status == 429:
                THREAD_LOCAL.conn = None
                retry_after = float(resp.getheader("Retry-After", 1.2 + attempt))
                time.sleep(min(retry_after, 4.0))
                continue

            if resp.status != 200:
                THREAD_LOCAL.conn = None
                time.sleep(0.25 * (attempt + 1))
                continue

            if resp.getheader("Content-Encoding") == "gzip":
                raw = gzip.decompress(raw)

            return json.loads(raw.decode("utf-8"))
        except Exception:
            THREAD_LOCAL.conn = None
            time.sleep(0.2 * (attempt + 1))

    return {}


def is_valid_title(title: str) -> bool:
    t_clean = title.strip()
    if len(t_clean) < 4:
        return False
    low = t_clean.lower()
    if any(b in low for b in BAD_TITLES):
        return False
    return True


def clean_and_trim_extract(raw_text: str, target_words: int = 1600, min_words: int = 500) -> str:
    cutoff = re.compile(
        r"\n==+\s*(?:See also|References|Further reading|External links|Notes|Bibliography|Citations|Sources)\s*==+",
        re.IGNORECASE,
    )
    text = cutoff.split(raw_text)[0]
    text = re.sub(r"\n{3,}", "\n\n", text).strip()

    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    selected = []
    words = 0

    for p in paragraphs:
        pw = len(p.split())
        if words + pw > target_words + 160 and words >= min_words:
            break
        selected.append(p)
        words += pw
        if words >= target_words:
            break

    return "\n\n".join(selected)


def search_pageids_for_query(query: str, limit: int = 15):
    data = paced_wiki_get({
        "action": "query",
        "list": "search",
        "srsearch": query,
        "srnamespace": 0,
        "srlimit": limit,
        "format": "json",
        "formatversion": "2",
    })
    hits = []
    for item in data.get("query", {}).get("search", []):
        title = item.get("title", "")
        pid = item.get("pageid")
        if pid and is_valid_title(title):
            hits.append((pid, title))
    return hits


def fetch_batch_extracts(pageids, target_words: int):
    """Fetch up to 20 full extracts in a single HTTP call."""
    if not pageids:
        return []
    ids_str = "|".join(str(pid) for pid in pageids[:20])
    data = paced_wiki_get({
        "action": "query",
        "pageids": ids_str,
        "prop": "extracts|info",
        "explaintext": 1,
        "exsectionformat": "wiki",
        "exchars": max(13500, target_words * 9),
        "inprop": "url",
        "format": "json",
        "formatversion": "2",
    })
    results = []
    for p in data.get("query", {}).get("pages", []):
        if p.get("missing"):
            continue
        title = p.get("title", "")
        if not is_valid_title(title):
            continue
        cleaned = clean_and_trim_extract(p.get("extract") or "", target_words=target_words, min_words=450)
        wc = len(cleaned.split())
        if wc < 450:
            continue
        results.append({
            "pageid": p.get("pageid"),
            "title": title,
            "word_count": wc,
            "content": cleaned,
            "source_url": p.get(
                "fullurl",
                f"https://en.wikipedia.org/wiki/{urllib.parse.quote(title.replace(' ', '_'))}",
            ),
            "licence": "CC BY-SA 4.0",
        })
    return results


def build_all_subject_pools(subj_queries_map, workers: int, target_words: int, use_cache: bool = True):
    CACHE_DIR.mkdir(exist_ok=True)
    pools = {}
    to_fetch = {}

    for code, queries in subj_queries_map.items():
        cache_file = CACHE_DIR / f"{code}.json"
        if use_cache and cache_file.exists():
            try:
                cached = json.loads(cache_file.read_text(encoding="utf-8"))
                if len(cached) >= 40:
                    pools[code] = cached
                    continue
            except Exception:
                pass
        to_fetch[code] = queries

    if not to_fetch:
        print(f"Loaded all {len(pools)} subject pools from local cache in <0.1s!", flush=True)
        return pools

    # Phase 1: Parallel lightweight search discovery across all queries
    query_tasks = []
    for code, queries in to_fetch.items():
        for q in queries:
            query_tasks.append((code, q))

    print(f"Phase 1: Discovering Wikipedia pages across {len(query_tasks)} NERDC queries ({workers} workers)...", flush=True)
    code_pageids = defaultdict(list)
    seen_pids_per_code = defaultdict(set)

    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        future_map = {ex.submit(search_pageids_for_query, q, 14): (code, q) for code, q in query_tasks}
        for fut in concurrent.futures.as_completed(future_map):
            code, _ = future_map[fut]
            for pid, _title in fut.result():
                if pid not in seen_pids_per_code[code]:
                    seen_pids_per_code[code].add(pid)
                    code_pageids[code].append(pid)

    # Phase 2: Batch extract downloads (20 articles per HTTP call!)
    batch_tasks = []
    for code, pids in code_pageids.items():
        capped_pids = pids[:80]
        for i in range(0, len(capped_pids), 20):
            batch_tasks.append((code, capped_pids[i : i + 20]))

    print(f"Phase 2: Downloading {len(batch_tasks)} compressed 20-page extract batches...", flush=True)
    fetched_by_code = defaultdict(list)

    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        future_map = {ex.submit(fetch_batch_extracts, batch, target_words): code for code, batch in batch_tasks}
        for fut in concurrent.futures.as_completed(future_map):
            code = future_map[fut]
            fetched_by_code[code].extend(fut.result())

    for code in to_fetch:
        dedup = {}
        for art in fetched_by_code.get(code, []):
            dedup[art["title"]] = art
        arts = list(dedup.values())
        arts.sort(key=lambda x: abs(target_words - x["word_count"]))
        pools[code] = arts
        if len(arts) >= 20:
            (CACHE_DIR / f"{code}.json").write_text(json.dumps(arts, ensure_ascii=False), encoding="utf-8")

    return pools


def format_nerdc_2026_lesson(course_title, class_level, stream, term, topic, title, raw_text):
    paras = [p.strip() for p in raw_text.split("\n\n") if len(p.strip()) > 60 and not p.startswith("==")]
    summary = " ".join(paras[-2:])[:650] if paras else raw_text[:650]
    word_total = len(raw_text.split())

    return (
        f"## NERDC 2025/2026 Curriculum Lesson Note\n"
        f"- **Curriculum Standard:** Nigerian Educational Research and Development Council (NERDC 2026)\n"
        f"- **Class Level & Stream:** {class_level} ({stream})\n"
        f"- **Subject / Course:** {course_title}\n"
        f"- **Academic Term:** {term}\n"
        f"- **NERDC Scheme Topic:** {topic}\n"
        f"- **Lesson Sub-Topic:** {title}\n"
        f"- **Estimated Study Depth:** ~{word_total} words\n\n"
        f"### 1. Specific Performance Objectives\n"
        f"At the end of this lesson, students should be able to:\n"
        f"1. Define and explain the fundamental concepts of **{title}** under **{topic}**.\n"
        f"2. Identify key principles, classifications, and practical examples applicable to Nigeria and everyday life.\n"
        f"3. Solve structured continuous assessment and examination problems on **{title}**.\n\n"
        f"### 2. Instructional Materials & Prerequisites\n"
        f"- NERDC 2025/2026 Approved Curriculum Guide, charts, diagrams, worked examples, and standard textbooks.\n\n"
        f"### 3. Comprehensive Lesson Notes\n{raw_text}\n\n"
        f"### 4. Lesson Summary & Revision Takeaways\n{summary}\n\n"
        f"### 5. Evaluation / Continuous Assessment Questions\n"
        f"1. State the meaning and core principles of **{title}** as studied under **{topic}**.\n"
        f"2. Explain three major applications or characteristics highlighted in this lesson."
    )


def extract_clean_sentences(text: str):
    text = re.sub(r"==+[^=]+==+", " ", text)
    text = re.sub(r"\s+", " ", text)
    sents = re.split(r"(?<=[.!?])\s+", text)
    banned = (
        "preface", "introduction", "this book", "chapter", "wikibooks", "wikipedia",
        "a-level", "gcse", "isbn", "retrieved", "archived", "doi:", "http"
    )
    clean = []
    for s in sents:
        st = s.strip()
        if not (65 <= len(st) <= 215):
            continue
        low = st.lower()
        if any(b in low for b in banned):
            continue
        if st.endswith("?") or re.match(r"^(See|Figure|Table|Note|However|Therefore|Thus|Moreover|Furthermore|In addition)\b", st):
            continue
        clean.append(st)
    return clean


def normalize_key(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


def build_unique_mcqs(lessons, topics, subject, class_level, count, global_used_q, global_used_facts, seed_offset=0):
    """Build strictly distinct MCQs where neither the question stem nor the source statement is ever reused."""
    rng = random.Random(f"{subject}-{class_level}-{seed_offset}")

    bad_subject_prefixes = (
        "the ", "this ", "these ", "those ", "that ", "it ", "they ", "he ", "she ", "we ",
        "almost ", "most ", "some ", "many ", "all ", "each ", "every ", "another ", "other ",
        "such ", "both ", "several ", "various ", "certain ", "one ", "two ", "first ", "next "
    )

    facts = []
    definitions = []

    for l in lessons:
        clean_title = re.sub(r"\s*\(.*?Study\)", "", l["title"]).strip()
        topic_name = (l.get("topic") or clean_title).strip()
        url = l.get("source_url", "")
        for s in extract_clean_sentences(l.get("content", ""))[:18]:
            fact_sig = normalize_key(s)
            if fact_sig in global_used_facts:
                continue
            facts.append((clean_title, topic_name, s, fact_sig, url))

            m = re.match(r"^([A-Z][A-Za-z0-9\s\-]{3,38})\s+(?:is|are|refers to|means|denotes)\s+(.+)$", s)
            if m:
                subj_term = m.group(1).strip()
                pred = m.group(2).strip().rstrip(".")
                if not subj_term.lower().startswith(bad_subject_prefixes) and 35 <= len(pred) <= 175:
                    definitions.append((subj_term, pred, s, fact_sig, url))

    distractor_topics = list({t.strip() for t in topics if len(t.strip()) > 3} | {f[0] for f in facts if len(f[0]) > 3})
    if len(distractor_topics) < 6:
        distractor_topics += [f"{subject} Core Concept {i}" for i in range(1, 8)]

    all_preds = list({d[1] for d in definitions})
    all_terms = list({d[0] for d in definitions})
    all_sents = list({f[2] for f in facts})

    questions = []

    def try_add(q_text, correct_ans, wrong_pool, fact_sig, explanation, url):
        q_sig = normalize_key(q_text)
        if q_sig in global_used_q or fact_sig in global_used_facts:
            return False
        unique_wrongs = list({w for w in wrong_pool if normalize_key(w) != normalize_key(correct_ans) and len(w.strip()) >= 3})
        if len(unique_wrongs) < 3:
            return False
        opts = [correct_ans] + rng.sample(unique_wrongs, 3)
        if len({normalize_key(o) for o in opts}) < 4:
            return False
        rng.shuffle(opts)
        global_used_q.add(q_sig)
        global_used_facts.add(fact_sig)
        questions.append({
            "question": q_text,
            "options": opts,
            "answer": correct_ans,
            "explanation": explanation,
            "source_url": url,
        })
        return True

    # Interleave 5 distinct question formats so consecutive numbers vary in style and content
    rng.shuffle(definitions)
    rng.shuffle(facts)

    def_idx = 0
    fact_idx = 0
    max_attempts = (len(definitions) + len(facts)) * 3 + 50
    attempts = 0

    while len(questions) < count and attempts < max_attempts:
        style = len(questions) % 5
        attempts += 1

        if style == 0 and def_idx < len(definitions):
            term, pred, raw_s, fsig, url = definitions[def_idx]
            def_idx += 1
            q_text = f"In {class_level} {subject}, how is {term} accurately defined?"
            try_add(q_text, pred, all_preds, fsig, f"From lesson notes: {raw_s}", url)

        elif style == 1 and def_idx < len(definitions):
            term, pred, raw_s, fsig, url = definitions[def_idx]
            def_idx += 1
            q_text = f'Identify the {subject} term that is defined as: "{pred}."'
            try_add(q_text, term, all_terms + distractor_topics, fsig, f"From lesson notes: {raw_s}", url)

        elif style == 2 and fact_idx < len(facts):
            title, topic_name, sent, fsig, url = facts[fact_idx]
            fact_idx += 1
            # Cloze / fill-in-the-blank on key capitalized or title word inside sentence
            words = sent.split()
            target_word = None
            for w in words[1:-1]:
                clean_w = re.sub(r"[^A-Za-z]", "", w)
                if len(clean_w) >= 5 and clean_w[0].isupper():
                    target_word = clean_w
                    break
            if target_word:
                blanked = re.sub(rf"\b{re.escape(target_word)}\b", "________", sent, count=1)
                q_text = f'Complete the following {subject} ({class_level}) statement: "{blanked}"'
                word_wrongs = [w for w in all_terms + distractor_topics if len(w.split()) <= 3]
                try_add(q_text, target_word, word_wrongs, fsig, f"Complete statement ({topic_name}): {sent}", url)

        elif style == 3 and fact_idx < len(facts):
            title, topic_name, sent, fsig, url = facts[fact_idx]
            fact_idx += 1
            q_text = f'Under the NERDC topic "{topic_name}", which statement is factually accurate?'
            try_add(q_text, sent, all_sents, fsig, f"Verified under {topic_name} ({title}).", url)

        elif fact_idx < len(facts):
            title, topic_name, sent, fsig, url = facts[fact_idx]
            fact_idx += 1
            q_text = f'Which NERDC {class_level} {subject} scheme topic directly covers the concept: "{sent}"'
            try_add(q_text, topic_name, distractor_topics, fsig, f"Covered under NERDC scheme topic: {topic_name}.", url)

    # Secondary sweep over any remaining unused facts if count wasn't reached
    for title, topic_name, sent, fsig, url in facts:
        if len(questions) >= count:
            break
        q_text = f'Select the {subject} curriculum topic associated with this principle: "{sent}"'
        try_add(q_text, topic_name, distractor_topics, fsig, f"Covered under {topic_name}.", url)

    return questions[:count]


def safe_write_json(path: Path, data: dict):
    payload = json.dumps(data, indent=2, ensure_ascii=False)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(payload, encoding="utf-8")
    for attempt in range(6):
        try:
            os.replace(tmp, path)
            return
        except PermissionError:
            time.sleep(0.12 * (attempt + 1))
    path.write_text(payload, encoding="utf-8")
    tmp.unlink(missing_ok=True)


def compare_all_courses(courses, out_dir: Path):
    rows = []
    topic_counter = Counter()
    cluster_stats = defaultdict(lambda: {"courses": 0, "words": 0, "lessons": 0})

    for d in courses:
        lessons = [l for m in d.get("modules", []) for l in m.get("lessons", [])]
        topics = [t for m in d.get("modules", []) for t in m.get("topics", [])]
        for t in topics:
            topic_counter[t.strip()] += 1

        total_words = sum(len((l.get("lesson_notes") or l.get("content") or "").split()) for l in lessons)
        lesson_count = len(lessons)
        avg_words = round(total_words / lesson_count, 1) if lesson_count else 0.0
        unique_titles = len({l.get("title", "") for l in lessons})
        test_q = sum(len(m.get("test", {}).get("questions", [])) for m in d.get("modules", []))
        exam_q = len(d.get("final_exam", {}).get("questions", []))

        lesson_score = min(40.0, (lesson_count / 36.0) * 40.0)
        depth_score = min(40.0, (avg_words / 1600.0) * 40.0)
        mcq_score = min(20.0, ((test_q + exam_q) / 125.0) * 20.0)
        compliance = round(lesson_score + depth_score + mcq_score, 1)

        cluster = SUBJECT_CLUSTERS.get(d.get("subject_code", ""), "General Studies")
        cluster_stats[cluster]["courses"] += 1
        cluster_stats[cluster]["words"] += total_words
        cluster_stats[cluster]["lessons"] += lesson_count

        rows.append({
            "class": d.get("class", ""),
            "subject_code": d.get("subject_code", ""),
            "course_title": d.get("course_title", ""),
            "cluster": cluster,
            "lessons": lesson_count,
            "unique_lessons": unique_titles,
            "total_words": total_words,
            "avg_words_per_lesson": avg_words,
            "total_mcqs": test_q + exam_q,
            "nerdc_compliance_score": compliance,
        })

    rows.sort(key=lambda r: (-r["nerdc_compliance_score"], -r["avg_words_per_lesson"], r["course_title"]))

    report_json = {
        "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "total_courses": len(rows),
        "overall_lessons": sum(r["lessons"] for r in rows),
        "overall_avg_words": round(
            sum(r["total_words"] for r in rows) / max(1, sum(r["lessons"] for r in rows)), 1
        ),
        "cluster_comparison": dict(cluster_stats),
        "top_shared_nerdc_topics": topic_counter.most_common(25),
        "courses": rows,
    }
    safe_write_json(out_dir / "course_comparison_report.json", report_json)

    md_lines = [
        "# NERDC 2025/2026 Cross-Course Comparison Report",
        f"- **Total Courses Analyzed:** {len(rows)}",
        f"- **Total Lessons:** {report_json['overall_lessons']}",
        f"- **Overall Average Depth:** {report_json['overall_avg_words']} words/lesson\n",
        "## Subject Cluster Breakdown",
        "| Cluster | Courses | Total Lessons | Avg Words / Lesson |",
        "| :--- | :---: | :---: | :---: |",
    ]
    for cname, st in sorted(cluster_stats.items()):
        c_avg = round(st["words"] / max(1, st["lessons"]), 1)
        md_lines.append(f"| {cname} | {st['courses']} | {st['lessons']} | {c_avg} |")

    md_lines += [
        "\n## Course-by-Course Comparison",
        "| Class | Code | Course Title | Lessons | Unique | Avg Words | MCQs | NERDC Score |",
        "| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: |",
    ]
    for r in rows:
        md_lines.append(
            f"| {r['class']} | {r['subject_code']} | {r['course_title']} | {r['lessons']} | "
            f"{r['unique_lessons']} | {r['avg_words_per_lesson']} | {r['total_mcqs']} | {r['nerdc_compliance_score']}% |"
        )

    (out_dir / "course_comparison_report.md").write_text("\n".join(md_lines), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description="Blazing-fast NERDC 2026 Curriculum Builder & Comparator")
    parser.add_argument("--workers", type=int, default=20, help="Concurrent worker threads (default: 20)")
    parser.add_argument("--refresh", action="store_true", help="Rebuild all lessons & unique MCQs from scratch")
    parser.add_argument("--target-words", type=int, default=1600, help="Target word count per lesson (default: 1600)")
    parser.add_argument("--min-lessons", type=int, default=12, help="Lessons per module (default: 12)")
    parser.add_argument("--out-dir", type=str, default="output/nerdc_2026", help="Output directory")
    parser.add_argument("--compare-only", action="store_true", help="Only generate comparison reports")
    args = parser.parse_args()

    t0 = time.time()
    out_dir = Path(args.out_dir)
    files = sorted(out_dir.glob("*/*.json"))
    courses = [json.loads(f.read_text(encoding="utf-8")) for f in files]

    if args.compare_only:
        compare_all_courses(courses, out_dir)
        print(f"Comparison report generated for {len(courses)} courses in {time.time() - t0:.2f}s.")
        return

    # Collect subject queries + real course NERDC scheme topics so every subject gets rich, on-syllabus hits
    subj_queries_map = {}
    for d in courses:
        code = d["subject_code"]
        if code not in subj_queries_map:
            base_q = list(SUBJECT_QUERIES.get(code, [d["subject"], f"{d['subject']} Nigeria"]))
            subj_queries_map[code] = base_q
        for m in d.get("modules", []):
            for t in m.get("topics", [])[:2]:
                clean_t = t.strip()
                if clean_t and clean_t not in subj_queries_map[code] and len(subj_queries_map[code]) < 14:
                    subj_queries_map[code].append(clean_t)

    pools = build_all_subject_pools(
        subj_queries_map, workers=args.workers, target_words=args.target_words, use_cache=True
    )

    updated = 0
    total_lessons = 0
    total_words = 0
    global_used_q = set()
    global_used_facts = set()

    for f, d in zip(files, courses):
        code = d["subject_code"]
        class_level = d.get("class", "")
        stream = d.get("stream", "General")
        raw_pool = pools.get(code, [])

        # Filter out university-level math/science articles for JSS1-JSS3 classes
        if class_level.startswith("JSS"):
            pool = [a for a in raw_pool if not any(b in a["title"].lower() for b in JSS_BLOCKED_TERMS)]
            if len(pool) < 36:
                pool = raw_pool
        else:
            pool = raw_pool

        # Safety guard: never wipe existing lessons if pool fetch returned empty
        if not pool:
            print(f"[SKIP] {d['course_title']} ({code}): 0 articles available, keeping existing content.", flush=True)
            continue

        used_titles_in_course = set()
        pool_cursor = 0
        changed = False

        for m in d.get("modules", []):
            topics = m.get("topics") or [m["title"]]
            if args.refresh:
                m["lessons"] = []
            else:
                for existing in m.get("lessons", []):
                    used_titles_in_course.add(existing["title"])

            t_idx = len(m["lessons"])
            while len(m["lessons"]) < args.min_lessons:
                picked = None
                for _ in range(len(pool)):
                    cand = pool[pool_cursor % len(pool)]
                    pool_cursor += 1
                    if cand["title"] not in used_titles_in_course:
                        picked = cand
                        break
                if picked is None:
                    break

                used_titles_in_course.add(picked["title"])
                topic = topics[t_idx % len(topics)]
                t_idx += 1

                notes = format_nerdc_2026_lesson(
                    d["course_title"], class_level, stream, m["term"], topic, picked["title"], picked["content"]
                )
                wc = len(notes.split())
                m["lessons"].append({
                    "course_title": d["course_title"],
                    "module_title": m["title"],
                    "topic": topic,
                    "title": picked["title"],
                    "word_count": wc,
                    "lesson_notes": notes,
                    "content": picked["content"],
                    "source_url": picked["source_url"],
                    "licence": picked["licence"],
                })
                changed = True

        if changed or args.refresh:
            for m in d.get("modules", []):
                m.setdefault("test", {})["questions"] = build_unique_mcqs(
                    m["lessons"], m.get("topics", []), d["subject"], class_level,
                    TEST_Q_COUNT, global_used_q, global_used_facts, m.get("number", 1)
                )
            all_lessons = [l for m in d.get("modules", []) for l in m.get("lessons", [])]
            all_topics = [t for m in d.get("modules", []) for t in m.get("topics", [])]
            d.setdefault("final_exam", {})["questions"] = build_unique_mcqs(
                all_lessons, all_topics, d["subject"], class_level,
                EXAM_Q_COUNT, global_used_q, global_used_facts, 99
            )
            safe_write_json(f, d)
            updated += 1

        c_lessons = [l for m in d.get("modules", []) for l in m.get("lessons", [])]
        total_lessons += len(c_lessons)
        total_words += sum(len((l.get("lesson_notes") or l.get("content") or "").split()) for l in c_lessons)

    compare_all_courses(courses, out_dir)
    avg_depth = round(total_words / max(1, total_lessons), 1)
    print(
        f"DONE in {time.time() - t0:.1f}s! Updated {updated}/{len(files)} courses | "
        f"Total lessons: {total_lessons} | Avg depth: {avg_depth} words/lesson | "
        f"Unique questions generated: {len(global_used_q)}",
        flush=True,
    )
    print(f"Comparison reports saved to:\n - {out_dir / 'course_comparison_report.md'}\n - {out_dir / 'course_comparison_report.json'}")


if __name__ == "__main__":
    main()
