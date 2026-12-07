interface BrandLogoProps {
  size?: "sm" | "md" | "lg";
}

export function BrandLogo({ size = "md" }: BrandLogoProps) {
  const iconSize = size === "sm" ? 24 : size === "lg" ? 36 : 28;
  const textClass =
    size === "sm"
      ? "text-[18px]"
      : size === "lg"
      ? "text-[24px]"
      : "text-[21px]";

  return (
    <div className="inline-flex items-center gap-2.5 select-none">
      <svg
        width={iconSize}
        height={iconSize}
        viewBox="0 0 32 32"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        aria-hidden="true"
      >
        <rect x="2" y="2" width="28" height="28" rx="8" fill="#F0F4F9" />
        <path
          d="M16 6.5L18.75 12.2L25 13.05L20.45 17.4L21.55 23.6L16 20.65V6.5Z"
          fill="#4285F4"
        />
        <path
          d="M16 6.5L13.25 12.2L7 13.05L11.55 17.4L10.45 23.6L16 20.65V6.5Z"
          fill="#FBBC04"
        />
        <circle cx="10" cy="9.5" r="2" fill="#EA4335" />
        <circle cx="22.5" cy="22.5" r="2" fill="#34A853" />
      </svg>
      <span
        className={`font-display tracking-[-0.02em] leading-none ${textClass}`}
      >
        <span className="font-semibold text-[#202124]">Game</span>
        <span className="font-normal text-[#5f6368]">Review</span>
      </span>
    </div>
  );
}
