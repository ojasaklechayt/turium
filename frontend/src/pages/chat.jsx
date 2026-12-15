import { useEffect, useRef } from "react";
import { ArrowUp, BookOpen, FileUp, Link2, NotebookPen } from "lucide-react";

const shortcuts = [
  { type: "note", label: "Write a note", Icon: NotebookPen },
  { type: "url", label: "Save a link", Icon: Link2 },
  { type: "file", label: "Add a file", Icon: FileUp },
];

export function ChatPage({ chat, setChat, focusRequest }) {
  const input = useRef(null);
  const threadEnd = useRef(null);
  const hasMessages = chat.messages.length > 0;

  useEffect(() => {
    if (focusRequest) input.current?.focus();
  }, [focusRequest]);

  useEffect(() => {
    threadEnd.current?.scrollIntoView({ block: "nearest" });
  }, [chat.messages]);

  function sendMessage(event) {
    event.preventDefault();
    const message = chat.draft.trim();
    if (!message) return;
    setChat({ draft: "", messages: [...chat.messages, message] });
  }

  return (
    <main className={hasMessages ? "chat-page chat-active" : "chat-page"}>
      <div className="chat-inner">
        {hasMessages ? (
          <section className="thread" aria-label="Current chat">
            <h1>Current chat</h1>
            <ol aria-live="polite">
              {chat.messages.map((message, index) => (
                <li key={index}><span className="sr-only">You</span>{message}</li>
              ))}
            </ol>
            <p className="preview-message" ref={threadEnd}>AI replies are unavailable in this preview.</p>
          </section>
        ) : (
          <header className="chat-welcome">
            <span className="welcome-mark"><BookOpen size={26} strokeWidth={1.6} /></span>
            <h1>What’s on your mind?</h1>
            <p>Start a chat or add something to your knowledge inbox.</p>
          </header>
        )}

        <form className="composer" onSubmit={sendMessage}>
          <textarea
            ref={input}
            aria-label="Message"
            placeholder="Ask a question…"
            rows={2}
            value={chat.draft}
            onChange={(event) => setChat({ ...chat, draft: event.target.value })}
            onKeyDown={(event) => {
              if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) {
                event.preventDefault();
                event.currentTarget.form.requestSubmit();
              }
            }}
          />
          <div className="composer-actions">
            <button className="send" type="submit" aria-label="Send message" disabled={!chat.draft.trim()}>
              <ArrowUp size={20} />
            </button>
          </div>
        </form>

        {!hasMessages && (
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
