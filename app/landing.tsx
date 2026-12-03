"use client";

import Link from "next/link";
import {
  ArrowRight, Atom, BookOpen, Calculator, GraduationCap, Landmark,
  Users, ClipboardCheck, Award, type LucideIcon,
} from "lucide-react";
import { useEffect, useState } from "react";
import type { CourseSummary } from "@/lib/course-types";
import { getCourseImage, getCourseSubject } from "@/lib/course-images";
import styles from "./landing.module.css";

type LoadState = "loading" | "ready" | "error";

const subjectIcons: Record<string, LucideIcon> = {
  "Mathematics": Calculator, "English Language": BookOpen, "Biology": Atom,
  "Chemistry": Atom, "Physics": Atom, "Basic Science": Atom,
  "Agricultural Science": GraduationCap, "Computer Studies": GraduationCap,
  "Social Studies": GraduationCap, "Civic Education": GraduationCap,
  "Geography": Landmark, "Government": Landmark, "Economics": GraduationCap,
  "Literature in English": BookOpen, "Further Mathematics": Calculator,
  "Basic Technology": GraduationCap, "Health and Physical Education": GraduationCap,
  "Data Processing": GraduationCap, "History": Landmark,
  "Christian Religious Studies": BookOpen, "Islamic Studies": BookOpen,
  "Animal Husbandry": GraduationCap, "Commerce": GraduationCap,
  "Financial Accounting": Calculator, "Business Studies": GraduationCap,
};

const SECONDARY_LEVELS = new Set(["JSS1", "JSS2", "JSS3", "SS1", "SS2", "SS3"]);
const SECONDARY_SUBJECTS = new Set([
  "Mathematics", "English Language", "Biology", "Chemistry", "Physics",
  "Agricultural Science", "Computer Studies", "Basic Science", "Basic Technology",
  "Social Studies", "Civic Education", "Geography", "Government", "Economics",
  "Literature in English", "Further Mathematics", "Health and Physical Education",
  "Data Processing", "History", "Christian Religious Studies", "Islamic Studies",
  "Animal Husbandry", "Commerce", "Financial Accounting", "Business Studies",
]);
function normalizeLevel(value: string) {
  const normalized = value.toUpperCase().replace(/[^A-Z0-9]/g, "");
  const junior = normalized.match(/^(?:JSS|JUNIORSECONDARY(?:SCHOOL)?)([1-3])$/);
  const senior = normalized.match(/^(?:SS|SENIORSECONDARY(?:SCHOOL)?)([1-3])$/);
  return junior ? `JSS${junior[1]}` : senior ? `SS${senior[1]}` : "";
}
function isSecondaryCourse(course: CourseSummary) {
  return SECONDARY_LEVELS.has(normalizeLevel(course.level));
}

const howSteps = [
  { number: "01", title: "Choose a course", body: "Browse subjects and choose a course that matches your interests and class level." },
  { number: "02", title: "Learn from clear lessons", body: "Follow structured lessons, examples and helpful learning materials at your own pace." },
  { number: "03", title: "Practice what you learn", body: "Take short quizzes and activities to check your understanding as you go." },
  { number: "04", title: "Track your progress", body: "See what you have completed and keep moving towards your learning goals." },
];

