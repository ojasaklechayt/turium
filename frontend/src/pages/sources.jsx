import { useEffect, useRef, useState } from "react";
import { ArrowUpRight, BookOpen, FileText, Link2, NotebookPen } from "lucide-react";
import { Card } from "@/components/ui/card";

import { ingestItem, listItems } from "@/integrations/items";
const types = {
  note: { label: "Note", Icon: NotebookPen },
  url: { label: "Link", Icon: Link2 },
  file: { label: "File", Icon: FileText },
};

function SourceForm({ sourceType, onSave }) {
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);
  const textInput = useRef(null);
  const fileInput = useRef(null);
  const isLinkTab = sourceType === "url";

  useEffect(() => {
    if (sourceType === "file") fileInput.current?.focus();
    if (sourceType === "note" || sourceType === "url") textInput.current?.focus();
  }, [sourceType]);

  async function submit(event) {
    event.preventDefault();
    if (saving) return;
    const form = event.currentTarget;
    const text = new FormData(form).get("content").trim();
    const file = fileInput.current.files[0];

    if (Boolean(text) === Boolean(file)) {
      setError(file ? "Save the text and file separately." : "Enter a note or link, or choose a file.");
      return;
    }

    if (isLinkTab && text && (!/^https?:\/\/\S+$/i.test(text) || !URL.canParse(text))) {
      setError("Enter a web link beginning with https:// or http://.");
      return;
    }
    const type = file ? "file" : isLinkTab ? "url" : "note";
    setSaving(true);
    try {
      await onSave(type, file ?? text);
      setError("");
      form.reset();
    } catch (error) {
      setError(error.message);
    } finally {
      setSaving(false);
    }
  }

  return (
    <form className="source-form" onSubmit={submit}>
      <nav className="source-tabs" aria-label="Text source type">
        <a href="#/sources/note" aria-current={!isLinkTab ? "page" : undefined} onClick={() => setError("")}>
          <NotebookPen size={16} /> Note
        </a>
        <a href="#/sources/url" aria-current={isLinkTab ? "page" : undefined} onClick={() => setError("")}>
          <Link2 size={16} /> Link
        </a>
      </nav>
      {isLinkTab ? (
        <label key="url">Web address
          <input disabled={saving} ref={textInput} name="content" type="url" placeholder="https://example.com/article" maxLength={2000} />
        </label>
      ) : (
        <label key="note">Note
          <textarea disabled={saving} ref={textInput} name="content" rows={5} placeholder="Write or paste a note…" maxLength={20000} />
        </label>
      )}
      <label className="file-picker">
        Or choose a file
        <input disabled={saving} ref={fileInput} type="file" aria-describedby="file-hint" />
      </label>
      <p id="file-hint" className="field-hint">
        Uploads up to 20 MiB can be saved. Text-based PDFs and UTF-8 TXT, MD, CSV, JSON, and LOG files
        up to 2 MiB can be searched.
      </p>
      {error && <p role="alert" className="form-error">{error}</p>}
      <button className="save-source" type="submit" disabled={saving}>{saving ? "Saving…" : "Save source"}</button>
    </form>
  );
}

export function SourcesPage({ sourceType }) {
  const [sources, setSources] = useState([]);
  const [saved, setSaved] = useState("");
  const [loading, setLoading] = useState(true);
  const [listError, setListError] = useState("");
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    listItems(controller.signal).then((items) => {
      setSources((current) => {
        const byId = new Map([...items, ...current].map((source) => [source.id, source]));
        return [...byId.values()].sort((a, b) => b.id - a.id);
      });
    }).catch((error) => {
      if (!controller.signal.aborted) setListError(error.message);
    }).finally(() => {
      if (!controller.signal.aborted) setLoading(false);
    });
    return () => controller.abort();
  }, [attempt]);

  async function saveSource(type, value) {
    setSaved("");
    const source = await ingestItem(type, value);
    setSources((current) => [source, ...current.filter((item) => item.id !== source.id)]);
    setSaved(source.indexing_error ?? `${types[source.source_type].label} saved and indexed.`);
  }

  return (
    <main className="sources-page">
      <header className="sources-heading">
        <span className="welcome-mark"><BookOpen size={24} strokeWidth={1.6} /></span>
        <h1>Your sources</h1>
        <p>Keep notes, links, and files together in your inbox.</p>
      </header>
      <div className="sources-grid">
        <Card className="source-card">
          <h2>Add a source</h2>
          <SourceForm sourceType={sourceType} onSave={saveSource} />
          {saved && <p className="save-status" role="status">{saved}</p>}
        </Card>

        <section className="library" aria-labelledby="saved-sources">
          <h2 id="saved-sources">Saved sources <span>{sources.length}</span></h2>
          {loading && <p role="status">Loading sources…</p>}
          {listError && (
            <div className="form-error">
              <p role="alert">{listError}</p>
              <button className="retry-link" onClick={() => {
                setLoading(true);
                setListError("");
                setAttempt((current) => current + 1);
              }}>Retry</button>
            </div>
          )}
          {!loading && !listError && sources.length === 0 && (
            <div className="library-empty">
              <BookOpen size={22} />
              <p>No sources yet</p>
              <span>Your saved items will appear here.</span>
            </div>
          )}
          {sources.length > 0 && (
            <ul>
              {sources.map((source) => {
                const { Icon, label } = types[source.source_type];
                return (
                  <li key={source.id}>
                    <span className="source-icon"><Icon size={17} /></span>
                    <div>
                      <span className="source-kind">{label}</span>
                      {source.source_type === "url"
                        ? <a href={source.content} target="_blank" rel="noreferrer">{source.content} <ArrowUpRight size={13} /></a>
                        : <p>{source.filename ?? source.content}</p>}
                    </div>
                  </li>
                );
              })}
            </ul>
          )}
        </section>
      </div>
    </main>
  );
}
