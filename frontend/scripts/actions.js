// What each button does: ask the server, then update the state.

import { api } from "./helpers/api_client.js";
import { getState, updateState } from "./helpers/app_state.js";
import { rememberWelcomeClosed } from "./helpers/remembered_choices.js";

async function whileBusy(work) {
  if (getState().busy) return;
  updateState({ busy: true, problem: "" });
  try {
    await work();
  } catch (error) {
    updateState({ problem: error.message });
  } finally {
    updateState({ busy: false, sendingText: null });
  }
}

async function showOverview(overview, announcement = "") {
  const selectedId = getState().selectedId ?? overview.payments[0].id;
  const payment = await api.payment(selectedId);
  updateState({ overview, selectedId, payment, announcement });
}

function describeNewDay(before, after) {
  const { weekday, number, month } = after.today;
  const previous = new Map(before.payments.map((p) => [p.id, p.status]));
  const changed = (status) => after.payments
    .filter((p) => p.status === status && previous.get(p.id) !== status)
    .map((p) => p.customer.split(" ")[0]);

  const parts = [`It is now ${weekday}, ${number} ${month}.`];
  const paid = changed("paid");
  const needsYou = changed("needs_owner");
  if (paid.length) parts.push(`${paid.join(" and ")} paid.`);
  if (needsYou.length) parts.push(`${needsYou.join(" and ")} needs your decision.`);
  return parts.join(" ");
}

async function changePayment(request) {
  const payment = await request;
  const [overview, health] = await Promise.all([api.overview(), api.health()]);
  updateState({ payment, overview, health, announcement: "" });
}

export const actions = {
  start: () => whileBusy(async () => {
    const overview = await api.overview();
    updateState({ health: await api.health() });
    await showOverview(overview);
  }),

  "open-tab": (tab) => whileBusy(async () => {
    updateState({ tab, announcement: "" });
    if (tab === "safety") updateState({ safetyRules: (await api.safetyRules()).rules });
    if (tab === "results" && !getState().results) updateState({ results: await api.results() });
  }),

  "select-payment": (id) => whileBusy(async () => {
    updateState({ selectedId: id, payment: await api.payment(id), draft: "", announcement: "" });
    // On a phone the plan sits below the list, so bring it into view.
    if (window.matchMedia("(max-width: 760px)").matches) {
      document.querySelector(".payment-plan")?.scrollIntoView();
    }
  }),

  "next-day": () => whileBusy(async () => {
    const before = getState().overview;
    const after = await api.nextDay();
    await showOverview(after, describeNewDay(before, after));
  }),

  pause: () => whileBusy(async () =>
    showOverview(await api.pause(), "WinBack is paused. Nothing will be charged or sent.")),

  resume: () => whileBusy(async () =>
    showOverview(await api.resume(), "WinBack is working again.")),

  "start-again": () => whileBusy(async () => {
    updateState({ selectedId: null, draft: "" });
    await showOverview(await api.startAgain(), "Everything is back to the first day.");
  }),

  "close-welcome": () => {
    rememberWelcomeClosed();
    updateState({ showWelcome: false });
  },

  "send-suggestion": (text) => actions.sendReply(text),

  sendReply: (text) => whileBusy(async () => {
    const trimmed = text.trim();
    if (!trimmed) throw new Error("Write a reply first.");
    updateState({ sendingText: trimmed, announcement: "" });
    // crypto.randomUUID only exists on https and localhost.
    const messageId = `${Date.now()}-${Math.random().toString(36).slice(2)}`;
    await changePayment(api.reply(getState().selectedId, messageId, trimmed));
    updateState({ draft: "" });
  }),

  pay: () => whileBusy(() => changePayment(api.pay(getState().selectedId))),

  "owner-decision": (choice) =>
    whileBusy(() => changePayment(api.ownerDecision(getState().selectedId, choice))),
};
