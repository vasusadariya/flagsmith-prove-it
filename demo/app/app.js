// Acme Checkout: a tiny page for the prove-it demo.
// Experiment: does a big, reassuring checkout button get more clicks than a small text button?
import flagsmith from "https://esm.sh/@flagsmith/flagsmith@12.6.0";
import { ENVIRONMENT_KEY } from "./config.js";

// One stable id per browser keeps analytics events associated with a visitor.
let uid = localStorage.getItem("acme-uid");
if (!uid) { uid = "web-" + crypto.randomUUID().slice(0, 12); localStorage.setItem("acme-uid", uid); }
document.getElementById("uid").textContent = uid;

await flagsmith.init({ environmentID: ENVIRONMENT_KEY, identity: uid, enableEvents: true });

const slot = document.getElementById("checkout");
let clicked = false;

function onCheckout() {
  clicked = true;
  flagsmith.trackEvent("checkout_click");
  flagsmith.flushEvents();
  slot.innerHTML = "<p>✅ Order placed. Thanks!</p>";
}

slot.innerHTML = `<button class="btn-big">Place order securely<small>Pay on delivery available</small></button>`;

slot.querySelector("button").addEventListener("click", onCheckout);

// guardrail: leaving without ordering counts as a bounce
document.addEventListener("visibilitychange", () => {
  if (document.visibilityState === "hidden" && !clicked) {
    flagsmith.trackEvent("bounce");
    flagsmith.flushEvents();
  }
});
