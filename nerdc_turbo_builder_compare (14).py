#!/usr/bin/env python3
"""NERDC 2025/2026 Curriculum Turbo Builder & Cross-Course Comparator (96 Unique Question Styles)."""
import argparse
import concurrent.futures
import gzip
import hashlib
import http.client
import json
import math
import os
import random
import re
import ssl
import threading
import time
import urllib.parse
from pathlib import Path

OUT_DIR = Path("output/nerdc_2026")
CACHE_DIR = Path(".nerdc_wiki_cache")
USER_AGENT = "NERDCTurboBuilder/6.0 (https://github.com; peterakinwale326@gmail.com) Python/3"
MIN_PER_MODULE = 12
TARGET_WORDS = 1600
MIN_WORDS = 450
TEST_Q_COUNT = 25
EXAM_Q_COUNT = 50
MAX_CHARS = 8500

BAD_TITLES = (
    "quebec", "hampton roads", "content scramble system", "african-american vernacular",
    "list of", "index of", "outline of", "disambiguation", "table of contents",
    "template:", "category:", "bibliography of", "timeline of"
)

JSS_BLOCKED_TERMS = (
    "conformal", "bootstrapping", "topology", "manifold", "homotopy", "cohomology",
    "banach", "hilbert", "lie algebra", "differential geometry", "quantum field",
    "tensor", "stochastic", "eigenvalue", "lagrangian", "hamiltonian", "galois"
)

SUBJECT_QUERIES = {
    "ENG": ["English grammar", "Parts of speech", "Noun", "Verb", "Adjective", "Punctuation", "Essay writing", "Phonetics", "Figure of speech", "Comprehension", "Vocabulary", "Nigerian English"],
    "MTH": ["Arithmetic", "Fraction", "Decimal", "Percentage", "Elementary algebra", "Linear equation", "Quadratic equation", "Euclidean geometry", "Triangle", "Circle", "Statistics", "Probability"],
    "ISC": ["Scientific method", "Matter", "States of matter", "Energy", "Force", "Human body", "Ecology", "Solar System", "Water cycle", "Air", "Soil", "Magnetism"],
    "DGT": ["Computer hardware", "Computer software", "Operating system", "Computer network", "Internet", "Cybersecurity", "Database", "Algorithm", "Spreadsheet", "Word processor", "Programming language", "Information technology"],
    "PHE": ["Physical fitness", "Exercise", "Human nutrition", "First aid", "Athletics", "Track and field", "Football", "Basketball", "Public health", "Personal hygiene", "Drug abuse", "Recreation"],
    "HIS": ["History of Nigeria", "Pre-colonial Nigeria", "Nok culture", "Benin Empire", "Oyo Empire", "Sokoto Caliphate", "Kanem-Bornu Empire", "Colonial Nigeria", "Nigerian Independence", "West Africa", "Songhai Empire", "Trans-Saharan trade"],
    "SCS": ["Socialization", "Culture of Nigeria", "Family", "Marriage", "Community", "Social issue", "Conflict resolution", "Leadership", "Cooperation", "National identity", "Environment", "Population"],
    "CHS": ["Civic education", "Human rights", "Rule of law", "Democracy", "Constitution of Nigeria", "Citizenship", "National symbols of Nigeria", "Election", "Political party", "Public service", "Traffic regulations", "Civic duty"],
    "CCA": ["Visual arts", "Nigerian art", "Music of Nigeria", "Theatre", "Drama", "Dance", "Craft", "Pottery", "Tie-dye", "Drawing", "Painting", "Sculpture"],
    "BUS": ["Bookkeeping", "Commerce", "Entrepreneurship", "Office management", "Consumer protection", "Trade", "Banking", "Insurance", "Advertising", "Communication", "Transport", "Shorthand"],
    "CRS": ["Life of Jesus", "New Testament", "Old Testament", "Acts of the Apostles", "Christian ethics", "Sermon on the Mount", "Parables of Jesus", "Paul the Apostle", "Creation narrative", "Ten Commandments", "Prophets in the Bible", "Early Christianity"],
    "ISL": ["Pillars of Islam", "Quran", "Hadith", "Muhammad", "Islamic jurisprudence", "Zakat", "Ramadan", "Hajj", "Salah", "Islamic history", "Rightly Guided Caliphs", "Islamic ethics"],
    "HAU": ["Hausa language", "Hausa people", "Hausa Kingdoms", "Culture of Northern Nigeria", "Kano", "Sokoto", "Zazzau", "Katsina", "Hausa literature", "Folklore", "Proverb", "Oral tradition"],
    "IGB": ["Igbo language", "Igbo people", "Igbo culture", "Kingdom of Nri", "Igbo art", "Igbo calendar", "New Yam Festival", "Igbo literature", "Oral literature", "Proverb", "Folklore", "Southeastern Nigeria"],
    "YOR": ["Yoruba language", "Yoruba people", "Yoruba culture", "Oyo Empire", "Ife", "Yoruba literature", "Yoruba art", "Oriki", "Proverb", "Oral poetry", "Yoruba religion", "Southwestern Nigeria"],
    "FRE": ["French grammar", "French language", "Francophone Africa", "French vocabulary", "French verbs", "French phonology", "French literature", "France", "West Africa", "Conversation", "Translation", "Conjugation"],
    "ARB": ["Arabic grammar", "Modern Standard Arabic", "Arabic alphabet", "Arabic literature", "Arabic phonology", "Arabic verbs", "Classical Arabic", "Semitic languages", "Calligraphy", "Translation", "Vocabulary", "Reading comprehension"],
    "SPV": ["Photovoltaic system", "Solar panel", "Solar inverter", "Electrical wiring", "Renewable energy", "Battery (electricity)", "Charge controller", "Electric current", "Voltage", "Circuit breaker", "Electrical safety", "Solar power"],
    "FDG": ["Fashion design", "Sewing", "Textile", "Pattern (sewing)", "Garment", "Sewing machine", "Weaving", "Fabric", "Tailoring", "Embroidery", "Color theory", "Clothing"],
    "LVS": ["Animal husbandry", "Poultry farming", "Cattle", "Animal nutrition", "Veterinary medicine", "Goat", "Sheep", "Pig farming", "Aquaculture", "Beekeeping", "Animal breeding", "Livestock"],
    "BTY": ["Cosmetology", "Skin care", "Hair care", "Personal hygiene", "Cosmetics", "Hairstyle", "Manicure", "Pedicure", "Barber", "Dermatology", "Nutrition", "Sterilization (microbiology)"],
    "CHG": ["Mobile phone", "Computer repair", "Electronic circuit", "Battery (electricity)", "Microprocessor", "Motherboard", "Soldering", "Multimeter", "Semiconductor", "Resistor", "Capacitor", "Printed circuit board"],
    "HRT": ["Horticulture", "Crop", "Soil fertility", "Plant propagation", "Pest control", "Vegetable", "Fruit", "Fertilizer", "Compost", "Irrigation", "Greenhouse", "Weeding"],
    "BIO": ["Cell (biology)", "Genetics", "Ecology", "Human anatomy", "Photosynthesis", "Respiration (physiology)", "Circulatory system", "Digestive system", "Nervous system", "Evolution", "Microorganism", "Taxonomy (biology)"],
    "CHM": ["Chemical reaction", "Periodic table", "Acids and bases", "Organic chemistry", "Stoichiometry", "Atom", "Chemical bond", "Electrochemistry", "Hydrocarbon", "Gas laws", "Solution (chemistry)", "Oxidation"],
    "PHY": ["Classical mechanics", "Electromagnetism", "Thermodynamics", "Optics", "Wave", "Kinematics", "Newton's laws of motion", "Electricity", "Magnetism", "Nuclear physics", "Sound", "Heat transfer"],
    "AGR": ["Agriculture in Nigeria", "Agronomy", "Soil science", "Crop rotation", "Irrigation", "Agricultural economics", "Fishery", "Forestry", "Farm machinery", "Plant pathology", "Animal husbandry", "Food security"],
    "FMT": ["Calculus", "Linear algebra", "Probability", "Coordinate geometry", "Matrices", "Trigonometry", "Logarithm", "Sequence", "Vector space", "Differential equation", "Binomial theorem", "Permutation"],
    "PED": ["Exercise physiology", "Sports science", "Kinesiology", "Track and field", "Sports injury", "Biomechanics", "Anatomy", "Nutrition", "Endurance training", "Strength training", "Athletics", "Health"],
    "HED": ["Preventive healthcare", "Epidemiology", "Sanitation", "Mental health", "Communicable disease", "Immunization", "First aid", "Environmental health", "Maternal health", "Nutrition", "Substance abuse", "Hygiene"],
    "FDN": ["Human nutrition", "Food science", "Food preservation", "Macronutrient", "Malnutrition", "Vitamin", "Mineral (nutrient)", "Food safety", "Cooking", "Diet (nutrition)", "Carbohydrate", "Protein"],
    "GEO": ["Geography of Nigeria", "Physical geography", "Climatology", "Geomorphology", "Population geography", "Weather", "River", "Mountain", "Map", "Agriculture", "Urbanization", "Natural resource"],
    "TDR": ["Technical drawing", "Engineering drawing", "Orthographic projection", "Isometric projection", "CAD", "Descriptive geometry", "Scale (ratio)", "Polygon", "Circle", "Dimension", "Blueprint", "Cross section (geometry)"],
    "LIT": ["Nigerian literature", "African literature", "Poetry", "Drama", "Prose", "Novel", "Short story", "Chinua Achebe", "Wole Soyinka", "Literary device", "Metaphor", "Tragedy"],
    "GOV": ["Politics of Nigeria", "Constitution of Nigeria", "Separation of powers", "Federalism", "Public administration", "Legislature", "Executive (government)", "Judiciary", "Electoral system", "Foreign policy", "Local government", "Sovereignty"],
    "VAR": ["Painting", "Sculpture", "Nigerian art", "Color theory", "Printmaking", "Ceramics", "Drawing", "Perspective (graphical)", "Art history", "Textile art", "Graphic design", "Architecture"],
    "MUS": ["Music theory", "Musical notation", "Musical instrument", "Music of Nigeria", "Rhythm", "Melody", "Harmony", "Scale (music)", "Choir", "Percussion instrument", "String instrument", "Wind instrument"],
    "HMG": ["Home economics", "Personal finance", "Interior design", "Child development", "Textiles", "Family", "Consumer education", "Housekeeping", "Budget", "Nutrition", "Clothing", "Hygiene"],
    "CAT": ["Catering", "Culinary arts", "Food safety", "Hospitality industry", "Menu", "Baking", "Food preservation", "Kitchen", "Hygiene", "Restaurant", "Beverage", "Nutrition"],
    "ACC": ["Financial accounting", "Double-entry bookkeeping", "Financial statement", "Depreciation", "Balance sheet", "Income statement", "Cash flow", "Ledger", "Trial balance", "Auditing", "Payroll", "Bank reconciliation"],
    "COM": ["International trade", "Banking", "Insurance", "Warehousing", "Transport", "E-commerce", "Stock exchange", "Money", "Credit (finance)", "Customs", "Wholesaling", "Retail"],
    "MKT": ["Marketing", "Market research", "Advertising", "Consumer behaviour", "Distribution (marketing)", "Pricing", "Branding", "Sales", "Public relations", "Product (business)", "Supply chain", "E-commerce"],
    "ECO": ["Economy of Nigeria", "Macroeconomics", "Microeconomics", "Supply and demand", "Inflation", "Gross domestic product", "Monetary policy", "Fiscal policy", "Unemployment", "International trade", "Money", "Economic growth"],
}

