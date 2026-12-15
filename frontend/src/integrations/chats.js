async function request(path, { method = "GET", body, signal } = {}) {
  let response;
  try {
    response = await fetch(`/api${path}`, {
      method,
      signal,
      headers: body ? { "Content-Type": "application/json" } : undefined,
      body: body ? JSON.stringify(body) : undefined,
    });
  } catch (error) {
    if (error.name === "AbortError") throw error;
    throw new Error("Could not reach the chat server.");
  }

  const data = await response.json().catch(() => null);
  if (!response.ok || data === null) {
    const detail = typeof data?.detail === "string" ? data.detail : "The chat request failed.";
    throw new Error(detail);
  }
  return data;
}

export function listChats(signal) {
  return request("/chats", { signal });
}

export function createChat() {
  return request("/chats", { method: "POST" });
}

export function getConversation(chatId, signal) {
  return request(`/chats/${chatId}/conversation`, { signal });
}

export function sendMessage(chatId, message) {
  return request(`/chats/${chatId}/conversation`, { method: "POST", body: { message } });
}
