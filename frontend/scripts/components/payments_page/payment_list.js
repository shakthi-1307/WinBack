// The failed payments, and how much money has come back.

import { safe } from "../../helpers/safe_text.js";

function row(payment, isSelected) {
  return `
    <li><button type="button" data-action="select-payment" data-value="${safe(payment.id)}"
        aria-pressed="${isSelected}">
      <span class="name">${safe(payment.customer)}</span>
      <span>${safe(payment.amount)}</span>
      <span class="status ${safe(payment.status)}">${safe(payment.status_label)}</span>
    </button></li>`;
}

export function paymentList(state) {
  const { payments, totals } = state.overview;
  return `
    <section class="sheet payment-list" aria-label="Failed payments">
      <div class="money">
        <strong>${safe(totals.recovered)}</strong>
        <span>recovered out of ${safe(totals.failed)}</span>
        <progress max="${totals.count}" value="${totals.recovered_count}"
          aria-label="${totals.recovered_count} of ${totals.count} payments recovered"></progress>
      </div>
      <ul>${payments.map((p) => row(p, p.id === state.selectedId)).join("")}</ul>
    </section>`;
}
