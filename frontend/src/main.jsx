import { StrictMode, useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import { BookOpen, MessageCircle, Plus, Sprout } from "lucide-react";
import { ChatPage } from "./pages/chat";
import { SourcesPage } from "./pages/sources";
import { useChatWorkspace } from "./use-chat-workspace";
import "./index.css";

function App() {
  const [route, setRoute] = useState(window.location.hash);
  const [, page, item] = route.split("/");
  const isSources = page === "sources";
  const chatId = page === "chat" && /^[1-9]\d*$/.test(item ?? "") ? item : null;
  const workspace = useChatWorkspace(chatId);

  useEffect(() => {
    const syncRoute = () => setRoute(window.location.hash);
    window.addEventListener("hashchange", syncRoute);
    return () => window.removeEventListener("hashchange", syncRoute);
  }, []);

  return (
    <div className="workspace">
      <aside className="rail">
        <a className="brand" href="#/chat" aria-label="Turium home">
          <span className="brand-mark"><Sprout size={19} /></span>
          <span>Turium</span>
        </a>
        <button className="new-chat" onClick={workspace.newChat} disabled={workspace.chat.busy}>
          <Plus size={18} /> New chat
        </button>
        {workspace.sidebarError && <p className="rail-status" role="alert">{workspace.sidebarError}</p>}
        <nav aria-label="Workspace">
          <a href="#/chat" aria-current={!isSources && !chatId ? "page" : undefined}>
            <MessageCircle size={17} /> Chat
          </a>
          <a href="#/sources" aria-current={isSources ? "page" : undefined}>
            <BookOpen size={17} /> Sources
          </a>
        </nav>
        <section className="chat-history" aria-labelledby="chat-history-title">
          <h2 id="chat-history-title">Recent chats</h2>
          {workspace.listStatus === "loading" && <p className="rail-status" role="status">Loading chats…</p>}
          {workspace.listStatus !== "loading" && workspace.listStatus !== "ready" && (
            <div className="rail-status">
              <p role="alert">{workspace.listStatus}</p>
              <button className="retry-link" onClick={workspace.retryList}>Retry</button>
            </div>
          )}
          {workspace.listStatus === "ready" && !workspace.chats.length && <p className="rail-status">No chats yet.</p>}
          {!!workspace.chats.length && (
            <nav aria-label="Recent chats">
              {workspace.chats.map(({ id, title }) => (
                <a key={id} href={`#/chat/${id}`} aria-current={chatId === String(id) ? "page" : undefined}>
                  <MessageCircle size={15} className="shrink-0" />
                  <span className="min-w-0 truncate" title={title ?? undefined}>{title ?? `Chat #${id}`}</span>
                </a>
              ))}
            </nav>
          )}
        </section>
      </aside>

      <div className="stage">
        <header className="page-bar">
          <span>{isSources ? "Sources" : "Chat"}</span>
        </header>
        {isSources
          ? <SourcesPage sourceType={item} />
          : <ChatPage chatId={chatId} chat={workspace.chat} />}
      </div>
    </div>
  );
}

createRoot(document.getElementById("root")).render(
  <StrictMode><App /></StrictMode>,
);
