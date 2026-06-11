"use client";

import ReactMarkdown from "react-markdown";

export function ReportViewer({ markdown }: { markdown: string }) {
  return (
    <section>
      <h2 className="section-title">最终报告</h2>
      <div className="markdown-body mt-3 rounded-lg border border-line bg-white p-5">
        <ReactMarkdown>{markdown}</ReactMarkdown>
      </div>
    </section>
  );
}
