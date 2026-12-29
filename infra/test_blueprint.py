import unittest
from blueprint import generate


class Blueprint(unittest.TestCase):
    def test_environments(self):
        names = set()
        for env in ("production", "staging"):
            config = generate(
                env,
                "fixture",
                "https://" + env + ".invalid",
                ["sha256:" + "a" * 64] * 3,
            )
            self.assertEqual(config["databases"][0]["ipAllowList"], [])
            for s in config["services"]:
                self.assertNotIn(s["name"], names)
                names.add(s["name"])
                keys = [v["key"] for v in s["envVars"]]
                self.assertEqual(len(keys), len(set(keys)))
                self.assertNotIn("DSA_DATABASE_URL", keys)
                if s["type"] == "web":
                    self.assertFalse(any("DATABASE_URL" in k for k in keys))
                if not s["name"].endswith("deletion"):
                    self.assertNotIn("AUTH0_MANAGEMENT_CLIENT_SECRET", keys)
                self.assertIn("@sha256:", s["image"]["url"])

    def test_reject_tags(self):
        with self.assertRaises(ValueError):
            generate("production", "fixture", "https://example.invalid", ["latest"] * 3)


if __name__ == "__main__":
    unittest.main()
