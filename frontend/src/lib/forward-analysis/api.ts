import { appConfig } from "@/lib/config";
import type {
  ForwardAnalysisRequest,
  ForwardAnalysisResponse,
} from "@/lib/forward-analysis/types";

async function postJson<T>(path: string, payload: unknown): Promise<T> {
  const response = await fetch(`${appConfig.apiBaseUrl}${path}`, {
    method: "POST",
    cache: "no-store",
    headers: {
      Accept: "application/json",
      "Content-Type": "application/json",
    },
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    const body = await response.text();
    throw new Error(body || `Forward Analysis API request failed with status ${response.status}`);
  }

  return (await response.json()) as T;
}

export function runForwardAnalysis(
  payload: ForwardAnalysisRequest,
): Promise<ForwardAnalysisResponse> {
  return postJson<ForwardAnalysisResponse>("/analysis/forward", payload);
}
