#!/usr/bin/env python3
"""Tests for scripts/rebrand.py: python3 scripts/test_rebrand.py"""
import importlib.util, pathlib, unittest

HERE = pathlib.Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("rebrand", HERE / "rebrand.py")
rebrand = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rebrand)

KEYS = {"Open Zigzag", "Zigzag would restart into \0 now."}


def app(line):
    return rebrand.rewrite_swift(pathlib.PurePosixPath("Zigzag/App/Some.swift"), line, KEYS)


def test(line):
    return rebrand.rewrite_swift(pathlib.PurePosixPath("ZigzagTests/SomeTests.swift"), line, KEYS)


class Literals(unittest.TestCase):
    def test_the_codes_own_words_are_renamed(self):
        self.assertEqual(app(r'log("Zigzag is ready")'), r'log("Lacet is ready")')

    def test_a_catalog_key_stays_in_the_app_and_is_renamed_in_a_test(self):
        self.assertEqual(app(r'String(localized: "Open Zigzag")'), r'String(localized: "Open Zigzag")')
        self.assertEqual(test(r'#expect(title == "Open Zigzag")'), r'#expect(title == "Open Lacet")')

    def test_a_literal_inside_an_interpolation_is_read_as_its_own(self):
        self.assertEqual(app(r'x("\(n ? "none" : "\(c), since Zigzag opened \(d)")")'),
                         r'x("\(n ? "none" : "\(c), since Lacet opened \(d)")")')

    def test_a_catalog_key_with_a_literal_in_its_interpolation_stays(self):
        line = r'String(localized: "Zigzag would restart into \(v(a ?? "")) now.")'
        self.assertEqual(app(line), line)

    def test_a_key_stays_whatever_the_literal_in_its_interpolation_holds(self):
        for line in [r'String(localized: "Zigzag would restart into \(v ?? ")") now.")',
                     r'String(localized: "Zigzag would restart into \(f("(")) now.")']:
            self.assertEqual(app(line), line)

    def test_code_inside_an_interpolation_is_left_alone(self):
        self.assertEqual(app(r'"\(Zigzag.name) is Zigzag"'), r'"\(Zigzag.name) is Lacet"')

    def test_a_name_after_a_line_break_or_a_tab_is_renamed(self):
        self.assertEqual(app(r'"asked for\nZigzag in front\tZigzag"'), r'"asked for\nLacet in front\tLacet"')

    def test_a_backslash_then_n_is_not_a_line_break(self):
        self.assertEqual(app(r'"C:\\nZigzag and \\\nZigzag"'), r'"C:\\nZigzag and \\\nLacet"')

    def test_an_escaped_quote_does_not_end_the_literal(self):
        self.assertEqual(app(r'"say \"Zigzag\" twice" + "Zigzag"'), r'"say \"Lacet\" twice" + "Lacet"')

    def test_a_raw_string_is_one_literal(self):
        self.assertEqual(app(r'let j = #"{"name": "Zigzag"}"#'), r'let j = #"{"name": "Lacet"}"#')
        self.assertEqual(app(r'let re = #"\(Zigzag\)"# + "Zigzag"'), r'let re = #"\(Lacet\)"# + "Lacet"')

    def test_a_raw_string_ends_at_as_many_hashes_as_it_began_with(self):
        self.assertEqual(app(r'let j = ##"Zigzag "# and \##(n ? "Zigzag" : "") Zigzag"## + "Zigzag"'),
                         r'let j = ##"Lacet "# and \##(n ? "Lacet" : "") Lacet"## + "Lacet"')

    def test_names_kept_anywhere_stay(self):
        self.assertEqual(app(r'save("Zigzag Backup") + "Zigzag"'), r'save("Zigzag Backup") + "Lacet"')

    def test_a_comment_for_translators_stays_inside_a_raw_strings_interpolation(self):
        self.assertEqual(app(r'#"<a>\#(e(String(localized: "Open Zigzag", comment: "What Zigzag shows")))</a> Zigzag"#'),
                         r'#"<a>\#(e(String(localized: "Open Zigzag", comment: "What Zigzag shows")))</a> Lacet"#')

    def test_an_unclosed_literal_is_left_alone(self):
        self.assertEqual(app(r'let s = "Zigzag'), r'let s = "Zigzag')

    def test_a_marked_line_and_a_comment_keep_their_words(self):
        self.assertEqual(test(r'let p = "Zigzag/Resources" // rebrand:keep'), r'let p = "Zigzag/Resources" // rebrand:keep')
        self.assertEqual(app(r'// "Zigzag" is the name'), r'// "Zigzag" is the name')


class EnglishTable(unittest.TestCase):
    CATALOG = {"Open Zigzag": {},
               "menu.open-in-mini": {"localizations": {"en": {"stringUnit": {"state": "translated", "value": "Open in Zigzag Mini"}}}},
               "menu.close": {"localizations": {"en": {"stringUnit": {"state": "translated", "value": "Close"}}}},
               "Close Tab": {},
               "%lld tabs in Zigzag": {"localizations": {"en": {"variations": {"plural": {}}}}}}

    def test_a_string_gets_its_renamed_english_under_its_key_or_its_label(self):
        self.assertEqual(rebrand.own_english(self.CATALOG, {}),
                         {"Open Zigzag": "Open Lacet", "menu.open-in-mini": "Open in Lacet Mini",
                          "%lld tabs in Zigzag": "%lld tabs in Lacet"})

    def test_an_entry_the_table_has_is_left_to_it(self):
        self.assertEqual(rebrand.own_english(self.CATALOG, {"menu.open-in-mini": "x", "%lld tabs in Zigzag": "x"}), {"Open Zigzag": "Open Lacet"})


if __name__ == "__main__":
    unittest.main()
