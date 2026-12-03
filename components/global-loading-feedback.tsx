"use client";

import { useEffect, useState } from "react";
import { usePathname } from "next/navigation";

type PendingKind = "navigation" | "action" | "form";

export default function GlobalLoadingFeedback() {
  const pathname = usePathname();
  const [pending, setPending] = useState(false);

  useEffect(() => {
    let timeout: ReturnType<typeof setTimeout> | undefined;

    const show = (kind: PendingKind) => {
      setPending(true);
      if (timeout) clearTimeout(timeout);
      const duration = kind === "form" ? 15000 : kind === "navigation" ? 8000 : 1000;
      timeout = setTimeout(() => setPending(false), duration);
    };

    const handleClick = (event: MouseEvent) => {
      if (event.defaultPrevented || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
      const target = event.target;
      if (!(target instanceof Element)) return;

      const link = target.closest<HTMLAnchorElement>("a[href]");
      if (link) {
        if (link.target === "_blank" || link.hasAttribute("download") || link.getAttribute("aria-disabled") === "true") return;
        const destination = new URL(link.href, window.location.href);
        if (destination.origin !== window.location.origin) return;
        if (destination.pathname === window.location.pathname && destination.search === window.location.search && destination.hash) return;
        if (destination.href !== window.location.href) show("navigation");
        return;
      }

      const button = target.closest<HTMLButtonElement>("button, [role='button']");
      if (button && !button.disabled && button.getAttribute("aria-disabled") !== "true") show("action");
    };

    const handleSubmit = (event: Event) => {
      const form = event.target;
      if (form instanceof HTMLFormElement && !form.hasAttribute("data-no-global-loading")) show("form");
    };

    document.addEventListener("click", handleClick, true);
    document.addEventListener("submit", handleSubmit, true);
    return () => {
      document.removeEventListener("click", handleClick, true);
      document.removeEventListener("submit", handleSubmit, true);
      if (timeout) clearTimeout(timeout);
    };
  }, []);

  useEffect(() => {
    setPending(false);
  }, [pathname]);

  return (
    <div className={`global-loading-feedback${pending ? " is-visible" : ""}`} role="status" aria-live="polite" aria-label={pending ? "Loading" : undefined}>
      <span className="global-loading-feedback__bar" />
      <span className="global-loading-feedback__spinner" />
      <span className="global-loading-feedback__label">Loading…</span>
    </div>
  );
}
