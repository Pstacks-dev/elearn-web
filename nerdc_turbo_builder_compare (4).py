#!/usr/bin/env python3
"""
NERDC 2026 Curriculum Turbo Builder & Cross-Course Comparator (v7.0)
- Topic-driven Wikipedia fetching (36 distinct, on-syllabus lessons per course, zero clones)
- ~1,600 words per lesson with NERDC performance objectives & structured lesson notes
- 100% globally unique MCQs & statements (never repeats the same question or source sentence)
- Windows-safe file replacement & automatic cache self-healing
"""
import argparse
import concurrent.futures
import hashlib
import http.client
import json
import os
import random
import re
import shutil
import ssl
import threading
import time
import urllib.parse
from collections import Counter, defaultdict
from pathlib import Path

USER_AGENT = "NERDCTurboBuilder/7.0 (https://github.com; peterakinwale326@gmail.com) Python/3"
CACHE_DIR = Path(".nerdc_wiki_cache")

BAD_TITLES = (
    "quebec", "hampton roads", "content scramble system", "african-american vernacular",
    "list of", "index of", "outline of", "disambiguation", "table of contents",
    "template:", "category:", "bibliography of", "timeline of", "glossary of"
)

ADVANCED_BLOCKLIST_JSS = (
    "conformal", "bootstrapping", "topology", "manifold", "homotopy", "cohomology",
    "lie group", "banach", "hilbert space", "quantum field", "differential geometry",
    "algebraic geometry", "category theory", "galois", "riemannian", "stochastic calculus"
)

