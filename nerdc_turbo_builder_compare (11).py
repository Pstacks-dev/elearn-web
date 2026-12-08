#!/usr/bin/env python3
"""
NERDC 2025/2026 Curriculum Turbo Builder & Cross-Course Comparator (v9.0)
- Fast gzip-compressed Wikipedia generator=search fetcher with rate-limit-safe concurrency.
- Builds/expands every module to >= 12 distinct lessons (~1,600 words each) in NERDC 2026 format.
- Guarantees 100% globally unique MCQs (unique questions, unique statements, 4 distinct options).
- Generates cross-course comparison reports (.md and .json).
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

USER_AGENT = "NERDCTurboBuilder/9.0 (https://github.com; peterakinwale326@gmail.com) Python/3"
CACHE_DIR = Path(".nerdc_wiki_cache")

BAD_TITLES = (
    "quebec", "hampton roads", "content scramble system", "african-american vernacular",
    "list of", "index of", "outline of", "disambiguation", "table of contents",
    "template:", "category:", "bibliography of", "timeline of", "glossary of",
    "history of wikipedia", "wikipedia:"
)

JSS_BLOCKED_TERMS = (
    "conformal", "bootstrapping", "topology", "manifold", "homotopy",
    "cohomology", "quantum field", "differential geometry", "lie algebra",
    "stochastic calculus", "galois", "banach", "hilbert space"
)

SUBJECT_QUERIES = {
    "ENG": ["Noun", "Verb", "Adjective", "Adverb", "Punctuation", "Sentence (linguistics)", "Reading comprehension"],
    "MTH": ["Arithmetic", "Fraction", "Decimal", "Elementary algebra", "Linear equation", "Geometry", "Statistics"],
    "ISC": ["Scientific method", "Matter", "Energy", "Human body", "Ecosystem", "Force", "Chemical element"],
    "DGT": ["Computer hardware", "Operating system", "Computer network", "Internet", "Cybersecurity", "Database", "Spreadsheet"],
    "PHE": ["Physical fitness", "Human nutrition", "First aid", "Athletics", "Public health", "Personal hygiene"],
    "HIS": ["History of Nigeria", "Pre-colonial Nigeria", "West Africa", "Colonial Nigeria", "Benin Empire", "Sokoto Caliphate"],
    "SCS": ["Socialization", "Culture of Nigeria", "Family", "Community", "Social norm", "National integration"],
    "CHS": ["Civic education", "Human rights", "Rule of law", "Democracy", "Constitution of Nigeria", "Citizenship"],
    "CCA": ["Visual arts", "Nigerian art", "Music of Nigeria", "Theatre", "Handicraft", "Color theory"],
    "BUS": ["Bookkeeping", "Commerce", "Entrepreneurship", "Office management", "Consumer protection", "Trade"],
    "CRS": ["Life of Jesus", "New Testament", "Old Testament", "Acts of the Apostles", "Christian ethics", "Parables of Jesus"],
    "ISL": ["Pillars of Islam", "Quran", "Hadith", "Muhammad", "Islamic jurisprudence", "Zakat"],
    "HAU": ["Hausa language", "Hausa people", "Hausa Kingdoms", "Culture of Northern Nigeria", "Kano"],
    "IGB": ["Igbo language", "Igbo people", "Igbo culture", "Kingdom of Nri", "Igboland"],
    "YOR": ["Yoruba language", "Yoruba people", "Yoruba culture", "Oyo Empire", "Yorubaland"],
    "FRE": ["French grammar", "French language", "Francophone Africa", "French vocabulary", "French verbs"],
    "ARB": ["Arabic grammar", "Modern Standard Arabic", "Arabic alphabet", "Arabic literature", "Classical Arabic"],
    "SPV": ["Photovoltaic system", "Solar panel", "Solar inverter", "Electrical wiring", "Renewable energy", "Battery (electricity)"],
    "FDG": ["Fashion design", "Sewing", "Textile", "Pattern (sewing)", "Garment", "Weaving"],
    "LVS": ["Animal husbandry", "Poultry farming", "Cattle", "Animal nutrition", "Veterinary medicine", "Livestock"],
    "BTY": ["Cosmetology", "Skin care", "Hair care", "Personal hygiene", "Cosmetics", "Manicure"],
    "CHG": ["Mobile phone", "Computer repair", "Electronic circuit", "Microprocessor", "Soldering", "Multimeter"],
    "HRT": ["Horticulture", "Crop", "Soil fertility", "Plant propagation", "Pest control", "Vegetable farming"],
    "BIO": ["Cell (biology)", "Genetics", "Ecology", "Human anatomy", "Photosynthesis", "Evolution", "Microorganism"],
    "CHM": ["Chemical reaction", "Periodic table", "Acids and bases", "Organic chemistry", "Stoichiometry", "Chemical bond"],
    "PHY": ["Classical mechanics", "Electromagnetism", "Thermodynamics", "Optics", "Wave", "Electricity", "Newton's laws of motion"],
    "AGR": ["Agriculture in Nigeria", "Agronomy", "Soil science", "Crop rotation", "Irrigation", "Fertilizer"],
    "FMT": ["Calculus", "Linear algebra", "Probability", "Coordinate geometry", "Matrix (mathematics)", "Trigonometry"],
    "PED": ["Exercise physiology", "Sports science", "Kinesiology", "Track and field", "Sports injury", "Physical education"],
    "HED": ["Preventive healthcare", "Epidemiology", "Sanitation", "Mental health", "Communicable disease", "Vaccination"],
    "FDN": ["Human nutrition", "Food science", "Food preservation", "Nutrient", "Malnutrition", "Food safety"],
    "GEO": ["Geography of Nigeria", "Physical geography", "Climatology", "Geomorphology", "Population geography", "Map"],
    "TDR": ["Technical drawing", "Engineering drawing", "Orthographic projection", "Isometric projection", "Computer-aided design"],
    "LIT": ["Nigerian literature", "African literature", "Poetry", "Drama", "Prose", "Literary device"],
    "GOV": ["Politics of Nigeria", "Constitution of Nigeria", "Separation of powers", "Federalism", "Public administration", "Electoral system"],
    "VAR": ["Painting", "Sculpture", "Nigerian art", "Drawing", "Printmaking", "Ceramics"],
    "MUS": ["Music theory", "Musical notation", "Musical instrument", "Music of Nigeria", "Rhythm", "Harmony"],
    "HMG": ["Home economics", "Personal finance", "Interior design", "Child development", "Textiles", "Household management"],
    "CAT": ["Catering", "Culinary arts", "Food safety", "Hospitality industry", "Menu", "Baking"],
    "ACC": ["Financial accounting", "Double-entry bookkeeping", "Financial statement", "Depreciation", "Balance sheet", "Ledger"],
    "COM": ["International trade", "Banking", "Insurance", "Warehousing", "Transport", "E-commerce"],
    "MKT": ["Marketing", "Market research", "Advertising", "Consumer behaviour", "Distribution (marketing)", "Branding"],
    "ECO": ["Economy of Nigeria", "Macroeconomics", "Microeconomics", "Supply and demand", "Inflation", "Fiscal policy"],
}

SUBJECT_CLUSTERS = {
    "ENG": "Languages & Communication", "FRE": "Languages & Communication", "ARB": "Languages & Communication",
    "HAU": "Nigerian Languages", "IGB": "Nigerian Languages", "YOR": "Nigerian Languages",
    "MTH": "Mathematics & Computing", "FMT": "Mathematics & Computing", "DGT": "Mathematics & Computing",
    "ISC": "Pure & Applied Sciences", "BIO": "Pure & Applied Sciences", "CHM": "Pure & Applied Sciences",
    "PHY": "Pure & Applied Sciences", "AGR": "Pure & Applied Sciences", "GEO": "Pure & Applied Sciences",
    "TDR": "Pure & Applied Sciences",
    "PHE": "Health & Physical Education", "PED": "Health & Physical Education", "HED": "Health & Physical Education",
    "HIS": "Humanities & Social Sciences", "SCS": "Humanities & Social Sciences", "CHS": "Humanities & Social Sciences",
    "CRS": "Humanities & Social Sciences", "ISL": "Humanities & Social Sciences", "LIT": "Humanities & Social Sciences",
    "GOV": "Humanities & Social Sciences",
    "CCA": "Creative Arts", "VAR": "Creative Arts", "MUS": "Creative Arts",
    "BUS": "Business & Economics", "ACC": "Business & Economics", "COM": "Business & Economics",
    "MKT": "Business & Economics", "ECO": "Business & Economics",
    "SPV": "Vocational & Trade Skills", "FDG": "Vocational & Trade Skills", "LVS": "Vocational & Trade Skills",
    "BTY": "Vocational & Trade Skills", "CHG": "Vocational & Trade Skills", "HRT": "Vocational & Trade Skills",
    "FDN": "Vocational & Trade Skills", "HMG": "Vocational & Trade Skills", "CAT": "Vocational & Trade Skills",
}

THREAD_LOCAL = threading.local()
SSL_CTX = ssl.create_default_context()
RATE_LOCK = threading.Lock()
LAST_REQ_TIME = 0.0
DIAG_LOGGED = False


def get_conn():
    conn = getattr(THREAD_LOCAL, "conn", None)
    if conn is None:
        conn = http.client.HTTPSConnection("en.wikipedia.org", timeout=15, context=SSL_CTX)
        THREAD_LOCAL.conn = conn
    return conn


def throttled_get(path: str):
    global LAST_REQ_TIME
    with RATE_LOCK:
        now = time.time()
        wait = 0.09 - (now - LAST_REQ_TIME)
        if wait > 0:
            time.sleep(wait)
        LAST_REQ_TIME = time.time()

    conn = get_conn()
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
    if resp.getheader("Content-Encoding") == "gzip":
        raw = gzip.decompress(raw)
    return resp.status, raw


def clean_and_trim_extract(raw_text: str, target_words: int, min_words: int) -> str:
    cutoff = re.compile(
        r"\n==+\s*(?:See also|References|Further reading|External links|Notes|Bibliography|Citations)\s*==+",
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


def fetch_query_articles(query: str, target_words: int, min_words: int):
    global DIAG_LOGGED
    params = urllib.parse.urlencode({
        "action": "query",
        "generator": "search",
        "gsrsearch": query,
        "gsrnamespace": 0,
        "gsrlimit": 15,
        "prop": "extracts|info",
        "explaintext": 1,
        "exchars": 14000,
        "inprop": "url",
        "format": "json",
        "formatversion": "2",
    })
    path = f"/w/api.php?{params}"

    for attempt in range(4):
        try:
            status, raw = throttled_get(path)
            if not DIAG_LOGGED:
                DIAG_LOGGED = True
                print(f"[DIAG] First Wikipedia API response status={status}, bytes={len(raw)}", flush=True)
            if status == 429:
                THREAD_LOCAL.conn = None
                time.sleep(1.2 + attempt * 1.0)
                continue
            if status != 200:
                THREAD_LOCAL.conn = None
                time.sleep(0.4)
                continue

            data = json.loads(raw.decode("utf-8"))
            results = []
            for p in data.get("query", {}).get("pages", []):
                title = (p.get("title") or "").strip()
                if len(title) < 4:
                    continue
                tl = title.lower()
                if any(b in tl for b in BAD_TITLES):
                    continue
                extract = p.get("extract") or ""
                cleaned = clean_and_trim_extract(extract, target_words, min_words)
                wc = len(cleaned.split())
                if wc < min_words:
                    continue
                results.append({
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
        except Exception:
            THREAD_LOCAL.conn = None
            time.sleep(0.35 * (attempt + 1))
    return []


def build_subject_pools(courses, workers: int, target_words: int, min_words: int, use_cache: bool):
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    subj_queries = defaultdict(list)
    subj_names = {}

    for c in courses:
        code = c["subject_code"]
        subj_names[code] = c["subject"]
        base_q = SUBJECT_QUERIES.get(code, [c["subject"], f"{c['subject']} Nigeria"])
        for q in base_q:
            if q not in subj_queries[code]:
                subj_queries[code].append(q)
        # Add top unique NERDC scheme topics per subject for tight syllabus coverage
        for m in c.get("modules", []):
            for t in m.get("topics", [])[:2]:
                clean_t = re.sub(r"[^A-Za-z0-9\s\-]", " ", t).strip()
                if len(clean_t) >= 5 and clean_t not in subj_queries[code] and len(subj_queries[code]) < 10:
                    subj_queries[code].append(clean_t)

    pools = {}
    queries_to_fetch = []
    for code, q_list in subj_queries.items():
        cache_file = CACHE_DIR / f"{code}.json"
        if use_cache and cache_file.exists():
            try:
                cached = json.loads(cache_file.read_text(encoding="utf-8"))
                if len(cached) >= 40:
                    pools[code] = cached
                    continue
            except Exception:
                pass
        pools[code] = []
        for q in q_list:
            queries_to_fetch.append((code, q))

    if queries_to_fetch:
        print(
            f"Fetching {len(queries_to_fetch)} NERDC queries across {len(subj_queries)} subjects "
            f"using {workers} workers...",
            flush=True,
        )
        raw_by_code = defaultdict(list)
        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
            future_map = {
                ex.submit(fetch_query_articles, q, target_words, min_words): code
                for code, q in queries_to_fetch
            }
            for fut in concurrent.futures.as_completed(future_map):
                code = future_map[fut]
                raw_by_code[code].extend(fut.result())

        for code, arts in raw_by_code.items():
            seen = set()
            deduped = []
            for a in arts:
                if a["title"] not in seen:
                    seen.add(a["title"])
                    deduped.append(a)
            deduped.sort(key=lambda x: abs(target_words - x["word_count"]))
            pools[code] = deduped
            if len(deduped) >= 20:
                (CACHE_DIR / f"{code}.json").write_text(
                    json.dumps(deduped, ensure_ascii=False), encoding="utf-8"
                )

    return pools


def format_nerdc_2026_outline(course_title, class_level, stream, term, topic, title, raw_text):
    paras = [p.strip() for p in raw_text.split("\n\n") if len(p.strip()) > 60 and not p.startswith("==")]
    summary = paras[-1][:550] if paras else raw_text[:550]
    word_total = len(raw_text.split())

    return (
        f"## NERDC 2025/2026 Curriculum Lesson Note\n"
        f"- **Curriculum Standard:** NERDC 2025/2026 Revised Basic & Senior Secondary Curriculum\n"
        f"- **Class Level & Stream:** {class_level} ({stream})\n"
        f"- **Subject / Course:** {course_title}\n"
        f"- **Academic Term:** {term}\n"
        f"- **NERDC Scheme Topic:** {topic}\n"
        f"- **Sub-Topic / Lesson Focus:** {title}\n"
        f"- **Estimated Lesson Depth:** ~{word_total} words\n\n"
        f"### Specific Performance Objectives\n"
        f"By the end of this lesson, students should be able to:\n"
        f"1. Define and explain the foundational principles of **{title}** under **{topic}**.\n"
        f"2. Identify key classifications, processes, or formulas and apply them to Nigerian and global contexts.\n"
        f"3. Solve structured continuous assessment and examination problems on **{title}**.\n\n"
        f"### Instructional Materials & Prerequisites\n"
        f"- NERDC 2025/2026 Approved Textbook, Scheme of Work Chart, Worked Examples, and Digital Reference Notes.\n\n"
        f"### Comprehensive Lesson Notes\n{raw_text}\n\n"
        f"### Lesson Summary & Key Takeaways\n{summary}\n\n"
        f"### Evaluation & Continuous Assessment Exercises\n"
        f"1. State the meaning and core significance of **{title}** in **{course_title}**.\n"
        f"2. Explain three major principles or applications discussed in this lesson.\n"
        f"3. Relate **{title}** to the broader NERDC scheme theme of **{topic}**."
    )


def clean_sentences(text: str):
    text = re.sub(r"==+[^=]+==+", " ", text)
    text = re.sub(r"\s+", " ", text)
    sents = re.split(r"(?<=[.!?])\s+", text)
    banned = (
        "preface", "introduction", "this book", "chapter", "wikibooks",
        "wikipedia", "a-level", "gcse", "isbn", "retrieved", "archived"
    )
    valid = []
    for s in sents:
        st = s.strip()
        if not (65 <= len(st) <= 215):
            continue
        if st.endswith("?") or re.match(r"^(See|Figure|Table|Note|However|Therefore|Thus|Moreover|Furthermore)\b", st):
            continue
        if any(b in st.lower() for b in banned):
            continue
        valid.append(st)
    return valid


def is_valid_term(term: str) -> bool:
    tl = term.lower().strip()
    if len(term) < 4 or len(term) > 42:
        return False
    bad_starts = (
        "the ", "this ", "these ", "those ", "almost ", "most ", "some ",
        "many ", "every ", "each ", "such ", "other ", "both ", "all ", "another "
    )
    if any(tl.startswith(bs) for bs in bad_starts):
        return False
    if re.search(r"\d{4}", term):
        return False
    return True


def build_unique_mcqs(
    lessons,
    topics,
    subject: str,
    class_level: str,
    count: int,
    global_used_q: set,
    global_used_facts: set,
    seed_key: str,
):
    rng = random.Random(seed_key)
    facts = []
    concept_defs = []

    for l in lessons:
        clean_title = re.sub(r"\s*\(.*?Study\)", "", l["title"]).split("/")[-1].strip()
        topic_name = (l.get("topic") or clean_title).strip()
        url = l.get("source_url", "")

        for s in clean_sentences(l.get("content", ""))[:18]:
            norm_s = re.sub(r"[^a-z0-9]", "", s.lower())
            if norm_s in global_used_facts:
                continue
            facts.append((clean_title, topic_name, s, norm_s, url))

            m = re.match(r"^([A-Z][A-Za-z0-9\s\-]{3,40})\s+(?:is|are|refers to|means)\s+(.+)$", s)
            if m:
                term = m.group(1).strip()
                defn = m.group(2).strip()
                if is_valid_term(term) and 40 <= len(defn) <= 175:
                    concept_defs.append((term, defn, norm_s, url))

    clean_topics = list({t.strip() for t in topics if len(t.strip()) > 3})
    clean_titles = list({re.sub(r"\s*\(.*?Study\)", "", l["title"]).strip() for l in lessons if len(l["title"].strip()) >= 4})
    concept_terms = list({c[0] for c in concept_defs})

    questions = []

    def try_add(q_text: str, correct: str, distractor_candidates: list, norm_fact: str, url: str, explanation: str):
        if len(questions) >= count:
            return False
        norm_q = re.sub(r"[^a-z0-9]", "", q_text.lower())
        if norm_q in global_used_q:
            return False
        if norm_fact and norm_fact in global_used_facts:
            return False

        unique_wrongs = list({
            d.strip() for d in distractor_candidates
            if d and d.strip().lower() != correct.strip().lower() and len(d.strip()) >= 2
        })
        if len(unique_wrongs) < 3:
            return False

        opts = [correct.strip()] + rng.sample(unique_wrongs, 3)
        if len({o.lower() for o in opts}) < 4:
            return False

        rng.shuffle(opts)
        global_used_q.add(norm_q)
        if norm_fact:
            global_used_facts.add(norm_fact)

        questions.append({
            "question": q_text,
            "options": opts,
            "answer": correct.strip(),
            "explanation": explanation,
            "source_url": url,
        })
        return True

    # Style 1: Term -> Definition
    rng.shuffle(concept_defs)
    all_defs = [c[1] for c in concept_defs]
    for term, defn, norm_s, url in concept_defs:
        if len(questions) >= count:
            break
        q = f"In {class_level} {subject}, which definition accurately explains {term}?"
        try_add(q, defn, all_defs, norm_s, url, f"{term} is defined as: {defn}")

    # Style 2: Definition -> Term
    rng.shuffle(concept_defs)
    for term, defn, norm_s, url in concept_defs:
        if len(questions) >= count:
            break
        q = f"Identify the {subject} concept described as: \"{defn}\""
        try_add(q, term, concept_terms + clean_titles, norm_s, url, f"The description corresponds to {term}.")

    # Style 3: Cloze / Fill-in-the-Blank from verified lesson facts
    rng.shuffle(facts)
    for clean_title, topic_name, sent, norm_s, url in facts:
        if len(questions) >= count:
            break
        words = sent.split()
        candidates = [
            w.strip(".,;:()") for w in words[2:-1]
            if len(w.strip(".,;:()")) >= 6 and w.strip(".,;:()").isalpha()
        ]
        if not candidates:
            continue
        target_word = rng.choice(candidates)
        blanked = re.sub(rf"\b{re.escape(target_word)}\b", "________", sent, count=1)
        if blanked == sent:
            continue
        word_wrongs = [
            w.strip(".,;:()") for _, _, s2, _, _ in facts[:30]
            for w in s2.split()
            if len(w.strip(".,;:()")) >= 5 and w.strip(".,;:()").isalpha()
            and w.strip(".,;:()").lower() != target_word.lower()
        ]
        q = f"Complete the following {class_level} {subject} statement: \"{blanked}\""
        try_add(q, target_word, word_wrongs, norm_s, url, f"The missing term in this {topic_name} statement is '{target_word}'.")

    # Style 4: Fact -> Lesson Topic Association
    rng.shuffle(facts)
    for clean_title, topic_name, sent, norm_s, url in facts:
        if len(questions) >= count:
            break
        q = f"Which {class_level} {subject} lesson topic is directly illustrated by the statement: \"{sent}\""
        try_add(q, clean_title, clean_titles + clean_topics, norm_s, url, f"This fact belongs to the lesson on {clean_title} ({topic_name}).")

    # Style 5: Statement Verification (4 distinct statements, 1 true lesson fact)
    rng.shuffle(facts)
    all_fact_sents = [f[2] for f in facts]
    for clean_title, topic_name, sent, norm_s, url in facts:
        if len(questions) >= count:
            break
        q = f"Select the factually accurate statement relating to {clean_title} in {class_level} {subject}:"
        try_add(q, sent, all_fact_sents, norm_s, url, f"Verified from {class_level} {subject} ({topic_name}).")

    return questions[:count]


def safe_write_json(path: Path, data: dict):
    tmp = path.with_suffix(".tmp")
    payload = json.dumps(data, indent=2, ensure_ascii=False)
    tmp.write_text(payload, encoding="utf-8")
    for attempt in range(6):
        try:
            os.replace(tmp, path)
            return
        except PermissionError:
            time.sleep(0.15 * (attempt + 1))
    path.write_text(payload, encoding="utf-8")
    tmp.unlink(missing_ok=True)


def generate_comparison_reports(courses: list, out_dir: Path):
    rows = []
    topic_courses = defaultdict(set)

    for c in courses:
        code = c["subject_code"]
        cluster = SUBJECT_CLUSTERS.get(code, "General Studies")
        modules = c.get("modules", [])
        lessons = [l for m in modules for l in m.get("lessons", [])]
        total_words = sum(len((l.get("lesson_notes") or l.get("content") or "").split()) for l in lessons)
        avg_words = round(total_words / len(lessons), 1) if lessons else 0.0
        test_qs = sum(len(m.get("test", {}).get("questions", [])) for m in modules)
        exam_qs = len(c.get("final_exam", {}).get("questions", []))
        unique_titles = len({l.get("title") for l in lessons})

        for m in modules:
            for t in m.get("topics", []):
                topic_courses[t.strip()].add(f"{c['course_title']} ({c['class']})")

        # Weighted NERDC 2026 Compliance Score (100 max)
        lesson_score = min(40.0, (len(lessons) / 36.0) * 40.0)
        depth_score = min(30.0, (avg_words / 1600.0) * 30.0)
        distinct_score = min(15.0, (unique_titles / max(1, len(lessons))) * 15.0) if lessons else 0.0
        assessment_score = min(15.0, ((test_qs + exam_qs) / 125.0) * 15.0)
        compliance = round(lesson_score + depth_score + distinct_score + assessment_score, 1)

        rows.append({
            "course_title": c["course_title"],
            "class": c["class"],
            "subject_code": code,
            "cluster": cluster,
            "modules": len(modules),
            "lessons": len(lessons),
            "unique_lessons": unique_titles,
            "total_words": total_words,
            "avg_words_per_lesson": avg_words,
            "test_questions": test_qs,
            "exam_questions": exam_qs,
            "nerdc_compliance_score": compliance,
        })

    rows.sort(key=lambda r: (-r["nerdc_compliance_score"], -r["avg_words_per_lesson"], r["course_title"]))

    cluster_summary = defaultdict(lambda: {"courses": 0, "lessons": 0, "words": 0, "scores": []})
    for r in rows:
        cs = cluster_summary[r["cluster"]]
        cs["courses"] += 1
        cs["lessons"] += r["lessons"]
        cs["words"] += r["total_words"]
        cs["scores"].append(r["nerdc_compliance_score"])

    shared_topics = {
        t: sorted(cs) for t, cs in topic_courses.items() if len(cs) >= 2
    }

    report_json = {
        "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "total_courses": len(rows),
        "total_lessons": sum(r["lessons"] for r in rows),
        "overall_avg_words_per_lesson": round(
            sum(r["total_words"] for r in rows) / max(1, sum(r["lessons"] for r in rows)), 1
        ),
        "cluster_summary": {
            k: {
                "courses": v["courses"],
                "total_lessons": v["lessons"],
                "avg_words_per_lesson": round(v["words"] / max(1, v["lessons"]), 1),
                "avg_compliance_score": round(sum(v["scores"]) / max(1, len(v["scores"])), 1),
            }
            for k, v in sorted(cluster_summary.items())
        },
        "shared_cross_course_topics_count": len(shared_topics),
        "courses": rows,
    }

    json_path = out_dir / "course_comparison_report.json"
    md_path = out_dir / "course_comparison_report.md"
    json_path.write_text(json.dumps(report_json, indent=2, ensure_ascii=False), encoding="utf-8")

    md_lines = [
        "# NERDC 2025/2026 Cross-Course Comparison Report",
        f"- **Generated:** {report_json['generated_at']}",
        f"- **Total Courses:** {report_json['total_courses']}",
        f"- **Total Lessons:** {report_json['total_lessons']}",
        f"- **Overall Average Depth:** {report_json['overall_avg_words_per_lesson']} words/lesson",
        f"- **Cross-Course Shared Scheme Topics:** {len(shared_topics)}\n",
        "## Subject Cluster Comparison",
        "| Cluster | Courses | Total Lessons | Avg Words/Lesson | Avg NERDC Score |",
        "| :--- | :---: | :---: | :---: | :---: |",
    ]
    for cname, cdata in report_json["cluster_summary"].items():
        md_lines.append(
            f"| {cname} | {cdata['courses']} | {cdata['total_lessons']} | "
            f"{cdata['avg_words_per_lesson']} | {cdata['avg_compliance_score']}% |"
        )

    md_lines.extend([
        "\n## Course-by-Course Breakdown",
        "| Course | Class | Code | Lessons (Unique) | Avg Words | MCQs (Test+Exam) | NERDC Score |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: |",
    ])
    for r in rows:
        md_lines.append(
            f"| {r['course_title']} | {r['class']} | {r['subject_code']} | "
            f"{r['lessons']} ({r['unique_lessons']}) | {r['avg_words_per_lesson']} | "
            f"{r['test_questions']}+{r['exam_questions']} | {r['nerdc_compliance_score']}% |"
        )

    md_path.write_text("\n".join(md_lines), encoding="utf-8")
    return md_path, json_path


def main():
    parser = argparse.ArgumentParser(description="NERDC 2025/2026 Turbo Builder & Cross-Course Comparator")
    parser.add_argument("--workers", type=int, default=12, help="Number of concurrent Wikipedia fetcher threads")
    parser.add_argument("--refresh", action="store_true", help="Rebuild all lessons and MCQs from scratch")
    parser.add_argument("--target-words", type=int, default=1600, help="Target word count per lesson")
    parser.add_argument("--min-lessons", type=int, default=12, help="Minimum distinct lessons per module")
    parser.add_argument("--out-dir", type=str, default="output/nerdc_2026", help="Directory containing course JSONs")
    parser.add_argument("--compare-only", action="store_true", help="Only run cross-course comparison reports")
    args = parser.parse_args()

    t0 = time.time()
    out_dir = Path(args.out_dir)
    files = sorted(out_dir.glob("*/*.json"))
    if not files:
        print(f"No course JSON files found under {out_dir}", flush=True)
        return

    courses = [json.loads(f.read_text(encoding="utf-8")) for f in files]

    if args.compare_only:
        md_path, json_path = generate_comparison_reports(courses, out_dir)
        print(f"Comparison reports generated in {time.time() - t0:.1f}s:\n - {md_path}\n - {json_path}", flush=True)
        return

    safe_workers = max(1, min(args.workers, 14))
    min_raw_words = max(550, int(args.target_words * 0.45))
    pools = build_subject_pools(
        courses, workers=safe_workers, target_words=args.target_words, min_words=min_raw_words, use_cache=not args.refresh
    )

    global_used_q = set()
    global_used_facts = set()
    updated_courses = 0
    total_lessons_count = 0
    total_words_count = 0
    total_unique_qs = 0

    for f, d in zip(files, courses):
        code = d["subject_code"]
        class_level = d.get("class", "JSS1")
        stream = d.get("stream", "General")
        is_jss = class_level.upper().startswith("JSS")

        raw_pool = pools.get(code, [])
        if is_jss:
            pool = [a for a in raw_pool if not any(bt in a["title"].lower() for bt in JSS_BLOCKED_TERMS)]
        else:
            pool = list(raw_pool)

        if not pool:
            print(f"[SKIP] {d['course_title']} ({class_level}) ({code}): 0 articles available, keeping existing.", flush=True)
            continue

        used_titles_in_course = set()
        if not args.refresh:
            for m in d.get("modules", []):
                for l in m.get("lessons", []):
                    used_titles_in_course.add(l.get("title", ""))

        pool_idx = 0
        changed = False

        def pick_distinct_article():
            nonlocal pool_idx
            for _ in range(len(pool)):
                cand = pool[pool_idx % len(pool)]
                pool_idx += 1
                if cand["title"] not in used_titles_in_course:
                    used_titles_in_course.add(cand["title"])
                    return cand
            return None

        for m in d.get("modules", []):
            topics = m.get("topics") or [m["title"]]
            if args.refresh:
                m["lessons"] = []

            # Expand existing short lessons if not refreshing
            if not args.refresh:
                for l in m["lessons"]:
                    wc = len((l.get("lesson_notes") or l.get("content") or "").split())
                    if wc < int(args.target_words * 0.7):
                        art = pick_distinct_article()
                        if art:
                            topic = l.get("topic") or topics[0]
                            notes = format_nerdc_2026_outline(
                                d["course_title"], class_level, stream, m["term"], topic, art["title"], art["content"]
                            )
                            l.update({
                                "title": art["title"],
                                "word_count": len(notes.split()),
                                "lesson_notes": notes,
                                "content": art["content"],
                                "source_url": art["source_url"],
                                "licence": art["licence"],
                            })
                            changed = True

            # Top up module to >= min_lessons distinct articles
            t_i = len(m["lessons"])
            while len(m["lessons"]) < args.min_lessons:
                art = pick_distinct_article()
                if art is None:
                    break
                topic = topics[t_i % len(topics)]
                t_i += 1
                notes = format_nerdc_2026_outline(
                    d["course_title"], class_level, stream, m["term"], topic, art["title"], art["content"]
                )
                m["lessons"].append({
                    "course_title": d["course_title"],
                    "module_title": m["title"],
                    "topic": topic,
                    "title": art["title"],
                    "word_count": len(notes.split()),
                    "lesson_notes": notes,
                    "content": art["content"],
                    "source_url": art["source_url"],
                    "licence": art["licence"],
                })
                changed = True

        # Always rebuild globally unique MCQs when lessons exist
        all_lessons = [l for m in d.get("modules", []) for l in m.get("lessons", [])]
        if all_lessons:
            for m in d.get("modules", []):
                m_qs = build_unique_mcqs(
                    m["lessons"],
                    m.get("topics", []),
                    d["subject"],
                    class_level,
                    25,
                    global_used_q,
                    global_used_facts,
                    f"{code}-{class_level}-M{m['number']}",
                )
                m.setdefault("test", {})["questions"] = m_qs
                total_unique_qs += len(m_qs)

            all_topics = [t for m in d.get("modules", []) for t in m.get("topics", [])]
            exam_qs = build_unique_mcqs(
                all_lessons,
                all_topics,
                d["subject"],
                class_level,
                50,
                global_used_q,
                global_used_facts,
                f"{code}-{class_level}-EXAM",
            )
            d.setdefault("final_exam", {})["questions"] = exam_qs
            total_unique_qs += len(exam_qs)
            changed = True

        for l in all_lessons:
            total_lessons_count += 1
            total_words_count += len((l.get("lesson_notes") or l.get("content") or "").split())

        if changed:
            safe_write_json(f, d)
            updated_courses += 1

    md_path, json_path = generate_comparison_reports(courses, out_dir)
    avg_depth = round(total_words_count / max(1, total_lessons_count), 1)
    print(
        f"DONE in {time.time() - t0:.1f}s! Updated {updated_courses}/{len(files)} courses | "
        f"Total lessons: {total_lessons_count} | Avg depth: {avg_depth} words/lesson | "
        f"Unique questions generated: {total_unique_qs}",
        flush=True,
    )
    print(f"Comparison reports saved to:\n - {md_path}\n - {json_path}", flush=True)


if __name__ == "__main__":
    main()
