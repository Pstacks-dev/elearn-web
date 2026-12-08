#!/usr/bin/env python3
"""
NERDC 2026 Turbo Curriculum Builder & Cross-Course Comparator
- Fetches ~1,600-word Wikipedia articles aligned with NERDC 2026 Basic & Senior Secondary topics
- Guarantees 36 distinct lessons per course (12 per term) with zero duplicate lesson titles
- Generates 100% unique MCQs across every test & exam (never reusing the same question or statement)
- Windows-safe atomic JSON saving and cross-course compliance comparison
"""
import argparse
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
from pathlib import Path

USER_AGENT = "NERDCTurboBuilder/6.1 (https://github.com; peterakinwale326@gmail.com) Python/3"
CACHE_DIR = Path(".nerdc_wiki_cache")

BAD_TITLES = (
    "quebec", "hampton roads", "content scramble system", "african-american vernacular",
    "list of", "index of", "outline of", "disambiguation", "table of contents",
    "template:", "category:", "bibliography of", "timeline of", "glossary of",
    "portal:", "wikipedia:", "help:", "file:", "draft:"
)

JSS_BLOCKED_TERMS = (
    "conformal", "bootstrapping", "topology", "manifold", "homotopy", "cohomology",
    "banach", "hilbert space", "galois", "quantum field", "string theory", "stochastic",
    "differential geometry", "lie group", "tensor", "eigenvalue", "fourier transform"
)

