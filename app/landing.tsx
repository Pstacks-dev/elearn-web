"use client";

import Link from "next/link";
import {
  ArrowRight, Atom, BookOpen, BriefcaseBusiness, Calculator, Code2,
  Compass, GraduationCap, HeartPulse, Landmark, Languages, Music2, Palette,
  RefreshCw, Sparkles, Users, ClipboardCheck, Award, PlayCircle,
  type LucideIcon,
} from "lucide-react";
import { useEffect, useState } from "react";
import type { CourseSummary } from "@/lib/course-types";
import { getCourseImage } from "@/lib/course-images";
import SubjectArtwork from "@/components/subject-artwork";
import styles from "./landing.module.css";

type LoadState = "loading" | "ready" | "error";

const subjectIcons: Record<string, LucideIcon> = {
  Science: Atom, Mathematics: Calculator, English: BookOpen, History: Landmark,
  Technology: Code2, Business: BriefcaseBusiness, Art: Palette, Languages,
  Geography: Compass, "Computer Science": Code2, Health: HeartPulse, Music: Music2,
};

const steps = [
  { number: "01", title: "Choose your course", body: "Explore subjects and find lessons that match your class and learning goals.", icon: BookOpen },
  { number: "02", title: "Learn at your pace", body: "Work through clear lessons, examples and activities whenever you are ready.", icon: PlayCircle },
  { number: "03", title: "Practice and improve", body: "Check your understanding with quizzes and track the topics you have completed.", icon: ClipboardCheck },
  { number: "04", title: "See your progress", body: "Build confidence as you complete modules and prepare for your assessments.", icon: Award },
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
  const featuredCourses = courses.slice(0, 6);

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
          <Link href="/signup" className={styles.navCta}>Join for free <ArrowRight size={15} /></Link>
        </nav>
      </header>

      <main>
        <section className={styles.hero}>
          <div className={styles.heroInner}>
            <div className={styles.heroCopy}>
              <span className={styles.eyebrow}><Sparkles size={14} /> LEARN SOMETHING NEW EVERY DAY</span>
              <h1>Learn more.<br /><em>Become more.</em></h1>
              <p className={styles.heroLead}>A better way to learn, revise and grow. Explore engaging secondary school courses, build real understanding and make progress at your own pace.</p>
              <div className={styles.heroActions}>
                <Link href="/explore" className={styles.primaryButton}>Start learning free <ArrowRight size={17} /></Link>
                <Link href="/courses" className={styles.secondaryButton}>Browse all courses</Link>
              </div>
              <div className={styles.heroProof}>
                <div className={styles.avatarStack} aria-hidden="true"><span>F</span><span>L</span><span>S</span><span>+</span></div>
                <div><strong>Learning made clearer</strong><small>Lessons, practice and progress in one place</small></div>
              </div>
            </div>
            <div className={styles.heroMedia}>
              <img src="/media/lesson-images/photo-1503676260728-1c00da094a0b.jpg" alt="Students learning together in a classroom" />
              <div className={styles.imageTag}><span><Users size={17} /></span><div><strong>Made for curious minds</strong><small>Learn at your own pace</small></div></div>
              <div className={styles.floatingStat}><strong>{loadState === "ready" ? courses.length : "—"}</strong><span>Courses to explore</span></div>
            </div>
          </div>
          <div className={styles.heroBottom}>
            <div><strong>{loadState === "ready" ? courses.length : "—"}</strong><span>Available courses</span></div>
            <div><strong>{loadState === "ready" ? totalLessons.toLocaleString() : "—"}</strong><span>Learning lessons</span></div>
            <div><strong>{loadState === "ready" ? subjects.length : "—"}</strong><span>Subject areas</span></div>
            <div className={styles.heroBottomNote}>A little progress every day adds up.</div>
          </div>
        </section>

        <section className={styles.programs} id="programs">
          <div className={styles.sectionHeading}>
            <div><span className={styles.sectionEyebrow}>EXPLORE OUR PROGRAMS</span><h2>Find the right course<br />for your next step.</h2></div>
            <div className={styles.headingAside}><p>Build strong foundations with structured courses, helpful lessons and activities designed to support your learning journey.</p><Link href="/courses">View all courses <ArrowRight size={16} /></Link></div>
          </div>

          {loadState === "loading" && <div className={styles.courseGrid}>{[1,2,3].map((item) => <div className={styles.skeletonCard} key={item}><div /><span /><span /></div>)}</div>}
          {loadState === "error" && <div className={styles.stateCard}><p>We couldn’t load the course library right now.</p><button onClick={() => { setLoadState("loading"); setReload((value) => value + 1); }}><RefreshCw size={15} /> Try again</button></div>}
          {loadState === "ready" && featuredCourses.length === 0 && <div className={styles.stateCard}><p>New courses are on the way. Please check back soon.</p></div>}
          {loadState === "ready" && featuredCourses.length > 0 && <div className={styles.courseGrid}>
            {featuredCourses.slice(0, 3).map((course) => {
              const Icon = subjectIcons[course.subject] ?? GraduationCap;
              return <Link href={`/courses/${course.id}`} className={styles.courseCard} key={course.id}>
                <div className={styles.courseImage}><img src={getCourseImage(course.title, course.subject, course.thumbnailUrl)} alt="" loading="lazy" /><span className={styles.imagePill}><Icon size={13} /> {course.subject}</span></div>
                <div className={styles.courseBody}><span className={styles.courseLevel}>{course.level}</span><h3>{course.title}</h3><p>Build your understanding with guided lessons and practice.</p><div className={styles.courseFooter}><span>{course.lessonCount} lessons <i /> {course.quizCount} quizzes</span><b><ArrowRight size={17} /></b></div></div>
              </Link>;
            })}
          </div>}
          <div className={styles.programsFoot}><span>Discover a subject you enjoy. Start learning today.</span><Link href="/explore">Explore the course library <ArrowRight size={16} /></Link></div>
        </section>

        <section className={styles.outcomes}>
          <div className={styles.outcomesIntro}><span className={styles.sectionEyebrow}>YOUR LEARNING JOURNEY</span><h2>Everything you need<br />to move forward.</h2><p>More than a collection of notes. Fieldnote brings the tools and structure together to help you understand, practice and keep growing.</p><Link href="/signup" className={styles.lightButton}>Create your free account <ArrowRight size={16} /></Link></div>
          <div className={styles.outcomeGrid}>
            <article><span><BookOpen size={20} /></span><h3>Clear lessons</h3><p>Understand topics through structured explanations and examples.</p><small>LEARN WITH CONFIDENCE</small></article>
            <article><span><ClipboardCheck size={20} /></span><h3>Practice activities</h3><p>Use quizzes to check what you know and spot what to revisit.</p><small>MAKE IT STICK</small></article>
            <article><span><Award size={20} /></span><h3>Progress that counts</h3><p>Keep track of your learning and celebrate each completed step.</p><small>SEE HOW FAR YOU’VE COME</small></article>
          </div>
        </section>

        <section className={styles.howSection} id="how-it-works">
          <div className={styles.sectionHeading}><div><span className={styles.sectionEyebrow}>SIMPLE BY DESIGN</span><h2>How Fieldnote works.</h2></div><p className={styles.howIntro}>A straightforward path from choosing a topic to feeling confident in what you have learned.</p></div>
          <div className={styles.stepsGrid}>{steps.map((step) => { const Icon = step.icon; return <article className={styles.stepCard} key={step.number}><span className={styles.stepNumber}>{step.number}</span><span className={styles.stepIcon}><Icon size={20} /></span><h3>{step.title}</h3><p>{step.body}</p><ArrowRight className={styles.stepArrow} size={17} /></article>; })}</div>
        </section>

        {loadState === "ready" && subjects.length > 0 && <section className={styles.subjectSection}>
          <div className={styles.sectionHeading}><div><span className={styles.sectionEyebrow}>LEARN ACROSS SUBJECTS</span><h2>Explore your interests.</h2></div><Link href="/courses" className={styles.textLink}>All subjects <ArrowRight size={16} /></Link></div>
          <div className={styles.subjectGrid}>{subjects.slice(0, 6).map((subject) => { const Icon = subjectIcons[subject] ?? GraduationCap; return <Link href={`/courses?subject=${encodeURIComponent(subject)}`} className={styles.subjectCard} key={subject}><div className={styles.subjectArtwork}><SubjectArtwork subject={subject} /></div><span><Icon size={18} /></span><strong>{subject}</strong><ArrowRight size={16} /></Link>; })}</div>
        </section>}

        <section className={styles.finalCta}><div><span className={styles.sectionEyebrow}>YOUR NEXT CHAPTER STARTS HERE</span><h2>Ready to make learning<br />part of your everyday?</h2><p>Join Fieldnote and take the next step, one lesson at a time.</p></div><Link href="/signup" className={styles.primaryButton}>Start learning free <ArrowRight size={17} /></Link></section>
      </main>

      <footer className={styles.footer}><Link href="/" className={styles.brand}><span className={styles.brandMark} aria-hidden="true"><i /><i /><i /><i /></span>Fieldnote</Link><p>Make every lesson count.</p><div><Link href="/courses">Courses</Link><Link href="/feedback">Feedback</Link><Link href="/login">Log in</Link><Link href="/signup">Sign up</Link></div><small>© {new Date().getFullYear()} Fieldnote. Keep learning.</small></footer>
    </div>
  );
}
