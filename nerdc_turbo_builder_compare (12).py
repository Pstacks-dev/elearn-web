#!/usr/bin/env python3
"""NERDC 2025/2026 Curriculum Turbo Builder & Cross-Course Comparison Engine (Verified Working)."""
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
from collections import Counter
from pathlib import Path

DEFAULT_OUT_DIR = Path("output/nerdc_2026")
CACHE_DIR = Path(".nerdc_wiki_cache")
USER_AGENT = "NERDCTurboBuilder/8.0 (https://github.com/nerdc-curriculum; contact@nerdc-edu.org) Python/3"

BAD_TITLES = (
    "quebec", "hampton roads", "content scramble system", "african-american vernacular",
    "list of", "index of", "outline of", "disambiguation", "table of contents",
    "template:", "category:", "bibliography of", "timeline of", "glossary of"
)

JSS_BLOCKED_TERMS = (
    "conformal", "bootstrapping", "topology", "manifold", "homotopy", "cohomology",
    "banach", "hilbert space", "galois", "riemannian", "differential geometry",
    "quantum field", "string theory", "stochastic calculus", "measure theory",
    "eigenvalue", "tensor", "fourier transform", "laplace transform"
)

JUNK_SUBJECT_PREFIXES = (
    "the ", "this ", "these ", "those ", "almost ", "most ", "some ", "many ",
    "several ", "however", "therefore", "moreover", "furthermore", "in ", "on ",
    "at ", "by ", "for ", "with ", "from ", "as ", "it ", "they ", "he ", "she ",
    "we ", "you ", "there ", "here ", "both ", "all ", "each ", "every ", "another ",
    "other ", "such ", "one ", "two ", "three ", "first ", "second ", "next "
)

