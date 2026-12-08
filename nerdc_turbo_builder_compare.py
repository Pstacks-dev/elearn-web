#!/usr/bin/env python3
"""
NERDC 2026 Turbo Builder & Course Comparator (v6.0)
- Targets genuine NERDC courses and expands/tops up lessons to ~1,600 words.
- Pulls curriculum-aligned Wikipedia extracts concurrently using 20 workers (< 60s).
- Generates a comprehensive course comparison report (JSON & Markdown) across all courses.
"""
import concurrent.futures
import http.client
import json
import os
import random
import re
import ssl
import threading
import time
import urllib.parse
from collections import defaultdict
from pathlib import Path

OUT_DIR = Path("output/nerdc_2026")
REPORT_JSON = OUT_DIR / "course_comparison_report.json"
REPORT_MD = OUT_DIR / "course_comparison_report.md"

USER_AGENT = "NERDCTurboBuilder/6.0 (https://github.com; peterakinwale326@gmail.com) Python/3"
WORKERS = 20
MIN_PER_MODULE = 12
TARGET_WORDS = 1600
MIN_WORDS = 650
EXPAND_THRESHOLD = 1100  # Existing lessons shorter than this will be expanded to ~1,600 words
TEST_Q_COUNT = 25
EXAM_Q_COUNT = 50

BAD_TITLES = (
    "quebec", "hampton roads", "content scramble system", "african-american vernacular",
    "list of", "index of", "outline of", "disambiguation", "table of contents",
    "template:", "category:", "bibliography of", "timeline of"
)

# Official NERDC Subject Grouping & Curriculum Search Queries
NERDC_CATEGORIES = {
    "Core & General": {"ENG", "MTH", "ISC", "DGT", "PHE", "SCS", "CHS"},
    "Sciences & Mathematics": {"BIO", "CHM", "PHY", "AGR", "FMT", "PED", "HED", "GEO"},
    "Humanities & Arts": {"HIS", "CRS", "ISL", "LIT", "GOV", "VAR", "MUS", "CCA"},
    "Languages": {"HAU", "IGB", "YOR", "FRE", "ARB"},
    "Business & Economics": {"BUS", "ACC", "COM", "MKT", "ECO"},
    "Technology & Vocational (Trade)": {"SPV", "FDG", "LVS", "BTY", "CHG", "HRT", "FDN", "TDR", "HMG", "CAT"},
}

