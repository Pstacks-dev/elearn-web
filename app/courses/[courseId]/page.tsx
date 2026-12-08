import Link from "next/link";
import { notFound } from "next/navigation";
import QuizPlayer from "@/components/QuizPlayer";
import { getCourseById } from "@/lib/courses";
import type { CourseData, CourseModule, LessonItem } from "@/lib/courses";
import { cleanThirdPartyReferences } from "@/lib/course-display";
import { getFinalExamQuestions, getModuleAssessmentQuestions } from "@/lib/course-index";
import styles from "./course-reader.module.css";

type PageProps = {
  params: Promise<{ courseId: string }>;
  searchParams: Promise<{ [key: string]: string | string[] | undefined }>;
};

function cleanLessonText(value: string) {
  let text = cleanThirdPartyReferences(value)
    .split(/\r?\n/)
    .filter((line) =>
      !/^\s*(?:#{1,6}\s*)?preface\b/i.test(line) &&
      !/^\s*.*\bocr\b.*(?:syllabus|endorsed|textbook|book|source)\b.*$/i.test(line),
    )
    .join("\n")
    .replace(/\bocr\b/gi, "")
    .replace(/\r\n?/g, "\n")
    .replace(/\$\$/g, "")
    .replace(/[ \t]{2,}/g, " ")
    .replace(/<ref\b[^>]*>[\s\S]*?<\/ref\s*>/gi, "")
    .replace(/<ref\b[^>]*\/\s*>/gi, "")
    .replace(/\[\[(?:File|Image|Category):[^\]]*\]\]/gi, "")
    .replace(/\[\[([^\]|]*?)\|([^\]]*?)\]\]/g, "$2")
    .replace(/\[\[([^\]]*?)\]\]/g, "$1")
    .replace(/\[https?:\/\/\S+\s+([^\]]+)\]/gi, "$1")
    .replace(/\[([^\]]+)\]\(https?:\/\/[^)]+\)/gi, "$1")
    .replace(/https?:\/\/\S+/gi, "")
    .replace(/<[^>]*>/g, "");

  for (let pass = 0; pass < 3; pass += 1) {
    text = text.replace(/\{\{[^{}]*\}\}/g, "");
  }

  return text
    .replace(/'{2,5}/g, "")
    .replace(/^\s*\|[-\s|]+\|\s*$/gm, "")
    .replace(/^\s*[=*#]{2,}\s*(.*?)\s*[=*#]{2,}\s*$/gm, "## $1")
    .replace(/&nbsp;/gi, " ")
    .replace(/[ \t]+\n/g, "\n")
    .replace(/\n{3,}/g, "\n\n")
    .trim();
}

function LessonBody({ lesson }: { lesson: LessonItem }) {
  const text = cleanLessonText(lesson.lesson_notes.trim() || lesson.content.trim());
  if (!text) {
    return <p className={styles.emptyLesson}>Lesson notes are being prepared.</p>;
  }

  const blocks: { type: "paragraph" | "heading" | "list"; text: string }[] = [];
  let paragraph: string[] = [];
  const flushParagraph = () => {
    if (paragraph.length) {
      blocks.push({ type: "paragraph", text: paragraph.join(" ") });
      paragraph = [];
    }
  };

  for (const line of text.split("\n")) {
    const trimmed = line.trim();
    if (!trimmed) {
      flushParagraph();
      continue;
    }
    const heading = trimmed.match(/^#{1,6}\s+(.+)$/);
    const listItem = trimmed.match(/^(?:[-*•]|\d+[.)])\s+(.+)$/);
    if (heading) {
      flushParagraph();
      blocks.push({ type: "heading", text: heading[1] });
    } else if (listItem) {
      flushParagraph();
      blocks.push({ type: "list", text: listItem[1] });
    } else {
      paragraph.push(trimmed);
    }
  }
  flushParagraph();

  return (
    <div className={styles.lessonText}>
      {blocks.map((block, index) => {
        if (block.type === "heading") return <h3 key={index}>{block.text}</h3>;
        if (block.type === "list") return <p className={styles.listItem} key={index}>{block.text}</p>;
        return <p key={index}>{block.text}</p>;
      })}
    </div>
  );
}

function getModuleTopics(module: CourseModule) {
  const supplied = module.topics.filter(Boolean);
  if (supplied.length) return supplied;
  const lessonTopics = [...new Set(module.lessons.map((lesson) => lesson.topic.trim()).filter(Boolean))];
  return lessonTopics.length ? lessonTopics : module.lessons.map((lesson) => lesson.title);
}

function lessonLink(course: CourseData, module: CourseModule, index: number) {
  return `/courses/${encodeURIComponent(course.id)}?module=${module.number}&lesson=${index}`;
}

function LessonNavigation({
  course,
  module,
  lessonIndex,
}: {
  course: CourseData;
  module: CourseModule;
  lessonIndex: number;
}) {
  const previous = lessonIndex > 0 ? lessonIndex - 1 : -1;
  const next = module.number !== 1 && lessonIndex < module.lessons.length - 1
    ? lessonIndex + 1
    : -1;
  return (
    <nav className={styles.lessonNavigation} aria-label="Lesson navigation">
      {previous >= 0 ? (
        <Link href={lessonLink(course, module, previous)}>← Previous lesson</Link>
      ) : <span aria-disabled="true">First lesson</span>}
      {next >= 0 ? (
        <Link href={lessonLink(course, module, next)}>Next lesson →</Link>
      ) : module.number !== 1 ? <span aria-disabled="true">End of term</span> : null}
    </nav>
  );
}

export default async function CoursePage({ params, searchParams }: PageProps) {
  const [{ courseId }, query] = await Promise.all([params, searchParams]);
  const course = await getCourseById(courseId);
  if (!course) notFound();

  const requestedModule = typeof query.module === "string" ? Number(query.module) : Number.NaN;
  const activeModule = course.modules.find((courseModule) => courseModule.number === requestedModule) ??
    course.modules[0];
  const requestedLesson = typeof query.lesson === "string" ? Number(query.lesson) : Number.NaN;
  const lessonIndex = activeModule && Number.isInteger(requestedLesson) &&
      requestedLesson >= 0 && requestedLesson < activeModule.lessons.length
    ? requestedLesson
    : 0;
  const lesson = activeModule?.lessons[lessonIndex];
  const junior = course.class.startsWith("JSS");

  return (
    <main className={styles.page}>
      <header className={styles.topbar}>
        <Link href="/courses" className={styles.back}>← Course library</Link>
        <span>2025/2026 curriculum</span>
      </header>

      <div className={styles.layout}>
        <section className={styles.courseHeader}>
          <p className={styles.eyebrow}>{junior ? "JUNIOR SECONDARY SCHOOL" : "SENIOR SECONDARY SCHOOL"}</p>
          <h1>{cleanLessonText(course.course_title || course.subject)}</h1>
          <div className={styles.badges}>
            <span>{course.class}</span>
            <span>{course.group} stream</span>
            <span>{course.subject_code}</span>
            <span>Exam preparation</span>
          </div>
        </section>

        <section className={styles.termSection} aria-labelledby="terms-heading">
          <div className={styles.sectionHeading}>
            <div>
              <p className={styles.eyebrow}>SCHEME OF WORK</p>
              <h2 id="terms-heading">Three terms, one learning journey</h2>
            </div>
          </div>
          <div className={styles.termGrid}>
            {course.modules.map((courseModule) => {
              const isActive = activeModule?.number === courseModule.number;
              const topics = getModuleTopics(courseModule);
              return (
                <article className={isActive ? styles.activeTerm : styles.termCard} key={courseModule.number}>
                  <Link href={lessonLink(course, courseModule, 0)} className={styles.termLink}>
                    <span className={styles.termNumber}>TERM {courseModule.number}</span>
                    <h3>{courseModule.term}</h3>
                    <p className={styles.moduleTitle}>{cleanLessonText(courseModule.title)}</p>
                  </Link>
                  <p className={styles.topicLabel}>Curriculum topics</p>
                  {topics.length ? (
                    <ul className={styles.topicList}>
                      {topics.map((topic) => <li key={topic}>{cleanLessonText(topic)}</li>)}
                    </ul>
                  ) : <p className={styles.emptyTopics}>Topics are being prepared.</p>}
                  <p className={styles.lessonCount}>{courseModule.lessons.length} lessons</p>
                </article>
              );
            })}
          </div>
        </section>

        {activeModule ? (
          <section className={styles.learningGrid}>
            <aside className={styles.lessonSidebar} aria-label={`${activeModule.term} lessons`}>
              <p className={styles.eyebrow}>{activeModule.term.toUpperCase()}</p>
              <h2>Lessons</h2>
              {activeModule.lessons.length ? (
                <ol>
                  {activeModule.lessons.map((item, index) => (
                    <li key={`${item.title}-${index}`}>
                      <Link
                        href={lessonLink(course, activeModule, index)}
                        aria-current={index === lessonIndex ? "page" : undefined}
                        className={index === lessonIndex ? styles.selectedLesson : styles.lessonLink}
                      >
                        <span>{String(index + 1).padStart(2, "0")}</span>
                        {cleanLessonText(item.title)}
                      </Link>
                    </li>
                  ))}
                </ol>
              ) : <p className={styles.emptyLesson}>Lessons for this term are being prepared.</p>}
              <p className={styles.eyebrow}>ASSESSMENTS</p>
              <nav aria-label="Course assessments">
                <Link href="#module-assessment" className={styles.lessonLink}>
                  Continuous Assessment / Test
                </Link>
                <Link href="#final-exam" className={styles.lessonLink}>
                  End-of-Session Examination
                </Link>
              </nav>
            </aside>

            <div className={styles.learningContent}>
              {lesson ? (
                <article className={styles.lessonCard}>
                  <p className={styles.eyebrow}>{cleanLessonText(lesson.topic) || activeModule.term}</p>
                  <h2>{cleanLessonText(lesson.title)}</h2>
                  <LessonBody lesson={lesson} />
                  <LessonNavigation course={course} module={activeModule} lessonIndex={lessonIndex} />
                </article>
              ) : (
                <section className={styles.lessonCard}>
                  <h2>{activeModule.term}</h2>
                  <p className={styles.emptyLesson}>Lesson content is being prepared for this term.</p>
                </section>
              )}

              <QuizPlayer
                id="module-assessment"
                key={`${activeModule.number}-test`}
                title={`${activeModule.term} · Continuous Assessment / Test`}
                questions={getModuleAssessmentQuestions(activeModule)}
                timeLimitMinutes={30}
              />
              <QuizPlayer
                id="final-exam"
                key={`${course.id}-final-exam`}
                title="End-of-Session Examination"
                questions={getFinalExamQuestions(course)}
                timeLimitMinutes={45}
              />
            </div>
          </section>
        ) : (
          <p className={styles.emptyLesson}>Course terms are being prepared.</p>
        )}
      </div>
    </main>
  );
}