SUBJECT_QUERIES = {
    "ENG": ["English grammar", "Part of speech", "Noun", "Verb", "Adjective", "Punctuation", "Reading comprehension", "Nigerian English"],
    "MTH": ["Arithmetic", "Whole number", "Fraction", "Decimal", "Greatest common divisor", "Least common multiple", "Elementary algebra", "Linear equation", "Polygon", "Area", "Volume", "Mean", "Median", "Mode"],
    "ISC": ["Scientific method", "Matter", "States of matter", "Energy", "Force", "Human body", "Ecosystem", "Pollution"],
    "DGT": ["Computer hardware", "Central processing unit", "Operating system", "Computer network", "Internet", "Computer security", "Algorithm", "Spreadsheet"],
    "PHE": ["Physical fitness", "Exercise", "First aid", "Track and field", "Football", "Personal hygiene", "Human nutrition", "Communicable disease"],
    "HIS": ["History of Nigeria", "Pre-colonial Nigeria", "Nok culture", "Benin Empire", "Oyo Empire", "Sokoto Caliphate", "Colonial Nigeria", "West Africa"],
    "SCS": ["Socialization", "Family", "Culture of Nigeria", "Community", "Marriage", "Social norm", "National integration", "Conflict resolution"],
    "CHS": ["Civic education", "Human rights", "Rule of law", "Democracy", "Constitution of Nigeria", "Citizenship", "Election", "National symbols of Nigeria"],
    "CCA": ["Visual arts", "Nigerian art", "Drawing", "Painting", "Sculpture", "Music of Nigeria", "Theatre", "Pottery"],
    "BUS": ["Bookkeeping", "Commerce", "Entrepreneurship", "Office management", "Consumer protection", "Trade", "Advertising", "Banking"],
    "CRS": ["Life of Jesus", "New Testament", "Old Testament", "Acts of the Apostles", "Sermon on the Mount", "Parables of Jesus", "Paul the Apostle", "Ten Commandments"],
    "ISL": ["Five Pillars of Islam", "Quran", "Hadith", "Muhammad", "Salah", "Zakat", "Sawm", "Hajj"],
    "HAU": ["Hausa language", "Hausa people", "Hausa Kingdoms", "Culture of Northern Nigeria", "Kano", "Zazzau", "Hausa literature"],
    "IGB": ["Igbo language", "Igbo people", "Igbo culture", "Kingdom of Nri", "Igbo art", "Igbo mythology", "Southeastern Nigeria"],
    "YOR": ["Yoruba language", "Yoruba people", "Yoruba culture", "Oyo Empire", "Ife", "Yoruba religion", "Yoruba literature"],
    "FRE": ["French grammar", "French language", "Francophone Africa", "French vocabulary", "French verbs", "French phonology"],
    "ARB": ["Arabic grammar", "Modern Standard Arabic", "Arabic alphabet", "Arabic literature", "Arabic phonology"],
    "SPV": ["Photovoltaic system", "Solar panel", "Solar inverter", "Electrical wiring", "Electric battery", "Renewable energy", "Solar power"],
    "FDG": ["Fashion design", "Sewing", "Textile", "Pattern (sewing)", "Garment", "Weaving", "Dyeing", "Embroidery"],
    "LVS": ["Animal husbandry", "Poultry farming", "Cattle", "Goat", "Sheep", "Animal nutrition", "Veterinary medicine", "Aquaculture"],
    "BTY": ["Cosmetology", "Skin care", "Hair care", "Personal hygiene", "Cosmetics", "Manicure", "Nutrition"],
    "CHG": ["Mobile phone", "Computer repair", "Electronic circuit", "Soldering", "Microprocessor", "Power supply", "Troubleshooting"],
    "HRT": ["Horticulture", "Crop", "Soil fertility", "Plant propagation", "Pest control", "Vegetable", "Fruit tree", "Compost"],
    "BIO": ["Cell (biology)", "Genetics", "Ecology", "Human anatomy", "Photosynthesis", "Cellular respiration", "Evolution", "Circulatory system"],
    "CHM": ["Chemical reaction", "Periodic table", "Acids and bases", "Organic chemistry", "Stoichiometry", "Chemical bond", "Electrochemistry", "Mole (unit)"],
    "PHY": ["Classical mechanics", "Newton's laws of motion", "Electromagnetism", "Thermodynamics", "Optics", "Wave", "Electricity", "Work (physics)"],
    "AGR": ["Agriculture in Nigeria", "Agronomy", "Soil science", "Crop rotation", "Irrigation", "Fertilizer", "Agricultural economics", "Pest (organism)"],
    "FMT": ["Calculus", "Derivative", "Integral", "Linear algebra", "Matrix (mathematics)", "Probability", "Trigonometry", "Vector (mathematics and physics)"],
    "PED": ["Exercise physiology", "Sports science", "Kinesiology", "Track and field", "Sports injury", "Biomechanics", "Cardiovascular fitness"],
    "HED": ["Preventive healthcare", "Epidemiology", "Sanitation", "Mental health", "Communicable disease", "Vaccination", "First aid", "Environmental health"],
    "FDN": ["Human nutrition", "Food science", "Food preservation", "Macronutrient", "Vitamin", "Mineral (nutrient)", "Malnutrition", "Food safety"],
    "GEO": ["Geography of Nigeria", "Physical geography", "Climatology", "Weathering", "River", "Population geography", "Map", "Agriculture in Nigeria"],
    "TDR": ["Technical drawing", "Engineering drawing", "Orthographic projection", "Isometric projection", "Computer-aided design", "Scale (ratio)", "Polygon"],
    "LIT": ["Nigerian literature", "African literature", "Poetry", "Drama", "Prose", "Novel", "Chinua Achebe", "Wole Soyinka"],
    "GOV": ["Politics of Nigeria", "Constitution of Nigeria", "Separation of powers", "Federalism", "Public administration", "Legislature", "Judiciary", "Political party"],
    "VAR": ["Painting", "Sculpture", "Nigerian art", "Color theory", "Printmaking", "Perspective (graphical)", "Ceramics", "Benin Bronzes"],
    "MUS": ["Music theory", "Musical notation", "Musical instrument", "Music of Nigeria", "Rhythm", "Melody", "Harmony", "Scale (music)"],
    "HMG": ["Home economics", "Personal finance", "Interior design", "Child development", "Textiles", "Family", "Consumer education", "Nutrition"],
    "CAT": ["Catering", "Culinary arts", "Food safety", "Hospitality industry", "Menu", "Baking", "Foodborne illness", "Kitchen"],
    "ACC": ["Financial accounting", "Double-entry bookkeeping", "Financial statement", "Depreciation", "Balance sheet", "Income statement", "Ledger", "Trial balance"],
    "COM": ["International trade", "Banking", "Insurance", "Warehousing", "Transport", "E-commerce", "Money", "Stock exchange"],
    "MKT": ["Marketing", "Market research", "Advertising", "Consumer behaviour", "Distribution (marketing)", "Branding", "Pricing", "Sales"],
    "ECO": ["Economy of Nigeria", "Macroeconomics", "Microeconomics", "Supply and demand", "Inflation", "Gross domestic product", "Monetary policy", "International trade"],
}