SUBJECT_QUERIES = {
    "ENG": ["English grammar", "Parts of speech", "Essay writing", "Phonetics", "Nigerian English"],
    "MTH": ["Elementary algebra", "Euclidean geometry", "Arithmetic", "Trigonometry", "Statistics"],
    "ISC": ["Scientific method", "Matter", "Energy", "Human body", "Ecology"],
    "DGT": ["Computer hardware", "Operating system", "Computer network", "Cybersecurity", "Programming language"],
    "PHE": ["Physical fitness", "Human nutrition", "First aid", "Athletics", "Public health"],
    "HIS": ["History of Nigeria", "Pre-colonial Nigeria", "West Africa", "Colonial Nigeria", "Songhai Empire"],
    "SCS": ["Socialization", "Culture of Nigeria", "Family", "Social issue", "Community"],
    "CHS": ["Civic education", "Human rights", "Rule of law", "Democracy", "Constitution of Nigeria"],
    "CCA": ["Visual arts", "Nigerian art", "Music of Nigeria", "Theatre", "Craft"],
    "BUS": ["Bookkeeping", "Commerce", "Entrepreneurship", "Office management", "Consumer protection"],
    "CRS": ["Life of Jesus", "New Testament", "Old Testament", "Acts of the Apostles", "Christian ethics"],
    "ISL": ["Pillars of Islam", "Quran", "Hadith", "Muhammad", "Islamic jurisprudence"],
    "HAU": ["Hausa language", "Hausa people", "Hausa Kingdoms", "Culture of Northern Nigeria"],
    "IGB": ["Igbo language", "Igbo people", "Igbo culture", "Kingdom of Nri"],
    "YOR": ["Yoruba language", "Yoruba people", "Yoruba culture", "Oyo Empire"],
    "FRE": ["French grammar", "French language", "Francophone Africa", "French vocabulary"],
    "ARB": ["Arabic grammar", "Modern Standard Arabic", "Arabic alphabet", "Arabic literature"],
    "SPV": ["Photovoltaic system", "Solar panel", "Solar inverter", "Electrical wiring", "Renewable energy"],
    "FDG": ["Fashion design", "Sewing", "Textile", "Pattern (sewing)", "Garment"],
    "LVS": ["Animal husbandry", "Poultry farming", "Cattle", "Animal nutrition", "Veterinary medicine"],
    "BTY": ["Cosmetology", "Skin care", "Hair care", "Personal hygiene", "Cosmetics"],
    "CHG": ["Mobile phone", "Computer repair", "Electronic circuit", "Battery (electricity)", "Microprocessor"],
    "HRT": ["Horticulture", "Crop", "Soil fertility", "Plant propagation", "Pest control"],
    "BIO": ["Cell (biology)", "Genetics", "Ecology", "Human anatomy", "Photosynthesis"],
    "CHM": ["Chemical reaction", "Periodic table", "Acids and bases", "Organic chemistry", "Stoichiometry"],
    "PHY": ["Classical mechanics", "Electromagnetism", "Thermodynamics", "Optics", "Wave"],
    "AGR": ["Agriculture in Nigeria", "Agronomy", "Soil science", "Crop rotation", "Irrigation"],
    "FMT": ["Calculus", "Linear algebra", "Probability", "Coordinate geometry", "Matrices"],
    "PED": ["Exercise physiology", "Sports science", "Kinesiology", "Track and field", "Sports injury"],
    "HED": ["Preventive healthcare", "Epidemiology", "Sanitation", "Mental health", "Communicable disease"],
    "FDN": ["Human nutrition", "Food science", "Food preservation", "Macronutrient", "Malnutrition"],
    "GEO": ["Geography of Nigeria", "Physical geography", "Climatology", "Geomorphology", "Population geography"],
    "TDR": ["Technical drawing", "Engineering drawing", "Orthographic projection", "Isometric projection", "CAD"],
    "LIT": ["Nigerian literature", "African literature", "Poetry", "Drama", "Prose"],
    "GOV": ["Politics of Nigeria", "Constitution of Nigeria", "Separation of powers", "Federalism", "Public administration"],
    "VAR": ["Painting", "Sculpture", "Nigerian art", "Color theory", "Printmaking"],
    "MUS": ["Music theory", "Musical notation", "Musical instrument", "Music of Nigeria", "Rhythm"],
    "HMG": ["Home economics", "Personal finance", "Interior design", "Child development", "Textiles"],
    "CAT": ["Catering", "Culinary arts", "Food safety", "Hospitality industry", "Menu"],
    "ACC": ["Financial accounting", "Double-entry bookkeeping", "Financial statement", "Depreciation", "Balance sheet"],
    "COM": ["International trade", "Banking", "Insurance", "Warehousing", "Transport"],
    "MKT": ["Marketing", "Market research", "Advertising", "Consumer behaviour", "Distribution (marketing)"],
    "ECO": ["Economy of Nigeria", "Macroeconomics", "Microeconomics", "Supply and demand", "Inflation"],
}

THREAD_LOCAL = threading.local()
SSL_CTX = ssl.create_default_context()


def get_conn():
    conn = getattr(THREAD_LOCAL, "conn", None)
    if conn is None:
        conn = http.client.HTTPSConnection("en.wikipedia.org", timeout=15, context=SSL_CTX)
        THREAD_LOCAL.conn = conn
    return conn


def get_category(code: str) -> str:
    for cat, codes in NERDC_CATEGORIES.items():
        if code in codes:
            return cat
    return "General / Elective"


def clean_wiki_extract(raw_text: str) -> str:
    """Strip non-instructional Wikipedia footer sections and trim cleanly near ~1,600 words."""
    cutoff_pattern = re.compile(
        r"\n==+\s*(?:See also|References|Further reading|External links|Notes|Bibliography|Citations)\s*==+",
        re.IGNORECASE,
    )
    raw_text = cutoff_pattern.split(raw_text)[0]
    raw_text = re.sub(r"\n{3,}", "\n\n", raw_text).strip()

    paragraphs = [p.strip() for p in raw_text.split("\n\n") if p.strip()]
    selected = []
    word_count = 0

    for p in paragraphs:
        p_words = len(p.split())
        if word_count + p_words > TARGET_WORDS + 150 and word_count >= MIN_WORDS:
            break
        selected.append(p)
        word_count += p_words
        if word_count >= TARGET_WORDS:
            break

    return "\n\n".join(selected)