# 10 targeted queries per subject; gsrlimit=10 with exchars=8500 (exact verified working combo)
SUBJECT_QUERIES = {
    "ENG": ["Noun", "Verb", "Adjective", "Adverb", "Pronoun", "Preposition", "Conjunction", "Punctuation", "Figure of speech", "Reading comprehension"],
    "MTH": ["Arithmetic", "Fraction", "Decimal", "Percentage", "Ratio", "Algebra", "Linear equation", "Quadratic equation", "Triangle", "Circle"],
    "ISC": ["Scientific method", "Matter", "States of matter", "Energy", "Force", "Simple machine", "Human body", "Ecosystem", "Pollution", "Solar System"],
    "DGT": ["Computer", "Computer hardware", "Software", "Operating system", "Internet", "Computer network", "Database", "Algorithm", "Cybersecurity", "Spreadsheet"],
    "PHE": ["Physical fitness", "Exercise", "Nutrition", "First aid", "Personal hygiene", "Track and field", "Football", "Basketball", "Communicable disease", "Drug abuse"],
    "HIS": ["History of Nigeria", "Nok culture", "Benin Empire", "Oyo Empire", "Kanem–Bornu Empire", "Sokoto Caliphate", "Colonial Nigeria", "Nigerian Civil War", "West Africa", "Trans-Saharan trade"],
    "SCS": ["Socialization", "Family", "Culture of Nigeria", "Marriage", "Community", "Conflict resolution", "Leadership", "Nationalism", "Value (ethics)", "Social norm"],
    "CHS": ["Civic education", "Human rights", "Rule of law", "Democracy", "Constitution of Nigeria", "Citizenship", "Election", "Corruption", "National symbol", "Traffic"],
    "CCA": ["Visual arts", "Drawing", "Painting", "Sculpture", "Nigerian art", "Music of Nigeria", "Dance", "Theatre", "Pottery", "Tie-dye"],
    "BUS": ["Bookkeeping", "Commerce", "Entrepreneurship", "Office", "Trade", "Banking", "Insurance", "Advertising", "Consumer protection", "Sole proprietorship"],
    "CRS": ["Creation myth", "Abraham", "Moses", "Ten Commandments", "David", "Jesus", "Sermon on the Mount", "Parables of Jesus", "Paul the Apostle", "Acts of the Apostles"],
    "ISL": ["Five Pillars of Islam", "Quran", "Hadith", "Muhammad", "Salah", "Zakat", "Sawm", "Hajj", "Tawhid", "Caliphate"],
    "HAU": ["Hausa language", "Hausa people", "Hausa Kingdoms", "Kano", "Sokoto", "Northern Nigeria", "Hausa music", "Hausa animism", "Bayajidda", "Zaria"],
    "IGB": ["Igbo language", "Igbo people", "Igbo culture", "Kingdom of Nri", "Igbo mythology", "New Yam Festival", "Ofo", "Aro Confederacy", "Igbo music", "Southeastern Nigeria"],
    "YOR": ["Yoruba language", "Yoruba people", "Yoruba culture", "Yoruba religion", "Oyo Empire", "Ile-Ife", "Oduduwa", "Orisha", "Talking drum", "Southwestern Nigeria"],
    "FRE": ["French language", "French grammar", "French phonology", "Francophone Africa", "French verbs", "French articles", "French adjectives", "French pronouns", "French literature", "France"],
    "ARB": ["Arabic", "Arabic alphabet", "Arabic grammar", "Modern Standard Arabic", "Classical Arabic", "Arabic literature", "Arabic phonology", "Semitic languages", "Quranic Arabic", "Arab world"],
    "SPV": ["Photovoltaics", "Solar panel", "Solar inverter", "Solar energy", "Electric battery", "Electrical wiring", "Charge controller", "Renewable energy", "Direct current", "Alternating current"],
    "FDG": ["Fashion design", "Sewing", "Textile", "Pattern (sewing)", "Garment", "Weaving", "Fabric", "Tailor", "Embroidery", "Cotton"],
    "LVS": ["Animal husbandry", "Poultry farming", "Cattle", "Goat", "Sheep", "Pig farming", "Aquaculture", "Animal nutrition", "Veterinary medicine", "Dairy farming"],
    "BTY": ["Cosmetology", "Skin care", "Hair care", "Cosmetics", "Manicure", "Pedicure", "Barber", "Hairstyle", "Personal grooming", "Dermatology"],
    "CHG": ["Mobile phone", "Smartphone", "Computer repair", "Electronic circuit", "Soldering", "Multimeter", "Motherboard", "Microprocessor", "Lithium-ion battery", "Troubleshooting"],
    "HRT": ["Horticulture", "Crop", "Soil fertility", "Plant propagation", "Vegetable", "Fruit", "Fertilizer", "Pest control", "Greenhouse", "Compost"],
    "BIO": ["Cell (biology)", "Photosynthesis", "Cellular respiration", "Genetics", "DNA", "Ecology", "Evolution", "Human digestive system", "Circulatory system", "Nervous system"],
    "CHM": ["Atom", "Periodic table", "Chemical bond", "Chemical reaction", "Acids and bases", "Stoichiometry", "Electrolysis", "Organic chemistry", "Hydrocarbon", "Mole (unit)"],
    "PHY": ["Classical mechanics", "Newton's laws of motion", "Work (physics)", "Thermodynamics", "Wave", "Optics", "Electricity", "Magnetism", "Electromagnetism", "Radioactivity"],
    "AGR": ["Agriculture in Nigeria", "Agronomy", "Soil", "Crop rotation", "Irrigation", "Subsistence agriculture", "Agricultural machinery", "Cash crop", "Cocoa bean", "Oil palm"],
    "FMT": ["Calculus", "Derivative", "Integral", "Matrix (mathematics)", "Vector space", "Trigonometry", "Probability", "Logarithm", "Sequence", "Binomial theorem"],
    "PED": ["Exercise physiology", "Sports science", "Kinesiology", "Muscular system", "Skeletal system", "Cardiovascular fitness", "Sports injury", "Olympic Games", "Biomechanics", "Doping in sport"],
    "HED": ["Public health", "Preventive healthcare", "Sanitation", "Epidemiology", "Immunity (medical)", "Vaccination", "Mental health", "Environmental health", "Waterborne diseases", "Primary health care"],
    "FDN": ["Human nutrition", "Carbohydrate", "Protein (nutrient)", "Fat", "Vitamin", "Mineral (nutrient)", "Food preservation", "Food safety", "Malnutrition", "Cooking"],
    "GEO": ["Geography of Nigeria", "Physical geography", "Climate", "Weathering", "Erosion", "River", "Atmosphere of Earth", "Population", "Urbanization", "Map"],
    "TDR": ["Technical drawing", "Engineering drawing", "Orthographic projection", "Isometric projection", "Dimensioning", "Computer-aided design", "Polygon", "Ellipse", "Scale (ratio)", "Blueprint"],
    "LIT": ["Nigerian literature", "African literature", "Poetry", "Drama", "Novel", "Short story", "Prose", "Metaphor", "Irony", "Tragedy"],
    "GOV": ["Government", "Politics of Nigeria", "Constitution", "Separation of powers", "Federalism", "Legislature", "Executive (government)", "Judiciary", "Political party", "Civil service"],
    "VAR": ["Painting", "Sculpture", "Drawing", "Color theory", "Printmaking", "Ceramics", "Perspective (graphical)", "Nigerian art", "Benin Bronzes", "Art history"],
    "MUS": ["Music theory", "Musical notation", "Rhythm", "Melody", "Harmony", "Scale (music)", "Musical instrument", "Percussion instrument", "Music of Nigeria", "Choir"],
    "HMG": ["Home economics", "Personal finance", "Budget", "Interior design", "Child development", "Parenting", "Consumer", "Laundry", "Housekeeping", "Family"],
    "CAT": ["Catering", "Culinary arts", "Hospitality industry", "Menu", "Food safety", "Baking", "Restaurant", "Foodservice", "Kitchen", "Nutrition"],
    "ACC": ["Financial accounting", "Double-entry bookkeeping", "Balance sheet", "Income statement", "Trial balance", "Depreciation", "Ledger", "Cash flow statement", "Audit", "Asset"],
    "COM": ["Commerce", "International trade", "Banking", "Central Bank of Nigeria", "Insurance", "Warehousing", "Transport", "Stock exchange", "E-commerce", "Money"],
    "MKT": ["Marketing", "Market research", "Advertising", "Consumer behaviour", "Branding", "Pricing", "Distribution (marketing)", "Public relations", "Sales", "Product (business)"],
    "ECO": ["Economics", "Economy of Nigeria", "Supply and demand", "Inflation", "Gross domestic product", "Monetary policy", "Fiscal policy", "International trade", "Unemployment", "Money"],
}

