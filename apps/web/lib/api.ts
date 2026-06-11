import type {
  CreateResearchRunResponse,
  ResearchDepth,
  ResearchRunDetail,
  ResearchRunListItem
} from "@/lib/types";

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    cache: "no-store",
    headers: {
      "Content-Type": "application/json",
      ...((init?.headers as Record<string, string> | undefined) ?? {})
    }
  });

  if (!response.ok) {
    const body = await response.text();
    throw new Error(body || `Request failed with status ${response.status}`);
  }

  return response.json() as Promise<T>;
}

export async function createResearchRun(input: {
  question: string;
  depth: ResearchDepth;
}): Promise<CreateResearchRunResponse> {
  return request<CreateResearchRunResponse>("/research/runs", {
    method: "POST",
    body: JSON.stringify(input)
  });
}

export async function listResearchRuns(): Promise<ResearchRunListItem[]> {
  return request<ResearchRunListItem[]>("/research/runs");
}

export async function getResearchRun(id: string): Promise<ResearchRunDetail> {
  return request<ResearchRunDetail>(`/research/runs/${id}`);
}