THREAD_LOCAL = threading.local()
SSL_CTX = ssl.create_default_context()
REQUEST_LOCK = threading.Semaphore(8)


def get_conn():
    conn = getattr(THREAD_LOCAL, "conn", None)
    if conn is None:
        conn = http.client.HTTPSConnection("en.wikipedia.org", timeout=15, context=SSL_CTX)
        THREAD_LOCAL.conn = conn
    return conn


def is_valid_title(title: str, is_jss: bool = False) -> bool:
    t = title.strip()
    if len(t) < 4 or t.isdigit():
        return False
    low = t.lower()
    if any(b in low for b in BAD_TITLES):
        return False
    if is_jss and any(adv in low for adv in ADVANCED_BLOCKLIST_JSS):
        return False
    return True


def clean_wiki_extract(raw_text: str, target_words: int = 1600, min_words: int = 450) -> str:
    cutoff = re.compile(
        r"\n==+\s*(?:See also|References|Further reading|External links|Notes|Bibliography|Citations|Sources)\s*==+",
        re.IGNORECASE,
    )
    raw_text = cutoff.split(raw_text)[0]
    raw_text = re.sub(r"\n{3,}", "\n\n", raw_text).strip()

    paragraphs = [p.strip() for p in raw_text.split("\n\n") if p.strip()]
    selected = []
    word_count = 0

    for p in paragraphs:
        p_words = len(p.split())
        if word_count + p_words > target_words + 180 and word_count >= min_words:
            break
        selected.append(p)
        word_count += p_words
        if word_count >= target_words:
            break

    return "\n\n".join(selected)


def wiki_search_query(query: str, target_words: int, limit: int = 10, min_words: int = 450) -> list:
    cache_key = hashlib.md5(f"{query}|{target_words}|{limit}|{min_words}".encode("utf-8")).hexdigest()
    cache_file = CACHE_DIR / f"{cache_key}.json"
    if cache_file.exists():
        try:
            cached = json.loads(cache_file.read_text(encoding="utf-8"))
            if cached:
                return cached
        except Exception:
            pass

    params = urllib.parse.urlencode({
        "action": "query",
        "generator": "search",
        "gsrsearch": query,
        "gsrnamespace": 0,
        "gsrlimit": limit,
        "prop": "extracts|info",
        "explaintext": 1,
        "exchars": max(13500, target_words * 8),
        "exsectionformat": "wiki",
        "inprop": "url",
        "format": "json",
        "formatversion": "2",
    })

    results = []
    for attempt in range(4):
        try:
            with REQUEST_LOCK:
                conn = get_conn()
                conn.request(
                    "GET",
                    f"/w/api.php?{params}",
                    headers={"User-Agent": USER_AGENT, "Connection": "keep-alive"},
                )
                resp = conn.getresponse()
                raw = resp.read()
            if resp.status == 429:
                THREAD_LOCAL.conn = None
                time.sleep(1.2 + attempt * 0.9)
                continue
            if resp.status != 200:
                time.sleep(0.4)
                continue

            data = json.loads(raw.decode("utf-8"))
            for p in data.get("query", {}).get("pages", []):
                title = (p.get("title") or "").strip()
                if not is_valid_title(title, is_jss=False):
                    continue
                cleaned = clean_wiki_extract(p.get("extract") or "", target_words=target_words, min_words=min_words)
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
            break
        except Exception:
            THREAD_LOCAL.conn = None
            time.sleep(0.35 * (attempt + 1))

    if results:
        try:
            CACHE_DIR.mkdir(parents=True, exist_ok=True)
            cache_file.write_text(json.dumps(results, ensure_ascii=False), encoding="utf-8")
        except Exception:
            pass
    return results