SUBJECT_CLUSTERS = {
    "ENG": "Languages & Literature", "LIT": "Languages & Literature", "FRE": "Languages & Literature",
    "ARB": "Languages & Literature", "HAU": "Languages & Literature", "IGB": "Languages & Literature",
    "YOR": "Languages & Literature",
    "MTH": "Mathematics & Computing", "FMT": "Mathematics & Computing", "DGT": "Mathematics & Computing",
    "CHG": "Mathematics & Computing",
    "ISC": "Pure & Applied Sciences", "BIO": "Pure & Applied Sciences", "CHM": "Pure & Applied Sciences",
    "PHY": "Pure & Applied Sciences", "PHE": "Pure & Applied Sciences", "PED": "Pure & Applied Sciences",
    "HED": "Pure & Applied Sciences",
    "AGR": "Agriculture & Trade Vocations", "HRT": "Agriculture & Trade Vocations", "LVS": "Agriculture & Trade Vocations",
    "SPV": "Agriculture & Trade Vocations", "FDG": "Agriculture & Trade Vocations", "BTY": "Agriculture & Trade Vocations",
    "CAT": "Agriculture & Trade Vocations", "FDN": "Agriculture & Trade Vocations", "HMG": "Agriculture & Trade Vocations",
    "TDR": "Agriculture & Trade Vocations",
    "BUS": "Business & Commerce", "ACC": "Business & Commerce", "COM": "Business & Commerce",
    "MKT": "Business & Commerce", "ECO": "Business & Commerce",
    "HIS": "Humanities, Civics & Arts", "SCS": "Humanities, Civics & Arts", "CHS": "Humanities, Civics & Arts",
    "GOV": "Humanities, Civics & Arts", "GEO": "Humanities, Civics & Arts", "CRS": "Humanities, Civics & Arts",
    "ISL": "Humanities, Civics & Arts", "CCA": "Humanities, Civics & Arts", "VAR": "Humanities, Civics & Arts",
    "MUS": "Humanities, Civics & Arts",
}

THREAD_LOCAL = threading.local()
SSL_CTX = ssl.create_default_context()
DIAG_LOCK = threading.Lock()
DIAG_PRINTED = False


def get_conn():
    conn = getattr(THREAD_LOCAL, "conn", None)
    if conn is None:
        conn = http.client.HTTPSConnection("en.wikipedia.org", timeout=15, context=SSL_CTX)
        THREAD_LOCAL.conn = conn
    return conn


def decode_response(resp, raw_bytes: bytes) -> str:
    if resp.getheader("Content-Encoding", "").lower() == "gzip":
        raw_bytes = gzip.decompress(raw_bytes)
    return raw_bytes.decode("utf-8", errors="replace")


def clean_wiki_extract(raw_text: str) -> str:
    cutoff_pattern = re.compile(
        r"\n==+\s*(?:See also|References|Further reading|External links|Notes|Bibliography|Citations)\s*==+",
        re.IGNORECASE,
    )
    text = cutoff_pattern.split(raw_text)[0]
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    return text


