import type { Metadata } from "next";
import { Geist, Geist_Mono } from "next/font/google";
import { GlobalThemeControls } from "@/components/ThemeProvider";
import "./globals.css";
import { ThemeProvider } from "../components/ThemeProvider";

const geistSans = Geist({
  variable: "--font-geist-sans",
  subsets: ["latin"],
});

const geistMono = Geist_Mono({
  variable: "--font-geist-mono",
  subsets: ["latin"],
});

const themeBootstrap = `(() => {
  let theme = "dark";
  try {
    const saved = localStorage.getItem("t2s-theme");
    theme = saved === "light" || saved === "dark"
      ? saved
      : (window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
  } catch {
    theme = window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
  }
  document.documentElement.dataset.theme = theme;
  document.documentElement.style.colorScheme = theme;
})();`;

export const metadata: Metadata = {
  title: "T2S | Talent to Skill",
  description: "Discover your potential. Build your future with T2S.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html
      lang="en"
      className={`${geistSans.variable} ${geistMono.variable} h-full antialiased`}
      suppressHydrationWarning
    >
<<<<<<< HEAD
      <head>
        <script dangerouslySetInnerHTML={{ __html: themeBootstrap }} />
      </head>
      <body className="min-h-full flex flex-col">
        <GlobalThemeControls>{children}</GlobalThemeControls>
=======
      <body className="min-h-full flex flex-col">
        <ThemeProvider>{children}</ThemeProvider>
>>>>>>> origin/main
      </body>
    </html>
  );
}
