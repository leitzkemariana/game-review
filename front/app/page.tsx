"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { BrandLogo } from "@/components/BrandLogo";
import { obterToken } from "@/lib/api";

export default function HomePage() {
  const router = useRouter();

  useEffect(() => {
    const token = obterToken();
    router.replace(token ? "/dashboard" : "/login");
  }, [router]);

  return (
    <main className="flex flex-1 flex-col items-center justify-center bg-[#f0f4f9] p-6">
      <div className="flex flex-col items-center gap-4">
        <BrandLogo size="lg" />
        <div className="h-1 w-40 overflow-hidden rounded-full bg-[#e0e3e7]">
          <div className="h-full w-1/2 animate-pulse rounded-full bg-[#1a73e8]" />
        </div>
      </div>
    </main>
  );
}
