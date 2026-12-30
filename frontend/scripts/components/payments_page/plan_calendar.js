// The 21 days as a wall calendar, with what happened and what is planned.

import { safe } from "../../helpers/safe_text.js";

const WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];

const MARKS = {
  failed: "Failed",
  declined: "Bank said no",
  retry: "Try again",
  message: "Send link",
  paid: "Paid",
};

function dayCell(day, index) {
  const classes = ["day"];
  if (day.is_past) classes.push("past");
  if (day.is_today) classes.push("today");
  if (day.weekday === "Sun") classes.push("sunday");
  if (day.mark) classes.push(`has-${day.mark}`);

  const showMonth = index === 0 || day.number === 1;
  const meaning = [day.full, day.is_today ? "today" : "", MARKS[day.mark] ?? ""]
    .filter(Boolean).join(", ");
  const column = index === 0 ? ` style="grid-column:${WEEKDAYS.indexOf(day.weekday) + 1}"` : "";

  return `
    <li class="${classes.join(" ")}"${column}>
      <span class="visually-hidden">${safe(meaning)}</span>
      <span aria-hidden="true">
        <span class="number">${day.number}</span>
        ${showMonth ? `<span class="month">${safe(day.month)}</span>` : ""}
        ${day.mark ? `<span class="mark">${MARKS[day.mark]}</span>` : ""}
      </span>
    </li>`;
}

export function planCalendar(days) {
  const names = WEEKDAYS.map((name) =>
    `<li class="weekday ${name === "Sun" ? "sunday" : ""}" aria-hidden="true">${name}</li>`).join("");
  return `<ul class="plan-calendar" aria-label="Plan for the next 21 days">
    ${names}${days.map(dayCell).join("")}</ul>`;
}
