from __future__ import annotations

from types import SimpleNamespace  # //// Neoffice — for with_utils_only

import frappe
from frappe.email.doctype.notification.notification import Notification


def with_utils_only(context: dict) -> dict:
    """The context of a notification, where `frappe` holds the formatting helpers and nothing that reads a document."""
    # //// Neoffice — added: Frappe 15 gives a notification's template `frappe.utils` and nothing else. Frappe 16 gives it the
    # //// whole of the safe `frappe`, written for a template a System Manager wrote. A letter is written by a marketing account
    # //// and may be changed after its notification was enabled, so both the preview and the send keep the rule of Frappe 15.
    return {**context, "frappe": SimpleNamespace(utils=getattr(context.get("frappe"), "utils", None))}


class LettersNotification(Notification):
    """Extends Frappe's Notification to use a visual Letter as the email body.

    When a Notification document has its `letter` custom field set, the
    Letter's compiled HTML is used instead of the `message` field.  Any
    Jinja expressions written in the Letter's text blocks (e.g.
    ``{{ doc.customer_name }}``) are resolved against the standard Frappe
    notification context at send time.
    """

    def validate(self):
        super().validate()
        if getattr(self, "letter", None):
            self._validate_letter_unique()

    def _validate_letter_unique(self):
        existing = frappe.db.get_value(
            "Notification",
            {"letter": self.letter, "name": ("!=", self.name or "")},
            "name",
        )
        if existing:
            frappe.throw(
                frappe._(
                    "Letter {0} is already linked to Notification {1}. "
                    "Each Letter can only be linked to one Notification."
                ).format(self.letter, existing),
                frappe.ValidationError,
            )

    # //// Neoffice — Frappe 16 also hands over the subject and the message of the notification's e-mail template
    # //// (`template_content`): without it here, no notification of the site was sent by e-mail. A Letter takes its place, as it
    # //// takes the message's; Frappe 15 hands over nothing.
    def send_an_email(self, doc, context, *template_content):
        if getattr(self, "letter_message_type", None) == "Letter Builder" and getattr(self, "letter", None):
            original_message = self.message
            try:
                self.message = self._compile_letter()
                super().send_an_email(doc, with_utils_only(context))  # //// Neoffice — see with_utils_only
            finally:
                self.message = original_message
        else:
            super().send_an_email(doc, context, *template_content)  # //// Neoffice — Frappe 16 hands the template too

    def _compile_letter(self) -> str:
        """Compile the linked Letter's blocks into the HTML `send_an_email` sends.

        Trust boundary: the returned HTML still passes through Frappe's own
        `send_an_email` -> `frappe.render_template`, which resolves any
        `{{ doc.x }}` a Letters author wrote. That render already runs inside
        jinja2's SandboxedEnvironment with `safe_render=True` (blocks `.__`
        attribute access) — see `frappe/utils/jinja.py`. The exposure this
        leaves is limited to a lower-privileged Letters author needing a
        System Manager to knowingly link + enable the Notification first.
        """
        import json

        from letters.letters.utils.email_compiler import EmailCompiler

        letter = frappe.get_doc("Letter", self.letter)
        blocks = json.loads(letter.blocks_json or "[]")
        compiler = EmailCompiler(
            blocks,
            preview_text=letter.preview_text or "",
            email_width=letter.email_width or 600,
        )
        return compiler.compile()
