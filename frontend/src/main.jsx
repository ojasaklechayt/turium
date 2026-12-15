import { StrictMode, useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import { BookOpen, MessageCircle, Plus, Sprout } from "lucide-react";
import { ChatPage } from "./pages/chat";
import { SourcesPage } from "./pages/sources";
import "./index.css";

function App() {
  const [route, setRoute] = useState(window.location.hash);
  const [chat, setChat] = useState({ draft: "", messages: [] });
  const [focusRequest, setFocusRequest] = useState(0);
  const [, page, sourceType] = route.split("/");
  const isSources = page === "sources";

  useEffect(() => {
    const syncRoute = () => setRoute(window.location.hash);
    window.addEventListener("hashchange", syncRoute);
    return () => window.removeEventListener("hashchange", syncRoute);
  }, []);

  function startChat() {
    window.location.hash = "/chat";
    setChat({ draft: "", messages: [] });
    setFocusRequest((count) => count + 1);
  }

  return (
    <div className="workspace">
      <aside className="rail">
        <a className="brand" href="#/chat" aria-label="Turium home">
          <span className="brand-mark"><Sprout size={19} /></span>
          <span>Turium</span>
        </a>
        <button className="new-chat" onClick={startChat}><Plus size={18} /> New chat</button>
        <nav aria-label="Workspace">
          <a href="#/chat" aria-current={!isSources ? "page" : undefined}>
            <MessageCircle size={17} /> Chat
          </a>
          <a href="#/sources" aria-current={isSources ? "page" : undefined}>
            <BookOpen size={17} /> Sources
          </a>
        </nav>
      </aside>

      <div className="stage">
        <header className="page-bar">
          <span>{isSources ? "Sources" : "Chat"}</span>
        </header>
        {isSources
          ? <SourcesPage sourceType={sourceType} />
          : <ChatPage chat={chat} setChat={setChat} focusRequest={focusRequest} />}
      </div>
    </div>
  );
}

createRoot(document.getElementById("root")).render(
  <StrictMode><App /></StrictMode>,
);
