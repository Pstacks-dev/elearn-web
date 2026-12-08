"use client";

import Link from "next/link";
import {
  Atom, ArrowRight, BookOpen, Calculator, Compass, GraduationCap,
  HeartPulse, Landmark, Search, SlidersHorizontal, type LucideIcon,
} from "lucide-react";
import { useEffect, useState } from "react";
import type { CourseSummary } from "@/lib/course-types";
import { getCourseImage, getCourseImageAlt } from "@/lib/course-images";
import styles from "./course-catalog.module.css";

type CatalogState = "loading" | "ready" | "error";
type SortMode = "title" | "subject" | "lessons";
type EnrolledProgress = { completedLessons: number; percent: number };
type ProfileCoursesResponse = { courses?: CourseSummary[] };

const SECONDARY_LEVELS = ["JSS1", "JSS2", "JSS3", "SS1", "SS2", "SS3"] as const;
const SECONDARY_SUBJECTS = [
  "Mathematics", "English Language", "Biology", "Chemistry", "Physics",
  "Agricultural Science", "Computer Studies", "Basic Science", "Basic Technology",
  "Social Studies", "Civic Education", "Geography", "Government", "Economics",
  "Literature in English", "Further Mathematics", "Health and Physical Education",
  "Data Processing", "History", "Christian Religious Studies", "Islamic Studies",
  "Animal Husbandry", "Commerce", "Financial Accounting", "Business Studies",
] as const;

const subjectIcons: Record<string, LucideIcon> = {
  "Mathematics": Calculator, "English Language": BookOpen, "Biology": Atom,
  "Chemistry": Atom, "Physics": Atom, "Basic Science": Atom,
  "Agricultural Science": GraduationCap, "Computer Studies": GraduationCap,
  "Basic Technology": Compass, "Social Studies": GraduationCap,
  "Civic Education": GraduationCap, "Geography": Compass, "Government": Landmark,
  "Economics": GraduationCap, "Literature in English": BookOpen,
  "Further Mathematics": Calculator, "Health and Physical Education": HeartPulse,
  "Data Processing": GraduationCap, "History": Landmark,
  "Christian Religious Studies": BookOpen, "Islamic Studies": BookOpen,
  "Animal Husbandry": GraduationCap, "Commerce": GraduationCap,
  "Financial Accounting": Calculator, "Business Studies": GraduationCap,
};

const subjectTones: Record<string, string> = {
  "Mathematics": "blue", "English Language": "rose", "Biology": "mint",
  "Chemistry": "mint", "Physics": "blue", "Basic Science": "mint",
  "Agricultural Science": "leaf", "Computer Studies": "navy",
  "Basic Technology": "slate", "Social Studies": "gold",
  "Civic Education": "gold", "Geography": "leaf", "Government": "gold",
  "Economics": "orange", "Literature in English": "rose",
  "Further Mathematics": "blue", "Health and Physical Education": "aqua",
  "Data Processing": "navy", "History": "gold",
  "Christian Religious Studies": "rose", "Islamic Studies": "teal",
  "Animal Husbandry": "leaf", "Commerce": "orange",
  "Financial Accounting": "orange", "Business Studies": "orange",
};

function normalizeLevel(value: string) {
  const normalized = value.toUpperCase().replace(/[^A-Z0-9]/g, "");
  const junior = normalized.match(/^(?:JSS|JUNIORSECONDARY(?:SCHOOL)?)([1-3])$/);
  const senior = normalized.match(/^(?:SS|SENIORSECONDARY(?:SCHOOL)?)([1-3])$/);
  return junior ? `JSS${junior[1]}` : senior ? `SS${senior[1]}` : "";
}

function secondarySubject(title: string, subject: string) {
  const name = title.toLowerCase();
  if (/further mathematics/.test(name)) return "Further Mathematics";
  if (/mathematics/.test(name)) return "Mathematics";
  if (/literature in english/.test(name)) return "Literature in English";
  if (/english/.test(name)) return "English Language";
  if (/agricultural science/.test(name)) return "Agricultural Science";
  if (/computer studies|computer science/.test(name)) return "Computer Studies";
  if (/data processing/.test(name)) return "Data Processing";
  if (/history/.test(name)) return "History";
  if (/christian religious studies|\bcrs\b/.test(name)) return "Christian Religious Studies";
  if (/islamic studies|\birs\b/.test(name)) return "Islamic Studies";
  if (/animal husbandry/.test(name)) return "Animal Husbandry";
  if (/business studies/.test(name)) return "Business Studies";
  if (/commerce/.test(name)) return "Commerce";
  if (/financial accounting/.test(name)) return "Financial Accounting";
  if (/basic technology/.test(name)) return "Basic Technology";
  if (/basic science/.test(name)) return "Basic Science";
  if (/biology/.test(name)) return "Biology";
  if (/chemistry/.test(name)) return "Chemistry";
  if (/physics/.test(name)) return "Physics";
  if (/social studies/.test(name)) return "Social Studies";
  if (/civic education/.test(name)) return "Civic Education";
  if (/government/.test(name)) return "Government";
  if (/geography/.test(name)) return "Geography";
  if (/economics/.test(name)) return "Economics";
  if (/physical and health education|health and physical education|physical education/.test(name)) return "Health and Physical Education";
  const sourceSubject = String(subject ?? "").toLowerCase();
  return SECONDARY_SUBJECTS.find((item) => item.toLowerCase() === sourceSubject) ?? "";
}

