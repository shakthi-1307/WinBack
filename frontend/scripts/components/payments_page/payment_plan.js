// The middle column: the problem, the plan, and how WinBack got there.

import { safe } from "../../helpers/safe_text.js";
import { activityList } from "./activity_list.js";
import { ownerDecision } from "./owner_decision.js";
import { planCalendar } from "./plan_calendar.js";
import { replyMeaning } from "./reply_meaning.js";

export function paymentPlan(state) {
  const { payment, busy } = state;
  if (!payment) return '<section class="sheet payment-plan">Loading…</section>';
  const needsOwner = payment.status === "needs_owner";
  return `
    <article class="sheet payment-plan">
      <h2>${safe(payment.customer)}, ${safe(payment.amount)}</h2>
      <p class="problem-line">Why it failed: ${safe(payment.problem)}</p>
      <p class="headline">${safe(payment.headline)}</p>
      ${needsOwner ? "" : `<p class="note">${safe(payment.note)}</p>`}
      ${ownerDecision(payment, busy)}
      ${planCalendar(payment.days)}
      ${replyMeaning(payment.last_reply)}
      ${activityList(payment.activity)}
    </article>`;
}