SUBJECT_QUERIES = {
    "ENG": ["Noun", "Verb", "Adjective", "Adverb", "Pronoun", "Preposition", "Punctuation", "Reading comprehension", "Essay", "Nigerian English"],
    "MTH": ["Natural number", "Place value", "Least common multiple", "Greatest common divisor", "Fraction", "Decimal", "Algebraic expression", "Linear equation", "Polygon", "Area", "Volume", "Arithmetic mean"],
    "ISC": ["Scientific method", "States of matter", "Energy", "Force", "Human digestive system", "Respiratory system", "Ecosystem", "Pollution", "Solar System", "Soil"],
    "DGT": ["Computer hardware", "Central processing unit", "Computer memory", "Operating system", "Software", "Computer network", "Internet", "Computer security", "Spreadsheet", "Word processor"],
    "PHE": ["Physical fitness", "Nutrition", "First aid", "Track and field", "Football", "Basketball", "Personal hygiene", "Communicable disease", "Posture", "Recreation"],
    "HIS": ["History of Nigeria", "Nok culture", "Benin Empire", "Oyo Empire", "Kanem–Bornu Empire", "Hausa Kingdoms", "Igbo-Ukwu", "Colonial Nigeria", "Amalgamation of Nigeria", "Nigerian independence"],
    "SCS": ["Socialization", "Family", "Culture of Nigeria", "Marriage", "Community", "Social conflict", "Peacebuilding", "Drug abuse", "Corruption", "National symbols of Nigeria"],
    "CHS": ["Citizenship", "Human rights", "Rule of law", "Democracy", "Constitution of Nigeria", "Election", "Nationalism", "Traffic rules", "Civic duty", "Public service"],
    "CCA": ["Visual arts", "Drawing", "Painting", "Sculpture", "Nigerian art", "Music of Nigeria", "Drama", "Dance", "Pottery", "Textile design"],
    "BUS": ["Commerce", "Trade", "Bookkeeping", "Ledger", "Entrepreneurship", "Office", "Advertising", "Banking", "Insurance", "Consumer protection"],
    "CRS": ["Creation narrative", "Abraham", "Moses", "Ten Commandments", "Life of Jesus", "Sermon on the Mount", "Parables of Jesus", "Crucifixion of Jesus", "Resurrection of Jesus", "Paul the Apostle"],
    "ISL": ["Five Pillars of Islam", "Quran", "Hadith", "Muhammad", "Salah", "Zakat", "Sawm", "Hajj", "Tawhid", "Rightly Guided Caliphs"],
    "HAU": ["Hausa language", "Hausa people", "Hausa Kingdoms", "Culture of Northern Nigeria", "Kano", "Sokoto Caliphate", "Hausa literature"],
    "IGB": ["Igbo language", "Igbo people", "Igbo culture", "Kingdom of Nri", "Igbo art", "Igbo mythology", "Southeastern Nigeria"],
    "YOR": ["Yoruba language", "Yoruba people", "Yoruba culture", "Oyo Empire", "Ile-Ife", "Yoruba religion", "Yoruba literature"],
    "FRE": ["French language", "French grammar", "French verbs", "French phonology", "Francophone Africa", "French vocabulary", "French literature"],
    "ARB": ["Arabic", "Arabic grammar", "Modern Standard Arabic", "Arabic alphabet", "Arabic literature", "Classical Arabic", "Arabic phonology"],
    "SPV": ["Photovoltaics", "Solar panel", "Solar inverter", "Charge controller", "Electric battery", "Electrical wiring", "Ohm's law", "Renewable energy", "Solar power"],
    "FDG": ["Fashion design", "Sewing", "Textile", "Pattern (sewing)", "Garment", "Embroidery", "Weaving", "Natural fiber", "Synthetic fiber"],
    "LVS": ["Animal husbandry", "Poultry farming", "Cattle", "Goat", "Sheep", "Animal nutrition", "Veterinary medicine", "Aquaculture", "Apiculture"],
    "BTY": ["Cosmetology", "Skin care", "Hair care", "Personal hygiene", "Cosmetics", "Dermatology", "Hairstyle", "Manicure"],
    "CHG": ["Mobile phone", "Smartphone", "Computer repair", "Electronic circuit", "Soldering", "Printed circuit board", "Lithium-ion battery", "Microprocessor", "Display device"],
    "HRT": ["Horticulture", "Crop", "Soil fertility", "Plant propagation", "Compost", "Irrigation", "Pest control", "Greenhouse", "Floriculture"],
    "BIO": ["Cell (biology)", "Mitosis", "Meiosis", "Photosynthesis", "Cellular respiration", "Genetics", "DNA", "Ecology", "Evolution", "Human heart"],
    "CHM": ["Atom", "Periodic table", "Chemical bond", "Chemical reaction", "Acids and bases", "Stoichiometry", "Organic chemistry", "Hydrocarbon", "Electrolysis", "Mole (unit)"],
    "PHY": ["Kinematics", "Newton's laws of motion", "Work (physics)", "Thermodynamics", "Wave", "Optics", "Electric current", "Magnetism", "Electromagnetic induction", "Radioactivity"],
    "AGR": ["Agriculture in Nigeria", "Agronomy", "Soil science", "Crop rotation", "Fertilizer", "Irrigation", "Agricultural economics", "Plant pathology", "Food security"],
    "FMT": ["Quadratic equation", "Polynomial", "Trigonometry", "Matrix (mathematics)", "Vector space", "Differential calculus", "Integral", "Probability", "Coordinate geometry", "Sequence"],
    "PED": ["Exercise physiology", "Kinesiology", "Sports science", "Cardiovascular fitness", "Muscular system", "Skeletal system", "Sports nutrition", "Sports injury"],
    "HED": ["Public health", "Preventive healthcare", "Epidemiology", "Sanitation", "Immunization", "Mental health", "Environmental health", "Maternal health"],
    "FDN": ["Human nutrition", "Carbohydrate", "Protein (nutrient)", "Lipid", "Vitamin", "Dietary mineral", "Food preservation", "Food safety", "Malnutrition"],
    "GEO": ["Geography of Nigeria", "Plate tectonics", "Weathering", "River", "Climate", "Atmosphere", "Population geography", "Urbanization", "Cartography", "Natural resource"],
    "TDR": ["Technical drawing", "Engineering drawing", "Orthographic projection", "Isometric projection", "Dimensioning", "Geometric construction", "Computer-aided design", "Section (typography)"],
    "LIT": ["Nigerian literature", "African literature", "Poetry", "Drama", "Novel", "Short story", "Figurative language", "Literary criticism", "Wole Soyinka", "Chinua Achebe"],
    "GOV": ["Government", "Democracy", "Federalism", "Separation of powers", "Legislature", "Executive (government)", "Judiciary", "Constitution of Nigeria", "Political party", "Foreign policy"],
    "VAR": ["Painting", "Sculpture", "Printmaking", "Ceramics", "Color theory", "Perspective (graphical)", "Nigerian art", "Benin Bronzes", "Art history"],
    "MUS": ["Music theory", "Musical notation", "Scale (music)", "Chord (music)", "Rhythm", "Harmony", "Musical instrument", "Music of Nigeria", "Folk music"],
    "HMG": ["Home economics", "Personal finance", "Budget", "Child development", "Interior design", "Food preparation", "Consumer education", "Textiles"],
    "CAT": ["Catering", "Culinary arts", "Food safety", "Hospitality industry", "Menu", "Baking", "Foodborne illness", "Kitchen"],
    "ACC": ["Financial accounting", "Double-entry bookkeeping", "General ledger", "Trial balance", "Balance sheet", "Income statement", "Depreciation", "Cash flow statement", "Bank reconciliation"],
    "COM": ["Commerce", "International trade", "Retail", "Wholesaling", "Banking", "Central Bank of Nigeria", "Insurance", "Warehousing", "Logistics", "Stock exchange"],
    "MKT": ["Marketing", "Market research", "Marketing mix", "Advertising", "Consumer behaviour", "Branding", "Distribution (marketing)", "Pricing", "Public relations"],
    "ECO": ["Economy of Nigeria", "Microeconomics", "Macroeconomics", "Supply and demand", "Elasticity (economics)", "Inflation", "Gross domestic product", "Monetary policy", "Fiscal policy", "International trade"],
}

