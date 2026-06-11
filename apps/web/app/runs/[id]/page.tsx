import Link from "next/link";
import { notFound } from "next/navigation";

import { PlanViewer } from "@/components/PlanViewer";
import { ReportViewer } from "@/components/ReportViewer";
import { RunStatus } from "@/components/RunStatus";
import { SourceList } from "@/components/SourceList";
import { getResearchRun } from "@/lib/api";
import type { ResearchRunDetail } from "@/lib/types";

type Props = {
  params: Promise<{ id: string }>;
};

export default async function RunDetailPage({ params }: Props) {
  const { id } = await params;
  let run: ResearchRunDetail;

  try {
    run = await getResearchRun(id);
  } catch {
    notFound();
  }

  return (
    <div className="space-y-8">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <Link href="/runs" className="text-sm text-slate-600 hover:underline">
            返回历史
          </Link>
          <h1 className="mt-3 text-2xl font-semibold leading-tight text-slate-950">
            {run.question}
          </h1>
          <p className="mt-2 text-sm text-slate-500">
            {run.depth} · {new Date(run.created_at).toLocaleString()}
          </p>
        </div>
        <RunStatus status={run.status} />
      </div>

      {run.errors.length > 0 ? (
        <section className="rounded-lg border border-amber-200 bg-amber-50 p-4">
          <h2 className="text-sm font-semibold text-amber-900">运行提示</h2>
          <ul className="mt-2 space-y-1 text-sm text-amber-800">
            {run.errors.map((error) => (
              <li key={error}>{error}</li>
            ))}
          </ul>
        </section>
      ) : null}

      <PlanViewer plan={run.plan} />
      <SourceList
        searchResults={run.search_results}
        sources={run.sources}
        notes={run.notes}
      />
      <ReportViewer markdown={run.final_report_markdown} />
    </div>
  );
}
