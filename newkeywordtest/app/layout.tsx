import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "History Sessions Test",
  description: "Sessions 데이터 기반 문제 풀이 테스트",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="ko">
      <body>{children}</body>
    </html>
  );
}
