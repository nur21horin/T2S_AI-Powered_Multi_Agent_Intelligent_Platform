"use client";

<<<<<<< HEAD
import { createContext, useContext, useEffect, useMemo, useState } from "react";

type Theme = "light" | "dark";
type ThemeContextValue = { theme: Theme; toggleTheme: () => void };

const ThemeContext = createContext<ThemeContextValue | null>(null);
const THEME_STORAGE_KEY = "t2s-theme";

export function ThemeProvider({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  const [theme, setTheme] = useState<Theme>("dark");

  useEffect(() => {
    const currentTheme =
      document.documentElement.dataset.theme === "light" ? "light" : "dark";
    setTheme(currentTheme);
    document.documentElement.classList.add("theme-ready");
=======
import { createContext, useContext, useEffect, useState } from "react";

type Theme = "night" | "light";
const ThemeContext = createContext<{ theme: Theme; toggleTheme: () => void }>({
  theme: "night",
  toggleTheme: () => {},
});

export function ThemeProvider({ children }: { children: React.ReactNode }) {
  const [theme, setTheme] = useState<Theme>("night");

  useEffect(() => {
    const saved = window.localStorage.getItem("t2s-theme");
    const initial: Theme = saved === "light" ? "light" : "night";
    setTheme(initial);
    document.documentElement.dataset.theme = initial;
>>>>>>> origin/main
  }, []);

  function toggleTheme() {
    setTheme((current) => {
<<<<<<< HEAD
      const next = current === "dark" ? "light" : "dark";
      document.documentElement.dataset.theme = next;
      document.documentElement.style.colorScheme = next;
      try {
        window.localStorage.setItem(THEME_STORAGE_KEY, next);
      } catch {
        // The current page still changes theme when storage is unavailable.
      }
=======
      const next = current === "night" ? "light" : "night";
      document.documentElement.dataset.theme = next;
      window.localStorage.setItem("t2s-theme", next);
>>>>>>> origin/main
      return next;
    });
  }

<<<<<<< HEAD
  const value = useMemo(() => ({ theme, toggleTheme }), [theme]);
  return (
    <ThemeContext.Provider value={value}>{children}</ThemeContext.Provider>
  );
}

function SunIcon() {
  return (
    <svg
      aria-hidden="true"
      viewBox="0 0 24 24"
      fill="none"
      className="h-5 w-5"
      stroke="currentColor"
      strokeWidth="1.7"
      strokeLinecap="round"
    >
      <circle cx="12" cy="12" r="3.5" />
      <path d="M12 2.5v2M12 19.5v2M4.93 4.93l1.42 1.42m11.3 11.3 1.42 1.42M2.5 12h2m15 0h2M4.93 19.07l1.42-1.42m11.3-11.3 1.42-1.42" />
    </svg>
  );
}

function MoonIcon() {
  return (
    <svg
      aria-hidden="true"
      viewBox="0 0 24 24"
      fill="none"
      className="h-5 w-5"
      stroke="currentColor"
      strokeWidth="1.7"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <path d="M20.2 15.1A8.6 8.6 0 0 1 8.9 3.8 8.8 8.8 0 1 0 20.2 15.1Z" />
    </svg>
  );
}

export function ThemeToggle({ floating = false }: { floating?: boolean }) {
  const context = useContext(ThemeContext);
  if (!context)
    throw new Error("ThemeToggle must be used within ThemeProvider.");
  const { theme, toggleTheme } = context;
  const isLight = theme === "light";

=======
  return (
    <ThemeContext.Provider value={{ theme, toggleTheme }}>
      {children}
    </ThemeContext.Provider>
  );
}

export function ThemeToggle({ className = "" }: { className?: string }) {
  const { theme, toggleTheme } = useContext(ThemeContext);
>>>>>>> origin/main
  return (
    <button
      type="button"
      onClick={toggleTheme}
<<<<<<< HEAD
      aria-label={`Switch to ${isLight ? "dark" : "light"} mode`}
      title={`Switch to ${isLight ? "dark" : "light"} mode`}
      aria-pressed={isLight}
      className={`theme-toggle inline-flex h-10 w-10 shrink-0 items-center justify-center rounded-xl border border-white/10 text-amber-300 transition-colors hover:border-cyan-400/40 hover:bg-white/5 focus-visible:ring-2 focus-visible:ring-cyan-400 focus-visible:ring-offset-2 ${floating ? "theme-toggle-floating" : ""}`}
    >
      {isLight ? <SunIcon /> : <MoonIcon />}
    </button>
  );
}

export function GlobalThemeControls({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  return (
    <ThemeProvider>
      {children}
      <ThemeToggle floating />
    </ThemeProvider>
  );
}
=======
      aria-label={`Switch to ${theme === "night" ? "light" : "night"} mode`}
      title={`Switch to ${theme === "night" ? "light" : "night"} mode`}
      className={`theme-toggle ${className}`}
    >
      <span aria-hidden="true">{theme === "night" ? "N" : "L"}</span>
      <span>{theme === "night" ? "Light mode" : "Night mode"}</span>
    </button>
  );
}
>>>>>>> origin/main
