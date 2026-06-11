import type { SearchResult, SourceDocument, SourceNote } from "@/lib/types";

export function SourceList({
  searchResults,
  sources,
  notes
}: {
  searchResults: SearchResult[];
  sources: SourceDocument[];
  notes: SourceNote[];
}) {
  const notesBySource = new Map(notes.map((note) => [note.source_id, note]));

  return (
    <section className="space-y-5">
      <h2 className="section-title">来源与笔记</h2>

      <div>
        <h3 className="subsection-title">搜索结果</h3>
        <div className="mt-3 space-y-3">
          {searchResults.map((result) => (
            <div
              key={result.id}
              className="rounded-lg border border-line bg-white p-4"
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <a
                  href={result.url}
                  className="text-sm font-semibold text-slate-950 hover:underline"
                >
                  {result.title}
                </a>
                <span className="text-xs text-slate-500">
                  {result.source_type} · {result.score.toFixed(2)}
                </span>
              </div>
              <p className="mt-2 text-sm leading-6 text-slate-600">
                {result.snippet}
              </p>
              {result.query ? (
                <p className="mt-2 text-xs text-slate-500">
                  query: {result.query}
                </p>
              ) : null}
            </div>
          ))}
        </div>
      </div>

      <div>
        <h3 className="subsection-title">读取来源</h3>
        <div className="mt-3 space-y-3">
          {sources.map((source) => {
            const note = notesBySource.get(source.source_id);
            return (
              <article
                key={source.source_id}
                className="rounded-lg border border-line bg-white p-4"
              >
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <a
                      href={source.url}
                      className="text-sm font-semibold text-slate-950 hover:underline"
                    >
                      {source.title}
                    </a>
                    <div className="mt-1 text-xs text-slate-500">
                      {source.author ?? "unknown author"} ·{" "}
                      {source.published_at ?? "unknown date"}
                    </div>
                  </div>
                  <span
                    className={`rounded-md border px-2 py-1 text-xs font-medium ${
                      source.read_status === "success"
                        ? "border-emerald-200 bg-emerald-50 text-emerald-700"
                        : "border-red-200 bg-red-50 text-red-700"
                    }`}
                  >
                    {source.read_status}
                  </span>
                </div>

                {source.error ? (
                  <p className="mt-3 rounded-md border border-red-100 bg-red-50 px-3 py-2 text-sm text-red-700">
                    {source.error}
                  </p>
                ) : null}

                {note ? (
                  <div className="mt-4 border-t border-line pt-4">
                    <div className="flex items-center justify-between gap-3">
                      <h4 className="text-sm font-semibold text-slate-900">
                        Source note
                      </h4>
                      <span className="text-xs text-slate-500">
                        relevance {note.relevance_score.toFixed(2)}
                      </span>
                    </div>
                    <p className="mt-2 text-sm leading-6 text-slate-700">
                      {note.summary}
                    </p>
                    <div className="mt-3 grid gap-3 lg:grid-cols-2">
                      <MiniList title="Key points" items={note.key_points} />
                      <MiniList title="Limitations" items={note.limitations} />
                    </div>
                  </div>
                ) : null}
              </article>
            );
          })}
        </div>
      </div>
    </section>
  );
}

function MiniList({ title, items }: { title: string; items: string[] }) {
  return (
    <div>
      <div className="text-xs font-semibold uppercase tracking-wide text-slate-500">
        {title}
      </div>
      <ul className="mt-2 space-y-1 text-sm text-slate-700">
        {items.map((item) => (
          <li key={item}>{item}</li>
        ))}
      </ul>
    </div>
  );
}
