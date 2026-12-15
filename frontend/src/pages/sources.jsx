import { useEffect, useRef, useState } from "react";
import { ArrowUpRight, BookOpen, FileText, Link2, NotebookPen } from "lucide-react";
import { Card } from "@/components/ui/card";

const storageKey = "turium.preview.sources";
const types = {
  note: { label: "Note", Icon: NotebookPen },
  url: { label: "Link", Icon: Link2 },
  file: { label: "File", Icon: FileText },
};

function readSources() {
  try {
    return JSON.parse(localStorage.getItem(storageKey)) ?? [];
  } catch {
    return [];
  }
}

function SourceForm({ sourceType, onSave }) {
  const [error, setError] = useState("");
  const textInput = useRef(null);
  const fileInput = useRef(null);
  const isLinkTab = sourceType === "url";

  useEffect(() => {
    if (sourceType === "file") fileInput.current?.focus();
    if (sourceType === "note" || sourceType === "url") textInput.current?.focus();
  }, [sourceType]);

  function submit(event) {
    event.preventDefault();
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
    try {
      onSave({ id: crypto.randomUUID(), type, content: file?.name ?? text });
      setError("");
      form.reset();
    } catch {
      setError("Couldn’t save to this browser. Please try again.");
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
          <input ref={textInput} name="content" type="url" placeholder="https://example.com/article" maxLength={2000} />
        </label>
      ) : (
        <label key="note">Note
          <textarea ref={textInput} name="content" rows={5} placeholder="Write or paste a note…" maxLength={20000} />
        </label>
      )}
      <label className="file-picker">
        Or choose a file
        <input ref={fileInput} type="file" aria-describedby="file-hint" />
      </label>
      <p id="file-hint" className="field-hint">This preview saves the file name in your browser.</p>
      {error && <p role="alert" className="form-error">{error}</p>}
      <button className="save-source" type="submit">Save source</button>
    </form>
  );
}

export function SourcesPage({ sourceType }) {
  const [sources, setSources] = useState(readSources);
  const [saved, setSaved] = useState("");

  function saveSource(source) {
    const next = [source, ...sources];
    localStorage.setItem(storageKey, JSON.stringify(next));
    setSources(next);
    setSaved(`${types[source.type].label} saved.`);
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
          {sources.length === 0 ? (
            <div className="library-empty">
              <BookOpen size={22} />
              <p>No sources yet</p>
              <span>Your saved items will appear here.</span>
            </div>
          ) : (
            <ul>
              {sources.map((source) => {
                const { Icon, label } = types[source.type];
                return (
                  <li key={source.id}>
                    <span className="source-icon"><Icon size={17} /></span>
                    <div>
                      <span className="source-kind">{label}</span>
                      {source.type === "url"
                        ? <a href={source.content} target="_blank" rel="noreferrer">{source.content} <ArrowUpRight size={13} /></a>
                        : <p>{source.content}</p>}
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
