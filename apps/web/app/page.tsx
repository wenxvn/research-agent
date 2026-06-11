import Link from "next/link";

import { ResearchForm } from "@/components/ResearchForm";

export default function HomePage() {
  return (
    <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_320px]">
      <section>
        <div className="mb-5">
          <h1 className="text-3xl font-semibold tracking-normal text-slate-950">
            Research Agent
          </h1>
          <p className="mt-2 max-w-2xl text-sm leading-6 text-slate-600">
            输入一个问题，生成带引用的研究报告。
          </p>
        </div>
        <ResearchForm />
      </section>

      <aside className="space-y-4">
        <div className="rounded-lg border border-line bg-white p-4">
          <h2 className="text-sm font-semibold text-slate-950">V0.1 范围</h2>
          <ul className="mt-3 space-y-2 text-sm leading-6 text-slate-600">
            <li>个人研究员 Agent</li>
            <li>同步执行 research run</li>
            <li>SQLite 保存历史</li>
            <li>默认 mock search</li>
          </ul>
        </div>
        <Link
          href="/runs"
          className="block rounded-lg border border-line bg-white p-4 text-sm font-medium text-slate-950 hover:border-slate-400"
        >
          查看历史研究任务
        </Link>
      </aside>
    </div>
  );
}
