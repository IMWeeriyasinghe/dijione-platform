import { AppProviders, ThemeProvider } from "@dijione/design-system";
import type { Metadata } from "next";
import { Geist, Geist_Mono } from "next/font/google";
import "./globals.css";

const geistSans = Geist({
  variable: "--font-geist-sans",
  subsets: ["latin"],
});

const geistMono = Geist_Mono({
  variable: "--font-geist-mono",
  subsets: ["latin"],
});

export const metadata: Metadata = {
  title: "DijiOne — by Dijital Team",
  description: "The unified digital operating workspace for Dijital Team.",
};

// Anti-flash inline script: runs synchronously before first paint, before React
// hydrates, to set the correct data-theme attribute from the saved preference.
// Must be a string literal so the Server Component can inline it safely.
const ANTI_FLASH_SCRIPT = `(function(){try{var p=localStorage.getItem('dijione-theme-preference');var t=p==='dark'?'dark':p==='light'?'light':(window.matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light');document.documentElement.setAttribute('data-theme',t);}catch(e){}})();`;

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    // suppressHydrationWarning: data-theme is set by the anti-flash script before
    // React hydrates, so the server-rendered HTML and the hydrated DOM will differ
    // on this attribute. React's hydration warning is intentionally suppressed here
    // — this is the established pattern for preventing theme flashes.
    <html
      lang="en"
      suppressHydrationWarning
      className={`${geistSans.variable} ${geistMono.variable} h-full antialiased`}
    >
      {/* Anti-flash script must be first inside <head> to run before stylesheets paint. */}
      <head>
        {/* eslint-disable-next-line @next/next/no-sync-scripts */}
        <script dangerouslySetInnerHTML={{ __html: ANTI_FLASH_SCRIPT }} />
      </head>
      <body className="min-h-full flex flex-col bg-dt-background text-dt-text-primary">
        <ThemeProvider>
          <AppProviders>{children}</AppProviders>
        </ThemeProvider>
      </body>
    </html>
  );
}
