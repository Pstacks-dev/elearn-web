#!/usr/bin/env python3
"""Generate natural classroom-style multiple-choice questions for NERDC courses.

Works directly on any `courses/` directory (no `curriculum.json` required).
Replaces old "Complete the statement" templates with natural classroom questions:
  - "What is ...?"
  - "Which of the following is an example of ...?"
  - "Which term is best described by ...?"
  - "What happens when ...?"

Usage:
    python build_tests-v6.py --refresh
    python build_tests-v6.py --dir path/to/courses --refresh
"""
import argparse
import json
import random
import re
import sys
from pathlib import Path

TEST_QUESTIONS = 25
EXAM_QUESTIONS = 50

JUNK_PHRASES = (
    "preface", "introduction", "table of contents", "this book", "this chapter",
    "in this section", "a-level", "gcse", "wikibooks", "wikiversity",
    "openstax", "creative commons", "cc by-sa", "figure ", "table ",
    "click here", "see also", "edit source", "http", "isbn",
)

STOPWORDS = {
    "the", "and", "that", "which", "with", "from", "into", "their", "there",
    "these", "those", "this", "what", "when", "where", "while", "whose",
    "about", "after", "before", "being", "between", "both", "during", "each",
    "either", "for", "have", "having", "into", "many", "more", "most", "much",
    "other", "over", "same", "some", "such", "than", "them", "then", "they",
    "through", "under", "very", "were", "will", "would", "could", "should",
    "also", "because", "called", "known", "used", "using", "make", "made",
}


def find_courses_dir(custom_dir=None):
    if custom_dir:
        p = Path(custom_dir)
        if p.exists() and p.is_dir():
            return p
        sys.exit(f"Directory not found: {custom_dir}")

    candidates = [
        Path("courses"),
        Path("output/courses"),
        Path("data/courses"),
        Path("src/data/courses"),
        Path("public/courses"),
        Path("src/courses"),
    ]
    for c in candidates:
        if c.exists() and c.is_dir() and any(c.rglob("*.json")):
            return c

    # Fallback recursive search up to 3 levels deep
    for root, dirs, _ in os.walk("."):
        depth = root.count(os.sep)
        if depth > 3 or "node_modules" in root or ".git" in root or ".next" in root:
            continue
        if "courses" in dirs:
            cand = Path(root) / "courses"
            if any(cand.rglob("*.json")):
                return cand

    sys.exit("Could not locate your 'courses/' folder. Pass it explicitly with: python build_tests-v6.py --dir <path>")


