"use client";

import Link from "next/link";
import { useState, type FormEvent } from "react";
import { ArrowLeft, ArrowRight, LockKeyhole, Mail, ShieldCheck } from "lucide-react";
import { getAdminImage, getAdminImageAlt } from "@/lib/course-images";
import styles from "../auth-form.module.css";

type AuthResponse = {
  message?: string;
  user?: { role?: string };
};

export default function AdminLoginForm() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [message, setMessage] = useState("");
  const [submitting, setSubmitting] = useState(false);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSubmitting(true);
    setMessage("");

    try {
      const login = await fetch("/api/auth/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email: email.trim().toLowerCase(), password }),
      });
      const loginResult = await login.json().catch(() => ({})) as AuthResponse;
      if (!login.ok) {
        setMessage(loginResult.message ?? "Sign-in failed. Check your details and try again.");
        return;
      }

      const session = await fetch("/api/auth/me", { cache: "no-store" });
      const sessionResult = await session.json().catch(() => ({})) as AuthResponse;
      if (!session.ok || !sessionResult.user) {
        setMessage(sessionResult.message ?? "Could not verify the administrator session.");
        return;
      }
      if (sessionResult.user.role !== "admin") {
        await fetch("/api/auth/logout", { method: "POST" });
        setMessage("This account does not have administrator access.");
        return;
      }

      window.location.replace("/admin");
    } catch {
      setMessage("Could not reach the authentication service. Try again.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <main className={`${styles.page} ${styles.loginPage}`}>
      <header className={styles.header}>
        <Link href="/" className={styles.brand} aria-label="School Note home">
          <span className={styles.brandMark} aria-hidden="true"><i /><i /><i /><i /></span>
          <span>School Note</span>
        </Link>
        <Link href="/courses" className={styles.backLink}><ArrowLeft size={15} /> Browse courses</Link>
      </header>
      <section className={styles.authLayout} aria-labelledby="admin-login-title">
        <div className={styles.formPanel}>
          <p className={styles.eyebrow}>SECURE ADMINISTRATION</p>
          <h1 id="admin-login-title">Administrator sign in.</h1>
          <p className={styles.intro}>Sign in to manage courses, learners, feedback, and assistant conversations.</p>
          <form className={styles.form} onSubmit={submit}>
            <div className={styles.field}>
              <label htmlFor="admin-email">Email address</label>
              <span className={styles.inputWrap}>
                <Mail size={17} strokeWidth={1.8} aria-hidden="true" />
                <input
                  id="admin-email"
                  name="email"
                  type="email"
                  autoComplete="username"
                  value={email}
                  onChange={(event) => setEmail(event.target.value)}
                  required
                  maxLength={254}
                />
              </span>
            </div>
            <div className={styles.field}>
              <label htmlFor="admin-password">Password</label>
              <span className={styles.inputWrap}>
                <LockKeyhole size={17} strokeWidth={1.8} aria-hidden="true" />
                <input
                  id="admin-password"
                  name="password"
                  type="password"
                  autoComplete="current-password"
                  value={password}
                  onChange={(event) => setPassword(event.target.value)}
                  required
                  maxLength={200}
                />
              </span>
            </div>
            {message && <p className={styles.errorMessage} role="alert">{message}</p>}
            <button className={styles.submitButton} type="submit" disabled={submitting}>
              {submitting ? "Verifying…" : <>Sign in to admin <ArrowRight size={16} /></>}
            </button>
          </form>
          <p className={styles.switchMode}>Not an administrator? <Link href="/login">Sign in as a learner</Link></p>
        </div>
        <aside className={styles.sidePanel}>
          <img className={styles.schoolPhoto} src={getAdminImage()} alt={getAdminImageAlt()} />
          <span className={styles.panelIcon}><ShieldCheck size={20} strokeWidth={1.7} /></span>
          <p className={styles.sideEyebrow}>SECURE ADMINISTRATION</p>
          <h2>Manage School Note.</h2>
          <p>Keep courses, learners, and support resources organized in one place.</p>
          <Link href="/courses" className={styles.sideLink}>Browse course library <ArrowRight size={15} /></Link>
        </aside>
      </section>
      <footer className={styles.footer}><span>School Note</span><span>Administrator access</span></footer>
    </main>
  );
}