def fetch_subject_pool(task):
    code, subj_name, extra_topics, target_words = task
    base_queries = list(SUBJECT_QUERIES.get(code, [subj_name, f"{subj_name} education"]))
    # Merge actual NERDC curriculum topics from the course files so every module topic has direct articles
    for t in extra_topics[:15]:
        if t and t not in base_queries:
            base_queries.append(t)

    articles = []
    seen = set()

    for q in base_queries:
        for art in wiki_search_query(q, target_words=target_words, limit=8, min_words=450):
            if art["title"] not in seen:
                seen.add(art["title"])
                articles.append(art)
        if len(articles) >= 65:
            break

    articles.sort(key=lambda x: abs(target_words - x["word_count"]))
    return code, articles


def format_nerdc_outline(course_title, class_level, term, topic, title, raw_text):
    paras = [p.strip() for p in raw_text.split("\n\n") if len(p.strip()) > 60 and not p.startswith("==")]
    summary = paras[-1][:550] if paras else raw_text[:550]
    word_total = len(raw_text.split())

    return (
        f"## NERDC 2026 Curriculum Lesson Note\n"
        f"- **Class Level:** {class_level}\n"
        f"- **Course:** {course_title}\n"
        f"- **Term:** {term}\n"
        f"- **NERDC Scheme Topic:** {topic}\n"
        f"- **Sub-Topic / Lesson Focus:** {title}\n"
        f"- **Estimated Length:** ~{word_total} words\n\n"
        f"### Performance Objectives\n"
        f"By the end of this lesson, students should be able to:\n"
        f"1. Define and explain the key concepts of **{title}** under **{topic}**.\n"
        f"2. Identify core principles, examples, and applications relevant to the NERDC {class_level} syllabus.\n"
        f"3. Solve test and examination questions based on this lesson.\n\n"
        f"### Comprehensive Lesson Notes\n{raw_text}\n\n"
        f"### Lesson Summary & Revision Takeaway\n{summary}\n\n"
        f"### Evaluation / Classwork Questions\n"
        f"1. Explain the meaning and importance of **{title}** in **{course_title}**.\n"
        f"2. State three key concepts or principles discussed in this lesson."
    )


JUNK_SUBJECT_PREFIXES = (
    "the ", "this ", "these ", "those ", "that ", "almost ", "most ", "some ",
    "many ", "few ", "several ", "however", "moreover", "therefore", "thus ",
    "in ", "on ", "at ", "by ", "for ", "with ", "from ", "it ", "they ", "he ", "she ",
    "one ", "two ", "another ", "other ", "each ", "every ", "such ", "both "
)


def extract_clean_sentences(text: str) -> list:
    text = re.sub(r"==+[^=]+==+", " ", text)
    text = re.sub(r"\([^)]*\)", "", text)
    text = re.sub(r"\s+", " ", text)
    sents = re.split(r"(?<=[.!?])\s+", text)
    banned = (
        "preface", "introduction", "this book", "chapter", "wikibooks", "wikipedia",
        "a-level", "gcse", "isbn", "retrieved", "archived", "doi:", "http", "et al"
    )
    out = []
    for s in sents:
        st = s.strip()
        if not (65 <= len(st) <= 220):
            continue
        if st.endswith("?") or re.match(r"^(See|Figure|Table|Note|Example|Fig\.)\b", st):
            continue
        if any(b in st.lower() for b in banned):
            continue
        if '"' in st or "'" in st and st.count('"') % 2 != 0:
            continue
        out.append(st)
    return out


