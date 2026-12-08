#!/usr/bin/env python3
"""Build natural classroom-style 4-option MCQs (25 per module test, 50 per final exam).

Generates questions like:
- "What is a/an <Concept>?"
- "Which of the following is an example of <Concept>?"
- "Which statement best describes <Concept>?"
Plus real scraped multiple-choice questions from Wikiversity and Wikibooks.
"""
import argparse
import http.client
import json
import os
import re
import socket
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from pathlib import Path

TEST_QUESTIONS = 25
EXAM_QUESTIONS = 50
USER_AGENT = "CourseBuilder/3.0 (https://github.com/pstacks/course-scraper; peterakinwale326@gmail.com) Python-urllib/3"
OUT = Path("output")
COURSES_DIR = OUT / "courses"
CURRICULUM = Path("curriculum.json")

OFFICIAL_NERDC_2026_CODES = {
    "ENG", "MTH", "ISC", "DGT", "PHE", "HIS", "SCS", "CHS", "CCA", "BUS",
    "CRS", "ISL", "HAU", "IGB", "YOR", "FRE", "ARB",
    "SPV", "FDG", "LVS", "BTY", "CHG", "HRT",
    "BIO", "CHM", "PHY", "AGR", "FMT", "PED", "HED", "FDN", "GEO", "TDR",
    "LIT", "GOV", "VAR", "MUS", "HMG", "CAT",
    "ACC", "COM", "MKT", "ECO",
}

META_BLACKLIST = (
    "this is a book", "this module", "a-level", "as-level", "gcse",
    "ocr", "mei", "syllabus", "endorsed by", "awarded an", "linear exam",
    "taken as part of", "calculator in the", "wikipedia", "wikibooks",
    "wikiversity", "http", "isbn", "retrieved", "edit source", "click here",
    "preface", "table of contents", "appendix", "chapter", "figure ",
)

SKIP_CONCEPT_TITLES = (
    "preface", "introduction", "contents", "appendix", "index", "glossary",
    "syllabus", "ocr", "overview", "revision", "problems", "exercises", "summary",
)

STOPWORDS = {
    "the", "and", "of", "to", "in", "a", "an", "for", "on", "with",
    "is", "are", "was", "were", "by", "as", "at", "from", "or", "that",
    "this", "it", "be", "which", "what", "how", "why", "into", "their",
}


def load(path, default=None):
    if not path.exists():
        return default
    with open(path, encoding="utf-8-sig") as f:
        return json.load(f)


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    os.replace(tmp, path)


def keywords(text):
    return {w for w in re.findall(r"[a-z]{3,}", text.lower()) if w not in STOPWORDS}


def is_offline_error(err):
    msg = str(err).lower()
    if isinstance(err, urllib.error.URLError) and isinstance(err.reason, socket.gaierror):
        return True
    return any(k in msg for k in ("getaddrinfo", "name or service not known", "temporary failure"))


def http_json(req, timeout=20):
    attempt = 0
    while True:
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code == 429:
                wait = int(e.headers.get("Retry-After", 15))
                print(f"    [429 rate limit] waiting {wait}s...", flush=True)
                time.sleep(wait)
                attempt += 1
                if attempt <= 3:
                    continue
            if e.code not in (429, 500, 502, 503, 529) or attempt >= 3:
                return {}
            attempt += 1
            time.sleep(3 * attempt)
        except (OSError, http.client.HTTPException) as e:
            if is_offline_error(e):
                print("    [offline] waiting 10s for connection...", flush=True)
                time.sleep(10)
                continue
            if attempt >= 3:
                return {}
            attempt += 1
            time.sleep(2 * attempt)


def wiki(host, **params):
    params.update(format="json", formatversion="2")
    url = f"https://{host}/w/api.php?{urllib.parse.urlencode(params)}"
    time.sleep(0.25)
    return http_json(urllib.request.Request(url, headers={"User-Agent": USER_AGENT}))


def search_titles(host, query, limit=8):
    hits = wiki(host, action="query", list="search", srsearch=query, srnamespace=0, srlimit=limit)
    return [h["title"] for h in hits.get("query", {}).get("search", [])]


def fetch_raw_wikitext_batch(host, titles):
    results = []
    for i in range(0, len(titles), 10):
        chunk = titles[i:i + 10]
        if not chunk:
            continue
        data = wiki(
            host,
            action="query",
            prop="revisions|info",
            rvprop="content",
            rvslots="main",
            inprop="url",
            titles="|".join(chunk),
        )
        for p in data.get("query", {}).get("pages", []):
            revs = p.get("revisions", [])
            if not revs:
                continue
            raw = revs[0].get("slots", {}).get("main", {}).get("content", "")
            if raw:
                results.append({"title": p.get("title", ""), "raw": raw})
    return results


