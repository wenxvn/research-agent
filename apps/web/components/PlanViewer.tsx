import type { ResearchPlan } from "@/lib/types";

export function PlanViewer({ plan }: { plan: ResearchPlan }) {
  return (
    <section className="space-y-4">
      <div>
        <h2 className="section-title">研究计划</h2>
        <p className="mt-1 text-sm text-slate-600">{plan.research_question}</p>
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <ListBlock title="目标" items={plan.objectives} />
        <ListBlock title="子问题" items={plan.sub_questions} />
        <ListBlock title="搜索查询" items={plan.search_queries} />
        <ListBlock title="输出结构" items={plan.expected_output_structure} />
      </div>
    </section>
  );
}

function ListBlock({ title, items }: { title: string; items: string[] }) {
  return (
    <div className="rounded-lg border border-line bg-white p-4">
      <h3 className="text-sm font-semibold text-slate-900">{title}</h3>
      <ul className="mt-3 space-y-2 text-sm text-slate-700">
        {items.map((item) => (
          <li key={item} className="leading-6">
            {item}
          </li>
        ))}
      </ul>
    </div>
  );
}