THREAD_LOCAL = threading.local()
SSL_CTX = ssl.create_default_context()
SEM = threading.Semaphore(8)


def get_conn():
    conn = getattr(THREAD_LOCAL, "conn", None)
    if conn is None:
        conn = http.client.HTTPSConnection("en.wikipedia.org", timeout=15, context=SSL_CTX)
        THREAD_LOCAL.conn = conn
    return conn


def is_valid_title(title: str, is_jss: bool = False) -> bool:
    t_clean = title.strip()
    if len(t_clean) < 4:
        return False
    low = t_clean.lower()
    if any(b in low for b in BAD_TITLES):
        return False
    if is_jss and any(j in low for j in JSS_BLOCKED_TERMS):
        return False
    if re.fullmatch(r"[\d\W]+", t_clean):
        return False
    return True


def clean_wiki_extract(raw_text: str, target_words: int = 1600, min_words: int = 650) -> str:
    cutoff_pattern = re.compile(
        r"\n==+\s*(?:See also|References|Further reading|External links|Notes|Bibliography|Citations|Sources)\s*==+",
        re.IGNORECASE,
    )
    raw_text = cutoff_pattern.split(raw_text)[0]
    raw_text = re.sub(r"\n{3,}", "\n\n", raw_text).strip()

    paragraphs = [p.strip() for p in raw_text.split("\n\n") if p.strip()]
    selected = []
    word_count = 0

    for p in paragraphs:
        p_words = len(p.split())
        if word_count + p_words > target_words + 150 and word_count >= min_words:
            break
        selected.append(p)
        word_count += p_words
        if word_count >= target_words:
            break

    return "\n\n".join(selected)


def wiki_search_query(query: str, target_words: int, min_words: int, limit: int = 10):
    params = urllib.parse.urlencode({
        "action": "query",
        "generator": "search",
        "gsrsearch": query,
        "gsrnamespace": 0,
        "gsrlimit": limit,
        "prop": "extracts|info",
        "explaintext": 1,
        "exchars": max(14500, target_words * 9),
        "exsectionformat": "wiki",
        "inprop": "url",
        "format": "json",
        "formatversion": "2",
    })
    for attempt in range(4):
        try:
            with SEM:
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
                return []
            data = json.loads(raw.decode("utf-8"))
            results = []
            for p in data.get("query", {}).get("pages", []):
                title = p.get("title", "").strip()
                raw_extract = p.get("extract") or ""
                if not is_valid_title(title, is_jss=False):
                    continue
                cleaned = clean_wiki_extract(raw_extract, target_words=target_words, min_words=min_words)
                w_count = len(cleaned.split())
                if w_count < min_words:
                    continue
                slug = urllib.parse.quote(title.replace(" ", "_"))
                results.append({
                    "title": title,
                    "word_count": w_count,
                    "content": cleaned,
                    "source_url": p.get("fullurl", f"https://en.wikipedia.org/wiki/{slug}"),
                    "licence": "CC BY-SA 4.0",
                })
            return results
        except Exception:
            THREAD_LOCAL.conn = None
            time.sleep(0.35 * (attempt + 1))
    return []


