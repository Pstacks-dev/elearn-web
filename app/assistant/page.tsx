"use client";
import Link from "next/link";
import { BookOpen, ChevronLeft, CircleHelp, Home, Plus, Settings, Sparkles, Target, UserRound } from "lucide-react";
import LearningAssistant from "@/components/learning-assistant";
import styles from "./assistant.module.css";

export default function AssistantPage() {
  return <main className={styles.app}>
    <aside className={styles.sidebar}>
      <Link href="/" className={styles.brand}><span className={styles.brandMark}><BookOpen size={17}/></span>School Note</Link>
      <div className={styles.profile}><span className={styles.profileAvatar}>S</span><span><strong>My study space</strong><small>Independent learning</small></span><ChevronLeft size={15} className={styles.collapseIcon}/></div>
      <nav className={styles.primaryNav} aria-label="Assistant navigation">
        <a href="#home" className={styles.activeNav}><Home size={16}/>Home</a><a href="#assistant" onClick={(event) => { event.preventDefault(); window.dispatchEvent(new Event("school-note:new-chat")); }}><Plus size={16}/>New Chat</a><a href="#tasks"><Target size={16}/>My Tasks</a>
      </nav>
      <div className={styles.sidebarDivider}/>
      <p className={styles.navLabel}>YOUR LEARNING</p>
      <nav className={styles.secondaryNav} aria-label="Learning navigation"><Link href="/courses"><BookOpen size={16}/>Browse courses</Link><Link href="/profile"><UserRound size={16}/>My profile</Link><a href="#help"><CircleHelp size={16}/>Help centre</a></nav>
      <div className={styles.sidebarBottom}><div className={styles.tipCard}><span className={styles.tipIcon}><Sparkles size={15}/></span><strong>A little progress adds up.</strong><p>Ask questions, explore ideas, and keep learning at your pace.</p></div><Link href="/profile" className={styles.settingsLink}><Settings size={16}/>Settings</Link></div>
    </aside>
    <section className={styles.main} id="home">
      <header className={styles.topbar}>
        <div className={styles.chatTitle}>
          <strong>Study assistant</strong>
          <small>School Note · Independent study</small>
        </div>
        <div className={styles.chatHeaderActions}>
          <button type="button" className={styles.newChat} onClick={() => window.dispatchEvent(new Event("school-note:new-chat"))}>
            <Plus size={16} /> New chat
          </button>
          <Link href="/" className={styles.topbarLink}>Back to home <Home size={15}/></Link>
          <Link href="/courses" className={styles.topbarLink}>Explore courses <BookOpen size={15}/></Link>
        </div>
      </header>
      <div className={styles.dashboard}>
        <section className={styles.chatSection} id="assistant" aria-label="Chat with School Note">
          <span id="tasks" className={styles.tasksAnchor} />
          <LearningAssistant courseId="independent-study" courseTitle="Independent study" variant="embedded"/>
        </section>
      </div>
    </section>
  </main>;
}