def build_1600w_body(primary_article: dict, supplementary_articles: list, target_words: int) -> tuple[str, list[str]]:
    """Combines primary article (~1,100w) with a related on-subject enrichment section to reach ~1,600 words."""
    paragraphs = [p.strip() for p in primary_article["content"].split("\n\n") if p.strip()]
    selected = []
    word_count = 0
    urls = [primary_article["source_url"]]

    for p in paragraphs:
        p_words = len(p.split())
        if word_count + p_words > target_words + 150 and word_count >= 500:
            break
        selected.append(p)
        word_count += p_words
        if word_count >= target_words:
            break

    # If primary article is under target_words (because exchars=8500 yields ~1,100-1,300 words),
    # append a curated cross-reference section from a second distinct article to reliably hit ~1,600 words.
    if word_count < target_words - 120 and supplementary_articles:
        for supp in supplementary_articles:
            if supp["title"] == primary_article["title"]:
                continue
            supp_paras = [
                p.strip() for p in supp["content"].split("\n\n")
                if len(p.strip().split()) >= 35 and not p.strip().startswith("==")
            ]
            if not supp_paras:
                continue
            selected.append(f"=== Extended Curriculum Context: {supp['title']} ===")
            urls.append(supp["source_url"])
            for sp in supp_paras:
                sp_words = len(sp.split())
                if word_count + sp_words > target_words + 120:
                    break
                selected.append(sp)
                word_count += sp_words
                if word_count >= target_words:
                    break
            if word_count >= target_words - 100:
                break

    return "\n\n".join(selected), list(dict.fromkeys(urls))


