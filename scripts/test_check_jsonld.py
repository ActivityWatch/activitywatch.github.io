import importlib.util
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "check_jsonld", Path(__file__).with_name("check_jsonld.py")
)
check_jsonld = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check_jsonld)


def page(block: str, tag: str = 'type="application/ld+json"') -> str:
    return f"<html><script {tag}>{block}</script></html>"


class CheckHtmlTests(unittest.TestCase):
    def test_valid_block_passes(self):
        self.assertEqual(check_jsonld.check_html(page('{"@type": "WebSite"}')), [])

    def test_unparseable_block_fails(self):
        self.assertEqual(len(check_jsonld.check_html(page('{"a": "x\ny"}'))), 1)

    def test_non_json_constants_fail(self):
        for const in ("NaN", "Infinity", "-Infinity"):
            with self.subTest(const=const):
                errors = check_jsonld.check_html(page(f'{{"ratingValue": {const}}}'))
                self.assertEqual(len(errors), 1)
                self.assertIn(const, errors[0])

    def test_spaced_and_unquoted_type_attributes_are_checked(self):
        for tag in (
            'type = "application/ld+json"',
            "type=application/ld+json",
            "type='application/ld+json'",
            'TYPE="Application/LD+JSON"',
            'type="application/ld+json" nonce="abc"',
            'nonce="abc" type="application/ld+json"',
        ):
            with self.subTest(tag=tag):
                errors = check_jsonld.check_html(page('{"a": "x\ny"}', tag=tag))
                self.assertEqual(len(errors), 1)

    def test_data_type_attribute_is_not_treated_as_ld_json(self):
        for tag in (
            'data-type="application/ld+json"',
            'data-type="application/ld+json" type="text/javascript"',
        ):
            with self.subTest(tag=tag):
                self.assertEqual(
                    check_jsonld.check_html(page("var notJson = {", tag=tag)), []
                )

    def test_plain_scripts_are_ignored(self):
        html = (
            "<html><script>var x = {;</script>"
            '<script type="text/javascript">{oops</script></html>'
        )
        self.assertEqual(check_jsonld.check_html(html), [])

    def test_multiple_blocks_are_numbered_in_document_order(self):
        html = (
            '<script type="application/ld+json">{"ok": true}</script>'
            '<script type="application/ld+json">{"a": "x\ny"}</script>'
        )
        errors = check_jsonld.check_html(html)
        self.assertEqual(len(errors), 1)
        self.assertTrue(errors[0].startswith("block 1:"))

    def test_entities_are_not_decoded_inside_ld_json(self):
        # JSON strings may legitimately contain "&amp;" text; the checker must
        # validate the raw script text a browser/search engine sees.
        self.assertEqual(
            check_jsonld.check_html(page('{"name": "A &amp; B"}')), []
        )

    def test_unclosed_final_script_is_reported(self):
        for body in ('{"ok": true}', '{"a": "x\ny"}', ""):
            with self.subTest(body=body):
                html = page("{}") + f'<script type="application/ld+json">{body}'
                self.assertEqual(
                    check_jsonld.check_html(html), ["block 1: missing </script>"]
                )


if __name__ == "__main__":
    unittest.main()