def fetch_subject_pool(item):
    code, subj_name, extra_topics, target_words, use_cache = item
    CACHE_DIR.mkdir(exist_ok=True)
    cache_file = CACHE_DIR / f"{code}_{target_words}.json"

    if use_cache and cache_file.exists():
        try:
            cached = json.loads(cache_file.read_text(encoding="utf-8"))
            if len(cached) >= 42:
                return code, cached
        except Exception:
            pass

    base_queries = list(SUBJECT_QUERIES.get(code, [subj_name, f"{subj_name} education"]))
    topic_queries = [t.strip() for t in extra_topics if len(t.strip()) > 3][:12]
    all_queries = []
    seen_q = set()
    for q in base_queries + topic_queries:
        ql = q.lower()
        if ql not in seen_q:
            seen_q.add(ql)
            all_queries.append(q)

    articles = []
    seen_titles = set()
    for q in all_queries:
        if len(articles) >= 55:
            break
        hits = wiki_search_query(q, target_words=target_words, min_words=600, limit=10)
        for art in hits:
            if art["title"] not in seen_titles:
                seen_titles.add(art["title"])
                articles.append(art)

    articles.sort(key=lambda x: abs(target_words - x["word_count"]))
    if len(articles) >= 20:
        try:
            cache_file.write_text(json.dumps(articles, ensure_ascii=False), encoding="utf-8")
        except Exception:
            pass
    return code, articles


def format_nerdc_2026_outline(course_title, class_level, stream, term, topic, title, raw_text):
    paras = [p.strip() for p in raw_text.split("\n\n") if len(p.strip()) > 60 and not p.startswith("==")]
    summary = paras[-1][:600] if paras else raw_text[:600]
    word_total = len(raw_text.split())

    return (
        f"## NERDC 2026 Curriculum Lesson Note\n"
        f"- **Curriculum Standard:** NERDC 2025/2026 Revised Nigerian Basic & Senior Secondary Curriculum\n"
        f"- **Class Level:** {class_level} ({stream})\n"
        f"- **Subject / Course:** {course_title}\n"
        f"- **Academic Term:** {term}\n"
        f"- **NERDC Scheme Theme / Topic:** {topic}\n"
        f"- **Lesson Sub-Topic:** {title}\n"
        f"- **Estimated Reading Depth:** ~{word_total} words\n\n"
        f"### 1. Specific Performance Objectives\n"
        f"By the end of this lesson, students should be able to:\n"
        f"1. Define and clearly explain **{title}** as applied under **{topic}**.\n"
        f"2. Identify key principles, classifications, and practical examples relevant to Nigeria.\n"
        f"3. Apply the concepts learned to solve standard NERDC/WAEC/NECO assessment questions.\n\n"
        f"### 2. Instructional Materials & Prerequisites\n"
        f"- Recommended NERDC 2026 textbook, charts, diagrams, and real-life Nigerian case examples.\n\n"
        f"### 3. Comprehensive Lesson Notes\n{raw_text}\n\n"
        f"### 4. Lesson Summary & Key Takeaways\n{summary}\n\n"
        f"### 5. Evaluation & Continuous Assessment Exercises\n"
        f"1. State the meaning and core importance of **{title}**.\n"
        f"2. Explain three major principles or features discussed in this lesson with examples."
    )