def fetch_subject_pool(code_and_name):
    code, subj_name = code_and_name
    queries = SUBJECT_QUERIES.get(code, [subj_name, f"{subj_name} Nigeria"])
    articles = []
    seen = set()

    for q in queries:
        params = urllib.parse.urlencode({
            "action": "query",
            "generator": "search",
            "gsrsearch": q,
            "gsrnamespace": 0,
            "gsrlimit": 12,
            "prop": "extracts|info",
            "explaintext": 1,
            "exsectionformat": "wiki",
            "inprop": "url",
            "format": "json",
            "formatversion": "2",
        })
        for attempt in range(3):
            try:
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
                    time.sleep(1.0 + attempt * 0.8)
                    continue
                data = json.loads(raw.decode("utf-8")) if resp.status == 200 else {}
                for p in data.get("query", {}).get("pages", []):
                    title = p.get("title", "")
                    raw_extract = p.get("extract") or ""
                    if not title or title in seen:
                        continue
                    if any(b in title.lower() for b in BAD_TITLES):
                        continue

                    cleaned = clean_wiki_extract(raw_extract)
                    w_count = len(cleaned.split())
                    if w_count < MIN_WORDS:
                        continue

                    seen.add(title)
                    articles.append({
                        "title": title,
                        "word_count": w_count,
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
                time.sleep(0.25)

    articles.sort(key=lambda x: abs(TARGET_WORDS - x["word_count"]))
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
        f"1. Define and explain the core concepts of **{title}** within the context of **{topic}**.\n"
        f"2. Identify key principles, classifications, or real-world applications relevant to Nigeria and beyond.\n"
        f"3. Analyze and answer examination questions based on the lesson content.\n\n"
        f"### Comprehensive Lesson Notes\n{raw_text}\n\n"
        f"### Lesson Summary & Revision Takeaway\n{summary}\n\n"
        f"### Evaluation / Classwork Questions\n"
        f"1. Explain the meaning and significance of **{title}**.\n"
        f"2. Discuss three major principles or components highlighted in this lesson."
    )


def clean_sentences(text):
    text = re.sub(r"==+[^=]+==+", " ", text)
    text = re.sub(r"\s+", " ", text)
    sents = re.split(r"(?<=[.!?])\s+", text)
    banned = ("preface", "introduction", "this book", "chapter", "wikibooks", "wikipedia", "a-level", "gcse", "isbn")
    return [
        s.strip()
        for s in sents
        if 55 <= len(s.strip()) <= 210
        and not any(b in s.lower() for b in banned)
        and not s.strip().endswith("?")
        and not re.match(r"^(See|Figure|Table|Note)\b", s.strip())
    ]


def build_mcqs(lessons, topics, subject, count, used_q, seed_offset=0):
    rng = random.Random(f"{subject}-{seed_offset}")
    facts, concept_defs = [], []
    for l in lessons:
        title = l["title"].split("/")[-1].strip()
        for s in clean_sentences(l.get("content", ""))[:14]:
            facts.append((title, l.get("topic") or title, s, l.get("source_url", "")))
            m = re.match(r"^([A-Z][A-Za-z0-9\s\-]{2,40})\s+(?:is|are|refers to|means)\s+(.+)$", s)
            if m and len(m.group(2)) >= 35:
                concept_defs.append((m.group(1).strip(), m.group(2).strip(), l.get("source_url", "")))

    distractor_pool = list({t for t in topics if len(t) > 3} | {c[0] for c in concept_defs} | {f[0] for f in facts})
    if len(distractor_pool) < 6:
        distractor_pool += [f"{subject} Principle {i}" for i in range(1, 8)]

    questions = []
    rng.shuffle(concept_defs)
    for term, definition, url in concept_defs:
        if len(questions) >= count:
            break
        q_text = f"Which of the following best describes {term}?"
        if q_text in used_q:
            continue
        wrong_defs = [d for t, d, _ in concept_defs if t != term and d != definition] or [
            f[2] for f in facts if f[2] != definition
        ]
        if len(wrong_defs) < 3:
            continue
        opts = [definition] + rng.sample(wrong_defs, 3)
        rng.shuffle(opts)
        used_q.add(q_text)
        questions.append({"question": q_text, "options": opts, "answer": definition, "source_url": url})

    rng.shuffle(facts)
    for title, topic_name, sent, url in facts:
        if len(questions) >= count:
            break
        q_text = f'In {subject}, which concept or topic is directly associated with the statement: "{sent}"'
        if q_text in used_q:
            continue
        wrongs = [d for d in distractor_pool if d.lower() != topic_name.lower()]
        if len(wrongs) < 3:
            continue
        opts = [topic_name] + rng.sample(wrongs, 3)
        rng.shuffle(opts)
        used_q.add(q_text)
        questions.append({"question": q_text, "options": opts, "answer": topic_name, "source_url": url})

    idx = 1
    while len(questions) < count and topics:
        t = topics[(idx - 1) % len(topics)]
        q_text = f"Which of the following is an official NERDC curriculum focus area under {subject} (Topic Set {idx})?"
        idx += 1
        if q_text in used_q:
            continue
        wrongs = [w for w in distractor_pool if w != t] or ["Option A", "Option B", "Option C"]
        opts = [t] + rng.sample(wrongs, min(3, len(wrongs)))
        rng.shuffle(opts)
        used_q.add(q_text)
        questions.append({"question": q_text, "options": opts, "answer": t, "source_url": ""})

    return questions[:count]


def compare_all_courses(courses):
    """Compare all courses across metrics, word counts, topics, overlaps, and NERDC categories."""
    course_rows = []
    category_stats = defaultdict(lambda: {"courses": 0, "lessons": 0, "words": 0, "questions": 0})
    class_stats = defaultdict(lambda: {"courses": 0, "lessons": 0, "words": 0})
    topic_index = defaultdict(set)

    for d in courses:
        code = d.get("subject_code", "UNK")
        subj = d.get("subject", "Unknown")
        cls = d.get("class", "Unknown")
        title = d.get("course_title", f"{subj} ({cls})")
        cat = get_category(code)

        modules = d.get("modules", [])
        lessons = [l for m in modules for l in m.get("lessons", [])]
        topics = [t for m in modules for t in m.get("topics", [])]
        for t in topics:
            topic_index[t.strip().lower()].add(title)

        word_counts = [len((l.get("lesson_notes") or l.get("content") or "").split()) for l in lessons]
        total_words = sum(word_counts)
        avg_words = round(total_words / len(lessons), 1) if lessons else 0
        min_words = min(word_counts) if word_counts else 0
        max_words = max(word_counts) if word_counts else 0

        mod_q = sum(len(m.get("test", {}).get("questions", [])) for m in modules)
        exam_q = len(d.get("final_exam", {}).get("questions", []))
        total_q = mod_q + exam_q

        # NERDC Compliance Score (100% when >= 36 lessons, >= 1,450 avg words, and full test bank)
        lesson_score = min(1.0, len(lessons) / (MIN_PER_MODULE * 3)) * 40
        depth_score = min(1.0, avg_words / 1450) * 40
        eval_score = min(1.0, total_q / (TEST_Q_COUNT * 3 + EXAM_Q_COUNT)) * 20
        compliance_pct = round(lesson_score + depth_score + eval_score, 1)

        row = {
            "course_title": title,
            "subject_code": code,
            "subject": subj,
            "class": cls,
            "nerdc_category": cat,
            "modules_count": len(modules),
            "topics_count": len(topics),
            "lessons_count": len(lessons),
            "total_words": total_words,
            "avg_words_per_lesson": avg_words,
            "min_lesson_words": min_words,
            "max_lesson_words": max_words,
            "total_mcqs": total_q,
            "nerdc_compliance_score": compliance_pct,
        }
        course_rows.append(row)

        category_stats[cat]["courses"] += 1
        category_stats[cat]["lessons"] += len(lessons)
        category_stats[cat]["words"] += total_words
        category_stats[cat]["questions"] += total_q

        class_stats[cls]["courses"] += 1
        class_stats[cls]["lessons"] += len(lessons)
        class_stats[cls]["words"] += total_words

    # Cross-course topic overlaps (topics shared across 2+ courses)
    shared_topics = {
        topic: sorted(list(c_set))
        for topic, c_set in topic_index.items()
        if len(c_set) > 1
    }

    course_rows.sort(key=lambda x: (-x["total_words"], x["course_title"]))

    report = {
        "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "summary": {
            "total_courses": len(course_rows),
            "total_lessons": sum(r["lessons_count"] for r in course_rows),
            "total_words": sum(r["total_words"] for r in course_rows),
            "overall_avg_words_per_lesson": round(
                sum(r["total_words"] for r in course_rows) / max(1, sum(r["lessons_count"] for r in course_rows)), 1
            ),
            "total_mcqs": sum(r["total_mcqs"] for r in course_rows),
            "shared_cross_course_topics_count": len(shared_topics),
        },
        "by_nerdc_category": dict(category_stats),
        "by_class_level": dict(class_stats),
        "shared_topics": shared_topics,
        "courses_ranked": course_rows,
    }

    REPORT_JSON.parent.mkdir(parents=True, exist_ok=True)
    REPORT_JSON.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    # Build readable Markdown comparison table
    md_lines = [
        "# NERDC 2026 Curriculum Course Comparison Report",
        f"- **Generated:** {report['generated_at']}",
        f"- **Total Courses Compared:** {report['summary']['total_courses']}",
        f"- **Total Lessons:** {report['summary']['total_lessons']:,}",
        f"- **Total Words:** {report['summary']['total_words']:,} (Avg: **{report['summary']['overall_avg_words_per_lesson']} words/lesson**)",
        f"- **Total Assessment Questions:** {report['summary']['total_mcqs']:,}",
        f"- **Cross-Course Shared Topics:** {report['summary']['shared_cross_course_topics_count']}",
        "",
        "## 1. Comparison by NERDC Subject Cluster",
        "| NERDC Cluster | Courses | Total Lessons | Total Words | Avg Words/Lesson | Total MCQs |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for cat, st in sorted(category_stats.items()):
        avg_w = round(st["words"] / max(1, st["lessons"]), 1)
        md_lines.append(
            f"| {cat} | {st['courses']} | {st['lessons']:,} | {st['words']:,} | {avg_w:,} | {st['questions']:,} |"
        )

    md_lines += [
        "",
        "## 2. Comparison by Class Level",
        "| Class Level | Courses | Total Lessons | Total Words | Avg Words/Lesson |",
        "|---|---:|---:|---:|---:|",
    ]
    for cls, st in sorted(class_stats.items()):
        avg_w = round(st["words"] / max(1, st["lessons"]), 1)
        md_lines.append(f"| {cls} | {st['courses']} | {st['lessons']:,} | {st['words']:,} | {avg_w:,} |")

    md_lines += [
        "",
        "## 3. Course-by-Course Breakdown (Ranked by Total Word Depth)",
        "| Rank | Course Title | Code | Class | Category | Lessons | Avg Words | Total Words | MCQs | NERDC Score |",
        "|---:|---|---|---|---|---:|---:|---:|---:|---:|",
    ]
    for idx, r in enumerate(course_rows, 1):
        md_lines.append(
            f"| {idx} | {r['course_title']} | {r['subject_code']} | {r['class']} | {r['nerdc_category']} | "
            f"{r['lessons_count']} | {r['avg_words_per_lesson']:,} | {r['total_words']:,} | {r['total_mcqs']} | {r['nerdc_compliance_score']}% |"
        )

    REPORT_MD.write_text("\n".join(md_lines), encoding="utf-8")
    return report


def main():
    t0 = time.time()
    files = sorted(OUT_DIR.glob("*/*.json"))
    if not files:
        print(f"No course JSON files found in {OUT_DIR}/*/*.json", flush=True)
        return

    courses = [json.loads(f.read_text(encoding="utf-8")) for f in files]
    subj_map = {c["subject_code"]: c["subject"] for c in courses}

    print(f"Fetching ~{TARGET_WORDS}-word NERDC pools for {len(subj_map)} subjects using {WORKERS} workers...", flush=True)
    subject_pools = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=WORKERS) as ex:
        for code, arts in ex.map(fetch_subject_pool, subj_map.items()):
            subject_pools[code] = arts

    updated = 0
    expanded_existing = 0
    lessons_added = 0

    for f, d in zip(files, courses):
        code = d["subject_code"]
        pool = subject_pools.get(code, [])
        used_titles = {l["title"] for m in d["modules"] for l in m["lessons"]}
        pool_idx = 0
        changed = False

        for m in d["modules"]:
            topics = m.get("topics") or [m["title"]]

            # 1. Expand existing short lessons so every lesson hits ~1,600 words
            for idx_l, existing in enumerate(m["lessons"]):
                curr_words = len((existing.get("lesson_notes") or existing.get("content") or "").split())
                if curr_words < EXPAND_THRESHOLD and pool:
                    supp = pool[pool_idx % len(pool)]
                    pool_idx += 1
                    merged_raw = f"{existing.get('content', '').strip()}\n\n== Extended Curriculum Study: {supp['title']} ==\n{supp['content']}"
                    trimmed_raw = clean_wiki_extract(merged_raw)
                    topic_name = existing.get("topic") or topics[idx_l % len(topics)]
                    notes = format_nerdc_outline(
                        d["course_title"], d["class"], m["term"], topic_name, existing["title"], trimmed_raw
                    )
                    existing["content"] = trimmed_raw
                    existing["lesson_notes"] = notes
                    existing["word_count"] = len(notes.split())
                    expanded_existing += 1
                    changed = True

            # 2. Top up module to >= MIN_PER_MODULE lessons
            t_i = 0
            while len(m["lessons"]) < MIN_PER_MODULE and pool:
                picked = None
                for _ in range(len(pool)):
                    cand = pool[pool_idx % len(pool)]
                    pool_idx += 1
                    if cand["title"] not in used_titles:
                        picked = cand
                        break
                if picked is None:
                    base = pool[pool_idx % len(pool)]
                    pool_idx += 1
                    picked = dict(base, title=f"{base['title']} ({d['class']} {m['term']} Study)")

                used_titles.add(picked["title"])
                topic = topics[t_i % len(topics)]
                t_i += 1

                notes = format_nerdc_outline(
                    d["course_title"], d["class"], m["term"], topic, picked["title"], picked["content"]
                )
                m["lessons"].append({
                    "course_title": d["course_title"],
                    "module_title": m["title"],
                    "topic": topic,
                    "title": picked["title"],
                    "word_count": len(notes.split()),
                    "lesson_notes": notes,
                    "content": picked["content"],
                    "source_url": picked["source_url"],
                    "licence": picked["licence"],
                })
                lessons_added += 1
                changed = True

        if changed:
            used_q = set()
            for m in d["modules"]:
                m["test"]["questions"] = build_mcqs(m["lessons"], m["topics"], d["subject"], TEST_Q_COUNT, used_q, m["number"])
            all_lessons = [l for m in d["modules"] for l in m["lessons"]]
            all_topics = [t for m in d["modules"] for t in m["topics"]]
            d["final_exam"]["questions"] = build_mcqs(all_lessons, all_topics, d["subject"], EXAM_Q_COUNT, used_q, 99)
            tmp = f.with_suffix(".tmp")
            tmp.write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding="utf-8")
            os.replace(tmp, f)
            updated += 1

    # Run full cross-course comparison and export JSON + Markdown reports
    report = compare_all_courses(courses)
    elapsed = time.time() - t0

    print(
        f"DONE in {elapsed:.1f}s! Updated {updated}/{len(files)} courses | "
        f"Added {lessons_added} new lessons | Expanded {expanded_existing} short lessons | "
        f"Overall avg: {report['summary']['overall_avg_words_per_lesson']} words/lesson.",
        flush=True,
    )
    print(f"Comparison reports saved to:\n - {REPORT_MD}\n - {REPORT_JSON}", flush=True)


if __name__ == "__main__":
    main()
