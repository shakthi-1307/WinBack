// The buttons shown when WinBack hands a payment over to the shop owner.

import { safe } from "../../helpers/safe_text.js";

export function ownerDecision(payment, isBusy) {
  if (payment.status !== "needs_owner") return "";
  const off = isBusy ? "disabled" : "";
  const button = (choice, label) => `
    <button type="button" class="button" data-action="owner-decision"
      data-value="${choice}" ${off}>${label}</button>`;
  return `
    <section class="owner-decision">
      <h3>What do you want to do?</h3>
      <p>${safe(payment.note)}</p>
      <div class="choices">
        ${button("mark_paid", "Mark as paid")}
        ${button("continue", "Keep trying")}
        ${button("close", "Close this payment")}
      </div>
    </section>`;
}
