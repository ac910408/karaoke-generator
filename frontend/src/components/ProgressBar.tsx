interface ProgressBarProps {
  value: number;
  tone?: "accent" | "mint";
  height?: "sm" | "md";
}

export function ProgressBar({ value, tone = "accent", height = "md" }: ProgressBarProps) {
  const clamped = Math.min(100, Math.max(0, value));
  const gradient =
    tone === "mint"
      ? "from-mint to-emerald-300"
      : "from-accent-strong to-accent-soft";

  return (
    <div
      className={`relative w-full overflow-hidden rounded-full bg-white/8 ${
        height === "md" ? "h-2" : "h-1.5"
      }`}
      role="progressbar"
      aria-valuenow={Math.round(clamped)}
      aria-valuemin={0}
      aria-valuemax={100}
    >
      <div
        className={`absolute inset-y-0 left-0 rounded-full bg-linear-to-r ${gradient} transition-[width] duration-300 ease-out`}
        style={{ width: `${clamped}%` }}
      />
    </div>
  );
}