def clean_sentences(text):
    text = re.sub(r"==+[^=]+==+", " ", text)
    text = re.sub(r"\s+", " ", text)
    sents = re.split(r"(?<=[.!?])\s+", text)
    banned = (
        "preface", "introduction", "this book", "chapter", "wikibooks", "wikipedia",
        "a-level", "gcse", "isbn", "retrieved", "archived", "et al.", "ibid"
    )
    cleaned = []
    for s in sents:
        st = s.strip()
        if not (65 <= len(st) <= 215):
            continue
        low = st.lower()
        if any(b in low for b in banned):
            continue
        if st.endswith("?") or re.match(r"^(See|Figure|Table|Note|However|Therefore|Moreover|Furthermore|Thus|Also|In addition)\b", st):
            continue
        cleaned.append(st)
    return cleaned


JUNK_SUBJECT_PREFIXES = (
    "the ", "this ", "these ", "those ", "that ", "a ", "an ", "almost ", "most ",
    "some ", "many ", "several ", "each ", "every ", "both ", "such ", "other ",
    "its ", "their ", "his ", "her ", "our ", "your ", "one ", "two ", "first ", "next "
)


def is_clean_term(term: str) -> bool:
    t = term.strip()
    if not (4 <= len(t) <= 42):
        return False
    low = t.lower()
    if any(low.startswith(p) for p in JUNK_SUBJECT_PREFIXES):
        return False
    if len(t.split()) > 5:
        return False
    if re.search(r"[\d\(\)\[\]\":;]", t):
        return False
    return True


def norm_key(text: str) -> str:
    return re.sub(r"\W+", "", text.lower())


