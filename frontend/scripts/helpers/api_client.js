// Every request to the server. Nothing else lives here.

async function request(path, method = "GET", body) {
  let response;
  try {
    response = await fetch(path, {
      method,
      headers: body ? { "Content-Type": "application/json" } : {},
      body: body ? JSON.stringify(body) : undefined,
    });
  } catch {
    throw new Error("The server can't be reached. Check that it is running, then try again.");
  }
  if (response.ok) return response.json();

  const answer = await response.json().catch(() => ({}));
  throw new Error(typeof answer.detail === "string"
    ? answer.detail
    : "That didn't work. Please try again.");
}

const paymentPath = (id) => `/api/payments/${encodeURIComponent(id)}`;

export const api = {
  health: () => request("/api/health"),
  overview: () => request("/api/recovery"),
  nextDay: () => request("/api/recovery/next-day", "POST"),
  pause: () => request("/api/recovery/pause", "POST"),
  resume: () => request("/api/recovery/resume", "POST"),
  startAgain: () => request("/api/recovery/start-again", "POST"),
  payment: (id) => request(paymentPath(id)),
  reply: (id, messageId, text) =>
    request(`${paymentPath(id)}/replies`, "POST", { message_id: messageId, text }),
  pay: (id) => request(`${paymentPath(id)}/pay`, "POST"),
  ownerDecision: (id, choice) => request(`${paymentPath(id)}/owner-decision`, "POST", { choice }),
  safetyRules: () => request("/api/safety-rules"),
  results: () => request("/api/results"),
};
