"use client";

import { FormEvent, useState } from "react";
import { FilePlus2, Search, Trash2 } from "lucide-react";
import {
  createDocument,
  deleteDocument,
  getDocument,
  searchDocuments,
  DocumentResponse,
  SearchResponse,
} from "@/lib/api";

export default function Home() {
  const [tenantId, setTenantId] = useState("tenant-a");
  const [title, setTitle] = useState("");
  const [body, setBody] = useState("");
  const [metadata, setMetadata] = useState('{"category":"engineering"}');
  const [query, setQuery] = useState("postgres search");
  const [searchResponse, setSearchResponse] = useState<SearchResponse | null>(null);
  const [selected, setSelected] = useState<DocumentResponse | null>(null);
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);

  async function handleCreate(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setMessage("");
    try {
      const parsedMetadata = metadata.trim() ? JSON.parse(metadata) : {};
      const created = await createDocument(tenantId, { title, body, metadata: parsedMetadata });
      setMessage(`Created ${created.id}`);
      setTitle("");
      setBody("");
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Create failed");
    } finally {
      setBusy(false);
    }
  }

  async function handleSearch(event?: FormEvent<HTMLFormElement>) {
    event?.preventDefault();
    if (!query.trim()) return;
    setBusy(true);
    setMessage("");
    try {
      const response = await searchDocuments(tenantId, query);
      setSearchResponse(response);
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Search failed");
    } finally {
      setBusy(false);
    }
  }

  async function handleSelect(documentId: string) {
    setBusy(true);
    setMessage("");
    try {
      setSelected(await getDocument(tenantId, documentId));
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Fetch failed");
    } finally {
      setBusy(false);
    }
  }

  async function handleDelete(documentId: string) {
    setBusy(true);
    setMessage("");
    try {
      await deleteDocument(tenantId, documentId);
      setSelected(null);
      setMessage(`Deleted ${documentId}`);
      await handleSearch();
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Delete failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="shell">
      <header className="topbar">
        <div>
          <h1>Document Search MVP</h1>
          <p>Tenant-aware indexing, search, cache, and rate-limit demo</p>
        </div>
        <label className="tenant">
          <span>Tenant</span>
          <input value={tenantId} onChange={(event) => setTenantId(event.target.value)} />
        </label>
      </header>

      <section className="workspace">
        <form className="panel" onSubmit={handleCreate}>
          <div className="panel-title">
            <FilePlus2 size={18} />
            <h2>Index Document</h2>
          </div>
          <label>
            Title
            <input value={title} onChange={(event) => setTitle(event.target.value)} required />
          </label>
          <label>
            Body
            <textarea value={body} onChange={(event) => setBody(event.target.value)} required />
          </label>
          <label>
            Metadata JSON
            <textarea
              className="metadata"
              value={metadata}
              onChange={(event) => setMetadata(event.target.value)}
            />
          </label>
          <button disabled={busy || !tenantId.trim()} type="submit">
            Index
          </button>
        </form>

        <section className="panel results-panel">
          <form className="searchbar" onSubmit={handleSearch}>
            <Search size={18} />
            <input value={query} onChange={(event) => setQuery(event.target.value)} />
            <button disabled={busy || !tenantId.trim()} type="submit">
              Search
            </button>
          </form>

          {searchResponse && (
            <div className="metrics">
              <span>{searchResponse.results.length} results</span>
              <span>{searchResponse.latency_ms} ms</span>
              <span>{searchResponse.cached ? "cache hit" : "cache miss"}</span>
            </div>
          )}

          <div className="results">
            {searchResponse?.results.map((result) => (
              <article key={result.id} className="result">
                <button className="result-main" onClick={() => handleSelect(result.id)}>
                  <strong>{result.title}</strong>
                  <span dangerouslySetInnerHTML={{ __html: result.snippet }} />
                  <small>score {result.score.toFixed(4)}</small>
                </button>
                <button
                  aria-label={`Delete ${result.title}`}
                  className="icon-button"
                  onClick={() => handleDelete(result.id)}
                >
                  <Trash2 size={16} />
                </button>
              </article>
            ))}
          </div>
        </section>

        <aside className="panel detail">
          <h2>Document Detail</h2>
          {selected ? (
            <>
              <h3>{selected.title}</h3>
              <p>{selected.body}</p>
              <pre>{JSON.stringify(selected.metadata, null, 2)}</pre>
              <small>{selected.id}</small>
            </>
          ) : (
            <p className="muted">Select a search result to inspect its full document.</p>
          )}
        </aside>
      </section>

      {message && <div className="toast">{message}</div>}
    </main>
  );
}

