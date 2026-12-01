"use client";

import Link from "next/link";
import {
  ArrowRight, Atom, BookOpen, BriefcaseBusiness, Calculator, Code2,
  GraduationCap, Landmark, Palette, Users, ClipboardCheck, Award,
  PlayCircle, Laptop, BookMarked, type LucideIcon,
} from "lucide-react";
import { useEffect, useState } from "react";
import type { CourseSummary } from "@/lib/course-types";
import { getCourseImage } from "@/lib/course-images";
import styles from "./landing.module.css";

type LoadState = "loading" | "ready" | "error";

const subjectIcons: Record<string, LucideIcon> = {
  Science: Atom, Mathematics: Calculator, English: BookOpen, History: Landmark,
  Technology: Code2, Business: BriefcaseBusiness, Art: Palette,
  "Computer Science": Laptop, "Social Studies": GraduationCap,
  Agriculture: BookMarked,
};

const howSteps = [
  { number: "01", title: "Choose a course", body: "Browse subjects and choose a course that matches your interests and class level." },
  { number: "02", title: "Learn from clear lessons", body: "Follow structured lessons, examples and helpful learning materials at your own pace." },
  { number: "03", title: "Practice what you learn", body: "Take short quizzes and activities to check your understanding as you go." },
  { number: "04", title: "Track your progress", body: "See what you have completed and keep moving towards your learning goals." },
];

