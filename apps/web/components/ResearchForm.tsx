"use client";

import { useRouter } from "next/navigation";
import { FormEvent, useState } from "react";

import { createResearchRun } from "@/lib/api";
import type { ResearchDepth } from "@/lib/types";

const depths: ResearchDepth[] = ["quick", "standard", "deep"];

export function ResearchForm() {
  const router = useRouter();
  const [question, setQuestion] = useState("");
  const [depth, setDepth] = useState<ResearchDepth>("standard");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!question.trim()) {
      setError("请输入研究问题。");
      return;
    }

    setIsSubmitting(true);
    setError(null);
    try {
      const run = await createResearchRun({ question: question.trim(), depth });
      router.push(`/runs/${run.run_id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "创建研究任务失败。");
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <form
      onSubmit={onSubmit}
      className="rounded-lg border border-line bg-white p-5 shadow-sm"
    >
      <label
        htmlFor="question"
        className="text-sm font-medium text-slate-900"
      >
        研究问题
      </label>
      <textarea
        id="question"
        value={question}
        onChange={(event) => setQuestion(event.target.value)}
        placeholder="例如：帮我研究一下 MCP 的安全风险"
        className="mt-2 min-h-36 w-full resize-y rounded-md border border-line bg-white px-3 py-3 text-sm leading-6 text-slate-900 outline-none transition focus:border-slate-500 focus:ring-2 focus:ring-slate-200"
      />

      <div className="mt-4">
        <div className="text-sm font-medium text-slate-900">研究深度</div>
        <div className="mt-2 grid grid-cols-3 rounded-md border border-line bg-slate-50 p-1">
          {depths.map((item) => (
            <button
              key={item}
              type="button"
              onClick={() => setDepth(item)}
              className={`rounded px-3 py-2 text-sm font-medium transition ${
                depth === item
                  ? "bg-white text-slate-950 shadow-sm"
                  : "text-slate-600 hover:text-slate-950"
              }`}
            >
              {item}
            </button>
          ))}
        </div>
      </div>

      {error ? (
        <div className="mt-4 rounded-md border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700">
          {error}
        </div>
      ) : null}

      <div className="mt-5 flex items-center justify-between gap-3">
        <p className="text-xs text-slate-500">
          默认使用 mock search，本地无密钥也能跑完整流程。
        </p>
        <button
          type="submit"
          disabled={isSubmitting}
          className="rounded-md bg-slate-950 px-4 py-2 text-sm font-medium text-white transition hover:bg-slate-800 disabled:cursor-not-allowed disabled:bg-slate-400"
        >
          {isSubmitting ? "研究中..." : "生成报告"}
        </button>
      </div>
    </form>
  );
}
