"use client";

import { THEME_KEY } from "@/lib/settings";

// Applies the last-used palette before the first paint, so a saved theme never
// flashes the default one. React re-applies it after hydration (lib/settings.tsx).
const SCRIPT = `try{var t=JSON.parse(localStorage.getItem(${JSON.stringify(THEME_KEY)})||"null");if(t){var r=document.documentElement;for(var k in t.vars)r.style.setProperty(k,t.vars[k]);for(var d in t.data)r.dataset[d]=t.data[d];r.style.colorScheme=t.scheme}}catch(e){}`;

/** `text/plain` on the client so React doesn't warn about rendering a script. */
export function ThemeScript() {
  return (
    <script
      type={typeof window === "undefined" ? "text/javascript" : "text/plain"}
      suppressHydrationWarning
      dangerouslySetInnerHTML={{ __html: SCRIPT }}
    />
  );
}
