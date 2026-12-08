"use client";

import Link from "next/link";
import { useMemo, useState } from "react";
import Image from "next/image";
import { ArrowRight, BookOpen, CircleHelp, FileQuestion } from "lucide-react";
import { getCourseImage, getCourseImageAlt } from "@/lib/course-images";
import type { CourseCardSummary, CourseClass } from "@/lib/course-index";
import LogoutButton from "@/components/logout-button";
import styles from "./nerdc-course-catalog.module.css";

const classTabs: { value: CourseClass | "all"; label: string }[] = [
  { value: "all", label: "All classes" },
  { value: "JSS1", label: "JSS 1" },
  { value: "JSS2", label: "JSS 2" },
  { value: "JSS3", label: "JSS 3" },
  { value: "SS1", label: "SS 1" },
  { value: "SS2", label: "SS 2" },
  { value: "SS3", label: "SS 3" },
];

export default function NerdcCourseCatalog({ courses }: { courses: CourseCardSummary[] }) {
  const [selectedClass, setSelectedClass] = useState<CourseClass | "all">("all");
  const [selectedSubject, setSelectedSubject] = useState<string>("all");
  const [search, setSearch] = useState("");
  const subjects = useMemo(
    () => [...new Set(courses.map((course) => course.subject))]
      .filter(Boolean)
      .sort((a, b) => a.localeCompare(b)),
    [courses],
  );

  const filteredCourses = useMemo(() => {
    const query = search.trim().toLocaleLowerCase();
    return courses.filter((course) => {
      if (selectedClass !== "all" && course.class !== selectedClass) return false;
      if (selectedSubject !== "all" && course.subject !== selectedSubject) return false;
      const searchableText = [
        course.subject, course.code, course.subject_code, course.class, course.group,
        ...course.topics,
      ].join(" ").toLocaleLowerCase();
      return !query || searchableText.includes(query);
    });
  }, [courses, search, selectedClass, selectedSubject]);

  return (
    <main className={styles.page}>
      <header className={styles.header}>
        <Link href="/" className={styles.brand}>School Note</Link>
        <nav aria-label="Primary navigation">
          <Link href="/">Back to home</Link>
          <Link href="/courses" aria-current="page">Course library</Link>
          <Link href="/assistant">Study assistant</Link>
          <Link href="/profile">My profile</Link>
          <Link href="/feedback">Feedback</Link>
          <LogoutButton className={styles.logoutButton} />
        </nav>
      </header>

      <section className={styles.filters} aria-label="Filter course library">
        <label className={styles.search}>
          <span className={styles.visuallyHidden}>Search subjects or course codes</span>
          <input
            type="search"
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            placeholder="Search subjects, course codes, or topics"
          />
        </label>

        <div className={styles.filterGroup}>
          <span className={styles.filterLabel}>Class level</span>
          <div className={styles.tabs} role="tablist" aria-label="Class level">
            {classTabs.map((tab) => (
              <button
                key={tab.value}
                type="button"
                role="tab"
                aria-selected={selectedClass === tab.value}
                className={selectedClass === tab.value ? styles.activeTab : styles.tab}
                onClick={() => setSelectedClass(tab.value)}
              >
                {tab.label}
              </button>
            ))}
          </div>
        </div>

        <div className={styles.filterGroup}>
          <span className={styles.filterLabel}>Subject</span>
          <div className={styles.tabs} role="tablist" aria-label="Subject">
            <button
              type="button"
              role="tab"
              aria-selected={selectedSubject === "all"}
              className={selectedSubject === "all" ? styles.activeTab : styles.tab}
              onClick={() => setSelectedSubject("all")}
            >
              All subjects
            </button>
            {subjects.map((subject) => (
              <button
                key={subject}
                type="button"
                role="tab"
                aria-selected={selectedSubject === subject}
                className={selectedSubject === subject ? styles.activeTab : styles.tab}
                onClick={() => setSelectedSubject(subject)}
              >
                {subject}
              </button>
            ))}
          </div>
        </div>
      </section>

      <section className={styles.results} aria-live="polite">
        <div className={styles.resultsHeading}>
          <h2>Available courses</h2>
          <span>{filteredCourses.length} courses</span>
        </div>

        {filteredCourses.length > 0 ? (
          <div className={styles.grid}>
            {filteredCourses.map((course) => (
              <article className={styles.card} key={course.id}>
                <div className={styles.cardArtwork}>
                  <Image
                    src={getCourseImage(course.subject, course.subject)}
                    alt={getCourseImageAlt(course.subject, course.subject)}
                    fill
                    sizes="(max-width: 700px) 100vw, (max-width: 1100px) 50vw, 33vw"
                    className={styles.cardPhoto}
                  />
                  <div className={styles.imageOverlay}>
                    <span>{course.subject_code.slice(0, 2)}</span>
                    <strong>{course.subject}</strong>
                  </div>
                </div>
                <div className={styles.cardBody}>
                  <div className={styles.badges}>
                    <span>{course.group}</span>
                    <span>{course.class}</span>
                  </div>
                  <h3>{course.subject}</h3>
                  <div className={styles.courseCounts}>
                    <span><BookOpen size={13} /> {course.lessonCount} lessons</span>
                    <span><CircleHelp size={13} /> {course.quizCount} quizzes</span>
                    <span><FileQuestion size={13} /> {course.examQuestionCount} exam questions</span>
                  </div>
                  <Link href={`/courses/${encodeURIComponent(course.id)}`} className={styles.openCourse}>
                    Open course <ArrowRight size={15} aria-hidden="true" />
                  </Link>
                </div>
              </article>
            ))}
          </div>
        ) : (
          <div className={styles.emptyState}>
            <h3>No courses match these filters</h3>
            <p>Try another class level, subject stream, or search term.</p>
            <button
              type="button"
              onClick={() => {
                setSelectedClass("all");
                setSelectedSubject("all");
                setSearch("");
              }}
            >
              Clear filters
            </button>
          </div>
        )}
      </section>

      <footer className={styles.footer}>
        {filteredCourses.length} courses available
      </footer>
    </main>
  );
}
