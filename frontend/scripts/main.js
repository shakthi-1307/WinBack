// Starts the page: draws it whenever the state changes, and listens for clicks.

import { actions } from "./actions.js";
import { paymentsPage } from "./components/payments_page/payments_page.js";
import { resultsPage } from "./components/results_page/results_page.js";
import { safetyPage } from "./components/safety_page/safety_page.js";
import { renderPageHeader } from "./components/shared/page_header.js";
import { getState, onStateChange, updateState } from "./helpers/app_state.js";
import { wasWelcomeClosed } from "./helpers/remembered_choices.js";

const PAGES = { payments: paymentsPage, safety: safetyPage, results: resultsPage };

const header = document.getElementById("page-header");
const page = document.getElementById("page");
const announcement = document.getElementById("announcement");
const problem = document.getElementById("problem");

function focusedControl() {
  const element = document.activeElement;
  if (!element || element === document.body) return null;
  if (element.id) return `#${element.id}`;
  const { action, value } = element.dataset;
  if (!action) return null;
  return value === undefined
    ? `[data-action="${action}"]`
    : `[data-action="${action}"][data-value="${CSS.escape(value)}"]`;
}

let wantedFocus = null;

function draw(state) {
  // Redrawing replaces the buttons, so keyboard focus is put back afterwards.
  wantedFocus = focusedControl() ?? wantedFocus;

  renderPageHeader(header, state);
  if (state.overview) page.innerHTML = PAGES[state.tab](state);
  announcement.textContent = state.announcement;
  problem.textContent = state.problem;

  const messages = page.querySelector(".messages");
  if (messages) messages.scrollTop = messages.scrollHeight;

  const target = wantedFocus && document.querySelector(wantedFocus);
  if (target && !target.disabled) {
    target.focus({ preventScroll: true });
    wantedFocus = null;
  }
}

document.addEventListener("click", (event) => {
  const button = event.target.closest("button[data-action]");
  if (button) actions[button.dataset.action](button.dataset.value);
});

document.addEventListener("input", (event) => {
  // Saved without redrawing, so typing is never interrupted.
  if (event.target.name === "reply") getState().draft = event.target.value;
});

document.addEventListener("submit", (event) => {
  if (event.target.dataset.form !== "reply") return;
  event.preventDefault();
  actions.sendReply(new FormData(event.target).get("reply") ?? "");
});

onStateChange(draw);
updateState({ showWelcome: !wasWelcomeClosed() });
actions.start();
