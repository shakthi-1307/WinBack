// Everything that happened to one payment, newest first.

import { safe } from "../../helpers/safe_text.js";

export function activityList(activity) {
  const items = [...activity].reverse().map((event) => `
    <li>
      <span class="when">${safe(event.date)}</span>
      <div><strong>${safe(event.title)}</strong></div>
      ${event.detail ? `<div class="detail">${safe(event.detail)}</div>` : ""}
    </li>`).join("");
  return `
    <section class="activity">
      <h3>What has happened so far</h3>
      <ul>${items}</ul>
    </section>`;
}
