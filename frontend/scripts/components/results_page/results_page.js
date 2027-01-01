// WinBack compared with simple retrying, on 400 made-up payments.

import { safe } from "../../helpers/safe_text.js";
import { replyReadingResults } from "./reply_reading_results.js";

const number = new Intl.NumberFormat("en-IN");

function row(strategy, total) {
  const share = (strategy.recovered_payments / total) * 100;
  return `
    <tr class="${strategy.is_winback ? "winback" : ""}">
      <th scope="row">${safe(strategy.name)}</th>
      <td class="bar-space">${strategy.recovered_payments} of ${total}
        <span class="bar" style="width:${share.toFixed(1)}%"></span></td>
      <td>₹${number.format(strategy.recovered_rupees)}</td>
      <td>${strategy.charges_tried}</td>
      <td>${strategy.charges_that_could_never_work}</td>
      <td>${strategy.messages_sent}</td>
    </tr>`;
}

export function resultsPage(state) {
  const { results } = state;
  if (!results) return '<div class="reading-page"><p>Running 400 payments…</p></div>';
  return `
    <div class="reading-page">
      <h2>WinBack against simple retrying</h2>
      <p>Three ways of handling the same ${results.total_payments} failed payments,
         worth ₹${number.format(results.total_rupees)}.</p>
      <div class="sheet results" tabindex="0" role="region" aria-label="Results table">
        <table>
          <thead><tr>
            <th scope="col">Method</th><th scope="col">Payments recovered</th>
            <th scope="col">Money recovered</th><th scope="col">Charges tried</th>
            <th scope="col">Charges that could never work</th><th scope="col">Messages sent</th>
          </tr></thead>
          <tbody>${results.strategies.map((s) => row(s, results.total_payments)).join("")}</tbody>
        </table>
      </div>
      <section class="results-meaning">
        <h3>What this does and doesn’t prove</h3>
        <p>The payments and the bank’s answers are made up. The bank’s behaviour is fixed in a
           published file that every method shares, and WinBack never gets to see it.</p>
        <p>It shows that choosing the right day and the right action beats blind retrying in this
           simulation. It doesn’t include customer replies, which are measured separately below, and it is not a promise about real customers.</p>
      </section>
      ${replyReadingResults(results.reply_reading)}
    </div>`;
}
