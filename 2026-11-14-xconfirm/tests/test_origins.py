"""Origin identity: which organisation actually reported the story."""

import unittest

from xconfirm.origins import declared_origin, org_label


class TestDeclaredOrigin(unittest.TestCase):
    def test_according_to(self):
        self.assertEqual(declared_origin("Huang third affair, according to Reuters"), "reuters")

    def test_reuters_reports_prefix(self):
        self.assertEqual(declared_origin("Reuters reports Nvidia halves GPU output"), "reuters")

    def test_via(self):
        self.assertEqual(declared_origin("Nvidia halves GPU output via Reuters"), "reuters")

    def test_parenthetical_wire_slug(self):
        self.assertEqual(declared_origin("Nvidia halves GPU output (Reuters)"), "reuters")

    def test_trailing_dash_slug(self):
        self.assertEqual(declared_origin("Nvidia halves GPU output - Reuters"), "reuters")

    def test_reported_by(self):
        self.assertEqual(declared_origin("Chip supply cut reported by Reuters"), "reuters")

    def test_ap_alias_requires_case(self):
        self.assertEqual(declared_origin("FAA halts flights nationwide, according to AP"), "associated-press")
        # lowercase 'ap' inside a word must never resolve to the wire service
        self.assertIsNone(declared_origin("Snap ap proaches the market"))

    def test_afp_alias(self):
        self.assertEqual(declared_origin("Strike enters third week, AFP reports"), "afp")

    def test_associated_press_full_name(self):
        self.assertEqual(
            declared_origin("Storm warning issued via The Associated Press"), "associated-press"
        )

    def test_bloomberg(self):
        self.assertEqual(declared_origin("Nvidia demand outlook cut, Bloomberg reports"), "bloomberg")

    def test_no_attribution_returns_none(self):
        self.assertIsNone(declared_origin("Nvidia allegedly engineered scarcity by funding AI startups"))

    def test_plain_mention_is_not_attribution(self):
        # A story *about* Reuters is not a story reported *by* Reuters.
        self.assertIsNone(declared_origin("Reuters newsroom votes to strike over AI clause"))

    def test_first_position_wins(self):
        self.assertEqual(
            declared_origin("According to AP, then later Reuters reports a correction"),
            "associated-press",
        )

    def test_tie_is_deterministic(self):
        a = declared_origin("Reuters via AP")
        b = declared_origin("Reuters via AP")
        self.assertEqual(a, b)
        self.assertIn(a, {"reuters", "associated-press"})

    def test_empty(self):
        self.assertIsNone(declared_origin(""))
        self.assertIsNone(declared_origin(None))

    def test_org_label_is_human_readable(self):
        self.assertEqual(org_label("reuters"), "Reuters")
        self.assertEqual(org_label("associated-press"), "Associated Press")
        self.assertEqual(org_label("unknown-org"), "unknown-org")


if __name__ == "__main__":
    unittest.main()