def clean_markup(text):
    text = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]+)\]\]", r"\1", text)
    text = re.sub(r"'{2,3}", "", text)
    text = re.sub(r"#+\s*", "", text)
    text = re.sub(r"<[^>]+>", "", text)
    return " ".join(text.split()).strip()


def parse_wikiversity_quizzes(raw_text):
    """Extract real multiple-choice questions from Wikiversity/Wikibooks raw wikitext."""
    questions = []

    for quiz_block in re.findall(r"<quiz\b[^>]*>(.*?)</quiz>", raw_text, flags=re.S | re.I):
        blocks = re.split(r"\n(?=\{)", quiz_block.strip())
        for blk in blocks:
            blk = blk.strip()
            if not blk.startswith("{"):
                continue
            lines = blk.splitlines()
            q_header = re.sub(r"^\{|\|.*$", "", lines[0]).strip()
            q_text = clean_markup(q_header)
            if len(q_text) < 12 or any(b in q_text.lower() for b in META_BLACKLIST):
                continue

            options = []
            correct_answer = ""
            for opt_line in lines[1:]:
                opt_line = opt_line.strip()
                if opt_line.startswith("+"):
                    opt_clean = clean_markup(opt_line[1:].split("||")[0])
                    if opt_clean and opt_clean not in options:
                        options.append(opt_clean)
                        correct_answer = opt_clean
                elif opt_line.startswith("-"):
                    opt_clean = clean_markup(opt_line[1:].split("||")[0])
                    if opt_clean and opt_clean not in options:
                        options.append(opt_clean)

            if len(options) >= 4 and correct_answer:
                questions.append({
                    "question": q_text,
                    "options": options[:4],
                    "answer": correct_answer,
                })

    lines = raw_text.splitlines()
    i = 0
    while i < len(lines):
        line = clean_markup(lines[i])
        m_q = re.match(r"^(?:Q?\d+[\.\)]\s*)(.+\?)$", line)
        if m_q and i + 4 < len(lines):
            q_text = m_q.group(1).strip()
            opts = []
            ans = ""
            j = i + 1
            while j < min(i + 7, len(lines)):
                nxt = clean_markup(lines[j])
                m_opt = re.match(r"^(?:\*?\s*)?[A-Da-d][\.\)]\s*(.+)$", nxt)
                if m_opt:
                    opt_val = m_opt.group(1).strip()
                    if opt_val not in opts:
                        opts.append(opt_val)
                    if lines[j].strip().startswith("*") or "\x27\x27\x27" in lines[j]:
                        ans = opt_val
                    j += 1
                elif re.match(r"^(?:Answer|Ans)[:\.\)]\s*([A-Da-d])\b", nxt, re.I):
                    letter = re.match(r"^(?:Answer|Ans)[:\.\)]\s*([A-Da-d])\b", nxt, re.I).group(1).upper()
                    idx = ord(letter) - ord("A")
                    if 0 <= idx < len(opts):
                        ans = opts[idx]
                    j += 1
                    break
                else:
                    break
            if len(opts) >= 4 and 12 <= len(q_text) <= 350 and not any(b in q_text.lower() for b in META_BLACKLIST):
                questions.append({
                    "question": q_text,
                    "options": opts[:4],
                    "answer": ans or opts[0],
                })
                i = j
                continue
        i += 1

    return questions


def clean_sentences(notes):
    lines = []
    for raw in notes.splitlines():
        s = raw.strip()
        if not s or s.startswith("#") or s.startswith("=") or s.startswith("|"):
            continue
        s = re.sub(r"^[-*•\d\.\)]+\s*", "", s)
        s = clean_markup(s)
        if len(s) >= 35:
            lines.append(s)
    return re.split(r"(?<=[.!?])\s+", " ".join(lines))


def article_for(term):
    return "an" if term[0].lower() in "aeiou" else "a"


