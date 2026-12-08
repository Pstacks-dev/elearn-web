"use client";

import Link from "next/link";
import { ArrowLeft, ArrowRight, Check, Circle, GraduationCap, LockKeyhole, Mail, RefreshCw, UserRound } from "lucide-react";
import { useState, type FormEvent } from "react";
import { getSecondarySchoolImage, getSecondarySchoolImageAlt } from "@/lib/course-images";
import styles from "./auth-form.module.css";

type AuthMode = "login" | "signup";
type FormState = "idle" | "loading" | "resending" | "error" | "success";
type AuthFormProps = { mode: AuthMode };
type FieldName = "name" | "classLevel" | "email" | "password" | "code";

type ApiResult = { message?: string; error?: string; challengeToken?: string };

const emailPattern = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
const classLevels = ["JSS1", "JSS2", "JSS3", "SS1", "SS2", "SS3"] as const;

export default function AuthForm({ mode }: AuthFormProps) {
  const [formState, setFormState] = useState<FormState>("idle");
  const [message, setMessage] = useState("");
  const [stage, setStage] = useState<"credentials" | "verify">("credentials");
  const [challengeToken, setChallengeToken] = useState("");
  const [challengeEmail, setChallengeEmail] = useState("");
  const [name, setName] = useState("");
  const [classLevel, setClassLevel] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [code, setCode] = useState("");
  const [touched, setTouched] = useState<Record<FieldName, boolean>>({ name: false, classLevel: false, email: false, password: false, code: false });
  const [attempted, setAttempted] = useState(false);
  const isSignup = mode === "signup";
  const normalizedName = name.trim().replace(/\s+/g, " ");
  const normalizedEmail = email.trim().toLowerCase();
  const emailValid = normalizedEmail.length <= 254 && emailPattern.test(normalizedEmail);
  const nameValid = normalizedName.length >= 2 && normalizedName.length <= 120;
  const classLevelValid = classLevels.some((level) => level === classLevel);
  const passwordRequirements = [
    { label: "At least 8 characters", valid: password.length >= 8 },
    { label: "One uppercase letter", valid: /[A-Z]/.test(password) },
    { label: "One lowercase letter", valid: /[a-z]/.test(password) },
    { label: "One number", valid: /\d/.test(password) },
    { label: "No more than 200 characters", valid: password.length <= 200 },
  ];
  const passwordValid = password.length >= 8 && password.length <= 200 && (!isSignup || passwordRequirements.slice(1, 4).every((item) => item.valid));
  const codeValid = /^\d{6}$/.test(code);
  const formValid = stage === "verify"
    ? codeValid
    : emailValid && passwordValid && (!isSignup || (nameValid && classLevelValid));
  const busy = formState === "loading" || formState === "resending";

  function markTouched(field: FieldName) {
    setTouched((previous) => ({ ...previous, [field]: true }));
  }
  function clearMessageOnEdit() {
    if (formState === "error" || formState === "success") {
      setFormState("idle");
      setMessage("");
    }
  }

  function showError(field: FieldName) {
    return attempted || touched[field];
  }

  const nameError = normalizedName.length === 0
    ? "Name is required."
    : normalizedName.length < 2
      ? "Use at least 2 characters."
      : normalizedName.length > 120
        ? "Name must be 120 characters or fewer."
        : "";
  const classLevelError = classLevelValid ? "" : "Choose your current class level.";
  const emailError = normalizedEmail.length === 0
    ? "Email address is required."
    : normalizedEmail.length > 254
      ? "Email must be 254 characters or fewer."
      : !emailPattern.test(normalizedEmail)
        ? "Enter a valid email address."
        : "";
  const passwordError = password.length === 0
    ? "Password is required."
    : password.length < 8
      ? "Use at least 8 characters."
      : password.length > 200
        ? "Password must be 200 characters or fewer."
        : isSignup && !passwordRequirements.slice(1, 4).every((item) => item.valid)
          ? "Meet the remaining password requirements."
        : "";
  const codeError = code.length > 0 && !codeValid ? "Enter all 6 digits." : "";

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setAttempted(true);
    if (!emailValid || !passwordValid || (isSignup && (!nameValid || !classLevelValid))) return;
    setFormState("loading");
    setMessage("");

    const payload = {
      ...(isSignup ? { name: normalizedName, classLevel } : {}),
      email: normalizedEmail,
      password,
    };

    try {
      const response = await fetch(`/api/auth/${mode}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const result = await response.json().catch(() => ({})) as ApiResult;

      if (response.status === 202 && result.challengeToken) {
        setChallengeToken(result.challengeToken);
        setChallengeEmail(payload.email);
        setPassword("");
        setStage("verify");
        setFormState("success");
        setMessage(
          result.message ?? (isSignup
            ? "A verification code has been sent to your email. Enter it below to finish creating your account."
            : "A verification code was sent to your email.")
        );
        return;
      }

      if (!response.ok) {
        setFormState("error");
        setMessage(result.message ?? result.error ?? (response.status === 503
          ? "Authentication is not connected yet. Start the Node API and check its configuration."
          : "We couldn’t complete that request. Check your details and try again."));
        return;
      }

      if (isSignup) {
        setPassword("");
        setFormState("success");
        setMessage(result.message ?? "Your account was created. You can now log in.");
        return;
      }

      window.location.assign("/courses");
    } catch {
      setFormState("error");
      setMessage("Could not reach the authentication service. Check that your Node API is running.");
    }
  }

  async function handleVerify(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setAttempted(true);
    if (!codeValid) return;
    setFormState("loading");
    setMessage("");

    try {
      const response = await fetch("/api/auth/verify-2fa", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ challengeToken, code }),
      });
      const result = await response.json().catch(() => ({})) as ApiResult;
      if (!response.ok) {
        setFormState("error");
        setMessage(result.message ?? "That code could not be verified. Try again.");
        return;
      }
      window.location.assign("/courses");
    } catch {
      setFormState("error");
      setMessage("Could not reach the authentication service. Try again.");
    }
  }

  async function handleResend() {
    setFormState("resending");
    setMessage("");
    try {
      const response = await fetch("/api/auth/resend-2fa", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ challengeToken }),
      });
      const result = await response.json().catch(() => ({})) as ApiResult;
      if (!response.ok) {
        setFormState("error");
        setMessage(result.message ?? "Could not resend the code. Try again later.");
        return;
      }
      if (result.challengeToken) setChallengeToken(result.challengeToken);
      setFormState("success");
      setMessage(result.message ?? "A new verification code was sent.");
    } catch {
      setFormState("error");
      setMessage("Could not reach the authentication service. Try again.");
    }
  }

  function useDifferentAccount() {
    setStage("credentials");
    setChallengeToken("");
    setChallengeEmail("");
    setPassword("");
    setCode("");
    setMessage("");
    setFormState("idle");
  }

  return (
    <main className={`${styles.page} ${mode === "login" ? styles.loginPage : ""}`}>
      <header className={styles.header}>
        <Link href="/" className={styles.brand} aria-label="School Note home">
          <span className={styles.brandMark} aria-hidden="true"><i /><i /><i /><i /></span>
          <span>School Note</span>
        </Link>
        <Link href="/courses" className={styles.backLink}><ArrowLeft size={15} /> Browse courses</Link>
      </header>

      <section className={styles.authLayout} aria-labelledby="auth-title">
        <div className={styles.formPanel}>
          <p className={styles.eyebrow}>{isSignup ? "STUDENT REGISTRATION" : "STUDENT SIGN IN"}</p>
          <h1 id="auth-title">{stage === "verify" ? "Verify your email." : isSignup ? "Create your account." : "Log in to School Note."}</h1>
          <p className={styles.intro}>
            {stage === "verify"
              ? `Enter the six-digit verification code sent to ${challengeEmail}. It expires in 10 minutes.`
              : isSignup
                ? "Create an account to access courses, lessons, and assessments."
                : "Sign in to open your courses and lessons."}
          </p>

          {isSignup && stage === "credentials" && formState === "success" ? (
            <div className={styles.signupSuccess}>
              <p className={styles.successMessage} role="status">{message || "Your account was created."}</p>
              <Link href="/login" className={styles.submitButton}>Go to log in <ArrowRight size={16} /></Link>
            </div>
          ) : (
          <>
          <form className={styles.form} noValidate onSubmit={stage === "verify" ? handleVerify : handleSubmit}>
            {stage === "verify" ? (
              <div className={styles.field}>
                <label htmlFor="email-code">Email verification code</label>
                <span className={styles.inputWrap}><Mail size={17} strokeWidth={1.8} /><input id="email-code" name="code" type="text" inputMode="numeric" autoComplete="one-time-code" value={code} maxLength={16} placeholder="000000" aria-label="Six-digit email code" aria-invalid={showError("code") && !codeValid} aria-describedby="code-count code-error" onChange={(event) => { setCode(event.target.value.replace(/\D/g, "").slice(0, 6)); clearMessageOnEdit(); }} onBlur={() => markTouched("code")} /></span>
                <span className={styles.fieldMeta}><span id="code-error">{showError("code") && !codeValid ? (codeError || "Enter the six-digit code.") : "Enter the 6-digit code from your email."}</span><span id="code-count">{code.length}/6</span></span>
              </div>
            ) : isSignup ? (
              <>
              <div className={styles.field}>
                <label htmlFor="account-name">Name</label>
                <span className={styles.inputWrap}><UserRound size={17} strokeWidth={1.8} /><input id="account-name" name="name" type="text" autoComplete="name" value={name} maxLength={120} placeholder="Your name" aria-invalid={showError("name") && !nameValid} aria-describedby="name-count name-error" onChange={(event) => { setName(event.target.value); clearMessageOnEdit(); }} onBlur={() => { setName((value) => value.trim().replace(/\s+/g, " ")); markTouched("name"); }} /></span>
                <span className={styles.fieldMeta}><span id="name-error" className={showError("name") && nameError ? styles.inlineError : ""}>{showError("name") && nameError ? nameError : "Use the name you want shown on your learning account."}</span><span id="name-count">{name.length}/120</span></span>
              </div>
              <div className={styles.field}>
                <label htmlFor="account-class-level">Current class</label>
                <span className={styles.inputWrap}>
                  <GraduationCap size={17} strokeWidth={1.8} aria-hidden="true" />
                  <select
                    id="account-class-level"
                    name="classLevel"
                    value={classLevel}
                    required
                    aria-invalid={showError("classLevel") && !classLevelValid}
                    aria-describedby="class-level-error"
                    onChange={(event) => {
                      setClassLevel(event.target.value);
                      clearMessageOnEdit();
                    }}
                    onBlur={() => markTouched("classLevel")}
                  >
                    <option value="">Choose your class</option>
                    {classLevels.map((level) => <option value={level} key={level}>{level}</option>)}
                  </select>
                </span>
                <span id="class-level-error" className={`${styles.fieldMeta} ${showError("classLevel") && classLevelError ? styles.inlineError : ""}`}>
                  {showError("classLevel") && classLevelError
                    ? classLevelError
                    : "You can update this later from your profile."}
                </span>
              </div>
              </>
            ) : null}
            {stage === "credentials" ? (
              <>
                <div className={styles.field}>
                  <label htmlFor="account-email">Email address</label>
                  <span className={styles.inputWrap}><Mail size={17} strokeWidth={1.8} /><input id="account-email" name="email" type="email" autoComplete="email" value={email} maxLength={254} placeholder="you@example.com" aria-invalid={showError("email") && Boolean(emailError)} aria-describedby="email-count email-error" onChange={(event) => { setEmail(event.target.value); clearMessageOnEdit(); }} onBlur={() => { setEmail((value) => value.trim().toLowerCase()); markTouched("email"); }} /></span>
                  <span className={styles.fieldMeta}><span id="email-error" className={showError("email") && emailError ? styles.inlineError : ""}>{showError("email") && emailError ? emailError : isSignup ? "We’ll send an account verification code to this address." : "Use the email address on your learning account."}</span><span id="email-count">{email.length}/254</span></span>
                </div>
                <div className={styles.field}>
                  <label htmlFor="account-password">Password</label>
                  <span className={styles.inputWrap}><LockKeyhole size={17} strokeWidth={1.8} /><input id="account-password" name="password" type="password" autoComplete={isSignup ? "new-password" : "current-password"} value={password} maxLength={200} placeholder={isSignup ? "Create a password" : "Your password"} aria-invalid={showError("password") && Boolean(passwordError)} aria-describedby="password-count password-error" onChange={(event) => { setPassword(event.target.value); clearMessageOnEdit(); }} onBlur={() => markTouched("password")} /></span>
                  <span className={styles.fieldMeta}><span id="password-error" className={showError("password") && passwordError ? styles.inlineError : ""}>{showError("password") && passwordError ? passwordError : isSignup ? "Use the checklist below to make a strong password." : "Enter your account password."}</span><span id="password-count">{password.length}/200</span></span>
                  {isSignup ? (
                    <>
                    <p id="password-requirements-title" className={styles.rulesTitle}>Password requirements</p>
                    <ul className={styles.passwordChecklist} aria-labelledby="password-requirements-title">
                      {passwordRequirements.map((requirement) => (
                        <li className={requirement.valid ? styles.requirementMet : styles.requirementMissing} key={requirement.label}>
                          {requirement.valid ? <Check size={14} aria-hidden="true" /> : <Circle size={14} aria-hidden="true" />}
                          {requirement.label}
                        </li>
                      ))}
                    </ul>
                    </>
                  ) : null}
                </div>
              </>
            ) : null}

            {message ? <p className={formState === "error" ? styles.errorMessage : styles.successMessage} role={formState === "error" ? "alert" : "status"}>{message}</p> : null}

            {!message && formState !== "loading" && formState !== "resending" ? (
              <p className={formValid ? styles.formReady : styles.formHint} role="status">
                {formValid ? (stage === "verify" ? "Code is ready to verify." : "Required fields are complete.") : stage === "verify" ? "Enter all 6 digits to verify your email." : "Complete the required fields."}
              </p>
            ) : null}

            <button className={styles.submitButton} type="submit" disabled={!formValid || busy || (isSignup && stage === "credentials" && formState === "success")}>
              {formState === "loading"
                ? <><span className={`${styles.loadingSkeleton} ${styles.submitSkeleton} shimmer-skeleton`} aria-hidden="true" /> {stage === "verify" ? "Verifying code…" : isSignup ? "Creating account…" : "Checking details…"}</>
                : formState === "resending"
                  ? <><span className={`${styles.loadingSkeleton} ${styles.submitSkeleton} shimmer-skeleton`} aria-hidden="true" /> Sending a new code…</>
                : isSignup && stage === "credentials" && formState === "success"
                  ? <>Account created <Check size={16} /></>
                : <>{stage === "verify" ? "Verify code" : isSignup ? "Create account" : "Continue"} <ArrowRight size={16} /></>}
            </button>
            {busy ? <p className={styles.pendingState} role="status"><span className={`${styles.loadingSkeleton} shimmer-skeleton`} aria-hidden="true" /> Working securely…</p> : null}
          </form>

          {stage === "verify" ? (
            <div className={styles.verifyActions}>
              <button type="button" onClick={handleResend} disabled={busy}><RefreshCw size={14} /> Resend code</button>
              <button type="button" onClick={useDifferentAccount}>Use a different email</button>
            </div>
          ) : null}

          <p className={styles.switchMode}>
            {isSignup ? "Already have an account? " : "New to School Note? "}
            <Link href={isSignup ? "/login" : "/signup"}>{isSignup ? "Log in" : "Create an account"}</Link>
          </p>
          </>
          )}
        </div>

        <aside className={styles.sidePanel}>
          <img className={styles.schoolPhoto} src={getSecondarySchoolImage("auth")} alt={getSecondarySchoolImageAlt("auth")} />
          <span className={styles.panelIcon}><LockKeyhole size={20} strokeWidth={1.7} /></span>
          <p className={styles.sideEyebrow}>SECONDARY SCHOOL LEARNING</p>
          <h2>Courses, lessons, and assessments.</h2>
          <p>Browse the course library before or after signing in.</p>
          <Link href="/courses" className={styles.sideLink}>Open course library <ArrowRight size={15} /></Link>
        </aside>
      </section>

      <footer className={styles.footer}><span>School Note</span><span>Course access</span></footer>
    </main>
  );
}
