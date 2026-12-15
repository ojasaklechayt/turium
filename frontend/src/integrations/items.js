async function request(path, options) {
  const response = await fetch(`/api${path}`, options);
  const data = await response.json().catch(() => null);
  if (!response.ok || !data) {
    throw new Error(typeof data?.detail === "string" ? data.detail : "The source request failed.");
  }
  return data;
}

export function listItems(signal) {
  return request("/items", { signal });
}

export function ingestItem(type, value) {
  const body = new FormData();
  body.set("source_type", type);
  body.set(type === "file" ? "file" : "content", value);
  return request("/ingest", { method: "POST", body });
}
