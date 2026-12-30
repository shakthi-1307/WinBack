// Three steps shown until the visitor closes them.

export function welcomeGuide(state) {
  if (!state.showWelcome) return "";
  return `
    <section class="welcome-guide" aria-label="How to try WinBack">
      <h2>Seven payments failed today. WinBack is working on them.</h2>
      <ol>
        <li>Pick a customer from the list.</li>
        <li>Reply to WinBack as that customer.</li>
        <li>Press “Go to next day” and see what happens.</li>
      </ol>
      <button type="button" class="button" data-action="close-welcome">Got it</button>
    </section>`;
}