def clean_sentence(s):
    s = re.sub(r"\[[^\]]+\]", "", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def is_clean_fact(s):
    if len(s) < 45 or len(s) > 260:
        return False
    low = s.lower()
    if any(j in low for j in JUNK_PHRASES):
        return False
    if s.endswith("?") or s.endswith(":"):
        return False
    if re.match(r"^(however|therefore|thus|moreover|furthermore|in addition|for example|for instance|on the other hand|meanwhile),?\b", low):
        return False
    return True


def extract_concepts_and_facts(text):
    """Extract (term, definition_or_fact) pairs and clean factual sentences."""
    pairs = []
    sentences = re.split(r"(?<=[.!?])\s+", text)
    for raw in sentences:
        s = clean_sentence(raw)
        if not is_clean_fact(s):
            continue

        # Pattern 1: "X is/are a/an/the Y"
        m = re.match(r"^([A-Z][A-Za-z0-9\s\-]{2,35}?)\s+(?:is|are)\s+(?:a|an|the)\s+(.{20,180})\.$", s)
        if m:
            term = m.group(1).strip()
            desc = m.group(2).strip()
            if term.lower() not in STOPWORDS and len(term.split()) <= 4:
                pairs.append((term, desc, s))
                continue

        # Pattern 2: "X refers to / means / involves Y"
        m2 = re.match(r"^([A-Z][A-Za-z0-9\s\-]{2,35}?)\s+(?:refers to|means|involves|consists of|represents)\s+(.{20,180})\.$", s)
        if m2:
            term = m2.group(1).strip()
            desc = m2.group(2).strip()
            if term.lower() not in STOPWORDS and len(term.split()) <= 4:
                pairs.append((term, desc, s))
                continue

    return pairs


def extract_existing_questions(lesson):
    """Keep genuine existing questions that are NOT 'Complete the statement' fillers."""
    out = []
    for q in lesson.get("questions") or []:
        if isinstance(q, dict):
            q_text = q.get("question", "").strip()
            ans = q.get("answer", "").strip()
            opts = q.get("options", [])
        else:
            q_text = str(q).strip()
            ans = ""
            opts = []
        if not q_text or "complete the statement" in q_text.lower() or "fill in the missing" in q_text.lower():
            continue
        if len(q_text) >= 15 and ans:
            out.append({
                "question": q_text,
                "answer": ans,
                "options": opts,
                "source_url": lesson.get("source_url", ""),
            })
    return out


def build_mcq_pool(course, module):
    """Build natural classroom-style MCQs from all lessons in the module (and course fallback)."""
    mod_pairs = []
    for lesson in module.get("lessons", []):
        notes = lesson.get("lesson_notes") or lesson.get("content", "")
        for term, desc, full_s in extract_concepts_and_facts(notes):
            mod_pairs.append((term, desc, full_s, lesson.get("source_url", "")))

    # Course-wide term bank for realistic distractors
    all_terms = list(dict.fromkeys(
        t for m in course.get("modules", [])
        for l in m.get("lessons", [])
        for t, _, _ in extract_concepts_and_facts(l.get("lesson_notes") or l.get("content", ""))
    ))
    all_descs = list(dict.fromkeys(
        d for m in course.get("modules", [])
        for l in m.get("lessons", [])
        for _, d, _ in extract_concepts_and_facts(l.get("lesson_notes") or l.get("content", ""))
    ))

    # Fallback terms from topics/lesson titles if a module is sparse
    if len(all_terms) < 8:
        for m in course.get("modules", []):
            for t in m.get("topics", []):
                if t not in all_terms:
                    all_terms.append(t)
            for l in m.get("lessons", []):
                lt = l.get("title", "").strip()
                if lt and lt not in all_terms and len(lt) < 45:
                    all_terms.append(lt)

    rng = random.Random(f"{course.get('code', '')}-{module.get('number', 1)}")
    questions = []
    seen_q = set()

    # First include any genuine existing Q&A from lessons
    for lesson in module.get("lessons", []):
        for item in extract_existing_questions(lesson):
            if item["question"] not in seen_q:
                seen_q.add(item["question"])
                questions.append(item)

    templates = [
        ("def_to_term", lambda term, desc: f"Which term is best described as {desc}?"),
        ("term_to_def", lambda term, desc: f"Which of the following best describes {term}?"),
        ("what_is", lambda term, desc: f"What is {term}?"),
    ]

    for idx, (term, desc, full_s, src) in enumerate(mod_pairs):
        mode, fmt = templates[idx % len(templates)]
        q_text = fmt(term, desc)
        if q_text in seen_q:
            continue

        if mode == "def_to_term":
            distractors = [t for t in all_terms if t.lower() != term.lower()]
            if len(distractors) < 3:
                continue
            wrong = rng.sample(distractors, 3)
            options = wrong + [term]
            rng.shuffle(options)
            correct = term
        else:
            distractors = [d for d in all_descs if d.lower() != desc.lower() and abs(len(d) - len(desc)) < 90]
            if len(distractors) < 3:
                distractors = [d for d in all_descs if d.lower() != desc.lower()]
            if len(distractors) < 3:
                continue
            wrong = rng.sample(distractors, 3)
            options = wrong + [desc]
            rng.shuffle(options)
            correct = desc

        seen_q.add(q_text)
        questions.append({
            "question": q_text,
            "options": options,
            "answer": correct,
            "source_url": src,
        })

    return questions


def process_course(path, refresh=False):
    with open(path, encoding="utf-8-sig") as f:
        course = json.load(f)

    modules = course.get("modules", [])
    if not modules:
        return False

    used_global = set()
    module_pools = []

    for mod in modules:
        if not refresh and mod.get("test", {}).get("questions"):
            existing = mod["test"]["questions"]
            if not any("complete the statement" in q.get("question", "").lower() for q in existing):
                for q in existing:
                    used_global.add(q.get("question", ""))
                module_pools.append(existing)
                continue

        pool = build_mcq_pool(course, mod)
        selected = []
        for item in pool:
            q_str = item["question"]
            if q_str not in used_global:
                used_global.add(q_str)
                selected.append(item)
            if len(selected) >= TEST_QUESTIONS:
                break

        mod.setdefault("test", {})["questions"] = selected
        module_pools.append((mod, pool, selected))

    # Build strictly unique Final Exam across all 3 modules
    exam_qs = []
    if refresh or not course.get("final_exam", {}).get("questions") or any(
        "complete the statement" in q.get("question", "").lower()
        for q in course.get("final_exam", {}).get("questions", [])
    ):
        # First pull unused questions from each module's remaining pool
        remaining_by_mod = []
        for entry in module_pools:
            if isinstance(entry, tuple):
                _, pool, _ = entry
                rem = [q for q in pool if q["question"] not in used_global]
                remaining_by_mod.append(rem)

        if remaining_by_mod:
            max_r = max((len(r) for r in remaining_by_mod), default=0)
            for i in range(max_r):
                for rem in remaining_by_mod:
                    if i < len(rem) and len(exam_qs) < EXAM_QUESTIONS:
                        cand = rem[i]
                        if cand["question"] not in used_global:
                            used_global.add(cand["question"])
                            exam_qs.append(cand)

        course.setdefault("final_exam", {})["questions"] = exam_qs

    with open(path, "w", encoding="utf-8") as f:
        json.dump(course, f, indent=2, ensure_ascii=False)
    return True


def main():
    parser = argparse.ArgumentParser(description="Generate natural classroom-style MCQs for courses.")
    parser.add_argument("--dir", help="Path to courses folder (auto-detected if omitted)")
    parser.add_argument("--refresh", action="store_true", help="Overwrite existing tests and final exams")
    args = parser.parse_args()

    courses_dir = find_courses_dir(args.dir)
    json_files = sorted(courses_dir.rglob("*.json"))
    if not json_files:
        sys.exit(f"No course JSON files found in {courses_dir}")

    updated = 0
    for jf in json_files:
        if process_course(jf, refresh=args.refresh):
            updated += 1

    print(f"Scanned {courses_dir} -> Updated {updated} course files with natural classroom-style MCQs (zero duplicates).")


if __name__ == "__main__":
    main()
