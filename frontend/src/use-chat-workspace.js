import { useEffect, useRef, useState } from "react";
import { createChat, getConversation, listChats, sendMessage } from "@/integrations/chats";

const EMPTY_THREAD = [];

function titleFromMessage(message) {
  if (!message) return null;
  const words = message.trim().split(/\s+/);
  const title = words.slice(0, 6).join(" ");
  const characters = Array.from(title);
  return words.length > 6 || characters.length > 64
    ? `${characters.slice(0, 64).join("").trimEnd()}…`
    : title;
}

export function useChatWorkspace(chatId) {
  const [chats, setChats] = useState([]);
  const [listStatus, setListStatus] = useState("loading");
  const [listAttempt, setListAttempt] = useState(0);
  const [threads, setThreads] = useState({});
  const [drafts, setDrafts] = useState({});
  const [outgoing, setOutgoing] = useState({});
  const [errors, setErrors] = useState({});
  const [threadError, setThreadError] = useState(null);
  const [threadAttempt, setThreadAttempt] = useState(0);
  const [pending, setPending] = useState(null);
  const requesting = useRef(false);
  const chatKey = chatId ?? "new";
  const needsHistory = chatId !== null && threads[chatId] === undefined;

  useEffect(() => {
    const controller = new AbortController();
    listChats(controller.signal)
      .then((saved) => {
        setChats((current) => {
          const byId = new Map([...saved, ...current].map((chat) => [chat.id, chat]));
          return [...byId.values()].sort((a, b) => b.id - a.id);
        });
        setListStatus("ready");
      })
      .catch((error) => {
        if (!controller.signal.aborted) setListStatus(error.message);
      });
    return () => controller.abort();
  }, [listAttempt]);

  useEffect(() => {
    if (!needsHistory) return;
    const controller = new AbortController();
    getConversation(chatId, controller.signal)
      .then((messages) => setThreads((current) => ({ ...current, [chatId]: messages })))
      .catch((error) => {
        if (!controller.signal.aborted) setThreadError({ chatId, message: error.message });
      });
    return () => controller.abort();
  }, [chatId, needsHistory, threadAttempt]);

  function setDraft(value) {
    setDrafts((current) => ({ ...current, [chatKey]: value }));
  }

  async function saveChat(message) {
    if (requesting.current || (message && needsHistory)) return;
    requesting.current = true;
    const routeAtStart = window.location.hash;
    let targetId = message ? chatId : null;
    let targetKey = targetId ?? (message ? "new" : "sidebar");
    setErrors((current) => ({ ...current, [targetKey]: "" }));
    setPending({ key: targetKey, sending: Boolean(message) });
    if (message) {
      setOutgoing((current) => ({ ...current, [targetKey]: message }));
    }

    try {
      if (targetId === null) {
        const chat = await createChat();
        targetId = String(chat.id);
        setChats((current) => [chat, ...current.filter(({ id }) => id !== chat.id)]);
        setThreads((current) => ({ ...current, [targetId]: EMPTY_THREAD }));
        if (message) {
          setDrafts((current) => ({ ...current, new: "", [targetId]: message }));
          setOutgoing((current) => ({ ...current, new: null, [targetId]: message }));
        }
        targetKey = targetId;
        setPending({ key: targetKey, sending: Boolean(message) });
        if (window.location.hash === routeAtStart) window.location.hash = `/chat/${targetId}`;
      }

      if (message) {
        const turn = await sendMessage(targetId, message);
        setThreads((current) => ({
          ...current,
          [targetId]: [...(current[targetId] ?? EMPTY_THREAD), turn.user, turn.assistant],
        }));
        setDrafts((current) => ({ ...current, [targetId]: "" }));
        setOutgoing((current) => ({ ...current, [targetId]: null }));
      }
    } catch (error) {
      setErrors((current) => ({ ...current, [targetKey]: error.message }));
    } finally {
      requesting.current = false;
      setPending(null);
    }
  }

  const historyError = needsHistory && threadError?.chatId === chatId ? threadError.message : "";
  const chatList = chats.map((chat) => ({
    ...chat,
    title: chat.title
      ?? titleFromMessage(threads[chat.id]?.find(({ role }) => role === "user")?.content ?? outgoing[chat.id]),
  }));

  return {
    chats: chatList,
    listStatus,
    retryList: () => {
      setListStatus("loading");
      setListAttempt((attempt) => attempt + 1);
    },
    newChat: () => saveChat(),
    sidebarError: errors.sidebar,
    chat: {
      draft: drafts[chatKey] ?? "",
      outgoing: outgoing[chatKey],
      messages: threads[chatKey] ?? EMPTY_THREAD,
      historyError,
      loading: needsHistory && !historyError,
      sending: pending?.key === chatKey && pending.sending,
      busy: pending !== null,
      error: errors[chatKey],
      retryHistory: () => {
        setThreadError(null);
        setThreadAttempt((attempt) => attempt + 1);
      },
      setDraft,
      send: () => {
        const message = drafts[chatKey]?.trim();
        if (message) return saveChat(message);
      },
    },
  };
}
