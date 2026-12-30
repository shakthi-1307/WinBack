// Puts the three columns of the payments page together.

import { customerChat } from "./customer_chat.js";
import { paymentList } from "./payment_list.js";
import { paymentPlan } from "./payment_plan.js";
import { welcomeGuide } from "./welcome_guide.js";

export function paymentsPage(state) {
  return `
    ${welcomeGuide(state)}
    <div class="payments-page">
      ${paymentList(state)}
      ${paymentPlan(state)}
      ${customerChat(state)}
    </div>`;
}
