import type { Metadata } from "next";
import "@rainbow-me/rainbowkit/styles.css";
import "@fontsource/fira-code/400.css";
import "@fontsource/fira-code/600.css";
import "@fontsource/fira-sans/400.css";
import "@fontsource/fira-sans/700.css";
import "./globals.css";
import { Providers } from "@/app/providers";

export const metadata: Metadata = { title: "BestFX | GenLayer", description: "Execution quality inside the line." };
export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) { return <html lang="en"><body><Providers>{children}</Providers></body></html>; }
