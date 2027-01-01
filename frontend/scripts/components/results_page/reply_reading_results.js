// How well each reader understood the labelled test replies.

import { safe } from "../../helpers/safe_text.js";

const percent = (share) => `${Math.round(share * 100)}%`;

function row(reader) {
  const share = reader.correct / reader.total;
  const [low, high] = reader.likely_range;
  return `
    <tr>
      <th scope="row">${safe(reader.reader)}</th>
      <td class="bar-space">${reader.correct} of ${reader.total} (${percent(share)})
        <span class="bar" style="width:${percent(share)}"></span></td>
      <td>${percent(low)} to ${percent(high)}</td>
      <td>${reader.harmful}</td>
    </tr>`;
}

export function replyReadingResults(results) {
  if (!results) return "";
  return `
    <section class="results-meaning">
      <h2>How well replies are understood</h2>
      <p>Each reader got the same test replies in English, Tamil and Hindi. A reply counts only if
         both the meaning and the date are right.</p>
      <div class="sheet results" tabindex="0" role="region" aria-label="Reply reading results">
        <table>
          <thead><tr>
            <th scope="col">Reader</th><th scope="col">Understood correctly</th>
            <th scope="col">Likely true accuracy</th><th scope="col">Harmful mistakes</th>
          </tr></thead>
          <tbody>${results.readers.map(row).join("")}</tbody>
        </table>
      </div>
      <p>A harmful mistake could charge someone who didn’t agree, charge on the wrong day, or keep
         messaging someone who asked to be left alone. The replies were written for this test and
         are not from real customers.</p>
    </section>`;
}