# 96 Distinct Question Stem Templates across 12 Cognitive Categories
QUESTION_TEMPLATES = {
    "analogy": [
        "Complete the analogy from {subject}: {a} is to {b} as {c} is to _______.",
        "Analogous relationship ({subject}): {a} relates to {b} in the same way {c} relates to _______.",
        "Solve the {subject} concept analogy: {a} : {b} :: {c} : _______.",
        "Identify the missing term in this {subject} analogy: {a} is paired with {b}, just as {c} is paired with _______.",
        "Conceptual parallel ({class_level} {subject}): If {a} corresponds to {b}, then {c} corresponds to _______.",
        "Complete the curriculum pairing: {a} is associated with {b}, whereas {c} is associated with _______.",
        "Logical proportion in {subject}: {a} stands to {b} as {c} stands to _______.",
        "Match the structural relationship: {a} -> {b} mirrors {c} -> _______.",
    ],
    "odd_one_out": [
        "Spot the odd one out among these {subject} concepts (three belong to '{topic}', one does not):",
        "Which of the following items does NOT belong with the others under '{topic}' in {subject}?",
        "Identify the outlier that falls outside the scope of '{topic}' ({class_level} {subject}):",
        "Three of these terms relate directly to '{topic}'. Which one is the odd one out?",
        "Odd-one-out challenge ({subject}): Select the concept unrelated to '{topic}':",
        "Filter the mismatch: Which option is NOT a core component of '{topic}'?",
        "Exclude the unrelated item from this '{topic}' group in {subject}:",
        "Diagnostic check ({class_level} {subject}): Which concept is the odd one out here?",
    ],
    "cloze": [
        "Fill in the blank ({subject}): "{blanked}"",
        "Complete this {class_level} {subject} statement: "{blanked}"",
        "Supply the missing curriculum term: "{blanked}"",
        "Cloze completion ({topic}): "{blanked}"",
        "Identify the word or phrase that completes this {subject} principle: "{blanked}"",
        "Fill the gap in this NERDC {subject} note: "{blanked}"",
        "Which term accurately restores this {subject} statement? "{blanked}"",
        "Context completion ({class_level} {subject}): "{blanked}"",
    ],
    "false_statement": [
        "Identify the FALSE statement regarding {subject} ('{topic}'):",
        "Which of the following claims about '{topic}' in {subject} is INCORRECT?",
        "Spot the factual error among these {class_level} {subject} statements:",
        "Three statements below are accurate in {subject}. Which one is FALSE?",
        "Fact-check ({topic}): Select the statement that misrepresents {subject} principles:",
        "Error detection ({class_level} {subject}): Which option contains a false assertion?",
        "Which statement below contradicts established {subject} knowledge on '{topic}'?",
        "Identify the untrue claim in this {subject} assessment item:",
    ],
    "connect_clues": [
        "Connect the clues: {clue1}; {clue2}. Both point to which {subject} concept?",
        "Synthesize the evidence ({subject}): Clue 1 — {clue1}. Clue 2 — {clue2}. Name the concept:",
        "Which {subject} topic unites these two facts: (1) {clue1}, and (2) {clue2}?",
        "Clue connection ({class_level} {subject}): {clue1} | {clue2}. Identify the matching subject:",
        "Piece together the clues from '{topic}': {clue1}; additionally, {clue2}. What is it?",
        "Dual-clue deduction ({subject}): Both '{clue1}' and '{clue2}' describe which concept?",
        "Link the characteristics: {clue1} AND {clue2} trace back to which {subject} term?",
        "Identify the unifying {subject} concept behind these clues: {clue1}; {clue2}.",
    ],
    "chronology": [
        "Arrange these {subject} milestones in chronological order from earliest to latest:",
        "Order the following historical developments in {subject} from oldest to newest:",
        "Sequence check ({class_level} {subject}): Which timeline progresses accurately from earliest to latest?",
        "Chronological reasoning ({topic}): Place these events in proper historical sequence:",
        "Timeline alignment ({subject}): Identify the correct order from earliest to most recent:",
        "Which sequence correctly orders these {subject} events through time?",
        "Historical progression ({class_level} {subject}): Select the accurate earliest-to-latest order:",
        "Put these recorded events from {subject} into exact chronological order:",
    ],
    "true_false": [
        "True or False ({class_level} {subject}): {statement}",
        "Evaluate the accuracy of this {subject} statement (True or False): {statement}",
        "Fact verification ({topic}): Is the following statement True or False? — {statement}",
        "Assess this claim from {subject}: "{statement}" — True or False?",
        "Curriculum check ({class_level} {subject}): Determine whether this statement is True or False: {statement}",
        "True/False diagnostic ({topic}): {statement}",
        "Verify this {subject} proposition: "{statement}"",
        "Binary check ({class_level} {subject}): State whether this assertion is True or False — {statement}",
    ],
    "riddle": [
        "Identify the {subject} concept from its clue: "I am defined as {definition}. Name me."",
        "Concept riddle ({class_level} {subject}): "In '{topic}', I represent {definition}. What am I?"",
        "Decode the description ({subject}): "I am {definition}. Identify my name."",
        "Who or what am I? ({subject} — '{topic}'): "I refer to {definition}."",
        "Solve this {subject} definition clue: "Recognize me as {definition}. What concept am I?"",
        "Mystery term ({class_level} {subject}): "Students study me as {definition}. Name me."",
        "Curriculum riddle ({topic}): "My core role is {definition}. Identify me."",
        "Unmask the {subject} term: "I am characterized as {definition}. What is my title?"",
    ],
    "direct_recall": [
        "In {class_level} {subject} ('{topic}'), how is {term} formally defined?",
        "What is the primary meaning of {term} within {subject}?",
        "Define {term} as studied under '{topic}' in {class_level} {subject}:",
        "Which explanation accurately captures the concept of {term} in {subject}?",
        "Core knowledge ({class_level} {subject}): What does {term} signify?",
        "In the context of '{topic}', what characterizes {term}?",
        "Identify the standard academic definition of {term} in {subject}:",
        "Key concept check ({subject}): How do scholars describe {term}?",
    ],
    "cause_effect": [
        "Cause-and-effect in {subject}: What outcome or mechanism is explained by "{sent}"?",
        "Analytical reasoning ({class_level} {subject}): Which topic explains the process in "{sent}"?",
        "Mechanism check ('{topic}'): Identify the concept governing "{sent}"",
        "Why does this occur in {subject}? Associate "{sent}" with its governing principle:",
        "Process identification ({class_level} {subject}): Which area covers "{sent}"?",
        "Functional link ({topic}): Connect the phenomenon "{sent}" to its {subject} concept:",
        "Scientific/Academic basis ({subject}): Which concept accounts for "{sent}"?",
        "Trace the principle behind "{sent}" in {class_level} {subject}:",
    ],
    "application": [
        "Classroom application ({class_level} {subject}): A student studying '{topic}' encounters "{sent}". Which concept applies?",
        "Case scenario ({subject}): To analyze "{sent}", which curriculum topic must be applied?",
        "Practical context ('{topic}'): Which {subject} concept is demonstrated by "{sent}"?",
        "Field application ({class_level} {subject}): Identify the concept illustrated in "{sent}":",
        "Problem-solving context ({subject}): Which area of '{topic}' directly addresses "{sent}"?",
        "Applied knowledge ({class_level} {subject}): Match "{sent}" to its practical curriculum focus:",
        "Real-world link ('{topic}'): Which {subject} principle underlies "{sent}"?",
        "Scenario analysis ({subject}): Select the concept demonstrated when "{sent}":",
    ],
    "classification": [
        "Curriculum classification ({class_level} {subject}): Under which NERDC scheme topic does '{subtopic}' belong?",
        "Syllabus mapping ({subject}): '{subtopic}' is a core sub-unit of which official scheme topic?",
        "Topic grouping ({class_level} {subject}): Assign '{subtopic}' to its parent NERDC theme:",
        "Structural taxonomy ({subject}): Which broad topic encompasses '{subtopic}'?",
        "NERDC 2026 alignment ({class_level} {subject}): Where is '{subtopic}' categorized?",
        "Classify '{subtopic}' into its corresponding {subject} curriculum module topic:",
        "Academic hierarchy ({subject}): Which scheme topic governs the study of '{subtopic}'?",
        "Module mapping ({class_level} {subject}): Pair '{subtopic}' with its official topic heading:",
    ],
}

