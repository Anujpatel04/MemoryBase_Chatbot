const API_BASE = import.meta.env.VITE_API_BASE || "http://localhost:8000/api/v1";

export async function request<T>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(options.headers as Record<string, string>),
  };

  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  if (!response.ok) {
    const text = await response.text();
    throw new Error(text || "Request failed");
  }
  return response.json();
}

export async function streamChat(
  payload: { user_id: string; session_id: string; message: string },
  onChunk: (chunk: string) => void
): Promise<void> {
  const response = await fetch(`${API_BASE}/chat/stream`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(payload),
  });

  if (!response.body) {
    throw new Error("No response body");
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let done = false;

  while (!done) {
    const { value, done: doneReading } = await reader.read();
    done = doneReading;
    if (value) {
      const text = decoder.decode(value);
      const lines = text.split("\n\n");
      lines.forEach((line) => {
        if (line.startsWith("data: ")) {
          onChunk(line.replace("data: ", ""));
        }
      });
    }
  }
}
