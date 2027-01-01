/**
 * //// Neoffice — added file (no upstream equivalent).
 * The builder's page in the desk of Frappe 16, and for somebody without a right on the Notifications.
 *
 * Frappe 16 writes and draws the trail of the page on screen through the page's own object
 * (views/pageview.js: `this.wrapper.page?.set_breadcrumbs([...])`). Ours only said it has no sidebar: the page stopped there,
 * the app was mounted and never shown. And the list of letters asked for the Notifications of the site whoever opened it: refused,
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

  it("answers all that Frappe 16 calls on the page on screen", () => {
    const { wrapper, mount } = runPageScript();
    wrapper.on_page_load(wrapper);
    expect(mount).toHaveBeenCalledOnce();
    // views/pageview.js, once the page is loaded
    expect(() => wrapper.page?.set_breadcrumbs([{ label: "Letter Builder" }])).not.toThrow();
    // views/container.js change_to, by frappe.breadcrumbs.update; the sidebar is settled after it
    expect(() => wrapper.page?.render_breadcrumbs()).not.toThrow();
    expect(wrapper.page.hide_sidebar).toBe(true);
    // views/breadcrumbs.js, when a script adds a step to the trail
    expect(wrapper.page.get_breadcrumbs()).toEqual([{ label: "Letter Builder" }]);
    // ui/alt_keyboard_shortcuts.js, at each press of Alt
    expect(wrapper.page.wrapper[0]).toBe(wrapper);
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