def extract_concept_facts(lessons):
    """Extract clean definitions, examples, and key properties from lesson notes."""
    definitions = []
    examples = []
    properties = []

    for lesson in lessons:
        raw_title = lesson.get("title", "").split("/")[-1].strip()
        if not raw_title or len(raw_title) < 3 or len(raw_title) > 50:
            continue
        if any(skip in raw_title.lower() for skip in SKIP_CONCEPT_TITLES):
            continue

        notes = lesson.get("lesson_notes") or lesson.get("content", "")
        sents = clean_sentences(notes[:8000])

        for sent in sents:
            low = sent.lower()
            if any(b in low for b in META_BLACKLIST) or "?" in sent:
                continue
            if not (45 <= len(sent) <= 220):
                continue

            m_def = re.match(
                rf"^(?:A|An|The)?\s*{re.escape(raw_title)}\s+(is|are|refers to|means|consists of|represents)\s+(.+?)[.!]$",
                sent,
                flags=re.I,
            )
            if m_def:
                verb = m_def.group(1).lower()
                pred = m_def.group(2).strip()
                if 20 <= len(pred) <= 150:
                    pred_cap = pred[0].upper() + pred[1:]
                    definitions.append((raw_title, verb, pred_cap))
                    continue

            m_ex = re.search(
                r"(?:such as|for example,|for instance,|examples include)\s+([^.;:]+)",
                sent,
                flags=re.I,
            )
            if m_ex and raw_title.lower() in low:
                ex_chunk = m_ex.group(1).strip()
                parts = [p.strip() for p in re.split(r",|\band\b", ex_chunk) if 3 <= len(p.strip()) <= 45]
                if parts:
                    ex_item = parts[0][0].upper() + parts[0][1:]
                    examples.append((raw_title, ex_item))

            if raw_title.lower() in low and re.search(r"\b(helps|allows|causes|produces|contains|used to|essential|important|characterized)\b", low):
                properties.append((raw_title, sent))

    return definitions, examples, properties


def build_natural_mcqs(lessons, topic_keywords):
    """Build natural classroom-style MCQs ('What is...?', 'Which of these is an example of...?')."""
    definitions, examples, properties = extract_concept_facts(lessons)
    mcqs = []
    answer_counter = Counter()

    all_predicates = list(dict.fromkeys(pred for _, _, pred in definitions))
    all_terms = list(dict.fromkeys(
        [t for t, _, _ in definitions] + [t for t, _ in examples] + [t for t, _ in properties]
    ))

    for idx, (term, verb, correct_pred) in enumerate(definitions):
        if answer_counter[correct_pred.lower()] >= 1:
            continue
        distractors = [p for p in all_predicates if p.lower() != correct_pred.lower()]
        if len(distractors) < 3:
            continue
        shift = (idx * 2) % len(distractors)
        picked = (distractors[shift:] + distractors[:shift])[:3]
        options = [correct_pred] + picked
        rot = idx % 4
        options = options[rot:] + options[:rot]

        if verb in ("are", "consist of"):
            q_text = f"What are {term}?"
        else:
            q_text = f"What is {article_for(term)} {term}?"

        mcqs.append({
            "question": q_text,
            "options": options,
            "answer": correct_pred,
        })
        answer_counter[correct_pred.lower()] += 1

    for idx, (term, correct_ex) in enumerate(examples):
        if answer_counter[correct_ex.lower()] >= 1:
            continue
        other_exs = list(dict.fromkeys(
            ex for t, ex in examples if t.lower() != term.lower() and ex.lower() != correct_ex.lower()
        ))
        if len(other_exs) < 3:
            continue
        shift = idx % len(other_exs)
        picked = (other_exs[shift:] + other_exs[:shift])[:3]
        options = [correct_ex] + picked
        rot = (idx + 1) % 4
        options = options[rot:] + options[:rot]

        mcqs.append({
            "question": f"Which of the following is an example of {article_for(term)} {term}?",
            "options": options,
            "answer": correct_ex,
        })
        answer_counter[correct_ex.lower()] += 1

    for idx, (correct_term, fact_sent) in enumerate(properties):
        if answer_counter[correct_term.lower()] >= 2:
            continue
        other_terms = [t for t in all_terms if t.lower() != correct_term.lower()]
        if len(other_terms) < 3:
            continue
        cleaned_desc = re.sub(
            rf"\b(?:a|an|the)?\s*{re.escape(correct_term)}\b",
            "this concept",
            fact_sent,
            count=1,
            flags=re.I,
        ).strip()
        if cleaned_desc.lower() == fact_sent.lower():
            continue

        shift = (idx * 3) % len(other_terms)
        picked = (other_terms[shift:] + other_terms[:shift])[:3]
        options = [correct_term] + picked
        rot = (idx + 2) % 4
        options = options[rot:] + options[:rot]

        mcqs.append({
            "question": f'Which concept is described by the following statement: "{cleaned_desc}"',
            "options": options,
            "answer": correct_term,
        })
        answer_counter[correct_term.lower()] += 1

    if topic_keywords:
        mcqs.sort(
            key=lambda q: len(keywords(q["question"] + " " + q["answer"]) & topic_keywords),
            reverse=True,
        )
    return mcqs


