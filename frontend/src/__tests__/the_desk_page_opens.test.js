/**
 * //// Neoffice — added file (no upstream equivalent).
 * The builder's page in the desk of Frappe 16, and for somebody without a right on the Notifications.
 *
 * Frappe 16 writes the title of the page it has just loaded through the page's own object
 * (views/pageview.js: `this.wrapper.page?.set_breadcrumbs([...])`). Ours had no such method: the page stopped there, the app
 * was mounted and never shown. And the list of letters asked for the Notifications of the site whoever opened it: refused,
 * it opened « no access » over the page.
 */
import { describe, it, expect, vi, afterEach } from "vitest";
import { readFileSync } from "fs";
import { resolve } from "path";
import { mayReadNotifications } from "../utils/rights";

const read = (rel) => readFileSync(resolve(__dirname, rel), "utf-8");

// Runs main.js on the page's element, as the desk does, with the Vue app left out: its imports are styles and components.
function runPageScript() {
  const wrapper = document.createElement("div");
  const mount = vi.fn();
  const app = { use: () => app, mount };
  window.frappe = { pages: { "letter-builder": wrapper } };
  const source = read("../main.js").replace(/^import .*$/gm, "");
  new Function("createApp", "createPinia", "FrappeUI", "App", "frappe", source)(
    () => app, () => ({}), {}, {}, window.frappe
  );
  return { wrapper, mount };
}

describe("the letter-builder page of the desk", () => {
  afterEach(() => delete window.frappe);

  it("takes the title Frappe 16 gives to every page", () => {
    const { wrapper, mount } = runPageScript();
    wrapper.on_page_load(wrapper);
    expect(mount).toHaveBeenCalledOnce();
    expect(() => wrapper.page?.set_breadcrumbs([{ label: "Letter Builder" }])).not.toThrow();
    expect(wrapper.page.hide_sidebar).toBe(true);
  });
});

describe("the notifications of the site", () => {
  afterEach(() => delete window.frappe);

  it("are offered to who may read them, and to nobody else", () => {
    window.frappe = { model: { can_read: (doctype) => doctype === "Notification" } };
    expect(mayReadNotifications()).toBe(true);
    window.frappe = { model: { can_read: () => false } };
    expect(mayReadNotifications()).toBe(false);
    window.frappe = { pages: {} }; // outside the desk
    expect(mayReadNotifications()).toBe(true);
  });

  it("are asked for nowhere without that question", () => {
    const list = read("../pages/LettersDashboard.vue");
    expect(list).toMatch(/async function loadNotifications\(\) \{[^}]*if \(!readsNotifications\) return;/);
    expect(list).toMatch(/v-if="readsNotifications"/);
    expect(read("../components/LetterSettings.vue")).toMatch(/s\.id === "notifications"\) return .*mayReadNotifications\(\)/);
  });
});