export default function LandingPage() {
  const [courses, setCourses] = useState<CourseSummary[]>([]);
  const [loadState, setLoadState] = useState<LoadState>("loading");
  const [reload, setReload] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    fetch("/api/courses", { cache: "no-store", signal: controller.signal })
      .then(async (response) => {
        if (!response.ok) throw new Error("Course list unavailable");
        return (await response.json()) as CourseSummary[];
      })
      .then((data) => {
        setCourses(data
          .filter(isSecondaryCourse)
          .map((course) => ({
            ...course,
            subject: getCourseSubject(course.title, course.subject),
            level: normalizeLevel(course.level),
          }))
          .filter((course) => SECONDARY_SUBJECTS.has(course.subject)));
        setLoadState("ready");
      })
      .catch((error: unknown) => {
        if (error instanceof Error && error.name === "AbortError") return;
        setLoadState("error");
      });
    return () => controller.abort();
  }, [reload]);

  const totalLessons = courses.reduce((sum, course) => sum + course.lessonCount, 0);
  const subjects = Array.from(new Set(courses.map((course) => course.subject)));
  const featuredCourses = courses;

  return (
    <div className={styles.site}>
      <header className={styles.header}>
        <Link href="/" className={styles.brand} aria-label="School Note home">
          <span className={styles.brandMark} aria-hidden="true"><i /><i /><i /><i /></span>
          <span>School Note</span>
        </Link>
        <nav className={styles.navigation} aria-label="Main navigation">
          <Link href="/courses">Courses</Link>
          <a href="#programs">Subjects</a>
          <a href="#how-it-works">How it works</a>
          <Link href="/profile">My profile</Link>
          <Link href="/feedback">Feedback</Link>
          <Link href="/assistant">Study assistant</Link>
          <Link href="/login" className={styles.loginLink}>Log in</Link>
          <Link href="/signup" className={styles.navCta}>Join now <ArrowRight size={15} /></Link>
        </nav>
      </header>

      <main>
        <section className={styles.hero}>
          <div className={styles.heroInner}>
            <div className={styles.heroCopy}>
              <span className={styles.eyebrow}> <BookOpen size={14} /> LEARNING THAT MOVES YOU FORWARD</span>
              <h1>Learn smarter.<br /><em>Achieve more.</em></h1>
              <p className={styles.heroLead}>Everything you need to succeed in secondary school, from clear lessons to practice exercises, all in one place.</p>
              <div className={styles.heroActions}>
                <Link href="/explore" className={styles.primaryButton}>Start learning free <ArrowRight size={17} /></Link>
                <Link href="/courses" className={styles.secondaryButton}>Browse all courses</Link>
              </div>
              <div className={styles.heroStats}>
                <div><strong>{loadState === "ready" ? courses.length : "—"}</strong><span>Courses</span></div>
                <div><strong>{loadState === "ready" ? totalLessons.toLocaleString() : "—"}</strong><span>Lessons</span></div>
                <div><strong>{loadState === "ready" ? subjects.length : "—"}</strong><span>Subjects</span></div>
              </div>
            </div>
            <div className={styles.heroVisual}>
              <img src="/media/course-images/photo-1503676260728-1c00da094a0b.jpg" alt="Students learning together in a bright classroom" fetchPriority="high" />
              <div className={styles.heroImageCaption}><span><Users size={19} /></span><div><strong>Learn at your own pace</strong><small>Lessons, practice and progress in one place</small></div></div>
              <div className={styles.heroImageLabel}>A place to grow your knowledge</div>
            </div>
          </div>
        </section>

        <section className={styles.programs} id="programs">
          <div className={styles.sectionHeading}>
            <div><span className={styles.sectionEyebrow}>SECONDARY SCHOOL COURSES</span><h2>Available courses.<br />Find your next lesson.</h2></div>
            <div className={styles.headingAside}><p>Explore the subjects taught across Junior Secondary (JSS1–JSS3) and Senior Secondary (SS1–SS3).</p><Link href="/courses">Browse all courses <ArrowRight size={16} /></Link></div>
          </div>

          {loadState === "loading" && <div className={styles.courseGrid}>{[1,2,3].map((item) => <div className={styles.skeletonCard} key={item}><div /><span /><span /></div>)}</div>}
          {loadState === "error" && <div className={styles.stateCard}><p>We couldn’t load the course library right now.</p><button onClick={() => { setLoadState("loading"); setReload((value) => value + 1); }}>Try again <ArrowRight size={15} /></button></div>}
          {loadState === "ready" && featuredCourses.length > 0 && <div className={styles.courseGrid}>
            {featuredCourses.map((course) => {
              const Icon = subjectIcons[course.subject] ?? GraduationCap;
              return <Link href={`/courses/${course.id}`} className={styles.courseCard} key={course.id}>
                <div className={styles.courseImage}><img src={getCourseImage(course.title, course.subject, course.thumbnailUrl)} alt={course.title} loading="lazy" /><span className={styles.imagePill}>{course.subject}</span></div>
                <div className={styles.courseBody}><span className={styles.courseLevel}>{course.level}</span><h3>{course.title}</h3><p>{course.description || `Build your understanding of ${course.title} with guided lessons and practice for ${course.level}.`}</p><div className={styles.courseFooter}><span>{course.lessonCount} lessons · {course.quizCount} quizzes</span><b><ArrowRight size={17} /></b></div></div>
              </Link>;
            })}
          </div>}
          {loadState === "ready" && featuredCourses.length === 0 && <div className={styles.stateCard}><p>Secondary school courses will appear here as they are published.</p><Link href="/courses">View course library <ArrowRight size={15} /></Link></div>}
          <div className={styles.programsFoot}><span>Choose a subject that interests you and get started.</span><Link href="/explore">Explore all subjects <ArrowRight size={16} /></Link></div>
        </section>

        <section className={styles.achieve}>
          <div className={styles.achieveHeading}><span className={styles.sectionEyebrow}>WHAT YOU’LL ACHIEVE</span><h2>Build knowledge<br />that stays with you.</h2><p>Make learning active with the right mix of lessons, practice and progress tools.</p></div>
          <div className={styles.achieveGrid}>
            <article><span><BookOpen size={21} /></span><h3>Strong subject knowledge</h3><p>Learn key ideas through structured lessons and clear explanations.</p><small>LEARN WITH CONFIDENCE</small></article>
            <article><span><ClipboardCheck size={21} /></span><h3>Practice and assignments</h3><p>Check your understanding with quizzes and activities as you learn.</p><small>PUT KNOWLEDGE TO WORK</small></article>
            <article><span><Award size={21} /></span><h3>Visible progress</h3><p>Keep track of completed lessons and the progress you are making.</p><small>SEE HOW FAR YOU’VE COME</small></article>
          </div>
        </section>

        <section className={styles.howSection} id="how-it-works">
          <div className={styles.howInner}>
            <div className={styles.howIntro}><span className={styles.sectionEyebrow}>A CLEAR PATH TO LEARNING</span><h2>How it works.</h2><p>Get started in a few simple steps. Learn at a pace that works for you and keep building your skills.</p><Link href="/explore" className={styles.lightButton}>Explore courses <ArrowRight size={16} /></Link></div>
            <div className={styles.howList}>{howSteps.map((step) => <article key={step.number}><span>{step.number}</span><div><h3>{step.title}</h3><p>{step.body}</p></div><ArrowRight size={18} /></article>)}</div>
          </div>
        </section>

        <section className={styles.subjectSection}>
          <div className={styles.sectionHeading}><div><span className={styles.sectionEyebrow}>LEARN ACROSS SUBJECTS</span><h2>Explore your interests.</h2></div><Link href="/courses" className={styles.textLink}>All subjects <ArrowRight size={16} /></Link></div>
          <div className={styles.subjectGrid}>
            {(subjects.length ? subjects.slice(0, 6) : ["Mathematics", "English Language", "Basic Science", "Biology", "Chemistry", "Physics"]).map((subject, index) => {
              const Icon = subjectIcons[subject] ?? GraduationCap;
              const art = ["/media/course-images/photo-1509228468518-180dd4864904.jpg", "/media/course-images/photo-1506880018603-83d5b814b5a6.jpg", "/media/course-images/photo-1532094349884-543bc11b234d.jpg", "/media/course-images/photo-1576086213369-97a306d36557.jpg", "/media/course-images/photo-1532094349884-543bc11b234d.jpg", "/media/course-images/photo-1635070041078-e363dbe005cb.jpg"][index % 6];
              return <Link href={`/courses?subject=${encodeURIComponent(subject)}`} className={styles.subjectCard} key={subject}><img src={art} alt="" loading="lazy" /><span className={styles.subjectIcon}><Icon size={19} /></span><strong>{subject}</strong><ArrowRight size={17} /></Link>;
            })}
          </div>
        </section>

        <section className={styles.finalCta}><div><span className={styles.sectionEyebrow}>YOUR NEXT CHAPTER STARTS HERE</span><h2>Make learning part<br />of your everyday.</h2><p>Join School Note and take the next step, one lesson at a time.</p></div><Link href="/signup" className={styles.primaryButton}>Create your free account <ArrowRight size={17} /></Link></section>
      </main>

      <footer className={styles.footer}><Link href="/" className={styles.brand}><span className={styles.brandMark} aria-hidden="true"><i /><i /><i /><i /></span>School Note</Link><p>Learn more. Become more.</p><div><Link href="/courses">Courses</Link><Link href="/feedback">Feedback</Link><Link href="/assistant">Study assistant</Link><Link href="/login">Log in</Link><Link href="/signup">Sign up</Link></div><small>© {new Date().getFullYear()} School Note. Keep learning.</small></footer>
    </div>
  );
}
