import Link from "next/link";

import { RunStatus } from "@/components/RunStatus";
import { listResearchRuns } from "@/lib/api";
import type { ResearchRunListItem } from "@/lib/types";

export default async function RunsPage() {
  let runs: ResearchRunListItem[] = [];
  let error: string | null = null;

  try {
    runs = await listResearchRuns();
  } catch (err) {
    error = err instanceof Error ? err.message : "无法读取历史任务。";
  }

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold text-slate-950">历史研究任务</h1>
          <p className="mt-1 text-sm text-slate-600">
            所有 research runs 都保存在后端 SQLite 中。
          </p>
        </div>
        <Link
          href="/"
          className="rounded-md border border-line bg-white px-3 py-2 text-sm font-medium text-slate-800 hover:border-slate-400"
        >
          新研究
        </Link>
      </div>

      {error ? (
        <div className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">
          {error}
        </div>
      ) : null}

      {!error && runs.length === 0 ? (
        <div className="rounded-lg border border-line bg-white p-8 text-center text-sm text-slate-600">
          还没有研究任务。
        </div>
      ) : null}

      <div className="space-y-3">
        {runs.map((run) => (
          <Link
            href={`/runs/${run.id}`}
            key={run.id}
            className="block rounded-lg border border-line bg-white p-4 hover:border-slate-400"
          >
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <h2 className="text-sm font-semibold text-slate-950">
                  {run.question}
                </h2>
                <p className="mt-2 text-xs text-slate-500">
                  {run.depth} · {new Date(run.created_at).toLocaleString()}
                </p>
              </div>
              <RunStatus status={run.status} />
            </div>
          </Link>
        ))}
      </div>
    </div>
  );
}
