import unittest

from src.devtools_aggregate import choose_listing


class ListingDecisionTest(unittest.TestCase):
    def test_developer_tool_is_kept_and_generic_article_is_dropped(self):
        kept = choose_listing("Trace SDK", "https://example.test/trace", "example.test", "An API for developer observability")
        dropped = choose_listing("Weekly news", "https://example.test/news", "example.test", "A general industry roundup")
        self.assertIsNotNone(kept)
        self.assertEqual(kept.source, "example.test")
        self.assertIsNone(dropped)


if __name__ == "__main__":
    unittest.main()
