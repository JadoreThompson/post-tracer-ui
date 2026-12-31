import type { Metadata } from "next";
import { Suspense } from "react";
import { Geist_Mono } from "next/font/google";
import { Providers } from "@/components/providers";
import { ThemeScript } from "@/components/theme-script";
import "./globals.css";

const mono = Geist_Mono({ variable: "--font-mono", subsets: ["latin"] });

export const metadata: Metadata = {
  title: "Post Tracer",
  description: "Track social posts across campaigns",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    // The theme script sets palette variables and data-* attributes before hydration.
    <html
      lang="en"
      className={mono.variable}
      data-scrollbars="off"
      data-caps="none"
      data-variant="soft"
      suppressHydrationWarning
    >
      <head>
        <ThemeScript />
      </head>
      <body>
        <Suspense fallback={<div className="boot">◆ post tracer</div>}>
          <Providers>{children}</Providers>
        </Suspense>
      </body>
    </html>
  );
}
