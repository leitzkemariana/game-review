"use client";

import type { InputHTMLAttributes, ReactNode } from "react";

interface FormFieldProps extends InputHTMLAttributes<HTMLInputElement> {
  id: string;
  label: string;
  error?: string | null;
  helperText?: string;
  prefixText?: string;
  rightAdornment?: ReactNode;
}

export function FormField({
  id,
  label,
  error,
  helperText,
  prefixText,
  rightAdornment,
  className = "",
  ...inputProps
}: FormFieldProps) {
  const temErro = Boolean(error);

  return (
    <div className="space-y-1.5">
      <label
        htmlFor={id}
        className="block text-[13px] font-medium text-[#3c4043]"
      >
        {label}
      </label>

      <div
        className={`relative flex items-center rounded-lg border bg-white transition-colors ${
          temErro
            ? "border-[#d93025] ring-1 ring-[#d93025]/20"
            : "border-[#dadce0] hover:border-[#bdc1c6] focus-within:border-[#1a73e8] focus-within:ring-2 focus-within:ring-[#1a73e8]/15"
        }`}
      >
        {prefixText && (
          <span className="pl-3.5 pr-0.5 text-[14px] text-[#5f6368] select-none">
            {prefixText}
          </span>
        )}
        <input
          id={id}
          aria-invalid={temErro}
          aria-describedby={temErro ? `${id}-error` : helperText ? `${id}-helper` : undefined}
          className={`w-full bg-transparent py-2.5 text-[14px] text-[#202124] placeholder:text-[#80868b] focus:outline-none ${
            prefixText ? "pl-0.5" : "pl-3.5"
          } ${rightAdornment ? "pr-11" : "pr-3.5"} ${className}`}
          {...inputProps}
        />
        {rightAdornment && (
          <div className="absolute right-2 flex items-center">{rightAdornment}</div>
        )}
      </div>

      {temErro ? (
        <p
          id={`${id}-error`}
          role="alert"
          className="flex items-start gap-1.5 text-[12px] leading-4 text-[#d93025]"
        >
          <svg
            className="mt-0.5 h-3.5 w-3.5 shrink-0"
            viewBox="0 0 20 20"
            fill="currentColor"
            aria-hidden="true"
          >
            <path
              fillRule="evenodd"
              d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7 4a1 1 0 11-2 0 1 1 0 012 0zm-1-9a1 1 0 00-1 1v4a1 1 0 102 0V6a1 1 0 00-1-1z"
              clipRule="evenodd"
            />
          </svg>
          <span>{error}</span>
        </p>
      ) : helperText ? (
        <p id={`${id}-helper`} className="text-[12px] leading-4 text-[#5f6368]">
          {helperText}
        </p>
      ) : null}
    </div>
  );
}
