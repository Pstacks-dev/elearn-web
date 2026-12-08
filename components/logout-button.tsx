"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import styles from "./logout-button.module.css";

export default function LogoutButton({ className }: { className: string }) {
  const router = useRouter();
  const [pending, setPending] = useState(false);
  const [error, setError] = useState("");

  async function logOut() {
    if (pending) return;
    setPending(true);
    setError("");

    try {
      const response = await fetch("/api/auth/logout", { method: "POST" });
      if (!response.ok) {
        const result: unknown = await response.json().catch(() => null);
        const message = typeof result === "object" && result !== null &&
            "message" in result && typeof result.message === "string"
          ? result.message
          : `Unable to log out (${response.status}).`;
        throw new Error(message);
      }
      router.replace("/");
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Unable to log out.");
    } finally {
      setPending(false);
    }
  }

  return (
    <>
      <button className={className} type="button" onClick={() => void logOut()} disabled={pending} aria-busy={pending}>
        {pending ? "Logging out…" : "Log out"}
      </button>
      {error ? <span className={styles.error} role="alert">{error}</span> : null}
    </>
  );
}
