"use client";

import { useEffect } from "react";
import { workspaceLinks } from "./navigation";

function workspacePage(path: string) {
  return (
    workspaceLinks.some(([url]) => url === path) ||
    /^\/review\/[a-f0-9-]{36}(?:\/result)?$/.test(path)
  );
}

export function replacePage(destination: string) {
  const url = new URL(destination, location.href);
  if (
    url.origin !== location.origin ||
    !workspacePage(location.pathname) ||
    !workspacePage(url.pathname) ||
    !document.querySelector("main.app-shell, main.focus-shell") ||
    url.hash
  ) {
    location.replace(url.href);
    return;
  }
  history.replaceState(null, "", url.href);
  window.dispatchEvent(new Event("workspace-navigation"));
  window.scrollTo(0, 0);
}

// Keep workspace navigation in the current history entry. Native external
// links, downloads and explicit new-tab gestures retain browser behavior.
export default function SingleHistory() {
  useEffect(() => {
    const internal = (url: URL) =>
      url.origin === location.origin &&
      (!url.pathname.startsWith("/api/") ||
        url.pathname === "/api/v1/auth/login");

    function navigate(event: MouseEvent) {
      if (
        event.defaultPrevented ||
        event.button !== 0 ||
        event.metaKey ||
        event.ctrlKey ||
        event.shiftKey ||
        event.altKey
      )
        return;
      const link =
        event.target instanceof Element
          ? event.target.closest<HTMLAnchorElement>("a[href]")
          : null;
      if (
        !link ||
        link.hasAttribute("download") ||
        (link.target && link.target !== "_self")
      )
        return;
      const url = new URL(link.href);
      if (!internal(url)) return;
      event.preventDefault();
      replacePage(url.href);
    }

    function submit(event: SubmitEvent) {
      const form = event.target;
      if (event.defaultPrevented || !(form instanceof HTMLFormElement)) return;
      if (form.method !== "get" || (form.target && form.target !== "_self"))
        return;
      const url = new URL(form.action, location.href);
      if (!internal(url)) return;
      const params = new URLSearchParams();
      for (const [key, value] of new FormData(form, event.submitter)) {
        if (typeof value === "string") params.append(key, value);
      }
      url.search = params.toString();
      event.preventDefault();
      replacePage(url.href);
    }

    document.addEventListener("click", navigate);
    document.addEventListener("submit", submit);
    return () => {
      document.removeEventListener("click", navigate);
      document.removeEventListener("submit", submit);
    };
  }, []);
  return null;
}
