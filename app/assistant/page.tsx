"use client";
import Link from "next/link";
import { BookOpen, ChevronLeft, CircleHelp, FileText, Home, Plus, Settings, Sparkles, Target, UserRound, WandSparkles } from "lucide-react";
import LearningAssistant from "@/components/learning-assistant";
import styles from "./assistant.module.css";

export default function AssistantPage() {
  return <main className={styles.app}>
    <aside className={styles.sidebar}>
      <Link href="/" className={styles.brand}><span className={styles.brandMark}><BookOpen size={17}/></span>School Note</Link>
      <div className={styles.profile}><span className={styles.profileAvatar}>F</span><span><strong>My study space</strong><small>Independent learning</small></span><ChevronLeft size={15} className={styles.collapseIcon}/></div>
      <nav className={styles.primaryNav} aria-label="Assistant navigation">
        <a href="#home" className={styles.activeNav}><Home size={16}/>Home</a><a href="#assistant"><Plus size={16}/>New Chat</a><a href="#tasks"><Target size={16}/>My Tasks</a>
      </nav>
      <div className={styles.sidebarDivider}/>
      <p className={styles.navLabel}>YOUR LEARNING</p>
      <nav className={styles.secondaryNav} aria-label="Learning navigation"><Link href="/courses"><BookOpen size={16}/>Browse courses</Link><Link href="/profile"><UserRound size={16}/>My profile</Link><a href="#help"><CircleHelp size={16}/>Help centre</a></nav>
      <div className={styles.sidebarBottom}><div className={styles.tipCard}><span className={styles.tipIcon}><Sparkles size={15}/></span><strong>A little progress adds up.</strong><p>Ask questions, explore ideas, and keep learning at your pace.</p></div><Link href="/profile" className={styles.settingsLink}><Settings size={16}/>Settings</Link></div>
    </aside>
    <section className={styles.main} id="home">
      <header className={styles.topbar}><span className={styles.breadcrumb}>Your workspace <span>/</span> Study assistant</span><Link href="/courses" className={styles.topbarLink}>Explore courses <BookOpen size={15}/></Link></header>
      <div className={styles.dashboard}>
        <div className={styles.welcome}><span className={styles.welcomeEyebrow}>YOUR PERSONAL STUDY SPACE</span><h1>Welcome to School Note <span>✦</span></h1><p>What would you like to learn today?</p></div>
        <div className={styles.overviewGrid}>
          <section className={styles.recentCard}><div className={styles.cardHeading}><span><FileText size={15}/> PICK UP WHERE YOU LEFT OFF</span><span className={styles.cardDots}>···</span></div><h2>Ready when you are.</h2><p>Start a fresh conversation or explore one of your courses.</p><a href="#assistant" className={styles.textLink}>Start learning <span>↗</span></a></section>
          <section className={styles.featureCard}><span className={styles.featureIcon}><WandSparkles size={18}/></span><span className={styles.featureLabel}>STUDY COMPANION</span><h2>Make tricky ideas click.</h2><p>Break topics down, get examples, and practise at your own pace.</p></section>
        </div>
        <section className={styles.suggestionsSection} id="tasks"><div className={styles.sectionHeading}><div><span className={styles.sectionKicker}>A GOOD PLACE TO START</span><h2>Suggested for you</h2></div><span className={styles.suggestionHint}>Choose a prompt to begin</span></div>
          <div className={styles.promptGrid}>
            <a href="#assistant" className={styles.promptCard}><span className={styles.promptIcon}><Sparkles size={17}/></span><span><strong>Explain a difficult topic</strong><small>Make a complex idea easier to understand</small></span><span className={styles.promptArrow}>↗</span></a>
            <a href="#assistant" className={styles.promptCard}><span className={styles.promptIcon}><Target size={17}/></span><span><strong>Plan my revision</strong><small>Build a simple plan for your next study session</small></span><span className={styles.promptArrow}>↗</span></a>
            <a href="#assistant" className={styles.promptCard}><span className={styles.promptIcon}><BookOpen size={17}/></span><span><strong>Give me a practice question</strong><small>Test your understanding with a new question</small></span><span className={styles.promptArrow}>↗</span></a>
          </div>
        </section>
        <section className={styles.chatSection} id="assistant"><div className={styles.chatHeading}><div><span className={styles.sectionKicker}>SCHOOL NOTE AI</span><h2>Ask School Note</h2></div><span className={styles.online}><i/> Ready to help</span></div><LearningAssistant courseId="independent-study" courseTitle="Independent study" variant="embedded"/></section>
        <footer className={styles.footer} id="help">School Note helps you understand, practise, and learn independently.</footer>
      </div>
    </section>
  </main>;
}