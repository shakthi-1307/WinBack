// What the page currently shows. One object, and a list of who to tell.

const state = {
  tab: "payments",
  health: null,
  overview: null,
  selectedId: null,
  payment: null,
  safetyRules: null,
  results: null,
  busy: false,
  sendingText: null,
  draft: "",
  announcement: "",
  problem: "",
  showWelcome: true,
};

const listeners = [];

export const getState = () => state;

export function updateState(changes) {
  Object.assign(state, changes);
  listeners.forEach((listener) => listener(state));
}

export const onStateChange = (listener) => listeners.push(listener);
