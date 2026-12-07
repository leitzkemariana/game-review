import type { Metadata } from "next";
import { Inter, Plus_Jakarta_Sans } from "next/font/google";
import "./globals.css";

const inter = Inter({
  variable: "--font-inter",
  subsets: ["latin"],
  display: "swap",
});

const plusJakarta = Plus_Jakarta_Sans({
  variable: "--font-display",
  subsets: ["latin"],
  display: "swap",
});

export const metadata: Metadata = {
  title: "GameReview — Reviews de Jogos",
  description:
    "Sistema de review de jogos com interface limpa e moderna para avaliar, organizar e descobrir jogos.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html
      lang="pt-BR"
      className={`${inter.variable} ${plusJakarta.variable} h-full antialiased`}
    >
      <body className="min-h-full bg-[#f8f9fa] text-[#202124] flex flex-col font-sans selection:bg-[#d2e3fc] selection:text-[#174ea6]">
        {children}
      </body>
    </html>
  );
}
