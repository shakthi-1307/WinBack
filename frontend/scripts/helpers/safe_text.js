// Makes text safe to place inside HTML. Used for everything a person can type.

const REPLACEMENTS = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };

export const safe = (value) =>
  String(value ?? "").replace(/[&<>"']/g, (character) => REPLACEMENTS[character]);