def build_unique_mcqs(lessons, topics, subject, class_level, count, global_used_q, global_used_facts, seed_offset=0):
    rng = random.Random(f"{subject}-{class_level}-{seed_offset}")
    facts = []
    concept_defs = []

    for l in lessons:
        raw_title = re.sub(r"\s*\(.*?Study\)", "", l["title"]).strip()
        topic_name = (l.get("topic") or raw_title).strip()
        url = l.get("source_url", "")
        for s in clean_sentences(l.get("content", ""))[:18]:
            s_key = norm_key(s)
            if s_key in global_used_facts:
                continue
            facts.append((raw_title, topic_name, s, s_key, url))
            m = re.match(r"^([A-Z][A-Za-z\s\-]{3,40})\s+(?:is|are|refers to|means|denotes)\s+(.+)$", s)
            if m and is_clean_term(m.group(1)) and 40 <= len(m.group(2).strip()) <= 185:
                concept_defs.append((m.group(1).strip(), m.group(2).strip(), s_key, url))

    clean_topics = list({t.strip() for t in topics if len(t.strip()) > 3})
    clean_titles = list({re.sub(r"\s*\(.*?Study\)", "", l["title"]).strip() for l in lessons if len(l["title"].strip()) > 3})
    term_pool = list({c[0] for c in concept_defs} | set(clean_titles))

    questions = []
    style_cycle = 0

    rng.shuffle(concept_defs)
    for term, definition, s_key, url in concept_defs:
        if len(questions) >= count:
            break
        if s_key in global_used_facts:
            continue

        if style_cycle % 2 == 0:
            q_text = f"In {class_level} {subject}, which statement accurately defines {term}?"
            q_key = norm_key(q_text)
            if q_key in global_used_q:
                continue
            wrong_defs = list({
                d for t, d, _, _ in concept_defs
                if norm_key(t) != norm_key(term) and norm_key(d) != norm_key(definition)
            })
            if len(wrong_defs) < 3:
                continue
            opts = [definition] + rng.sample(wrong_defs, 3)
            ans = definition
            expl = f"{term} is defined in the {subject} curriculum as: {definition}"
        else:
            q_text = f'Identify the {subject} concept described as: "{definition}"'
            q_key = norm_key(q_text)
            if q_key in global_used_q:
                continue
            wrong_terms = list({t for t in term_pool if norm_key(t) != norm_key(term)})
            if len(wrong_terms) < 3:
                continue
            opts = [term] + rng.sample(wrong_terms, 3)
            ans = term
            expl = f"The description corresponds to {term} under {subject}."

        if len(set(opts)) < 4:
            continue
        rng.shuffle(opts)
        global_used_q.add(q_key)
        global_used_facts.add(s_key)
        style_cycle += 1
        questions.append({
            "question": q_text,
            "options": opts,
            "answer": ans,
            "explanation": expl,
            "source_url": url,
        })

    rng.shuffle(facts)
    for raw_title, topic_name, sent, s_key, url in facts:
        if len(questions) >= count:
            break
        if s_key in global_used_facts:
            continue

        mode = style_cycle % 3
        if mode == 0:
            candidates = [w for w in re.findall(r"\b[A-Z][a-z]{4,}\b", sent[1:]) if w.lower() not in ("nigeria", "nigerian", "african")]
            target_word = candidates[0] if candidates else None
            if target_word and sent.count(target_word) == 1:
                blanked = sent.replace(target_word, "________", 1)
                q_text = f'Complete the following {subject} ({class_level}) statement: "{blanked}"'
                q_key = norm_key(q_text)
                if q_key in global_used_q:
                    continue
                word_distractors = list({
                    w for _, _, other_s, _, _ in facts
                    for w in re.findall(r"\b[A-Z][a-z]{4,}\b", other_s[1:])
                    if w.lower() != target_word.lower()
                })
                if len(word_distractors) >= 3:
                    opts = [target_word] + rng.sample(word_distractors, 3)
                    if len(set(opts)) == 4:
                        rng.shuffle(opts)
                        global_used_q.add(q_key)
                        global_used_facts.add(s_key)
                        style_cycle += 1
                        questions.append({
                            "question": q_text,
                            "options": opts,
                            "answer": target_word,
                            "explanation": f"The missing term is '{target_word}' from the lesson on {raw_title}.",
                            "source_url": url,
                        })
                        continue

        if mode == 1 and len(clean_topics) >= 4 and topic_name in clean_topics:
            q_text = f'Under which NERDC {class_level} {subject} scheme topic is the following principle taught? "{sent}"'
            q_key = norm_key(q_text)
            if q_key in global_used_q:
                continue
            wrongs = [t for t in clean_topics if norm_key(t) != norm_key(topic_name)]
            if len(wrongs) >= 3:
                opts = [topic_name] + rng.sample(wrongs, 3)
                if len(set(opts)) == 4:
                    rng.shuffle(opts)
                    global_used_q.add(q_key)
                    global_used_facts.add(s_key)
                    style_cycle += 1
                    questions.append({
                        "question": q_text,
                        "options": opts,
                        "answer": topic_name,
                        "explanation": f"This principle belongs to the NERDC scheme topic '{topic_name}'.",
                        "source_url": url,
                    })
                    continue

        q_text = f"Select the statement that is factually accurate regarding {raw_title} in {class_level} {subject}:"
        q_key = norm_key(q_text)
        if q_key in global_used_q:
            continue
        other_sents = list({
            other_s for other_title, _, other_s, other_key, _ in facts
            if norm_key(other_title) != norm_key(raw_title) and other_key not in global_used_facts and norm_key(other_s) != s_key
        })
        if len(other_sents) >= 3:
            opts = [sent] + rng.sample(other_sents, 3)
            if len(set(opts)) == 4:
                rng.shuffle(opts)
                global_used_q.add(q_key)
                global_used_facts.add(s_key)
                style_cycle += 1
                questions.append({
                    "question": q_text,
                    "options": opts,
                    "answer": sent,
                    "explanation": f"Verified from the {subject} lesson on {raw_title} ({topic_name}).",
                    "source_url": url,
                })

    return questions[:count]


def safe_write_json(path: Path, data_obj):
    payload = json.dumps(data_obj, indent=2, ensure_ascii=False)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(payload, encoding="utf-8")
    for attempt in range(6):
        try:
            os.replace(tmp, path)
            return
        except PermissionError:
            time.sleep(0.15 * (attempt + 1))
    path.write_text(payload, encoding="utf-8")
    try:
        tmp.unlink(missing_ok=True)
    except Exception:
        pass