def fetch_topic_online_mcqs(subject, topics, target_count=100):
    pool = []
    seen = set()
    queries = [f"{subject} {t} quiz" for t in topics[:6]] + [
        f"{subject} quiz",
        f"{subject} multiple choice",
    ]
    for host in ("en.wikiversity.org", "en.wikibooks.org"):
        for q in queries:
            if len(pool) >= target_count:
                return pool
            titles = search_titles(host, q, limit=6)
            pages = fetch_raw_wikitext_batch(host, titles)
            for p in pages:
                for item in parse_wikiversity_quizzes(p["raw"]):
                    q_key = item["question"].lower()
                    if q_key not in seen:
                        seen.add(q_key)
                        pool.append(item)
                        if len(pool) >= target_count:
                            return pool
    return pool


def main():
    parser = argparse.ArgumentParser(description="Build natural classroom-style 25/50 4-option MCQs.")
    parser.add_argument("--only", nargs="+", help="course code prefixes, e.g. BIO ENG MTH HIS-SS1")
    parser.add_argument("--refresh", action="store_true", help="rebuild existing tests and exams")
    args = parser.parse_args()

    curriculum = load(CURRICULUM, [])
    if not curriculum:
        sys.exit("curriculum.json not found.")

    chosen = [
        c for c in curriculum
        if c.get("subject_code") in OFFICIAL_NERDC_2026_CODES
        and (not args.only or any(c["code"].startswith(o.upper()) for o in args.only))
    ]

    subject_online_cache = {}

    for idx, meta in enumerate(chosen, 1):
        path = COURSES_DIR / meta["file"]
        course = load(path)
        if not course:
            continue

        if args.refresh:
            for m in course["modules"]:
                m["test"]["questions"] = []
            course["final_exam"]["questions"] = []

        print(f"[{idx}/{len(chosen)}] {course.get('course_title', meta['code'])}: building natural MCQs...", flush=True)

        scode = meta["subject_code"]
        if scode not in subject_online_cache:
            all_topics = [t for m in course["modules"] for t in m.get("topics", [])]
            subject_online_cache[scode] = fetch_topic_online_mcqs(meta["subject"], all_topics, target_count=120)

        online_pool = subject_online_cache[scode]
        all_course_lessons = [l for m in course["modules"] for l in m.get("lessons", [])]
        course_wide_mcqs = build_natural_mcqs(all_course_lessons, set())

        course_used_questions = set()

        for mod in course["modules"]:
            q_list = mod["test"]["questions"]
            for q in q_list:
                course_used_questions.add(q["question"].lower())

            mod_kw = keywords(" ".join(mod.get("topics", [])) + " " + mod.get("title", ""))
            mod_lessons = mod.get("lessons", [])

            mod_natural = build_natural_mcqs(mod_lessons, mod_kw)
            for item in mod_natural:
                if len(q_list) >= TEST_QUESTIONS:
                    break
                q_key = item["question"].lower()
                if q_key not in course_used_questions:
                    course_used_questions.add(q_key)
                    q_list.append(item)

            scored_online = sorted(
                online_pool,
                key=lambda q: len(keywords(q["question"] + " " + " ".join(q["options"])) & mod_kw),
                reverse=True,
            )
            for item in scored_online:
                if len(q_list) >= TEST_QUESTIONS:
                    break
                q_key = item["question"].lower()
                if q_key not in course_used_questions:
                    course_used_questions.add(q_key)
                    q_list.append(dict(item))

            for item in course_wide_mcqs:
                if len(q_list) >= TEST_QUESTIONS:
                    break
                q_key = item["question"].lower()
                if q_key not in course_used_questions:
                    course_used_questions.add(q_key)
                    q_list.append(dict(item))

        exam_list = course["final_exam"]["questions"]
        for q in exam_list:
            course_used_questions.add(q["question"].lower())

        for item in course_wide_mcqs + online_pool:
            if len(exam_list) >= EXAM_QUESTIONS:
                break
            q_key = item["question"].lower()
            if q_key not in course_used_questions:
                course_used_questions.add(q_key)
                exam_list.append(dict(item))

        save(path, course)
        print(
            f"  -> Module Tests: {[len(m['test']['questions']) for m in course['modules']]} | "
            f"Final Exam: {len(exam_list)}",
            flush=True,
        )

    print("Done! Natural classroom-style MCQs generated with zero duplicates.")


if __name__ == "__main__":
    main()
