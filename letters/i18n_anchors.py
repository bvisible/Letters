# //// Neoffice — added file (no upstream equivalent)
"""The label and the help of each field this app adds to another document, said once so that the translators get them.

A Custom Field is declared as a plain dictionary and stored in the database as it is written; the desk translates it when it draws the
form. The extractor of the template reads `_()` calls only and never saw these words, so the desk showed them in English.

Never wrap the definition itself in `_()`: one language would be stored for everybody. A field without its anchor here turns this test
red: `tests/test_field_labels_reach_the_translators.py`.
"""

from frappe import _


def _i18n_anchors():
    """Never called: it exists so that the extractor finds the strings."""
    # install.py
    _("Email Body")
    _("Use a visual Letter design as the email body for this notification")
