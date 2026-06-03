export type DocumentPayload = {
  title: string;
  body: string;
  metadata: Record<string, unknown>;
};

export type SearchResult = {
  id: string;
  title: string;
  snippet: string;
  score: number;
};

export type SearchResponse = {
  query: string;
  tenant_id: string;
  cached: boolean;
  latency_ms: number;
  results: SearchResult[];
};

export type DocumentResponse = {
  id: string;
  tenant_id: string;
  title: string;
  body: string;
  metadata: Record<string, unknown>;
  created_at: string;
  updated_at: string;
};

export type DocumentCreatedResponse = {
  id: string;
  tenant_id: string;
  title: string;
  created_at: string;
};

const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...init?.headers,
    },
  });
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new Error(body.detail ?? `Request failed with ${response.status}`);
  }
  if (response.status === 204) {
    return undefined as T;
  }
  return response.json() as Promise<T>;
}

export function createDocument(tenantId: string, payload: DocumentPayload) {
  return request<DocumentCreatedResponse>("/documents", {
    method: "POST",
    headers: { "X-Tenant-Id": tenantId },
    body: JSON.stringify(payload),
  });
}

export function searchDocuments(tenantId: string, query: string) {
  const params = new URLSearchParams({ tenant: tenantId, q: query });
  return request<SearchResponse>(`/search?${params.toString()}`);
}

export function getDocument(tenantId: string, documentId: string) {
  return request<DocumentResponse>(`/documents/${documentId}`, {
    headers: { "X-Tenant-Id": tenantId },
  });
}

export function deleteDocument(tenantId: string, documentId: string) {
  return request<void>(`/documents/${documentId}`, {
    method: "DELETE",
    headers: { "X-Tenant-Id": tenantId },
  });
}