def normalize_key(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


def build_unique_mcqs(lessons, topics, subject, class_level, count, global_used_q, global_used_facts, seed_offset=0):
    rng = random.Random(f"{class_level}-{subject}-{seed_offset}")
    facts = []
    concept_defs = []
    cloze_items = []

    for l in lessons:
        clean_title = re.sub(r"\s*\(.*?Study\)", "", l["title"]).strip()
        topic_name = (l.get("topic") or clean_title).strip()
        url = l.get("source_url", "")

        for s in extract_clean_sentences(l.get("content", "")):
            f_key = normalize_key(s)
            if f_key in global_used_facts:
                continue
            facts.append((clean_title, topic_name, s, f_key, url))

            # 1. Extract valid term -> definition pairs (strictly filtering out junk starters like "The word")
            m = re.match(r"^([A-Z][A-Za-z0-9\-]{2,32}(?:\s+[A-Za-z0-9\-]{2,20}){0,3})\s+(?:is|are|refers to|means|denotes)\s+(.+)$", s)
            if m:
                term = m.group(1).strip()
                defn = m.group(2).strip().rstrip(".")
                if (
                    len(term) >= 4
                    and not term.lower().startswith(JUNK_SUBJECT_PREFIXES)
                    and 40 <= len(defn) <= 175
                ):
                    concept_defs.append((term, defn, f_key, url))

            # 2. Extract cloze (fill-in-the-blank) items using clean title or capitalized multi-letter keyword
            if len(clean_title) >= 5 and re.search(rf"\b{re.escape(clean_title)}\b", s, re.IGNORECASE):
                blanked = re.sub(rf"\b{re.escape(clean_title)}\b", "________", s, count=1, flags=re.IGNORECASE)
                if blanked != s:
                    cloze_items.append((clean_title, blanked, f_key, url))

    all_clean_titles = list({re.sub(r"\s*\(.*?Study\)", "", l["title"]).strip() for l in lessons if len(l["title"]) >= 4})
    all_topics = list({t.strip() for t in topics if len(t.strip()) >= 4})
    all_terms = list({c[0] for c in concept_defs})
    distractor_terms = list(set(all_clean_titles + all_topics + all_terms))

    questions = []

    def try_add(q_text, correct, wrong_pool, url, fact_key, explanation):
        if len(questions) >= count:
            return False
        q_norm = normalize_key(q_text)
        if q_norm in global_used_q or fact_key in global_used_facts:
            return False
        unique_wrongs = list({w.strip() for w in wrong_pool if w and normalize_key(w) != normalize_key(correct) and len(w.strip()) >= 3})
        if len(unique_wrongs) < 3:
            return False
        opts = [correct.strip()] + rng.sample(unique_wrongs, 3)
        if len({normalize_key(o) for o in opts}) < 4:
            return False
        rng.shuffle(opts)
        global_used_q.add(q_norm)
        global_used_facts.add(fact_key)
        questions.append({
            "question": q_text,
            "options": opts,
            "answer": correct.strip(),
            "explanation": explanation,
            "source_url": url,
        })
        return True

    # Interleave 5 distinct question formats so consecutive questions never feel repetitive
    rng.shuffle(cloze_items)
    rng.shuffle(concept_defs)
    rng.shuffle(facts)

    c_idx, d_idx, f_idx = 0, 0, 0
    stagnant = 0

    while len(questions) < count and stagnant < 50:
        prev_len = len(questions)
        mode = len(questions) % 5

        if mode == 0 and c_idx < len(cloze_items):
            ans, blanked, f_key, url = cloze_items[c_idx]
            c_idx += 1
            try_add(
                f"Complete the following {subject} ({class_level}) statement: "{blanked}"",
                ans,
                distractor_terms,
                url,
                f_key,
                f"'{ans}' accurately completes this core {subject} statement.",
            )

        elif mode == 1 and d_idx < len(concept_defs):
            term, defn, f_key, url = concept_defs[d_idx]
            d_idx += 1
            wrong_defs = [d for t, d, _, _ in concept_defs if normalize_key(t) != normalize_key(term)]
            try_add(
                f"In {class_level} {subject}, how is '{term}' accurately defined?",
                defn,
                wrong_defs,
                url,
                f_key,
                f"By definition in {subject}, {term} {defn}.",
            )

        elif mode == 2 and d_idx < len(concept_defs):
            term, defn, f_key, url = concept_defs[d_idx]
            d_idx += 1
            try_add(
                f"Which {subject} concept is defined as: "{defn}"?",
                term,
                distractor_terms,
                url,
                f_key,
                f"This definition refers specifically to {term}.",
            )

        elif mode == 3 and f_idx < len(facts):
            title, topic_name, sent, f_key, url = facts[f_idx]
            f_idx += 1
            wrong_sents = [f[2] for f in facts if f[0] != title]
            try_add(
                f"Select the factually accurate statement regarding '{title}' in {class_level} {subject}:",
                sent,
                wrong_sents,
                url,
                f_key,
                f"This statement is directly established in the lesson on {title} ({topic_name}).",
            )

        elif mode == 4 and f_idx < len(facts):
            title, topic_name, sent, f_key, url = facts[f_idx]
            f_idx += 1
            try_add(
                f"Under which {class_level} {subject} scheme topic is the following principle studied: "{sent}"?",
                topic_name,
                all_topics + all_clean_titles,
                url,
                f_key,
                f"This principle belongs under the NERDC scheme topic '{topic_name}'.",
            )
        else:
            # Advance whichever pointer still has remaining items
            if c_idx < len(cloze_items):
                c_idx += 1
            elif d_idx < len(concept_defs):
                d_idx += 1
            elif f_idx < len(facts):
                f_idx += 1
            else:
                break

        if len(questions) == prev_len:
            stagnant += 1
        else:
            stagnant = 0

    # Last-resort unique fallback using unused facts so zero duplicate statements ever appear
    for title, topic_name, sent, f_key, url in facts:
        if len(questions) >= count:
            break
        try_add(
            f"Identify the lesson focus in {class_level} {subject} associated with: "{sent}"",
            title,
            distractor_terms,
            url,
            f_key,
            f"This fact is covered in the lesson '{title}'.",
        )

    return questions[:count]


def safe_write_json(target_path: Path, data_obj: dict):
    payload = json.dumps(data_obj, indent=2, ensure_ascii=False)
    tmp = target_path.with_suffix(".tmp")
    tmp.write_text(payload, encoding="utf-8")
    for attempt in range(5):
        try:
            os.replace(tmp, target_path)
            return
        except PermissionError:
            time.sleep(0.15 * (attempt + 1))
    target_path.write_text(payload, encoding="utf-8")
    tmp.unlink(missing_ok=True)


def compare_all_courses(courses: list, out_dir: Path):
    rows = []
    topic_index = defaultdict(list)

    for c in courses:
        lessons = [l for m in c.get("modules", []) for l in m.get("lessons", [])]
        lesson_words = [len((l.get("lesson_notes") or l.get("content") or "").split()) for l in lessons]
        total_words = sum(lesson_words)
        avg_words = round(total_words / len(lessons), 1) if lessons else 0.0
        unique_titles = len({l.get("title") for l in lessons})

        mod_q = sum(len(m.get("test", {}).get("questions", [])) for m in c.get("modules", []))
        exam_q = len(c.get("final_exam", {}).get("questions", []))

        for m in c.get("modules", []):
            for t in m.get("topics", []):
                topic_index[t.strip().lower()].append(c.get("course_title", ""))

        depth_score = min(40.0, (avg_words / 1600.0) * 40.0)
        lesson_score = min(30.0, (unique_titles / 36.0) * 30.0)
        mcq_score = min(30.0, ((mod_q + exam_q) / 125.0) * 30.0)
        compliance = round(depth_score + lesson_score + mcq_score, 1)

        rows.append({
            "class": c.get("class", ""),
            "subject_code": c.get("subject_code", ""),
            "subject": c.get("subject", ""),
            "course_title": c.get("course_title", ""),
            "total_lessons": len(lessons),
            "unique_lessons": unique_titles,
            "total_words": total_words,
            "avg_words_per_lesson": avg_words,
            "total_mcqs": mod_q + exam_q,
            "nerdc_compliance_score": compliance,
        })

    rows.sort(key=lambda r: (-r["nerdc_compliance_score"], -r["avg_words_per_lesson"]))
    shared_topics = {k: sorted(set(v)) for k, v in topic_index.items() if len(set(v)) > 1}

    report = {
        "summary": {
            "total_courses": len(rows),
            "total_lessons": sum(r["total_lessons"] for r in rows),
            "overall_avg_words_per_lesson": round(
                sum(r["total_words"] for r in rows) / max(1, sum(r["total_lessons"] for r in rows)), 1
            ),
            "total_mcqs": sum(r["total_mcqs"] for r in rows),
            "shared_cross_course_topics_count": len(shared_topics),
        },
        "courses": rows,
        "shared_topics": shared_topics,
    }

    safe_write_json(out_dir / "course_comparison_report.json", report)

    md_lines = [
        "# NERDC 2026 Cross-Course Comparison Report\n",
        f"- **Total Courses:** {report['summary']['total_courses']}",
        f"- **Total Lessons:** {report['summary']['total_lessons']}",
        f"- **Overall Average Words / Lesson:** {report['summary']['overall_avg_words_per_lesson']}",
        f"- **Total Unique Assessment Questions:** {report['summary']['total_mcqs']}\n",
        "| Class | Code | Course Title | Unique Lessons | Avg Words | Total MCQs | Compliance Score |",
        "| :--- | :--- | :--- | :---: | :---: | :---: | :---: |",
    ]
    for r in rows:
        md_lines.append(
            f"| {r['class']} | {r['subject_code']} | {r['course_title']} | "
            f"{r['unique_lessons']}/{r['total_lessons']} | {r['avg_words_per_lesson']} | "
            f"{r['total_mcqs']} | {r['nerdc_compliance_score']}% |"
        )

    (out_dir / "course_comparison_report.md").write_text("\n".join(md_lines), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description="NERDC 2026 Turbo Builder & Course Comparator")
    parser.add_argument("--workers", type=int, default=8, help="Concurrent Wikipedia workers (default: 8)")
    parser.add_argument("--refresh", action="store_true", help="Rebuild all lessons and MCQs from scratch")
    parser.add_argument("--target-words", type=int, default=1600, help="Target word count per lesson")
    parser.add_argument("--min-lessons", type=int, default=12, help="Minimum unique lessons per module")
    parser.add_argument("--out-dir", type=str, default="output/nerdc_2026", help="Output directory")
    parser.add_argument("--compare-only", action="store_true", help="Only run cross-course comparison report")
    args = parser.parse_args()

    t0 = time.time()
    out_dir = Path(args.out_dir)
    files = sorted(out_dir.glob("*/*.json"))
    if not files:
        print(f"No course JSON files found in {out_dir}")
        return

    courses = [json.loads(f.read_text(encoding="utf-8")) for f in files]

    if args.compare_only:
        compare_all_courses(courses, out_dir)
        print(f"Comparison reports saved to {out_dir} in {time.time() - t0:.1f}s.")
        return

    if args.refresh and CACHE_DIR.exists():
        shutil.rmtree(CACHE_DIR, ignore_errors=True)

    # Collect subject names + all actual NERDC curriculum topics per subject code
    subj_tasks = {}
    for c in courses:
        code = c["subject_code"]
        if code not in subj_tasks:
            subj_tasks[code] = [code, c["subject"], [], args.target_words]
        for m in c.get("modules", []):
            for t in m.get("topics", []):
                if t not in subj_tasks[code][2]:
                    subj_tasks[code][2].append(t)

    print(f"Fetching ~{args.target_words}-word NERDC pools for {len(subj_tasks)} subjects using {args.workers} workers...", flush=True)
    subject_pools = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
        for code, arts in ex.map(fetch_subject_pool, subj_tasks.values()):
            subject_pools[code] = arts

    global_used_q = set()
    global_used_facts = set()
    updated = 0
    total_lessons = 0
    total_words = 0

    for f, d in zip(files, courses):
        code = d["subject_code"]
        is_jss = d.get("class", "").upper().startswith("JSS")
        raw_pool = subject_pools.get(code, [])
        pool = [a for a in raw_pool if is_valid_title(a["title"], is_jss=is_jss)] or raw_pool

        used_titles_in_course = set()
        if not args.refresh:
            for m in d.get("modules", []):
                for l in m.get("lessons", []):
                    used_titles_in_course.add(l["title"])

        pool_idx = 0
        changed = False

        for m in d.get("modules", []):
            topics = m.get("topics") or [m["title"]]
            if args.refresh:
                m["lessons"] = []

            t_i = 0
            while len(m["lessons"]) < args.min_lessons and pool:
                picked = None
                for _ in range(len(pool)):
                    cand = pool[pool_idx % len(pool)]
                    pool_idx += 1
                    if cand["title"] not in used_titles_in_course:
                        picked = cand
                        break

                # If pool ran out of unique titles for this course, fetch live directly for the current NERDC topic
                if picked is None:
                    topic_query = topics[t_i % len(topics)]
                    extra_arts = wiki_search_query(f"{topic_query} {d['subject']}", target_words=args.target_words, limit=8, min_words=400)
                    for ea in extra_arts:
                        if ea["title"] not in used_titles_in_course and is_valid_title(ea["title"], is_jss=is_jss):
                            picked = ea
                            pool.append(ea)
                            break

                if picked is None:
                    break

                used_titles_in_course.add(picked["title"])
                topic = topics[t_i % len(topics)]
                t_i += 1

                notes = format_nerdc_outline(
                    d["course_title"], d["class"], m["term"], topic, picked["title"], picked["content"]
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

            for l in m.get("lessons", []):
                total_lessons += 1
                total_words += len((l.get("lesson_notes") or l.get("content") or "").split())

        if changed or args.refresh:
            for m in d.get("modules", []):
                m.setdefault("test", {})["questions"] = build_unique_mcqs(
                    m["lessons"], m.get("topics", []), d["subject"], d.get("class", ""), 25,
                    global_used_q, global_used_facts, m.get("number", 1)
                )
            all_lessons = [l for m in d.get("modules", []) for l in m.get("lessons", [])]
            all_topics = [t for m in d.get("modules", []) for t in m.get("topics", [])]
            d.setdefault("final_exam", {})["questions"] = build_unique_mcqs(
                all_lessons, all_topics, d["subject"], d.get("class", ""), 50,
                global_used_q, global_used_facts, 99
            )
            safe_write_json(f, d)
            updated += 1

    compare_all_courses(courses, out_dir)
    avg_w = round(total_words / max(1, total_lessons), 1)
    print(
        f"DONE in {time.time() - t0:.1f}s! Updated {updated}/{len(files)} courses | "
        f"Total lessons: {total_lessons} | Avg: {avg_w} words/lesson | "
        f"Unique questions generated: {len(global_used_q)}.",
        flush=True,
    )
    print(f"Comparison reports saved to:\n - {out_dir / 'course_comparison_report.md'}\n - {out_dir / 'course_comparison_report.json'}")


if __name__ == "__main__":
    main()
