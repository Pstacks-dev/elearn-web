"use client";

import Link from "next/link";
import {
  BookOpen, ChevronLeft, CircleHelp, ClipboardList, FileText,
  Home, Plus, Settings, Target, UserRound,
} from "lucide-react";
import LearningAssistant from "@/components/learning-assistant";
import styles from "./assistant.module.css";

export default function AssistantPage() {
  return (
    <main className={styles.app}>
      <aside className={styles.sidebar}>
        <Link href="/" className={styles.brand}>
          <span className={styles.brandMark}><BookOpen size={17} /></span>
          School Note
        </Link>
        <div className={styles.profile}>
          <span className={styles.profileAvatar}>S</span>
          <span><strong>My study space</strong><small>Independent learning</small></span>
          <ChevronLeft size={15} className={styles.collapseIcon} />
        </div>
        <nav className={styles.primaryNav} aria-label="Assistant navigation">
          <a href="#home" className={styles.activeNav}><Home size={16} />Home</a>
          <a href="#assistant"><Plus size={16} />New chat</a>
          <a href="#tasks"><Target size={16} />My tasks</a>
        </nav>
        <div className={styles.sidebarDivider} />
        <p className={styles.navLabel}>YOUR LEARNING</p>
        <nav className={styles.secondaryNav} aria-label="Learning navigation">
          <Link href="/courses"><BookOpen size={16} />Browse courses</Link>
          <Link href="/profile"><UserRound size={16} />My profile</Link>
          <a href="#help"><CircleHelp size={16} />Help centre</a>
        </nav>
        <div className={styles.sidebarBottom}>
          <div className={styles.tipCard}>
            <span className={styles.tipIcon}><ClipboardList size={15} /></span>
            <strong>Keep making progress.</strong>
            <p>Ask questions, review a topic, or practise what you have learned.</p>
          </div>
          <Link href="/profile" className={styles.settingsLink}><Settings size={16} />Settings</Link>
        </div>
      </aside>

      <section className={styles.main} id="home">
        <header className={styles.topbar}>
          <span className={styles.breadcrumb}>Your workspace <span>/</span> Study assistant</span>
          <Link href="/courses" className={styles.topbarLink}>Explore courses <BookOpen size={15} /></Link>
        </header>

        <div className={styles.dashboard}>
          <div className={styles.welcome}>
            <span className={styles.welcomeEyebrow}>STUDY WORKSPACE</span>
            <h1>Your learning space</h1>
            <p>What would you like to work on today?</p>
          </div>

          <div className={styles.overviewGrid}>
            <section className={styles.recentCard}>
              <div className={styles.cardHeading}><span><FileText size={15} /> CONTINUE LEARNING</span></div>
              <h2>Start with a question.</h2>
              <p>Get help understanding a topic or pick up a subject you are studying.</p>
              <a href="#assistant" className={styles.textLink}>Open study assistant <span>↗</span></a>
            </section>
            <section className={styles.featureCard}>
              <span className={styles.featureLabel}>STUDY SUPPORT</span>
              <h2>Clear explanations. Useful practice.</h2>
              <p>Work through difficult ideas with examples and step-by-step guidance.</p>
            </section>
          </div>

          <section className={styles.suggestionsSection} id="tasks">
            <div className={styles.sectionHeading}>
              <div><span className={styles.sectionKicker}>QUICK START</span><h2>Choose what to do next</h2></div>
              <span className={styles.suggestionHint}>Select a prompt in the chat</span>
            </div>
            <div className={styles.promptGrid}>
              <a href="#assistant" className={styles.promptCard}>
                <span className={styles.promptIcon}><BookOpen size={17} /></span>
                <span><strong>Understand a topic</strong><small>Get a clear explanation with examples</small></span>
                <span className={styles.promptArrow}>↗</span>
              </a>
              <a href="#assistant" className={styles.promptCard}>
                <span className={styles.promptIcon}><Target size={17} /></span>
                <span><strong>Plan a revision session</strong><small>Organise what you need to study</small></span>
                <span className={styles.promptArrow}>↗</span>
              </a>
              <a href="#assistant" className={styles.promptCard}>
                <span className={styles.promptIcon}><ClipboardList size={17} /></span>
                <span><strong>Practise a subject</strong><small>Try questions to check your understanding</small></span>
                <span className={styles.promptArrow}>↗</span>
              </a>
            </div>
          </section>

          <section className={styles.chatSection} id="assistant">
            <div className={styles.chatHeading}>
              <div><span className={styles.sectionKicker}>LEARNING SUPPORT</span><h2>Study assistant</h2></div>
              <span className={styles.online}><i /> Ready</span>
            </div>
            <LearningAssistant courseId="independent-study" courseTitle="Independent study" variant="embedded" />
          </section>
          <footer className={styles.footer} id="help">School Note · Your space to understand, practise, and learn.</footer>
        </div>
      </section>
    </main>
  );
}
