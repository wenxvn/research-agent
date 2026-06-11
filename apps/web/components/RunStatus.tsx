import type { ResearchStatus } from "@/lib/types";

const styles: Record<ResearchStatus, string> = {
  running: "border-blue-200 bg-blue-50 text-blue-700",
  completed: "border-emerald-200 bg-emerald-50 text-emerald-700",
  failed: "border-red-200 bg-red-50 text-red-700"
};

export function RunStatus({ status }: { status: ResearchStatus }) {
  return (
    <span
      className={`inline-flex items-center rounded-md border px-2 py-1 text-xs font-medium ${styles[status]}`}
    >
      {status}
    </span>
  );
}
