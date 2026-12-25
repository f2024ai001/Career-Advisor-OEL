"""Run:  python -m unittest -v"""
import os
import tempfile
import unittest

import storage
from engine import AdvisoryAgent


class AgentTests(unittest.TestCase):
    agent = AdvisoryAgent()

    def domain(self, **kw):
        return self.agent.advise("Beginner", **kw)["domain"]

    def test_clear_profiles(self):
        self.assertEqual(self.domain(skills="pandas, SQL", subjects="statistics"), "Data Scientist")
        self.assertEqual(self.domain(skills="Figma", interests="wireframing"), "UI/UX Designer")
        self.assertEqual(self.domain(skills="Java, git", subjects="DSA"), "Software Engineer")

    def test_alias_and_typo(self):
        self.assertIn("machine learning", self.agent.extract_terms("ML"))
        self.assertIn("statistics", self.agent.extract_terms("statistcs"))

    def test_negation(self):
        self.assertNotIn("design", self.agent.extract_terms("I do not like design"))

    def test_keyword_stuffing_counts_once(self):
        once = self.agent.advise("Beginner", skills="figma")["ranking"]
        many = self.agent.advise("Beginner", skills="figma, figma, figma")["ranking"]
        self.assertEqual(once, many)

    def test_unknown_input_gives_no_guess(self):
        self.assertIsNone(self.domain(interests="cooking"))

    def test_level_changes_roadmap(self):
        a = self.agent.advise("Beginner", skills="docker, aws")["courses"]
        b = self.agent.advise("Advanced", skills="docker, aws")["courses"]
        self.assertNotEqual(a, b)


class StorageTests(unittest.TestCase):
    def test_save_load_export(self):
        with tempfile.TemporaryDirectory() as d:
            log, out = os.path.join(d, "r.jsonl"), os.path.join(d, "r.csv")
            result = {"domain": "Data Scientist", "share": 50, "courses": ["A", "B"]}
            storage.save({"name": "=1+1", "level": "Beginner"}, result, log)
            with open(log, "a") as f:
                f.write("broken line\n")
            self.assertEqual(len(storage.load(log)), 1)
            self.assertEqual(storage.export_csv(out, log), 1)
            with open(out, encoding="utf-8-sig") as f:
                self.assertIn("'=1+1", f.read())


if __name__ == "__main__":
    unittest.main()
