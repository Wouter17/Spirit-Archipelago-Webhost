import unittest  # noqa: N999
from random import Random
from xml.dom import ValidationErr

import yaml
from schema import SchemaError

from BaseClasses import PlandoOptions
from worlds.spirit_island import SpiritIslandWorld

from ..Options import AdvancedBossGoals
from ..options.AdvancedGoals import _parse_str, _sum_pairs
from ..SpiritIslandLevels import Adversary, Aspect, Spirit


class SIOptionsTests(unittest.TestCase):
    def try_parse(self, config):
        try:
            AdvancedBossGoals.schema.validate(config)
        except SchemaError as e:
            self.fail(f"Verifying schema {config} raised error: {e}")

    def verify_goal(self, config):
        self.try_parse(config)
        goals = AdvancedBossGoals(config)
        goals.verify(SpiritIslandWorld, "player_name", PlandoOptions(0))
        g1 = goals.parsed(Random(0))
        g2 = goals.parsed(Random(0))
        self.assertEqual(g1, g2)


# If you change any of the tests here, you should also change the examples


class SIOptionsDocumentationTests(SIOptionsTests):
    def test_example_unweighted(self):
        config = """
            2:
                "The Kingdom of Sweden":
                    - "Finder of Paths Unseen"
                    - "A Spread of Rampant Green (Regrowth)"
            1:
                "The Kingdom of France (Plantation Colony)":
                    - "Finder of Paths Unseen"
        """
        cfg = yaml.safe_load(config)
        self.verify_goal(cfg)

    def test_example_weighted(self):
        config = """
            "min": 2
            "max": 4
            2:
                "The Kingdom of Sweden":
                    "Finder of Paths Unseen": 4
                    "A Spread of Rampant Green (Regrowth)": 2
            1:
                "The Kingdom of France (Plantation Colony)":
                    "Finder of Paths Unseen": 2
        """
        cfg = yaml.safe_load(config)
        self.verify_goal(cfg)

    def test_example_unweighted_changed_order(self):
        config = """
            "min": 2
            "max": 4
            "Finder of Paths Unseen":
                2:
                    - "The Kingdom of Sweden"
                1:
                    - "The Kingdom of France (Plantation Colony)"
            "A Spread of Rampant Green (Regrowth)":
                2:
                    - "The Kingdom of Sweden"
        """
        cfg = yaml.safe_load(config)
        self.verify_goal(cfg)

    def test_example_unweighted_multi_minmax(self):
        config = """
            "min": 2
            "max": 4
            "Finder of Paths Unseen":
                "min": 1
                "max": 2
                2:
                    - "The Kingdom of Sweden"
                    - "The Tsardom of Russia"
                1:
                    - "The Kingdom of France (Plantation Colony)"
            "A Spread of Rampant Green (Regrowth)":
                2:
                    - "The Kingdom of Sweden"
        """
        cfg = yaml.safe_load(config)
        self.verify_goal(cfg)


class SIOptionsGoalsTests(SIOptionsTests):
    def test_empty_config(self):
        self.try_parse({})

    def test_example_weighted_multi_minmax(self):
        config = """
                "min": 2
                "max": 4
                "Finder of Paths Unseen":
                    "min": 1
                    "max": 2
                    2:
                        "The Kingdom of Sweden": 2
                        "The Tsardom of Russia": 4
                    1:
                        "The Kingdom of France (Plantation Colony)": 3
                "A Spread of Rampant Green (Regrowth)":
                    2:
                        "The Kingdom of Sweden": 2
            """
        cfg = yaml.safe_load(config)
        self.verify_goal(cfg)

    def test_parse_adversary(self):
        for a in Adversary:
            try:
                AdvancedBossGoals.Adversary_schema.validate(a.value)
            except ValidationErr as e:
                self.fail(f"Failed adversary schema validation for {a} with {e}")
            res = _parse_str(a.value)
            self.assertIsInstance(res[1], Adversary)
            self.assertEqual(res[0], "adversary")

    def test_parse_spirit(self):
        for s in list(Spirit):
            name = s.full_name
            try:
                AdvancedBossGoals.Spirit_schema.validate(name)
            except ValidationErr as e:
                self.fail(f"Failed spirit schema validation for {s} with {e}")
            res = _parse_str(name)
            self.assertIsInstance(res[1], Spirit)
            self.assertEqual(res[0], "spirit")

    def test_parse_aspect(self):
        for a in list(Aspect):
            name = a.full_name
            try:
                AdvancedBossGoals.Spirit_schema.validate(name)
            except ValidationErr as e:
                self.fail(f"Failed aspect schema validation for {a} with {e}")
            res = _parse_str(name)
            self.assertIsInstance(res[1], Aspect)
            self.assertEqual(res[0], "spirit")

    def test_parse_level(self):
        for i in range(7):
            try:
                AdvancedBossGoals.Level_schema.validate(i)
            except ValidationErr as e:
                self.fail(f"Failed level schema validation for {i} with {e}")
            res = _parse_str(str(i))
            self.assertIsInstance(res[1], int)
            self.assertEqual(res[0], "level")

class SIOptionsUtilitiesTests(unittest.TestCase):
    def test_sum_pairs(self):
        self.assertEqual(_sum_pairs([(1,2),(3,4),(1,2),(2,2)]), (7, 10))