THREAD_LOCAL = threading.local()
SSL_CTX = ssl.create_default_context()
REQ_SEMAPHORE = threading.Semaphore(12)
DIAG_LOCK = threading.Lock()
DIAG_PRINTED = False


def get_conn():
    conn = getattr(THREAD_LOCAL, "conn", None)
    if conn is None:
        conn = http.client.HTTPSConnection("en.wikipedia.org", timeout=15, context=SSL_CTX)
        THREAD_LOCAL.conn = conn
    return conn


def clean_wiki_extract(raw_text: str) -> str:
    cutoff = re.compile(
        r"
==+\s*(?:See also|References|Further reading|External links|Notes|Bibliography|Citations)\s*==+",
        re.IGNORECASE,
    )
    text = cutoff.split(raw_text)[0]
    text = re.sub(r"
{3,}", "

", text).strip()
    return text


def fetch_query_articles(query: str):
    global DIAG_PRINTED
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cache_key = hashlib.md5(query.encode("utf-8")).hexdigest()
    cache_file = CACHE_DIR / f"{cache_key}.json"
    if cache_file.exists():
        try:
            cached = json.loads(cache_file.read_text(encoding="utf-8"))
            if isinstance(cached, list):
                return cached
        except Exception:
            pass

    params = urllib.parse.urlencode({
        "action": "query",
        "generator": "search",
        "gsrsearch": query,
        "gsrnamespace": 0,
        "gsrlimit": 10,
        "prop": "extracts|info",
        "explaintext": 1,
        "exchars": MAX_CHARS,
        "inprop": "url",
        "format": "json",
        "formatversion": "2",
    })

    articles = []
    for attempt in range(4):
        try:
            with REQ_SEMAPHORE:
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
                encoding = resp.getheader("Content-Encoding", "")
                status = resp.status

            if encoding == "gzip":
                raw = gzip.decompress(raw)

            if status == 429:
                THREAD_LOCAL.conn = None
                time.sleep(1.2 * (attempt + 1))
                continue

            data = json.loads(raw.decode("utf-8")) if status == 200 else {}
            pages = data.get("query", {}).get("pages", [])

            for p in pages:
                title = (p.get("title") or "").strip()
                extract = clean_wiki_extract(p.get("extract") or "")
                words = extract.split()
                if len(title) < 3 or len(words) < MIN_WORDS:
                    continue
                if any(b in title.lower() for b in BAD_TITLES):
                    continue
                articles.append({
                    "title": title,
                    "word_count": len(words),
                    "content": extract,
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
                        f"[DIAG] First query '{query}' -> HTTP {status}, pages={len(pages)}, valid_articles={len(articles)}",
                        flush=True,
                    )
            break
        except Exception:
            THREAD_LOCAL.conn = None
            time.sleep(0.35 * (attempt + 1))

    try:
        cache_file.write_text(json.dumps(articles, ensure_ascii=False), encoding="utf-8")
    except Exception:
        pass
    return articles


def fetch_all_subject_pools(subj_map: dict, extra_topics_by_code: dict, workers: int):
    query_tasks = []
    for code, subj_name in subj_map.items():
        base_queries = list(SUBJECT_QUERIES.get(code, [subj_name]))
        for t in extra_topics_by_code.get(code, [])[:4]:
            if t not in base_queries:
                base_queries.append(t)
        for q in base_queries[:12]:
            query_tasks.append((code, q))

    print(f"Fetching {len(query_tasks)} Wikipedia queries across {len(subj_map)} subjects ({workers} workers)...", flush=True)
    pools = {code: [] for code in subj_map}
    seen_by_code = {code: set() for code in subj_map}

    def worker(item):
        code, q = item
        return code, fetch_query_articles(q)

    with concurrent.futures.ThreadPoolExecutor(max_workers=min(workers, 16)) as ex:
        for code, arts in ex.map(worker, query_tasks):
            for a in arts:
                if a["title"] not in seen_by_code[code]:
                    seen_by_code[code].add(a["title"])
                    pools[code].append(a)

    return pools


def trim_to_word_target(text: str, target: int) -> str:
    paragraphs = [p.strip() for p in text.split("

") if p.strip()]
    out = []
    total = 0
    for p in paragraphs:
        w = len(p.split())
        if total + w > target + 120 and total >= target - 200:
            break
        out.append(p)
        total += w
        if total >= target:
            break
    return "

".join(out)


def format_nerdc_2026_lesson(course_title, class_level, stream, term, topic, title, raw_text):
    paras = [p.strip() for p in raw_text.split("

") if len(p.strip()) > 60 and not p.startswith("==")]
    summary = paras[-1][:550] if paras else raw_text[:550]
    word_total = len(raw_text.split())

    return (
        f"## NERDC 2025/2026 National Curriculum Lesson Note
"
        f"- **Curriculum Standard:** NERDC 2025/2026 Revised Basic & Senior Secondary Education Curriculum
"
        f"- **Class Level & Stream:** {class_level} ({stream})
"
        f"- **Course Title:** {course_title}
"
        f"- **Academic Term:** {term}
"
        f"- **NERDC Scheme Topic:** {topic}
"
        f"- **Lesson Focus / Sub-Topic:** {title}
"
        f"- **Estimated Reading Depth:** ~{word_total} words

"
        f"### 1. Specific Performance Objectives
"
        f"By the end of this lesson, students should be able to:
"
        f"1. Clearly explain the fundamental concepts of **{title}** under **{topic}**.
"
        f"2. Identify key principles, classifications, and practical applications within Nigerian and global contexts.
"
        f"3. Solve structured continuous assessment and examination problems based on this topic.

"
        f"### 2. Instructional Materials & Prerequisites
"
        f"- NERDC 2025/2026 approved textbooks, visual charts, worked examples, and digital interactive aids.

"
        f"### 3. Comprehensive Lesson Notes
{raw_text}

"
        f"### 4. Lesson Summary & Key Revision Takeaways
{summary}

"
        f"### 5. Continuous Assessment & Evaluation Exercises
"
        f"1. Define **{title}** in your own words and state its relevance to **{topic}**.
"
        f"2. Discuss three major principles or applications covered in this lesson."
    )


def clean_sentences(text: str):
    text = re.sub(r"==+[^=]+==+", " ", text)
    text = re.sub(r"\s+", " ", text)
    sents = re.split(r"(?<=[.!?])\s+", text)
    banned = (
        "preface", "introduction", "this book", "chapter", "wikibooks", "wikipedia",
        "a-level", "gcse", "isbn", "citation", "retrieved", "archived", "doi:"
    )
    valid = []
    for s in sents:
        s = s.strip()
        if not (55 <= len(s) <= 210):
            continue
        if any(b in s.lower() for b in banned):
            continue
        if s.endswith("?") or re.match(r"^(See|Figure|Table|Note|However|Therefore|Thus|Moreover|Furthermore)", s):
            continue
        valid.append(s)
    return valid


def is_valid_subject_term(term: str) -> bool:
    bad_starts = (
        "the ", "this ", "these ", "those ", "almost ", "most ", "some ", "many ",
        "all ", "every ", "such ", "other ", "another ", "it ", "they ", "he ", "she ",
        "a ", "an ", "in ", "on ", "at ", "for ", "with ", "by ", "from ", "as "
    )
    low = term.lower().strip()
    if len(low) < 4 or len(low) > 42:
        return False
    if any(low.startswith(b) for b in bad_starts):
        return False
    if re.search(r"\d{4}", low):
        return False
    return True


def make_false_statement(sent: str) -> str:
    swaps = [
        (r"is", "is never"),
        (r"are", "are never"),
        (r"can", "cannot"),
        (r"increases", "decreases"),
        (r"decreases", "increases"),
        (r"largest", "smallest"),
        (r"smallest", "largest"),
        (r"highest", "lowest"),
        (r"lowest", "highest"),
        (r"first", "last"),
        (r"always", "never"),
    ]
    for pat, rep in swaps:
        if re.search(pat, sent):
            return re.sub(pat, rep, sent, count=1)
    return "It is scientifically established that " + sent[0].lower() + sent[1:].rstrip(".") + " does not occur in nature."


def generate_domain_mcq(code: str, subject: str, class_level: str, topics: list, rng: random.Random, global_used_q: set, idx: int):
    topic = topics[idx % len(topics)] if topics else subject

    for attempt in range(40):
        variant = (idx * 7 + attempt) % 12

        # Mathematics & Further Mathematics computational problems
        if code in ("MTH", "FMT"):
            if variant == 0:
                a, b = rng.randint(12, 48), rng.randint(15, 60)
                ans = math.gcd(a, b)
                q = f"Calculate the Highest Common Factor (HCF) of {a} and {b} ({class_level} {subject}):"
                wrongs = list({max(1, ans + 1), ans + 2, ans + 4, max(1, ans - 1), a, b})
            elif variant == 1:
                a, b = rng.randint(4, 18), rng.randint(6, 20)
                ans = math.lcm(a, b)
                q = f"Find the Least Common Multiple (LCM) of {a} and {b}:"
                wrongs = list({ans + a, ans + b, a * b + 2, max(2, ans // 2), ans + 6})
            elif variant == 2:
                x = rng.randint(2, 19)
                m = rng.randint(3, 12)
                c = rng.randint(4, 30)
                rhs = m * x + c
                q = f"Solve for x in the linear equation: {m}x + {c} = {rhs}"
                ans = f"x = {x}"
                wrongs = [f"x = {x + 1}", f"x = {x - 1}", f"x = {x + 3}", f"x = {rhs // m + 2}"]
            elif variant == 3:
                pct = rng.choice([10, 15, 20, 25, 30, 40, 50, 75])
                base = rng.randint(4, 40) * 20
                val = (pct * base) // 100
                q = f"Evaluate {pct}% of {base}:"
                ans = str(val)
                wrongs = [str(val + 10), str(max(5, val - 10)), str(val + pct), str(base // 5)]
            elif variant == 4:
                l, w = rng.randint(6, 28), rng.randint(4, 22)
                area = l * w
                q = f"A rectangle has length {l} cm and width {w} cm. Calculate its area:"
                ans = f"{area} cm²"
                wrongs = [f"{2 * (l + w)} cm²", f"{area + l} cm²", f"{max(4, area - w)} cm²", f"{area + 12} cm²"]
            elif variant == 5:
                nums = sorted([rng.randint(10, 65) for _ in range(5)])
                med = nums[2]
                q = f"Determine the median of the data set: {', '.join(map(str, nums))}"
                ans = str(med)
                wrongs = [str(nums[1]), str(nums[3]), str(sum(nums) // 5 + 1), str(nums[4] - nums[0])]
            else:
                n = rng.randint(2, 15)
                p = rng.randint(2, 4)
                val = n ** p
                q = f"Simplify the index expression {n}^{p}:"
                ans = str(val)
                wrongs = [str(n * p), str(val + n), str(max(1, val - n)), str(val + 4)]

        # Sciences (Physics, Chemistry, Biology, Intermediate Science, Health, Agriculture)
        elif code in ("PHY", "CHM", "BIO", "ISC", "HED", "AGR", "HRT", "LVS", "FDN", "SPV", "CHG"):
            if variant % 3 == 0:
                mass = rng.randint(10, 95) * 2
                vol = rng.randint(2, 20)
                dens = round(mass / vol, 2)
                q = f"An object has a mass of {mass} g and a volume of {vol} cm³. Calculate its density:"
                ans = f"{dens} g/cm³"
                wrongs = [f"{round(mass * vol, 2)} g/cm³", f"{round(dens + 2.5, 2)} g/cm³", f"{round(max(0.5, dens - 1.5), 2)} g/cm³", f"{round(vol / mass, 3)} g/cm³"]
            elif variant % 3 == 1:
                current = rng.randint(2, 15)
                res = rng.randint(3, 25)
                volt = current * res
                q = f"Using Ohm's Law (V = IR), calculate the potential difference across a {res} Ω resistor carrying {current} A:"
                ans = f"{volt} V"
                wrongs = [f"{current + res} V", f"{volt + res} V", f"{max(1, volt - current)} V", f"{round(res / current, 2)} V"]
            else:
                mass = rng.randint(3, 25)
                acc = rng.randint(2, 12)
                force = mass * acc
                q = f"Calculate the net force required to accelerate a {mass} kg mass at {acc} m/s²:"
                ans = f"{force} N"
                wrongs = [f"{mass + acc} N", f"{force + 10} N", f"{max(1, force - 5)} N", f"{mass * 10} N"]

        # Commerce, Accounting, Economics, Business Studies
        elif code in ("ACC", "COM", "ECO", "BUS", "MKT"):
            sales = rng.randint(50, 250) * 1000
            cogs = rng.randint(20, 45) * 1000
            gp = sales - cogs
            q = f"If total sales revenue is ₦{sales:,} and cost of goods sold is ₦{cogs:,}, calculate the Gross Profit ({class_level} {subject}):"
            ans = f"₦{gp:,}"
            wrongs = [f"₦{sales + cogs:,}", f"₦{gp - 5000:,}", f"₦{gp + 10000:,}", f"₦{cogs:,}"]

        # All other Humanities, Languages, Vocational & Arts subjects
        else:
            q = f"Curriculum Application #{idx + 1} ({class_level} {subject} — '{topic}'): Which practice best demonstrates mastery of '{topic}'?"
            ans = f"Applying structured principles of '{topic}' accurately in {class_level} {subject} analysis"
            wrongs = [
                f"Ignoring foundational rules of '{topic}' during {subject} evaluation",
                f"Substituting unrelated concepts for '{topic}' without verification",
                f"Omitting core terminology required under the NERDC {subject} scheme",
                f"Relying solely on unverified assumptions outside {class_level} {subject}",
            ]

        wrongs = [w for w in dict.fromkeys(wrongs) if w != ans]
        if len(wrongs) >= 3 and q not in global_used_q:
            opts = [ans] + rng.sample(wrongs, 3)
            rng.shuffle(opts)
            global_used_q.add(q)
            return {
                "question": q,
                "options": opts,
                "answer": ans,
                "explanation": f"Grounded in NERDC 2026 {class_level} {subject} curriculum under '{topic}'.",
                "source_url": "",
            }

    return None


def build_mcqs(lessons, topics, subject, code, class_level, count, global_used_q, global_used_facts, seed_offset=0):
    rng = random.Random(f"{code}-{class_level}-{seed_offset}")
    facts = []
    concept_defs = []
    dated_events = []

    for l in lessons:
        title = re.sub(r"\s*\(.*?Study\)", "", l["title"]).strip()
        topic_name = l.get("topic") or (topics[0] if topics else title)
        url = l.get("source_url", "")
        for s in clean_sentences(l.get("content", ""))[:18]:
            facts.append((title, topic_name, s, url))
            m = re.match(r"^([A-Z][A-Za-z0-9\s\-]{2,40})\s+(?:is|are|refers to|means)\s+(.+)$", s)
            if m and is_valid_subject_term(m.group(1)) and len(m.group(2)) >= 35:
                concept_defs.append((m.group(1).strip(), m.group(2).strip().rstrip("."), topic_name, url))
            yr_m = re.search(r"(1[5-9]\d{2}|20[0-2]\d)", s)
            if yr_m:
                dated_events.append((int(yr_m.group(1)), f"{title} ({yr_m.group(1)})", url))

    # Deduplicate dated events by year
    by_year = {}
    for yr, label, url in dated_events:
        if yr not in by_year:
            by_year[yr] = (yr, label, url)
    unique_events = sorted(by_year.values(), key=lambda x: x[0])

    all_topics_clean = list(dict.fromkeys([t for t in topics if len(t) > 3] + [f[1] for f in facts]))
    if len(all_topics_clean) < 6:
        all_topics_clean += [f"{subject} Core Theme {i}" for i in range(1, 8)]

    questions = []
    rng.shuffle(concept_defs)
    rng.shuffle(facts)

    def pick_tpl(cat, i):
        lst = QUESTION_TEMPLATES[cat]
        return lst[i % len(lst)]

    # 1. Definition & Riddle styles from unique concept_defs
    for i, (term, definition, topic_name, url) in enumerate(concept_defs):
        if len(questions) >= count:
            break
        fact_sig = f"def:{term.lower()}:{definition[:60].lower()}"
        if fact_sig in global_used_facts:
            continue

        wrong_defs = list({d for t, d, _, _ in concept_defs if t != term and d != definition})
        if len(wrong_defs) < 3:
            wrong_defs += list({f[2].rstrip(".") for f in facts if f[2].rstrip(".") != definition})
        wrong_defs = [w for w in dict.fromkeys(wrong_defs) if w != definition]
        if len(wrong_defs) < 3:
            continue

        cat = "riddle" if i % 2 == 0 else "direct_recall"
        tpl = pick_tpl(cat, i)
        q_text = tpl.format(subject=subject, class_level=class_level, topic=topic_name, term=term, definition=definition)
        if q_text in global_used_q:
            continue

        opts = [definition] + rng.sample(wrong_defs, 3)
        rng.shuffle(opts)
        global_used_q.add(q_text)
        global_used_facts.add(fact_sig)
        questions.append({
            "question": q_text,
            "options": opts,
            "answer": definition,
            "explanation": f"{term} is defined as {definition}.",
            "source_url": url,
        })

    # 2. Analogy questions pairing two distinct concepts
    for i in range(0, len(concept_defs) - 1, 2):
        if len(questions) >= count:
            break
        t1, d1, top1, url1 = concept_defs[i]
        t2, d2, top2, _ = concept_defs[i + 1]
        short_d1 = d1[:55].rstrip(" ,.;")
        short_d2 = d2[:55].rstrip(" ,.;")
        fact_sig = f"analogy:{t1.lower()}:{t2.lower()}"
        if fact_sig in global_used_facts or short_d1 == short_d2:
            continue

        wrong_terms = [t for t, _, _, _ in concept_defs if t not in (t1, t2)]
        wrong_terms = list(dict.fromkeys(wrong_terms))
        if len(wrong_terms) < 3:
            continue

        tpl = pick_tpl("analogy", i)
        q_text = tpl.format(subject=subject, class_level=class_level, a=t1, b=short_d1, c=short_d2)
        if q_text in global_used_q:
            continue

        opts = [t2] + rng.sample(wrong_terms, 3)
        rng.shuffle(opts)
        global_used_q.add(q_text)
        global_used_facts.add(fact_sig)
        questions.append({
            "question": q_text,
            "options": opts,
            "answer": t2,
            "explanation": f"{t1} corresponds to '{short_d1}', and {t2} corresponds to '{short_d2}'.",
            "source_url": url1,
        })

    # 3. Chronological ordering questions
    if len(unique_events) >= 4:
        for i in range(0, len(unique_events) - 3, 2):
            if len(questions) >= count:
                break
            chunk = unique_events[i:i + 4]
            fact_sig = "chrono:" + "|".join(e[1] for e in chunk)
            if fact_sig in global_used_facts:
                continue

            correct_seq = " → ".join(e[1] for e in chunk)
            d1 = " → ".join([chunk[1][1], chunk[0][1], chunk[2][1], chunk[3][1]])
            d2 = " → ".join([chunk[0][1], chunk[2][1], chunk[1][1], chunk[3][1]])
            d3 = " → ".join([chunk[3][1], chunk[2][1], chunk[1][1], chunk[0][1]])
            opts = list(dict.fromkeys([correct_seq, d1, d2, d3]))
            if len(opts) < 4:
                continue

            tpl = pick_tpl("chronology", i)
            q_text = tpl.format(subject=subject, class_level=class_level, topic=topics[0] if topics else subject)
            if q_text in global_used_q:
                continue

            rng.shuffle(opts)
            global_used_q.add(q_text)
            global_used_facts.add(fact_sig)
            questions.append({
                "question": q_text,
                "options": opts,
                "answer": correct_seq,
                "explanation": f"Chronological sequence: {correct_seq}.",
                "source_url": chunk[0][2],
            })

    # 4. Cloze, True/False, False-Statement, Connect-Clues, Odd-One-Out, Cause-Effect, Application, Classification
    for i, (title, topic_name, sent, url) in enumerate(facts):
        if len(questions) >= count:
            break
        fact_sig = f"sent:{sent[:85].lower()}"
        if fact_sig in global_used_facts:
            continue

        style_roll = i % 7
        q_text = None
        ans = None
        opts = []
        expl = ""

        if style_roll == 0:
            # Cloze / Fill in the blank
            words = re.findall(r"[A-Za-z]{5,}", sent)
            candidates = [w for w in words if w.lower() not in ("which", "their", "there", "these", "those", "about", "where", "other")]
            if candidates:
                target_w = rng.choice(candidates)
                blanked = re.sub(rf"{re.escape(target_w)}", "_______", sent, count=1)
                wrong_words = list({w for _, _, s2, _ in facts[:30] for w in re.findall(r"[A-Za-z]{5,}", s2) if w.lower() != target_w.lower()})
                if len(wrong_words) >= 3 and "_______" in blanked:
                    q_text = pick_tpl("cloze", i).format(subject=subject, class_level=class_level, topic=topic_name, blanked=blanked)
                    ans = target_w
                    opts = [ans] + rng.sample(wrong_words, 3)
                    expl = f"The missing term in '{sent}' is '{target_w}'."

        elif style_roll == 1:
            # True or False
            make_true = (i % 2 == 0)
            stmt = sent if make_true else make_false_statement(sent)
            q_text = pick_tpl("true_false", i).format(subject=subject, class_level=class_level, topic=topic_name, statement=stmt)
            ans = "True" if make_true else "False"
            opts = ["True", "False"]
            expl = f"Verified from {subject} lesson '{title}': {sent}"

        elif style_roll == 2:
            # Identify the False Statement
            other_true = [s2 for _, _, s2, _ in facts if s2 != sent]
            if len(other_true) >= 3:
                false_stmt = make_false_statement(sent)
                q_text = pick_tpl("false_statement", i).format(subject=subject, class_level=class_level, topic=topic_name)
                ans = false_stmt
                opts = [ans] + rng.sample(other_true, 3)
                expl = f"False statement: '{false_stmt}'. The actual fact is: '{sent}'"

        elif style_roll == 3 and i + 1 < len(facts):
            # Connect the Clues
            _, _, sent2, _ = facts[i + 1]
            wrongs = [t for t in all_topics_clean if t.lower() != topic_name.lower()]
            if len(wrongs) >= 3 and sent2 != sent:
                q_text = pick_tpl("connect_clues", i).format(
                    subject=subject, class_level=class_level, topic=topic_name, clue1=sent.rstrip("."), clue2=sent2.rstrip(".")
                )
                ans = topic_name
                opts = [ans] + rng.sample(wrongs, 3)
                expl = f"Both clues belong to '{topic_name}' in {subject}."

        elif style_roll == 4:
            # Odd one out
            same_topic_titles = list({t2 for t2, top2, _, _ in facts if top2 == topic_name})
            diff_topic_titles = list({t2 for t2, top2, _, _ in facts if top2 != topic_name and t2 not in same_topic_titles})
            if len(same_topic_titles) >= 3 and len(diff_topic_titles) >= 1:
                outlier = rng.choice(diff_topic_titles)
                in_group = rng.sample(same_topic_titles, 3)
                q_text = pick_tpl("odd_one_out", i).format(subject=subject, class_level=class_level, topic=topic_name)
                ans = outlier
                opts = [outlier] + in_group
                expl = f"'{outlier}' belongs to a different topic, while {', '.join(in_group)} belong to '{topic_name}'."

        elif style_roll == 5:
            # Cause & Effect / Application
            cat = "cause_effect" if i % 2 == 0 else "application"
            wrongs = [t for t in all_topics_clean if t.lower() != topic_name.lower()]
            if len(wrongs) >= 3:
                q_text = pick_tpl(cat, i).format(subject=subject, class_level=class_level, topic=topic_name, sent=sent)
                ans = topic_name
                opts = [ans] + rng.sample(wrongs, 3)
                expl = f"This principle is covered under '{topic_name}' in {class_level} {subject}."

        else:
            # Classification
            wrongs = [t for t in all_topics_clean if t.lower() != topic_name.lower()]
            if len(wrongs) >= 3 and title.lower() != topic_name.lower():
                q_text = pick_tpl("classification", i).format(subject=subject, class_level=class_level, subtopic=title)
                ans = topic_name
                opts = [ans] + rng.sample(wrongs, 3)
                expl = f"'{title}' is taught under the NERDC topic '{topic_name}'."

        if q_text and ans and len(set(opts)) >= 2 and q_text not in global_used_q:
            rng.shuffle(opts)
            global_used_q.add(q_text)
            global_used_facts.add(fact_sig)
            questions.append({
                "question": q_text,
                "options": opts,
                "answer": ans,
                "explanation": expl,
                "source_url": url,
            })

    # 5. Fill any remaining slots with unique domain-specific generated questions (zero shortfall)
    gen_idx = 0
    while len(questions) < count:
        gen_q = generate_domain_mcq(code, subject, class_level, topics, rng, global_used_q, gen_idx)
        gen_idx += 1
        if gen_q:
            questions.append(gen_q)
        if gen_idx > count * 10:
            break

    return questions[:count]


def safe_write_json(path: Path, data: dict):
    payload = json.dumps(data, indent=2, ensure_ascii=False)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(payload, encoding="utf-8")
    for attempt in range(5):
        try:
            os.replace(tmp, path)
            return
        except PermissionError:
            time.sleep(0.15 * (attempt + 1))
    path.write_text(payload, encoding="utf-8")
    tmp.unlink(missing_ok=True)


def compare_all_courses(courses: list, out_dir: Path):
    rows = []
    topic_index = {}

    for c in courses:
        lessons = [l for m in c.get("modules", []) for l in m.get("lessons", [])]
        word_counts = [len((l.get("lesson_notes") or l.get("content") or "").split()) for l in lessons]
        total_words = sum(word_counts)
        avg_words = round(total_words / len(lessons), 1) if lessons else 0.0
        test_q = sum(len(m.get("test", {}).get("questions", [])) for m in c.get("modules", []))
        exam_q = len(c.get("final_exam", {}).get("questions", []))

        for m in c.get("modules", []):
            for t in m.get("topics", []):
                topic_index.setdefault(t.lower(), set()).add(c["course_title"])

        depth_score = min(100.0, (avg_words / TARGET_WORDS) * 100.0)
        lesson_score = min(100.0, (len(lessons) / (MIN_PER_MODULE * 3)) * 100.0)
        mcq_score = min(100.0, ((test_q + exam_q) / ((TEST_Q_COUNT * 3) + EXAM_Q_COUNT)) * 100.0)
        compliance = round(0.45 * depth_score + 0.30 * lesson_score + 0.25 * mcq_score, 1)

        rows.append({
            "course_title": c["course_title"],
            "class": c["class"],
            "subject_code": c["subject_code"],
            "subject": c["subject"],
            "lessons": len(lessons),
            "total_words": total_words,
            "avg_words_per_lesson": avg_words,
            "module_test_questions": test_q,
            "final_exam_questions": exam_q,
            "nerdc_compliance_score": compliance,
        })

    rows.sort(key=lambda r: (-r["nerdc_compliance_score"], -r["avg_words_per_lesson"], r["course_title"]))
    shared_topics = {
        k: sorted(v) for k, v in sorted(topic_index.items()) if len(v) > 1
    }

    report_json = {
        "summary": {
            "total_courses": len(rows),
            "total_lessons": sum(r["lessons"] for r in rows),
            "total_words": sum(r["total_words"] for r in rows),
            "overall_avg_words_per_lesson": round(
                sum(r["total_words"] for r in rows) / max(1, sum(r["lessons"] for r in rows)), 1
            ),
            "total_mcq_questions": sum(r["module_test_questions"] + r["final_exam_questions"] for r in rows),
            "shared_cross_course_topics_count": len(shared_topics),
        },
        "courses": rows,
        "shared_cross_course_topics": shared_topics,
    }

    safe_write_json(out_dir / "course_comparison_report.json", report_json)

    md_lines = [
        "# NERDC 2025/2026 Cross-Course Comparison Report",
        "",
        f"- **Total Courses Compared:** {report_json['summary']['total_courses']}",
        f"- **Total Lessons:** {report_json['summary']['total_lessons']}",
        f"- **Overall Average Depth:** {report_json['summary']['overall_avg_words_per_lesson']} words/lesson",
        f"- **Total Unique MCQs:** {report_json['summary']['total_mcq_questions']}",
        "",
        "| Rank | Course | Class | Code | Lessons | Avg Words | Test Qs | Exam Qs | NERDC Score |",
        "| :--- | :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: |",
    ]
    for idx, r in enumerate(rows, 1):
        md_lines.append(
            f"| {idx} | {r['course_title']} | {r['class']} | {r['subject_code']} | "
            f"{r['lessons']} | {r['avg_words_per_lesson']} | {r['module_test_questions']} | "
            f"{r['final_exam_questions']} | {r['nerdc_compliance_score']}% |"
        )
    (out_dir / "course_comparison_report.md").write_text("
".join(md_lines), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description="NERDC 2025/2026 Curriculum Turbo Builder & Comparator")
    parser.add_argument("--workers", type=int, default=16, help="Number of concurrent workers")
    parser.add_argument("--refresh", action="store_true", help="Rebuild all lessons and MCQs")
    parser.add_argument("--target-words", type=int, default=TARGET_WORDS, help="Target word count per lesson")
    parser.add_argument("--min-lessons", type=int, default=MIN_PER_MODULE, help="Minimum lessons per module")
    parser.add_argument("--out-dir", type=str, default=str(OUT_DIR), help="Output directory")
    parser.add_argument("--compare-only", action="store_true", help="Only generate comparison reports")
    args = parser.parse_args()

    t0 = time.time()
    out_dir = Path(args.out_dir)
    files = sorted(out_dir.glob("*/*.json"))
    courses = [json.loads(f.read_text(encoding="utf-8")) for f in files]

    if args.compare_only:
        compare_all_courses(courses, out_dir)
        print(f"Comparison reports updated in {time.time() - t0:.1f}s!", flush=True)
        return

    subj_map = {c["subject_code"]: c["subject"] for c in courses}
    extra_topics = {}
    for c in courses:
        code = c["subject_code"]
        extra_topics.setdefault(code, [])
        for m in c.get("modules", []):
            for t in m.get("topics", []):
                if t not in extra_topics[code]:
                    extra_topics[code].append(t)

    pools = fetch_all_subject_pools(subj_map, extra_topics, args.workers)

    class_order = {"JSS1": 0, "JSS2": 1, "JSS3": 2, "SS1": 3, "SS2": 4, "SS3": 5}
    updated = 0
    total_lessons = 0
    total_words = 0
    global_used_q = set()
    global_used_facts = set()

    for f, d in zip(files, courses):
        code = d["subject_code"]
        cls = d["class"]
        stream = d.get("stream", "General")
        raw_pool = pools.get(code, [])

        if cls.startswith("JSS"):
            pool = [a for a in raw_pool if not any(b in a["title"].lower() or b in a["content"][:500].lower() for b in JSS_BLOCKED_TERMS)]
            if len(pool) < 12:
                pool = raw_pool
        else:
            pool = raw_pool

        if not pool:
            print(f"[SKIP] {d['course_title']} ({cls}) ({code}): 0 articles available, keeping existing.", flush=True)
            continue

        offset = (class_order.get(cls, 0) * 19) % len(pool)
        rotated_pool = pool[offset:] + pool[:offset]
        used_titles = set()
        pool_idx = 0

        for m in d["modules"]:
            if args.refresh:
                m["lessons"] = []
            else:
                for l in m["lessons"]:
                    used_titles.add(l["title"])

            topics = m.get("topics") or [m["title"]]
            t_i = 0

            while len(m["lessons"]) < args.min_lessons:
                primary = None
                for _ in range(len(rotated_pool)):
                    cand = rotated_pool[pool_idx % len(rotated_pool)]
                    pool_idx += 1
                    if cand["title"] not in used_titles:
                        primary = cand
                        break
                if primary is None:
                    primary = rotated_pool[pool_idx % len(rotated_pool)]
                    pool_idx += 1

                title = primary["title"]
                if title in used_titles:
                    title = f"{title} — {topics[t_i % len(topics)]}"
                used_titles.add(title)

                combined_parts = [primary["content"]]
                w_sum = len(primary["content"].split())

                # Pair up to 2 related cached articles to hit ~1,600 words cleanly
                aux_tries = 0
                while w_sum < args.target_words and aux_tries < 3 and len(rotated_pool) > 1:
                    aux = rotated_pool[(pool_idx + aux_tries) % len(rotated_pool)]
                    aux_tries += 1
                    if aux["title"] != primary["title"]:
                        combined_parts.append(f"#### Extended Curriculum Context: {aux['title']}
{aux['content']}")
                        w_sum += len(aux["content"].split())

                merged_text = trim_to_word_target("

".join(combined_parts), args.target_words)
                topic = topics[t_i % len(topics)]
                t_i += 1

                notes = format_nerdc_2026_lesson(
                    d["course_title"], cls, stream, m["term"], topic, title, merged_text
                )
                m["lessons"].append({
                    "course_title": d["course_title"],
                    "module_title": m["title"],
                    "topic": topic,
                    "title": title,
                    "word_count": len(notes.split()),
                    "lesson_notes": notes,
                    "content": merged_text,
                    "source_url": primary["source_url"],
                    "licence": primary["licence"],
                })

            m["test"]["questions"] = build_mcqs(
                m["lessons"], topics, d["subject"], code, cls, TEST_Q_COUNT, global_used_q, global_used_facts, m["number"]
            )
            total_lessons += len(m["lessons"])
            total_words += sum(len(l["lesson_notes"].split()) for l in m["lessons"])

        all_lessons = [l for m in d["modules"] for l in m["lessons"]]
        all_topics = [t for m in d["modules"] for t in m.get("topics", [])]
        d["final_exam"]["questions"] = build_mcqs(
            all_lessons, all_topics, d["subject"], code, cls, EXAM_Q_COUNT, global_used_q, global_used_facts, 99
        )

        safe_write_json(f, d)
        updated += 1

    compare_all_courses(courses, out_dir)
    avg_depth = round(total_words / max(1, total_lessons), 1)
    print(
        f"DONE in {time.time() - t0:.1f}s! Updated {updated}/{len(files)} courses | "
        f"Total lessons: {total_lessons} | Avg depth: {avg_depth} words/lesson | "
        f"Unique questions generated: {len(global_used_q)}",
        flush=True,
    )
    print(f"Comparison reports saved to:
 - {out_dir / 'course_comparison_report.md'}
 - {out_dir / 'course_comparison_report.json'}", flush=True)


if __name__ == "__main__":
    main()
