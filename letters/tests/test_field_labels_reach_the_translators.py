# //// Neoffice — added file (no upstream equivalent)

"""Each visible field this app adds to another document has its label and its help in the translation template.

A Custom Field declared in a Python dictionary is stored in the database as it is written and translated when the form is drawn. The
extractor of the template reads `_()` calls only, so it never sees these words: no translator gets them and the desk shows them in
English (93 fields of our apps on 01.01.2027). Each text is therefore said once, in `_()`, in `letters/i18n_anchors.py`, which nobody calls.

A field added without its anchor makes this test red: add `_("<its label>")` and `_("<its description>")` there, never around the
definition itself, which would store one language for everybody.
"""

import ast
import re
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
TEMPLATE = APP / "locale" / "main.pot"
# A dictionary or a call with these two keys places a field in a document: the column of a report has no `insert_after`.
PLACED = {"fieldname", "insert_after"}
WORDS = ("label", "description")


def sources(word):
    """The modules of the app, its tests aside, that write this word."""
    for path in sorted(APP.glob("**/*.py")):
        if "tests" not in path.parts and not path.name.startswith("test_"):
            text = path.read_text(encoding="utf-8")
            if word in text:
                yield path, ast.parse(text)


def text_of(node):
    """The sentence a node writes, or None: an empty one, or one made at run time."""
    return node.value if isinstance(node, ast.Constant) and isinstance(node.value, str) and node.value.strip() else None


def keys_of(node):
    """What a dictionary, or a call by keyword, gives to each key it writes."""
    if isinstance(node, ast.Dict):
        return {text_of(key): value for key, value in zip(node.keys, node.values, strict=True) if key}
    return {keyword.arg: keyword.value for keyword in node.keywords} if isinstance(node, ast.Call) else {}


def is_visible_field(field):
    hidden = field.get("hidden")
    return PLACED <= set(field) and not (isinstance(hidden, ast.Constant) and hidden.value)


def helpers(tree):
    """The functions that make a field from the words they are given: their name, and the place of each word."""
    found = {}
    for function in ast.walk(tree):
        if isinstance(function, ast.FunctionDef):
            names = [argument.arg for argument in function.args.args]
            for field in filter(is_visible_field, map(keys_of, ast.walk(function))):
                words = [getattr(field.get(key), "id", None) for key in WORDS]
                found.setdefault(function.name, {}).update({name: names.index(name) for name in words if name in names})
    return {name: places for name, places in found.items() if places}


def field_texts(tree):
    """The label and the help of each visible field that a module places in a document."""
    made = helpers(tree)
    for node in ast.walk(tree):
        field = keys_of(node)
        if is_visible_field(field):
            yield from filter(None, (text_of(field.get(key)) for key in WORDS))
        elif isinstance(node, ast.Call) and getattr(node.func, "id", None) in made:
            for name, place in made[node.func.id].items():
                given = node.args[place] if place < len(node.args) else field.get(name)
                if text_of(given):
                    yield text_of(given)


def asked_texts(tree):
    """The sentences a module says in `_()`: what the extractor reads."""
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and getattr(node.func, "id", None) in ("_", "_lt") and node.args:
            yield text_of(node.args[0])


class TestFieldLabelsReachTheTranslators(unittest.TestCase):
    def test_a_field_without_its_anchor_is_seen(self):
        tree = ast.parse('FIELD = {"fieldname": "x", "insert_after": "y", "label": "A word", "description": "Its " "help"}')
        self.assertEqual(list(field_texts(tree)), ["A word", "Its help"])
        hidden = ast.parse('FIELD = {"fieldname": "x", "insert_after": "y", "label": "A word", "hidden": 1}')
        self.assertEqual(list(field_texts(hidden)), [])
        made = ast.parse(
            'def link(name, label, after="z", help=None):\n'
            '    return {"fieldname": name, "insert_after": after, "label": label, "description": help}\n'
            'FIELD = link("x", "A word", help="Its help")'
        )
        self.assertEqual(list(field_texts(made)), ["A word", "Its help"])

    def test_every_label_and_help_of_a_field_is_in_the_template(self):
        placed = {}
        for path, tree in sources("insert_after"):
            placed.update(dict.fromkeys(field_texts(tree), str(path.relative_to(APP))))
        self.assertGreaterEqual(len(placed), 3, "the reader of the fields no longer sees them")
        written = re.findall(r'^msgid (".+")$', TEMPLATE.read_text(encoding="utf-8"), re.M)
        known = {ast.literal_eval(text) for text in written}
        if not known.issuperset(placed):  # a template made before the last anchor
            known.update(text for _path, tree in sources("_(") for text in asked_texts(tree))
        self.assertEqual({text: path for text, path in placed.items() if text not in known}, {})