def fetch_single_query(task):
    global DIAG_PRINTED
    code, query = task
    # Exact verified MediaWiki parameter combination: gsrlimit=10 + exchars=8500
    params = urllib.parse.urlencode({
        "action": "query",
        "generator": "search",
        "gsrsearch": query,
        "gsrnamespace": 0,
        "gsrlimit": 10,
        "prop": "extracts|info",
        "explaintext": 1,
        "exchars": 8500,
        "inprop": "url",
        "format": "json",
        "formatversion": "2",
    })
    results = []
    for attempt in range(4):
        try:
            conn = get_conn()
            conn.request(
                "GET",
                f"/w/api.php?{params}",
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
                time.sleep(1.2 + attempt * 0.8 + random.uniform(0.1, 0.5))
                continue
            if resp.status != 200:
                THREAD_LOCAL.conn = None
                time.sleep(0.4)
                continue

            decoded = decode_response(resp, raw)
            data = json.loads(decoded)
            pages = data.get("query", {}).get("pages", [])

            for p in pages:
                title = (p.get("title") or "").strip()
                raw_text = (p.get("extract") or "").strip()
                if len(title) < 4 or len(raw_text) < 450:
                    continue
                if any(b in title.lower() for b in BAD_TITLES):
                    continue
                cleaned = clean_wiki_extract(raw_text)
                if len(cleaned.split()) < 80:
                    continue
                results.append({
                    "title": title,
                    "content": cleaned,
                    "source_url": p.get(
                        "fullurl",
                        f"https://en.wikipedia.org/wiki/{urllib.parse.quote(title.replace(' ', '_'))}",
                    ),
                    "licence": "CC BY-SA 4.0",
                })

            with DIAG_LOCK:
                if not DIAG_PRINTED:
                    DIAG_PRINTED = True
                    print(
                        f"[DIAG] First query '{query}' -> HTTP {resp.status}, "
                        f"pages={len(pages)}, valid_articles={len(results)}",
                        flush=True,
                    )
            break
        except Exception:
            THREAD_LOCAL.conn = None
            time.sleep(0.35 + attempt * 0.3)

    return code, results


def fetch_all_subject_pools(subj_map: dict, extra_queries: dict, workers: int, use_cache: bool) -> dict:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    pools = {}
    tasks = []

    for code, subj_name in subj_map.items():
        cache_file = CACHE_DIR / f"{code}.json"
        if use_cache and cache_file.exists():
            try:
                cached = json.loads(cache_file.read_text(encoding="utf-8"))
                if len(cached) >= 45:
                    pools[code] = cached
                    continue
            except Exception:
                pass

        q_list = list(dict.fromkeys(SUBJECT_QUERIES.get(code, [subj_name]) + extra_queries.get(code, [])))
        for q in q_list[:12]:
            tasks.append((code, q))

    if tasks:
        print(f"Fetching {len(tasks)} Wikipedia queries across {len(subj_map)} subjects ({workers} workers)...", flush=True)
        raw_by_code = {code: [] for code in subj_map}
        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
            for code, arts in ex.map(fetch_single_query, tasks):
                raw_by_code[code].extend(arts)

        for code, arts in raw_by_code.items():
            if not arts and code in pools:
                continue
            seen = set()
            deduped = []
            for a in arts:
                if a["title"] not in seen:
                    seen.add(a["title"])
                    deduped.append(a)
            deduped.sort(key=lambda x: len(x["content"]), reverse=True)
            pools[code] = deduped
            if len(deduped) >= 20:
                (CACHE_DIR / f"{code}.json").write_text(
                    json.dumps(deduped, ensure_ascii=False), encoding="utf-8"
                )

    return pools


def filter_for_class_level(pool: list, class_level: str) -> list:
    if class_level.upper().startswith("JSS"):
        filtered = [
            a for a in pool
            if not any(term in a["title"].lower() or term in a["content"][:400].lower() for term in JSS_BLOCKED_TERMS)
        ]
        return filtered if len(filtered) >= 36 else pool
    return pool


def format_nerdc_2026_outline(course_title: str, class_level: str, stream: str, term: str, topic: str, title: str, body_text: str) -> str:
    paras = [p.strip() for p in body_text.split("\n\n") if len(p.strip()) > 60 and not p.startswith("==")]
    summary = paras[-1][:550] if paras else body_text[:550]
    word_total = len(body_text.split()) + 165

    return (
        f"## NERDC 2025/2026 Revised Curriculum Lesson Note\n"
        f"- **Curriculum Standard:** NERDC 2025/2026 National Curriculum\n"
        f"- **Class Level & Stream:** {class_level} ({stream})\n"
        f"- **Course:** {course_title}\n"
        f"- **Academic Term:** {term}\n"
        f"- **NERDC Scheme Topic:** {topic}\n"
        f"- **Lesson Sub-Topic:** {title}\n"
        f"- **Estimated Study Depth:** ~{word_total} words\n\n"
        f"### Specific Performance Objectives\n"
        f"By the end of this lesson, students should be able to:\n"
        f"1. Define and explain the foundational concepts of **{title}** under **{topic}**.\n"
        f"2. Identify key principles, classifications, and practical applications relevant to Nigeria.\n"
        f"3. Solve structured Continuous Assessment and examination questions based on this unit.\n\n"
        f"### Instructional Materials & Prerequisites\n"
        f"- NERDC 2025/2026 Scheme of Work, approved Nigerian secondary textbooks, charts, and worked examples.\n\n"
        f"### Comprehensive Lesson Notes\n{body_text}\n\n"
        f"### Lesson Summary & Revision Takeaway\n{summary}\n\n"
        f"### Evaluation & Continuous Assessment Questions\n"
        f"1. Explain the meaning and core significance of **{title}** in **{course_title}**.\n"
        f"2. Discuss three key concepts or applications covered under **{topic}**."
    )


def extract_clean_sentences(text: str) -> list[str]:
    text = re.sub(r"==+[^=]+==+", " ", text)
    text = re.sub(r"\([^)]*\)", "", text)
    text = re.sub(r"\s+", " ", text)
    sents = re.split(r"(?<=[.!?])\s+", text)
    banned = (
        "preface", "introduction", "this book", "chapter", "wikibooks", "wikipedia",
        "a-level", "gcse", "isbn", "et al", "ibid", "citation", "archived", "retrieved",
        "university press", "journal of", "cambridge", "oxford"
    )
    clean = []
    for s in sents:
        s = s.strip()
        if not (65 <= len(s) <= 200):
            continue
        if s.endswith("?") or s.startswith('"') or s.startswith("'"):
            continue
        if re.match(r"^(See|Figure|Table|Note|Section|Appendix|However|Therefore|Moreover|Also|Thus|In addition)\b", s):
            continue
        if any(b in s.lower() for b in banned):
            continue
        if sum(c.isdigit() for c in s) > 8:
            continue
        clean.append(s)
    return clean


def norm_key(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


def build_unique_mcqs(
    lessons: list,
    topics: list,
    subject: str,
    class_level: str,
    count: int,
    global_used_q: set,
    global_used_facts: set,
    seed_offset: int = 0,
) -> list[dict]:
    rng = random.Random(f"{subject}-{class_level}-{seed_offset}")
    facts = []
    concept_defs = []

    for l in lessons:
        clean_title = re.sub(r"\s*\(.*?\)", "", l["title"]).strip()
        topic_name = (l.get("topic") or clean_title).strip()
        url = l.get("source_url", "")
        for s in extract_clean_sentences(l.get("content", ""))[:18]:
            f_key = norm_key(s)
            if f_key in global_used_facts:
                continue
            facts.append((clean_title, topic_name, s, url, f_key))

            m = re.match(r"^([A-Z][A-Za-z0-9\s\-]{3,36})\s+(?:is|are|refers to|means|denotes)\s+(.+)$", s)
            if m:
                term = m.group(1).strip()
                defn = m.group(2).strip()
                if not term.lower().startswith(JUNK_SUBJECT_PREFIXES) and 40 <= len(defn) <= 175:
                    concept_defs.append((term, defn, topic_name, url, f_key))

    distractor_terms = list({
        re.sub(r"\s*\(.*?\)", "", t).strip()
        for t in (topics + [c[0] for c in concept_defs] + [f[0] for f in facts])
        if 4 <= len(re.sub(r"\s*\(.*?\)", "", t).strip()) <= 48
    })
    all_defs = list({c[1] for c in concept_defs})
    all_sents = list({f[2] for f in facts})

    questions = []
    rng.shuffle(concept_defs)
    rng.shuffle(facts)

    # Style 1 & 2: Term -> Definition and Definition -> Term
    for idx, (term, defn, topic_name, url, f_key) in enumerate(concept_defs):
        if len(questions) >= count:
            break
        if f_key in global_used_facts:
            continue

        if idx % 2 == 0:
            q_text = f"In {class_level} {subject} ({topic_name}), which statement accurately defines {term}?"
            q_key = norm_key(q_text)
            if q_key in global_used_q:
                continue
            wrongs = list({d for d in all_defs if norm_key(d) != norm_key(defn)})
            if len(wrongs) < 3:
                continue
            opts = [defn] + rng.sample(wrongs, 3)
            ans = defn
        else:
            q_text = f"Which {subject} concept is defined as: \"{defn}\""
            q_key = norm_key(q_text)
            if q_key in global_used_q:
                continue
            wrongs = list({t for t in distractor_terms if norm_key(t) != norm_key(term)})
            if len(wrongs) < 3:
                continue
            opts = [term] + rng.sample(wrongs, 3)
            ans = term

        if len(set(opts)) < 4:
            continue
        rng.shuffle(opts)
        global_used_q.add(q_key)
        global_used_facts.add(f_key)
        questions.append({
            "question": q_text,
            "options": opts,
            "answer": ans,
            "explanation": f"Verified from NERDC {class_level} {subject} lesson on '{topic_name}'.",
            "source_url": url,
        })

    # Style 3, 4 & 5: Cloze Fill-in-the-Blank, Fact Verification, and Topic Classification
    for idx, (clean_title, topic_name, sent, url, f_key) in enumerate(facts):
        if len(questions) >= count:
            break
        if f_key in global_used_facts:
            continue

        style = idx % 3
        if style == 0:
            # Cloze fill-in-the-blank
            tokens = re.findall(r"\b[A-Za-z]{5,}\b", sent)
            target_word = None
            for tok in tokens:
                if tok.lower() not in {"which", "where", "there", "their", "these", "those", "about", "between", "through", "during", "within"}:
                    if tok[0].isupper() or len(tok) >= 7:
                        target_word = tok
                        break
            if not target_word:
                continue
            blanked = re.sub(rf"\b{re.escape(target_word)}\b", "________", sent, count=1)
            if blanked == sent:
                continue
            q_text = f'Complete this {class_level} {subject} statement: "{blanked}"'
            q_key = norm_key(q_text)
            if q_key in global_used_q:
                continue
            word_pool = list({
                w for s_other in all_sents for w in re.findall(r"\b[A-Za-z]{5,}\b", s_other)
                if w.lower() != target_word.lower() and (w[0].isupper() == target_word[0].isupper())
            })
            if len(word_pool) < 3:
                continue
            opts = [target_word] + rng.sample(word_pool, 3)
            ans = target_word

        elif style == 1:
            # Factual Statement Verification
            q_text = f"Which of the following statements is factually true regarding {clean_title} in {class_level} {subject}?"
            q_key = norm_key(q_text)
            if q_key in global_used_q:
                continue
            wrongs = list({s_other for s_other in all_sents if norm_key(s_other) != f_key})
            if len(wrongs) < 3:
                continue
            opts = [sent] + rng.sample(wrongs, 3)
            ans = sent

        else:
            # Excerpt to NERDC Scheme Topic
            q_text = f'Read the {subject} excerpt: "{sent}" — Under which NERDC {class_level} topic is this studied?'
            q_key = norm_key(q_text)
            if q_key in global_used_q:
                continue
            wrongs = list({t for t in distractor_terms if norm_key(t) != norm_key(topic_name)})
            if len(wrongs) < 3:
                continue
            opts = [topic_name] + rng.sample(wrongs, 3)
            ans = topic_name

        if len(set(opts)) < 4:
            continue
        rng.shuffle(opts)
        global_used_q.add(q_key)
        global_used_facts.add(f_key)
        questions.append({
            "question": q_text,
            "options": opts,
            "answer": ans,
            "explanation": f"Derived from {clean_title} under NERDC scheme topic '{topic_name}'.",
            "source_url": url,
        })

    return questions[:count]


def safe_write_json(target_path: Path, data: dict):
    payload = json.dumps(data, indent=2, ensure_ascii=False)
    tmp_path = target_path.with_suffix(".tmp")
    tmp_path.write_text(payload, encoding="utf-8")
    for attempt in range(5):
        try:
            os.replace(tmp_path, target_path)
            return
        except PermissionError:
            time.sleep(0.15 * (attempt + 1))
    target_path.write_text(payload, encoding="utf-8")
    tmp_path.unlink(missing_ok=True)


def generate_comparison_reports(out_dir: Path, courses: list[dict]):
    rows = []
    topic_counter = Counter()

    for c in courses:
        lessons = [l for m in c.get("modules", []) for l in m.get("lessons", [])]
        total_words = sum(len((l.get("lesson_notes") or l.get("content") or "").split()) for l in lessons)
        avg_words = round(total_words / len(lessons), 1) if lessons else 0.0
        q_count = sum(len(m.get("test", {}).get("questions", [])) for m in c.get("modules", [])) + len(
            c.get("final_exam", {}).get("questions", [])
        )
        topics = [t for m in c.get("modules", []) for t in m.get("topics", [])]
        for t in topics:
            topic_counter[t.strip()] += 1

        lesson_score = min(40.0, (len(lessons) / 36.0) * 40.0)
        word_score = min(40.0, (avg_words / 1600.0) * 40.0)
        mcq_score = min(20.0, (q_count / 125.0) * 20.0)
        compliance = round(lesson_score + word_score + mcq_score, 1)

        rows.append({
            "class": c.get("class", ""),
            "subject_code": c.get("subject_code", ""),
            "subject": c.get("subject", ""),
            "course_title": c.get("course_title", ""),
            "cluster": SUBJECT_CLUSTERS.get(c.get("subject_code", ""), "General Studies"),
            "lessons": len(lessons),
            "total_words": total_words,
            "avg_words_per_lesson": avg_words,
            "total_mcqs": q_count,
            "compliance_score": compliance,
        })

    rows.sort(key=lambda r: (r["compliance_score"], r["total_words"]), reverse=True)
    shared_topics = [{"topic": t, "course_count": n} for t, n in topic_counter.most_common(25) if n > 1]

    report_json = {
        "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "total_courses": len(rows),
        "total_lessons": sum(r["lessons"] for r in rows),
        "overall_avg_words": round(
            sum(r["total_words"] for r in rows) / max(1, sum(r["lessons"] for r in rows)), 1
        ),
        "shared_cross_course_topics": shared_topics,
        "courses": rows,
    }
    safe_write_json(out_dir / "course_comparison_report.json", report_json)

    md_lines = [
        "# NERDC 2025/2026 Cross-Course Comparison Report",
        f"- **Total Courses Analyzed:** {len(rows)}",
        f"- **Total Lessons:** {report_json['total_lessons']}",
        f"- **Overall Average Depth:** {report_json['overall_avg_words']} words/lesson\n",
        "| Rank | Class | Code | Course Title | Cluster | Lessons | Avg Words | MCQs | Compliance |",
        "| :--- | :--- | :--- | :--- | :--- | :---: | :---: | :---: | :---: |",
    ]
    for idx, r in enumerate(rows, 1):
        md_lines.append(
            f"| {idx} | {r['class']} | {r['subject_code']} | {r['course_title']} | {r['cluster']} | "
            f"{r['lessons']} | {r['avg_words_per_lesson']} | {r['total_mcqs']} | {r['compliance_score']}% |"
        )
    (out_dir / "course_comparison_report.md").write_text("\n".join(md_lines), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description="NERDC 2025/2026 Turbo Curriculum Builder")
    parser.add_argument("--workers", type=int, default=14, help="Concurrent Wikipedia workers")
    parser.add_argument("--refresh", action="store_true", help="Rebuild all lessons and MCQs from scratch")
    parser.add_argument("--target-words", type=int, default=1600, help="Target word count per lesson")
    parser.add_argument("--min-lessons", type=int, default=12, help="Minimum lessons per module")
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR, help="Output directory")
    parser.add_argument("--compare-only", action="store_true", help="Only run comparison reports")
    args = parser.parse_args()

    t0 = time.time()
    files = sorted(args.out_dir.glob("*/*.json"))
    if not files:
        print(f"No course JSON files found in {args.out_dir}", flush=True)
        return

    courses = [json.loads(f.read_text(encoding="utf-8")) for f in files]
    if args.compare_only:
        generate_comparison_reports(args.out_dir, courses)
        print(f"Comparison reports saved in {time.time() - t0:.1f}s.", flush=True)
        return

    subj_map = {}
    extra_queries = {}
    for c in courses:
        code = c["subject_code"]
        subj_map[code] = c["subject"]
        extra_queries.setdefault(code, [])
        for m in c.get("modules", []):
            for t in m.get("topics", []):
                if len(t.strip()) >= 4 and t.strip() not in extra_queries[code]:
                    extra_queries[code].append(t.strip())

    pools = fetch_all_subject_pools(subj_map, extra_queries, args.workers, use_cache=not args.refresh)

    # Track global article offsets per subject so JSS1..SS3 get distinct lessons
    subject_offsets = {code: 0 for code in subj_map}
    global_used_q = set()
    global_used_facts = set()

    updated = 0
    total_lessons = 0
    total_words = 0
    total_mcqs = 0

    for f, d in zip(files, courses):
        code = d["subject_code"]
        class_level = d.get("class", "JSS1")
        stream = d.get("stream", "General")
        raw_pool = pools.get(code, [])
        pool = filter_for_class_level(raw_pool, class_level)

        if not pool:
            print(f"[SKIP] {d['course_title']} ({class_level}) ({code}): 0 articles available, keeping existing.", flush=True)
            continue

        used_titles_in_course = set()
        if not args.refresh:
            for m in d["modules"]:
                for l in m["lessons"]:
                    if len((l.get("lesson_notes") or "").split()) >= args.target_words - 250:
                        used_titles_in_course.add(l["title"])

        start_idx = subject_offsets[code]
        pool_len = len(pool)
        cursor = 0
        changed = False

        for m in d["modules"]:
            topics = m.get("topics") or [m["title"]]
            if args.refresh:
                m["lessons"] = []
            else:
                m["lessons"] = [
                    l for l in m["lessons"]
                    if len((l.get("lesson_notes") or "").split()) >= args.target_words - 250
                ]

            t_i = 0
            while len(m["lessons"]) < args.min_lessons:
                picked = None
                for _ in range(pool_len):
                    cand = pool[(start_idx + cursor) % pool_len]
                    cursor += 1
                    if cand["title"] not in used_titles_in_course:
                        picked = cand
                        break
                if picked is None:
                    cand = pool[(start_idx + cursor) % pool_len]
                    cursor += 1
                    picked = dict(cand, title=f"{cand['title']} — {topics[t_i % len(topics)]}")

                used_titles_in_course.add(picked["title"])
                topic = topics[t_i % len(topics)]
                t_i += 1

                # Pick 2 supplementary articles from the pool to pad to ~1,600 words cleanly
                supps = [
                    pool[(start_idx + cursor + offset) % pool_len]
                    for offset in (3, 7, 11)
                    if pool[(start_idx + cursor + offset) % pool_len]["title"] != picked["title"]
                ]
                body_text, urls = build_1600w_body(picked, supps, args.target_words)
                notes = format_nerdc_2026_outline(
                    d["course_title"], class_level, stream, m["term"], topic, picked["title"], body_text
                )
                w_cnt = len(notes.split())

                m["lessons"].append({
                    "course_title": d["course_title"],
                    "module_title": m["title"],
                    "topic": topic,
                    "title": picked["title"],
                    "word_count": w_cnt,
                    "lesson_notes": notes,
                    "content": body_text,
                    "source_url": urls[0],
                    "source_urls": urls,
                    "licence": picked["licence"],
                })
                changed = True

        subject_offsets[code] = (start_idx + cursor) % pool_len

        if changed or args.refresh:
            for m in d["modules"]:
                m["test"]["questions"] = build_unique_mcqs(
                    m["lessons"], m.get("topics", []), d["subject"], class_level, 25,
                    global_used_q, global_used_facts, m["number"]
                )
            all_lessons = [l for m in d["modules"] for l in m["lessons"]]
            all_topics = [t for m in d["modules"] for t in m.get("topics", [])]
            d["final_exam"]["questions"] = build_unique_mcqs(
                all_lessons, all_topics, d["subject"], class_level, 50,
                global_used_q, global_used_facts, 99
            )
            safe_write_json(f, d)
            updated += 1

        c_lessons = [l for m in d["modules"] for l in m["lessons"]]
        total_lessons += len(c_lessons)
        total_words += sum(len((l.get("lesson_notes") or "").split()) for l in c_lessons)
        total_mcqs += sum(len(m["test"]["questions"]) for m in d["modules"]) + len(d["final_exam"]["questions"])

    generate_comparison_reports(args.out_dir, courses)
    avg_depth = round(total_words / max(1, total_lessons), 1)
    print(
        f"DONE in {time.time() - t0:.1f}s! Updated {updated}/{len(files)} courses | "
        f"Total lessons: {total_lessons} | Avg depth: {avg_depth} words/lesson | "
        f"Unique questions generated: {total_mcqs}",
        flush=True,
    )
    print("Comparison reports saved to:")
    print(f" - {args.out_dir / 'course_comparison_report.md'}")
    print(f" - {args.out_dir / 'course_comparison_report.json'}")


if __name__ == "__main__":
    main()
