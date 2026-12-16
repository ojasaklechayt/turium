import { useEffect, useRef } from "react";
import { ArrowUp, BookOpen, FileUp, Link2, LoaderCircle, NotebookPen } from "lucide-react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

const shortcuts = [
  { type: "note", label: "Write a note", Icon: NotebookPen },
  { type: "url", label: "Save a link", Icon: Link2 },
  { type: "file", label: "Add a file", Icon: FileUp },
];

const markdownPlugins = [remarkGfm];
const markdownComponents = {
  table: ({ node: _node, ...props }) => (
    <div className="table-scroll"><table {...props} /></div>
  ),
};

function RetrievedSources({ sources }) {
  if (!sources?.length) return null;

  return (
    <section className="reply-sources" aria-label="Retrieved sources">
      <h2>Retrieved sources</h2>
      {sources.map(({ number, item_id, source_type, source, snippet }) => (
        <details key={number}>
          <summary>[{number}] {source ?? `Note #${item_id}`}</summary>
          <blockquote>{snippet}</blockquote>
          {source_type === "url" && /^https?:\/\//i.test(source ?? "") && (
            <a href={source} target="_blank" rel="noreferrer">Open original page</a>
          )}
        </details>
      ))}
    </section>
  );
}

export function ChatPage({ chatId, chat }) {
  const input = useRef(null);
  const threadEnd = useRef(null);
  const canSend = !chat.busy && !chat.loading && !chat.historyError;
  const hasThread = Boolean(chatId || chat.outgoing);

  useEffect(() => {
    if (chatId && !chat.loading && !chat.sending) input.current?.focus();
  }, [chatId, chat.loading, chat.sending]);

  useEffect(() => {
    if (chat.messages.length || chat.outgoing) threadEnd.current?.scrollIntoView({ block: "nearest" });
  }, [chat.messages, chat.outgoing, chat.sending]);

  function submit(event) {
    event.preventDefault();
    if (canSend) chat.send();
  }

  return (
    <main className={hasThread ? "chat-page chat-active" : "chat-page"}>
      <div className="chat-inner">
        {hasThread ? (
          <section className="thread" aria-label="Current chat">
            {chat.loading && <p className="chat-status" role="status">Loading messages…</p>}
            {chat.historyError && (
              <div className="chat-status">
                <p role="alert">{chat.historyError}</p>
                <button className="retry-link" onClick={chat.retryHistory}>Retry</button>
              </div>
            )}
            <ol aria-live="polite">
              {chat.messages.map(({ id, role, content, sources }) => (
                <li key={id} className={`message message-${role}`}>
                  <span className="message-author">{role === "user" ? "You" : "Turium"}</span>
                  {role === "assistant" ? (
                    <div className="reply-markdown">
                      <ReactMarkdown remarkPlugins={markdownPlugins} components={markdownComponents} skipHtml>
                        {content}
                      </ReactMarkdown>
                      <RetrievedSources sources={sources} />
                    </div>
                  ) : <p>{content}</p>}
                </li>
              ))}
              {chat.outgoing && (
                <li className="message message-user">
                  <span className="message-author">{chat.error ? "You · Reply failed" : "You"}</span>
                  <p>{chat.outgoing}</p>
                </li>
              )}
            </ol>
            {chat.sending && (
              <p className="chat-status mt-4 flex items-center gap-2" role="status">
                <LoaderCircle size={17} aria-hidden="true" className="motion-safe:animate-spin" />
                Waiting for a reply…
              </p>
            )}
            <div ref={threadEnd} />
          </section>
        ) : (
          <header className="chat-welcome">
            <span className="welcome-mark"><BookOpen size={26} strokeWidth={1.6} /></span>
            <h1>What’s on your mind?</h1>
            <p>Start a chat or add something to your knowledge inbox.</p>
          </header>
        )}

        <form className="composer" onSubmit={submit}>
          <textarea
            ref={input}
            aria-label="Message"
            placeholder="Ask a question…"
            rows={2}
            maxLength={20000}
            readOnly={chat.sending}
            value={chat.sending ? "" : chat.draft}
            onChange={(event) => chat.setDraft(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) {
                event.preventDefault();
                event.currentTarget.form.requestSubmit();
              }
            }}
          />
          <div className="composer-actions">
            <button className="send" type="submit" aria-label="Send message" disabled={!canSend || !chat.draft.trim()}>
              <ArrowUp size={20} />
            </button>
          </div>
          {chat.error && <p className="form-error chat-error" role="alert">{chat.error}</p>}
        </form>

        {!hasThread && (
          <nav className="shortcuts" aria-label="Source shortcuts">
            {shortcuts.map(({ type, label, Icon }) => (
              <a key={type} href={`#/sources/${type}`}><Icon size={16} /> {label}</a>
            ))}
          </nav>
        )}
      </div>
    </main>
  );
}
