// The top bar: tabs, today's date, and the buttons that move time.

import { safe } from "../../helpers/safe_text.js";

const TABS = [
  ["payments", "Payments"],
  ["safety", "Safety rules"],
  ["results", "Does it work?"],
];

const AI_STATUS = {
  off: "No AI key is set, so replies are read with simple keywords.",
  working: "AI is connected.",
  not_answering: "The AI isn’t answering, so replies are read with simple keywords.",
};

let shownDay = null;

function connections(health) {
  if (!health) return "";
  const ai = AI_STATUS[health.ai];
  const gateway = health.razorpay_test_mode_connected
    ? "Razorpay test mode is connected."
    : "Payments are pretend.";
  return `${ai} ${gateway} No real money is used.`;
}

export function renderPageHeader(root, state) {
  const { overview, tab, busy, health } = state;
  if (!overview) return;

  const isNewDay = shownDay !== null && shownDay !== overview.day;
  shownDay = overview.day;

  const tabs = TABS.map(([id, label]) => `
    <button type="button" data-action="open-tab" data-value="${id}"
      ${tab === id ? 'aria-current="page"' : ""}>${label}</button>`).join("");

  const { month, number, weekday } = overview.today;
  const off = busy ? "disabled" : "";

  root.innerHTML = `
    <div>
      <h1>WinBack</h1>
      <p class="shop">Practice shop: ${safe(overview.business)}</p>
    </div>
    <nav class="page-tabs" aria-label="Pages">${tabs}</nav>
    <div class="day-controls">
      <button type="button" class="text-button" data-action="start-again" ${off}>Start again</button>
      <button type="button" class="button" data-action="${overview.paused ? "resume" : "pause"}" ${off}>
        ${overview.paused ? "Resume WinBack" : "Pause WinBack"}</button>
      <button type="button" class="button main" data-action="next-day"
        ${busy || overview.paused || overview.is_over ? "disabled" : ""}>
        ${overview.is_over ? "21 days are over" : "Go to next day"}</button>
      <div class="today-sheet ${isNewDay ? "new-day" : ""}"
           role="img" aria-label="Today is ${safe(weekday)}, ${number} ${safe(month)}">
        <div class="month">${safe(month)}</div>
        <div class="number">${number}</div>
        <div class="weekday">${safe(weekday)}</div>
      </div>
    </div>
    <p class="connections">${connections(health)}</p>`;
}
