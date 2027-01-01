// The right column: a chat in which the visitor plays the customer.

import { safe } from "../../helpers/safe_text.js";

const CHANNELS = { whatsapp: "WhatsApp", sms: "SMS", email: "Email", voice: "Call" };

function bubble(message, showPayButton, isBusy) {
  const fromWinback = message.sender === "winback";
  const about = fromWinback
    ? `${CHANNELS[message.channel] ?? ""} from WinBack, ${message.date}` +
      (message.written_by === "ai" ? ". Worded by AI" : "")
    : message.date;
  const pay = showPayButton
    ? `<div><button type="button" class="button pay" data-action="pay" ${isBusy ? "disabled" : ""}>
         Pay now</button></div>`
    : "";
  return `
    <li class="message ${fromWinback ? "from-winback" : "from-customer"}">
      ${safe(message.text)}${pay}
      <span class="about">${safe(about)}</span>
    </li>`;
}

function messageArea(payment, state) {
  const messages = payment.messages;
  if (messages.length === 0 && !state.sendingText) {
    return '<p class="empty">WinBack hasn’t written to this customer. You can still write first.</p>';
  }
  const lastLink = messages.findLastIndex((m) => m.has_payment_link);
  const bubbles = messages.map((message, index) =>
    bubble(message, payment.can_pay && index === lastLink, state.busy)).join("");
  const sending = state.sendingText
    ? `<li class="message from-customer">${safe(state.sendingText)}
         <span class="about">WinBack is reading this…</span></li>`
    : "";
  return bubbles + sending;
}

export function customerChat(state) {
  const { payment, busy, overview, draft, health } = state;
  if (!payment) return "";
  const firstName = safe(payment.customer.split(" ")[0]);
  const off = busy || overview.paused ? "disabled" : "";
  const suggestions = payment.customer_card.suggested_replies.map((text) => `
    <button type="button" data-action="send-suggestion" data-value="${safe(text)}" ${off}>
      ${safe(text)}</button>`).join("");
  return `
    <section class="sheet customer-chat" aria-label="Chat as ${firstName}">
      <div class="story">
        <h3>You are playing ${firstName}</h3>
        <p>${safe(payment.customer_card.story)}</p>
        <p class="secret">WinBack doesn’t know this unless you tell it.</p>
      </div>
      <ul class="messages" tabindex="0" aria-label="Messages">${messageArea(payment, state)}</ul>
      <form data-form="reply">
        <label for="reply-text">Reply as ${firstName}</label>
        <div class="suggestions">${suggestions}</div>
        <div class="write">
          <input id="reply-text" name="reply" maxlength="500" autocomplete="off"
            placeholder="${health?.ai === "working" ? "Any language is fine" : "Write a reply"}" value="${safe(draft)}" ${off} />
          <button class="button main" ${off}>Send</button>
        </div>
      </form>
    </section>`;
}
