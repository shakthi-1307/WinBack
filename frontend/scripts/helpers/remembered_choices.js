// Small per-browser choices. Works without storage too: the choice is just forgotten.

const WELCOME_KEY = "winback-welcome-closed";

export function wasWelcomeClosed() {
  try {
    return localStorage.getItem(WELCOME_KEY) === "yes";
  } catch {
    return false;
  }
}

export function rememberWelcomeClosed() {
  try {
    localStorage.setItem(WELCOME_KEY, "yes");
  } catch {
    // Storage is blocked. The guide will show again next time.
  }
}