const fallbackCourses = [
  { title: "Science", subject: "Science", image: "/media/course-images/photo-1532094349884-543bc11b234d.jpg", description: "Explore the world through experiments, ideas and discovery." },
  { title: "Technology", subject: "Technology", image: "/media/course-images/photo-1498050108023-c5249f4df085.jpg", description: "Understand the technology shaping the world around us." },
  { title: "Business Studies", subject: "Business", image: "/media/course-images/photo-1556761175-b413da4baf72.jpg", description: "Learn how businesses, markets and organisations work." },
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
      .then((data) => { setCourses(data); setLoadState("ready"); })
      .catch((error: unknown) => {
        if (error instanceof Error && error.name === "AbortError") return;
        setLoadState("error");
      });
    return () => controller.abort();
  }, [reload]);

  const totalLessons = courses.reduce((sum, course) => sum + course.lessonCount, 0);
  const subjects = Array.from(new Set(courses.map((course) => course.subject)));
  const featuredCourses = courses.slice(0, 3);

  return (
    <div className={styles.site}>
      <header className={styles.header}>
        <Link href="/" className={styles.brand} aria-label="Fieldnote home">
          <span className={styles.brandMark} aria-hidden="true"><i /><i /><i /><i /></span>
          <span>Fieldnote</span>
        </Link>
        <nav className={styles.navigation} aria-label="Main navigation">
          <Link href="/courses">Courses</Link>
          <a href="#programs">Subjects</a>
          <a href="#how-it-works">How it works</a>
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
              <h1>Learn anything.<br /><em>Build your future.</em></h1>
              <p className={styles.heroLead}>Explore secondary school subjects, learn through clear lessons and put your knowledge into practice. Your next step starts here.</p>
              <div className={styles.heroActions}>
                <Link href="/explore" className={styles.primaryButton}>Start learning free <ArrowRight size={17} /></Link>
                <Link href="/courses" className={styles.secondaryButton}>Browse all courses</Link>
              </div>
              <div className={styles.heroStats}>
                <div><strong>{loadState === "ready" ? courses.length : "75"}</strong><span>Courses</span></div>
                <div><strong>{loadState === "ready" ? totalLessons.toLocaleString() : "2,025"}</strong><span>Lessons</span></div>
                <div><strong>{loadState === "ready" ? subjects.length : "9"}</strong><span>Subjects</span></div>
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
            <div><span className={styles.sectionEyebrow}>EXPLORE OUR TRAINING PROGRAMS</span><h2>Find a subject.<br />Discover what you can do.</h2></div>
            <div className={styles.headingAside}><p>Build strong foundations with guided courses and practical learning resources across a range of subjects.</p><Link href="/courses">Browse all courses <ArrowRight size={16} /></Link></div>
          </div>

          {loadState === "loading" && <div className={styles.courseGrid}>{[1,2,3].map((item) => <div className={styles.skeletonCard} key={item}><div /><span /><span /></div>)}</div>}
          {loadState === "error" && <div className={styles.stateCard}><p>We couldn’t load the course library right now.</p><button onClick={() => { setLoadState("loading"); setReload((value) => value + 1); }}>Try again <ArrowRight size={15} /></button></div>}
          {loadState === "ready" && featuredCourses.length > 0 && <div className={styles.courseGrid}>
            {featuredCourses.map((course) => {
              const Icon = subjectIcons[course.subject] ?? GraduationCap;
              return <Link href={`/courses/${course.id}`} className={styles.courseCard} key={course.id}>
                <div className={styles.courseImage}><img src={getCourseImage(course.title, course.subject, course.thumbnailUrl)} alt={course.title} loading="lazy" /><span className={styles.imagePill}>{course.subject}</span></div>
                <div className={styles.courseBody}><span className={styles.courseLevel}>{course.level}</span><h3>{course.title}</h3><p>Build your understanding with guided lessons and practice.</p><div className={styles.courseFooter}><span>{course.lessonCount} lessons · {course.quizCount} quizzes</span><b><ArrowRight size={17} /></b></div></div>
              </Link>;
            })}
          </div>}
          {loadState === "ready" && featuredCourses.length === 0 && <div className={styles.courseGrid}>
            {fallbackCourses.map((course) => <Link href="/courses" className={styles.courseCard} key={course.title}><div className={styles.courseImage}><img src={course.image} alt={course.title} loading="lazy" /><span className={styles.imagePill}>{course.subject}</span></div><div className={styles.courseBody}><span className={styles.courseLevel}>EXPLORE SUBJECT</span><h3>{course.title}</h3><p>{course.description}</p><div className={styles.courseFooter}><span>Explore courses</span><b><ArrowRight size={17} /></b></div></div></Link>)}
          </div>}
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
            {(subjects.length ? subjects.slice(0, 6) : ["Business", "Agriculture", "Science", "Technology", "Computer Science", "Social Studies"]).map((subject, index) => {
              const Icon = subjectIcons[subject] ?? GraduationCap;
              const art = ["/media/course-images/photo-1556761175-b413da4baf72.jpg", "/media/course-images/photo-1500382017468-9049fed747ef.jpg", "/media/course-images/photo-1532094349884-543bc11b234d.jpg", "/media/course-images/photo-1498050108023-c5249f4df085.jpg", "/media/course-images/photo-1581091226825-a6a2a5aee158.jpg", "/media/course-images/photo-1529107386315-e1a2ed48a620.jpg"][index % 6];
              return <Link href={`/courses?subject=${encodeURIComponent(subject)}`} className={styles.subjectCard} key={subject}><img src={art} alt="" loading="lazy" /><span className={styles.subjectIcon}><Icon size={19} /></span><strong>{subject}</strong><ArrowRight size={17} /></Link>;
            })}
          </div>
        </section>

        <section className={styles.finalCta}><div><span className={styles.sectionEyebrow}>YOUR NEXT CHAPTER STARTS HERE</span><h2>Make learning part<br />of your everyday.</h2><p>Join Fieldnote and take the next step, one lesson at a time.</p></div><Link href="/signup" className={styles.primaryButton}>Create your free account <ArrowRight size={17} /></Link></section>
      </main>

      <footer className={styles.footer}><Link href="/" className={styles.brand}><span className={styles.brandMark} aria-hidden="true"><i /><i /><i /><i /></span>Fieldnote</Link><p>Learn more. Become more.</p><div><Link href="/courses">Courses</Link><Link href="/feedback">Feedback</Link><Link href="/assistant">Study assistant</Link><Link href="/login">Log in</Link><Link href="/signup">Sign up</Link></div><small>© {new Date().getFullYear()} Fieldnote. Keep learning.</small></footer>
    </div>
  );
}
