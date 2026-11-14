"""Outlet identity: the registrable domain of the item URL, never the feed."""

import unittest

from xconfirm.outlets import registrable_domain


class TestRegistrableDomain(unittest.TestCase):
    def test_strips_www(self):
        self.assertEqual(registrable_domain("https://www.techcrunch.com/2026/11/13/x/"), "techcrunch.com")

    def test_keeps_subdomain_off(self):
        self.assertEqual(registrable_domain("https://edition.cnn.com/2026/11/13/us/x"), "cnn.com")

    def test_two_label_suffix_preserved(self):
        self.assertEqual(registrable_domain("https://www.bbc.co.uk/news/uk-1"), "bbc.co.uk")
        self.assertEqual(registrable_domain("https://news.com.au/x"), "news.com.au")

    def test_deep_subdomain_on_two_label_suffix(self):
        self.assertEqual(registrable_domain("https://amp.abc.net.au/x"), "abc.net.au")

    def test_bare_host_uppercase_and_port(self):
        self.assertEqual(registrable_domain("TECHCRUNCH.COM:443/x"), "techcrunch.com")

    def test_trailing_dot_host(self):
        self.assertEqual(registrable_domain("https://techcrunch.com./x"), "techcrunch.com")

    def test_missing_scheme_absolute_path(self):
        self.assertEqual(registrable_domain("//techcrunch.com/x"), "techcrunch.com")

    def test_empty_and_non_url(self):
        self.assertEqual(registrable_domain(""), "")
        self.assertEqual(registrable_domain(None), "")
        self.assertEqual(registrable_domain("nonsense"), "")

    def test_ip_literal_kept_whole(self):
        self.assertEqual(registrable_domain("http://192.168.0.41:8080/x"), "192.168.0.41")

    def test_identical_outlets_collapse(self):
        a = registrable_domain("https://techcrunch.com/2026/11/13/a/")
        b = registrable_domain("http://www.techcrunch.com/2026/11/12/b/")
        self.assertEqual(a, b)

    def test_different_outlets_do_not(self):
        self.assertNotEqual(
            registrable_domain("https://cointelegraph.com/news/x"),
            registrable_domain("https://reuters.com/x"),
        )

    def test_relative_path_is_not_an_outlet(self):
        self.assertEqual(registrable_domain("/2026/11/13/x/"), "")

    def test_ftp_scheme_still_parsed(self):
        self.assertEqual(registrable_domain("ftp://files.example.org/x"), "example.org")


if __name__ == "__main__":
    unittest.main()
