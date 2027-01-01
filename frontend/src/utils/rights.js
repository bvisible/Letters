// //// Neoffice — added file (no upstream equivalent): who writes letters and newsletters may have no right on the Notifications
// //// of the site. Their list, their section and their tab are then not offered, instead of being asked for and refused.

// Outside the desk (vite dev server) there is no frappe.model: the server alone decides.
export function mayReadNotifications() {
  const canRead = window.frappe?.model?.can_read;
  return canRead ? Boolean(canRead("Notification")) : true;
}
