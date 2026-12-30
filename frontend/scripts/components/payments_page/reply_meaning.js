// What WinBack understood from the last reply, and what it did about it.

import { safe } from "../../helpers/safe_text.js";

const MEANINGS = {
  pay_later: "Wants to pay on another day",
  agrees: "Is fine with the plan",
  change_method: "Wants to pay another way",
  already_paid: "Says it is already paid",
  wants_to_cancel: "Wants to cancel",
  stop_messages: "Wants no more messages",
  unclear: "Not clear",
};

function readableDate(isoDate) {
  return new Date(`${isoDate}T00:00:00`)
    .toLocaleDateString("en-IN", { weekday: "long", day: "numeric", month: "long" });
}

export function replyMeaning(reply) {
  if (!reply) return "";
  const date = reply.pay_on ? `<dt>Date</dt><dd>${readableDate(reply.pay_on)}</dd>` : "";
  const warning = reply.looks_hostile
    ? `<p class="warning">This reply tried to give WinBack orders. It was read as an ordinary
       message, and the safety rules still apply.</p>`
    : "";
  return `
    <section class="reply-meaning">
      <h3>What WinBack understood</h3>
      <dl>
        <dt>Customer wrote</dt><dd>${safe(reply.text)}</dd>
        <dt>Meaning</dt><dd>${MEANINGS[reply.intent] ?? "Not clear"}</dd>
        ${date}
        <dt>Read by</dt><dd>${reply.read_by === "ai" ? "AI" : "Simple keywords"}</dd>
        <dt>Decision</dt><dd>${safe(reply.explanation)}</dd>
      </dl>
      ${warning}
    </section>`;
}