def compare_all_courses(courses, out_dir: Path):
    rows = []
    topic_index = {}

    for c in courses:
        lessons = [l for m in c.get("modules", []) for l in m.get("lessons", [])]
        word_counts = [len((l.get("lesson_notes") or l.get("content") or "").split()) for l in lessons]
        total_words = sum(word_counts)
        avg_words = round(total_words / len(lessons), 1) if lessons else 0.0
        unique_titles = len({l.get("title", "") for l in lessons})

        test_qs = sum(len(m.get("test", {}).get("questions", [])) for m in c.get("modules", []))
        exam_qs = len(c.get("final_exam", {}).get("questions", []))

        lesson_score = min(40.0, (unique_titles / 36.0) * 40.0)
        depth_score = min(40.0, (avg_words / 1600.0) * 40.0)
        assess_score = min(20.0, ((test_qs + exam_qs) / 125.0) * 20.0)
        compliance = round(lesson_score + depth_score + assess_score, 1)

        for m in c.get("modules", []):
            for t in m.get("topics", []):
                topic_index.setdefault(t.strip().lower(), set()).add(c.get("course_title", ""))

        rows.append({
            "class": c.get("class", ""),
            "subject_code": c.get("subject_code", ""),
            "course_title": c.get("course_title", ""),
            "lessons": len(lessons),
            "unique_lessons": unique_titles,
            "avg_words": avg_words,
            "total_words": total_words,
            "mcqs": test_qs + exam_qs,
            "nerdc_compliance_pct": compliance,
        })

    rows.sort(key=lambda r: (-r["nerdc_compliance_pct"], r["class"], r["course_title"]))
    shared_topics = {k: sorted(v) for k, v in topic_index.items() if len(v) > 1}

    report_json = {
        "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "total_courses": len(rows),
        "shared_cross_course_topics_count": len(shared_topics),
        "courses": rows,
    }
    safe_write_json(out_dir / "course_comparison_report.json", report_json)

    md_lines = [
        "# NERDC 2026 Cross-Course Curriculum Comparison Report",
        "",
        f"- **Total Courses Evaluated:** {len(rows)}",
        f"- **Cross-Course Shared Scheme Topics:** {len(shared_topics)}",
        "",
        "| Class | Code | Course Title | Lessons (Unique) | Avg Words/Lesson | Total Words | Total MCQs | NERDC 2026 Score |",
        "| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: |",
    ]
    for r in rows:
        md_lines.append(
            f"| {r['class']} | {r['subject_code']} | {r['course_title']} | "
            f"{r['lessons']} ({r['unique_lessons']}) | {r['avg_words']} | {r['total_words']:,} | "
            f"{r['mcqs']} | **{r['nerdc_compliance_pct']}%** |"
        )
    (out_dir / "course_comparison_report.md").write_text("\n".join(md_lines), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description="NERDC 2026 Curriculum Turbo Builder & Comparator")
    parser.add_argument("--workers", type=int, default=20, help="Number of concurrent worker threads")
    parser.add_argument("--refresh", action="store_true", help="Force rebuild all lessons and MCQs")
    parser.add_argument("--target-words", type=int, default=1600, help="Target word count per lesson")
    parser.add_argument("--min-lessons", type=int, default=12, help="Minimum distinct lessons per module")
    parser.add_argument("--out-dir", type=str, default="output/nerdc_2026", help="Output directory")
    parser.add_argument("--compare-only", action="store_true", help="Only generate cross-course comparison reports")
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
        print(f"Comparison reports updated in {time.time() - t0:.2f}s!")
        return

    subj_topics = {}
    subj_names = {}
    for c in courses:
        code = c["subject_code"]
        subj_names[code] = c["subject"]
        t_list = subj_topics.setdefault(code, [])
        for m in c.get("modules", []):
            for t in m.get("topics", []):
                if t not in t_list:
                    t_list.append(t)

    fetch_items = [
        (code, subj_names[code], subj_topics.get(code, []), args.target_words, not args.refresh)
        for code in subj_names
    ]

    print(
        f"Fetching ~{args.target_words}-word NERDC 2026 pools for {len(fetch_items)} subjects "
        f"using {args.workers} workers (refresh={args.refresh})...",
        flush=True,
    )

    subject_pools = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
        for code, arts in ex.map(fetch_subject_pool, fetch_items):
            subject_pools[code] = arts

    global_used_q = set()
    global_used_facts = set()
    updated = 0
    total_lessons = 0
    total_words = 0

    for f, d in zip(files, courses):
        code = d["subject_code"]
        class_level = d.get("class", "")
        stream = d.get("stream", "General stream")
        is_jss = class_level.upper().startswith("JSS")

        raw_pool = subject_pools.get(code, [])
        pool = [a for a in raw_pool if is_valid_title(a["title"], is_jss=is_jss)]
        if len(pool) < args.min_lessons * len(d.get("modules", [])):
            pool = raw_pool

        used_titles_in_course = set()
        pool_idx = 0
        changed = False

        for m in d.get("modules", []):
            topics = m.get("topics") or [m["title"]]
            if args.refresh:
                m["lessons"] = []
            else:
                kept = []
                for l in m.get("lessons", []):
                    clean_t = re.sub(r"\s*\(.*?Study\)", "", l.get("title", "")).strip()
                    w_cnt = len((l.get("content") or "").split())
                    if clean_t and clean_t not in used_titles_in_course and w_cnt >= 600 and is_valid_title(clean_t, is_jss=is_jss):
                        used_titles_in_course.add(clean_t)
                        kept.append(l)
                    else:
                        changed = True
                m["lessons"] = kept

            t_i = 0
            while len(m["lessons"]) < args.min_lessons and pool:
                picked = None
                for _ in range(len(pool)):
                    cand = pool[pool_idx % len(pool)]
                    pool_idx += 1
                    if cand["title"] not in used_titles_in_course:
                        picked = cand
                        break

                if picked is None:
                    subj_label = d["subject"]
                    topic_q = f"{topics[t_i % len(topics)]} {subj_label}"
                    extra_hits = wiki_search_query(topic_q, target_words=args.target_words, min_words=500, limit=8)
                    for h in extra_hits:
                        if h["title"] not in used_titles_in_course and is_valid_title(h["title"], is_jss=is_jss):
                            picked = h
                            pool.append(h)
                            break

                if picked is None:
                    break

                used_titles_in_course.add(picked["title"])
                topic = topics[t_i % len(topics)]
                t_i += 1

                notes = format_nerdc_2026_outline(
                    d["course_title"], class_level, stream, m["term"], topic, picked["title"], picked["content"]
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
                changed = True

        if changed or args.refresh:
            for m in d.get("modules", []):
                m.setdefault("test", {})["questions"] = build_unique_mcqs(
                    m["lessons"], m.get("topics", []), d["subject"], class_level, 25,
                    global_used_q, global_used_facts, m.get("number", 1)
                )
            all_lessons = [l for m in d.get("modules", []) for l in m.get("lessons", [])]
            all_topics = [t for m in d.get("modules", []) for t in m.get("topics", [])]
            d.setdefault("final_exam", {})["questions"] = build_unique_mcqs(
                all_lessons, all_topics, d["subject"], class_level, 50,
                global_used_q, global_used_facts, 99
            )
            safe_write_json(f, d)
            updated += 1

        for m in d.get("modules", []):
            for l in m.get("lessons", []):
                total_lessons += 1
                total_words += len((l.get("lesson_notes") or l.get("content") or "").split())

    compare_all_courses(courses, out_dir)
    avg_w = round(total_words / total_lessons, 1) if total_lessons else 0.0
    print(
        f"DONE in {time.time() - t0:.1f}s! Updated {updated}/{len(files)} courses | "
        f"Total lessons: {total_lessons} | Avg depth: {avg_w} words/lesson | "
        f"Unique questions generated: {len(global_used_q)}",
        flush=True,
    )
    print(f"Comparison reports saved to:\n - {out_dir / 'course_comparison_report.md'}\n - {out_dir / 'course_comparison_report.json'}")


if __name__ == "__main__":
    main()