function isSecondaryCourse(course: CourseSummary) {
  return Boolean(normalizeLevel(course.level));
}

function getCourseBanner(course: CourseSummary) {
  return getCourseImage(course.title, course.subject);
}

export default function CourseCatalog() {
  const [courses, setCourses] = useState<CourseSummary[]>([]);
  const [enrolledProgress, setEnrolledProgress] = useState<Record<number, EnrolledProgress>>({});
  const [state, setState] = useState<CatalogState>("loading");
  const [search, setSearch] = useState("");
  const [activeSubject, setActiveSubject] = useState("All subjects");
  const [level, setLevel] = useState("All levels");
  const [sort, setSort] = useState<SortMode>("title");
  const [requestKey, setRequestKey] = useState(0);

  useEffect(() => {
    const selectedSubject = new URLSearchParams(window.location.search).get("subject");
    if (selectedSubject && SECONDARY_SUBJECTS.some((subject) => subject === selectedSubject)) {
      setActiveSubject(selectedSubject);
    }
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    setState("loading");

    fetch("/api/courses", { cache: "no-store", signal: controller.signal })
      .then(async (response) => {
        if (!response.ok) throw new Error("Catalog request failed");
        return (await response.json()) as CourseSummary[];
      })
      .then((data) => {
        setCourses(data
          .filter(isSecondaryCourse)
          .map((course) => ({
            ...course,
            level: normalizeLevel(course.level),
            subject: secondarySubject(course.title, course.subject),
          }))
          .filter((course) => Boolean(course.subject)));
        setState("ready");
      })
      .catch((error: unknown) => {
        if (error instanceof Error && error.name === "AbortError") return;
        setState("error");
      });

    return () => controller.abort();
  }, [requestKey]);

  useEffect(() => {
    if (!courses.length) {
      setEnrolledProgress({});
      return;
    }
    const controller = new AbortController();
    fetch("/api/profile", { cache: "no-store", signal: controller.signal })
      .then(async (response) => response.ok
        ? await response.json() as ProfileCoursesResponse
        : null)
      .then((profile) => {
        if (!profile) return;
        const next: Record<number, EnrolledProgress> = {};
        for (const enrolled of profile.courses ?? []) {
          try {
            const saved = localStorage.getItem(`fieldnote-progress-${enrolled.id}`);
            const parsed = saved ? JSON.parse(saved) as { completedLessons?: unknown } : {};
            const completedLessons = Array.isArray(parsed.completedLessons) ? parsed.completedLessons.length : 0;
            const totalLessons = Math.max(0, enrolled.lessonCount || 0);
            next[enrolled.id] = {
              completedLessons: Math.min(completedLessons, totalLessons),
              percent: totalLessons ? Math.min(100, Math.round((completedLessons / totalLessons) * 100)) : 0,
            };
          } catch {
            next[enrolled.id] = { completedLessons: 0, percent: 0 };
          }
        }
        setEnrolledProgress(next);
      })
      .catch((error: unknown) => {
        if (error instanceof Error && error.name === "AbortError") return;
      });
    return () => controller.abort();
  }, [courses]);

  const subjects = ["All subjects", ...SECONDARY_SUBJECTS.filter((subject) => courses.some((course) => course.subject === subject))];
  const levels = ["All levels", ...SECONDARY_LEVELS];
  const normalizedSearch = search.trim().toLocaleLowerCase();
  const filteredCourses = courses
    .filter((course) => activeSubject === "All subjects" || course.subject === activeSubject)
    .filter((course) => level === "All levels" || course.level === level)
    .filter((course) => {
      if (!normalizedSearch) return true;
      return `${course.title} ${course.subject} ${course.level} ${course.description}`
        .toLocaleLowerCase()
        .includes(normalizedSearch);
    })
    .sort((a, b) => {
      if (sort === "lessons") return b.lessonCount - a.lessonCount || a.title.localeCompare(b.title);
      if (sort === "subject") return a.subject.localeCompare(b.subject) || a.title.localeCompare(b.title);
      return a.title.localeCompare(b.title);
    });

  const lessonTotal = courses.reduce((total, course) => total + course.lessonCount, 0);
  const quizTotal = courses.reduce((total, course) => total + course.quizCount, 0);
  const examTotal = courses.filter((course) => course.examPassingScore !== null).length;
  return (
    <main className={styles.page}>
      <header className={styles.header}>
        <Link href="/" className={styles.brand} aria-label="School Note home">
          <span className={styles.brandMark} aria-hidden="true"><i /><i /><i /><i /></span>
          <span>School Note</span>
        </Link>
        <nav className={styles.headerNav} aria-label="Primary navigation">
          <span className={styles.currentNav}><BookOpen size={16} strokeWidth={2} /> Course library</span>
          <Link href="/assistant">Study assistant</Link>
          <Link href="/profile">My profile</Link>
          <Link href="/feedback">Feedback</Link>
          <Link href="/courses">All courses <ArrowRight size={14} strokeWidth={2} /></Link>
        </nav>
        <Link href="/admin/login" className={styles.headerNote}>Teaching hub</Link>
      </header>

      <section className={styles.intro} aria-labelledby="catalog-title">
        <div>
          <p className={styles.kicker}>SECONDARY SCHOOL COURSES</p>
          <h1 id="catalog-title">Course library</h1>
          <p className={styles.introText}>Explore every published course for JSS1–JSS3 and SS1–SS3. Filter by school subject and class level.</p>
        </div>
        <div className={styles.stats} aria-label="Catalog totals">
          <div><strong>{state === "ready" ? courses.length : "—"}</strong><span>courses</span></div>
          <div><strong>{state === "ready" ? lessonTotal.toLocaleString() : "—"}</strong><span>lessons</span></div>
          <div><strong>{state === "ready" ? quizTotal.toLocaleString() : "—"}</strong><span>quizzes</span></div>
          <div><strong>{state === "ready" ? examTotal : "—"}</strong><span>exams</span></div>
        </div>
      </section>

      <section className={styles.controls} aria-label="Find and filter courses">
        <label className={styles.searchBox}>
          <Search size={18} strokeWidth={1.8} aria-hidden="true" />
          <span className={styles.visuallyHidden}>Search courses</span>
          <input
            type="search"
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            placeholder="Search by course, subject, or topic"
          />
          {search ? <button type="button" onClick={() => setSearch("")} aria-label="Clear search">×</button> : null}
        </label>
        <label className={styles.selectBox}>
          <SlidersHorizontal size={16} strokeWidth={1.8} aria-hidden="true" />
          <span className={styles.visuallyHidden}>Sort courses</span>
          <select value={sort} onChange={(event) => setSort(event.target.value as SortMode)}>
            <option value="title">Sort: A to Z</option>
            <option value="subject">Sort: subject</option>
            <option value="lessons">Sort: most lessons</option>
          </select>
        </label>
      </section>

      {state === "ready" && courses.length > 0 ? (
        <div className={styles.filterBar} aria-label="Course filters">
          <div className={styles.subjectFilters} role="group" aria-label="Filter by subject">
            {subjects.map((subject) => (
              <button
                key={subject}
                type="button"
                className={activeSubject === subject ? styles.selectedFilter : styles.filterButton}
                aria-pressed={activeSubject === subject}
                onClick={() => setActiveSubject(subject)}
              >
                {subject}
              </button>
            ))}
          </div>
          <label className={styles.levelSelect}>
            <span>Level</span>
            <select value={level} onChange={(event) => setLevel(event.target.value)}>
              {levels.map((item) => <option key={item}>{item}</option>)}
            </select>
          </label>
        </div>
      ) : null}

      <div className={styles.resultsLine} aria-live="polite">
        <h2>{state === "ready" ? "Available courses" : "Course library"}</h2>
        {state === "ready" && courses.length > 0 ? <span>{filteredCourses.length} courses</span> : null}
      </div>

      {state === "loading" ? (
        <section className={styles.loadingState} role="status" aria-label="Loading courses" aria-busy="true">
          <div className={styles.skeletonGrid} aria-hidden="true">
            {[0, 1, 2, 3, 4, 5].map((item) => (
              <article className={styles.skeletonCard} key={item}>
                <span className={`${styles.skeletonArtwork} shimmer-skeleton`} />
                <div className={styles.skeletonDetails}>
                  <span className={`${styles.skeletonTag} shimmer-skeleton`} />
                  <span className={`${styles.skeletonTitle} shimmer-skeleton`} />
                  <span className={`${styles.skeletonLine} shimmer-skeleton`} />
                  <span className={`${styles.skeletonLine} shimmer-skeleton`} />
                </div>
              </article>
            ))}
          </div>
        </section>
      ) : null}

      {state === "error" ? (
        <section className={styles.statePanel} role="alert">
          <div className={`${styles.stateIcon} ${styles.errorIcon}`}><BookOpen size={21} strokeWidth={1.8} /></div>
          <h3>Course library unavailable</h3>
          <p>We couldn’t reach the course database. Check the connection and try again.</p>
          <button type="button" className={styles.primaryButton} onClick={() => setRequestKey((key) => key + 1)}>
            Try again <ArrowRight size={15} strokeWidth={2} />
          </button>
        </section>
      ) : null}

      {state === "ready" && courses.length === 0 ? (
        <section className={styles.statePanel}>
          <div className={styles.stateIcon}><GraduationCap size={22} strokeWidth={1.8} /></div>
          <h3>No published courses</h3>
          <p>Published courses will appear here.</p>
          <Link href="/courses" className={styles.secondaryButton}>Open course library <ArrowRight size={15} strokeWidth={2} /></Link>
        </section>
      ) : null}

      {state === "ready" && courses.length > 0 && filteredCourses.length === 0 ? (
        <section className={styles.statePanel}>
          <div className={styles.stateIcon}><Search size={21} strokeWidth={1.8} /></div>
          <h3>No courses match those filters</h3>
          <p>Adjust the search or clear the selected subject and level.</p>
          <button type="button" className={styles.secondaryButton} onClick={() => { setSearch(""); setActiveSubject("All subjects"); setLevel("All levels"); }}>
            Clear filters
          </button>
        </section>
      ) : null}

      {state === "ready" && filteredCourses.length > 0 ? (
        <section className={styles.courseGrid} aria-label="Course results">
          {filteredCourses.map((course, index) => {
            const CourseIcon = subjectIcons[course.subject] ?? GraduationCap;
            const tone = subjectTones[course.subject] ?? "mint";
            return (
              <article className={styles.courseCard} key={course.id}>
                <div className={styles.courseArtwork}>
                  <img
                    src={getCourseBanner(course)}
                    alt={getCourseImageAlt(course.title, course.subject)}
                    loading={index > 5 ? "lazy" : "eager"}
                  />
                  <span>{course.subject}</span>
                </div>
                <div className={styles.cardTop}>
                  <span className={`${styles.subjectIcon} ${styles[tone]}`}><CourseIcon size={20} strokeWidth={1.8} /></span>
                  <div className={styles.courseMeta}>
                    <span>{course.subject}</span>
                    <span className={styles.levelBadge}>{course.level}</span>
                  </div>
                </div>
                <h3>{course.title}</h3>
                <p className={styles.description}>{course.description?.trim() || `Build your understanding of ${course.title} with structured lessons and practice for ${course.level}.`}</p>
                <div className={styles.courseCounts}>
                  <span><BookOpen size={14} strokeWidth={1.8} /> {course.lessonCount} lessons</span>
                  <span><GraduationCap size={14} strokeWidth={1.8} /> {course.quizCount} quizzes</span>
                  {course.examPassingScore !== null ? <span>{course.examQuestionCount} exam questions</span> : <span>No final exam</span>}
                </div>
                {enrolledProgress[course.id] && (
                  <div className={styles.progressInfo}>
                    <span>Enrolled · {enrolledProgress[course.id].completedLessons}/{course.lessonCount} lessons · {enrolledProgress[course.id].percent}%</span>
                    <div className={styles.progressTrack} role="progressbar" aria-valuenow={enrolledProgress[course.id].percent} aria-valuemin={0} aria-valuemax={100} aria-label={`${course.title} progress`}>
                      <span style={{ width: `${enrolledProgress[course.id].percent}%` }} />
                    </div>
                  </div>
                )}
                <Link href={`/courses/${course.id}`} className={styles.cardLink}>
                  Open course <ArrowRight size={16} strokeWidth={2} />
                </Link>
              </article>
            );
          })}
        </section>
      ) : null}

      <footer className={styles.footer}>
        <span>School Note course library</span>
        {state === "ready" ? <span>{courses.length} courses · {lessonTotal.toLocaleString()} lessons</span> : null}
      </footer>
    </main>
  );
}
