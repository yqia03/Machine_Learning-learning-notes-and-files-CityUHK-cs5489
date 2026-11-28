import unittest

from evaluate import compare, spans


class BioEvaluationTest(unittest.TestCase):
    def test_adjacent_entities_of_same_type_are_distinct(self):
        self.assertEqual(spans("B-PER B-PER I-PER".split()), {("PER", 0, 1), ("PER", 1, 3)})

    def test_invalid_continuation_raises(self):
        for labels in ("O I-PER", "B-PER I-ORG", "S-PER"):
            with self.subTest(labels=labels), self.assertRaises(ValueError):
                spans(labels.split())

    def test_token_accuracy_masking_boundary_error(self):
        result = compare("B-PER I-PER O B-ORG".split(), "B-PER O O B-ORG".split())
        self.assertEqual(result, {"token_accuracy": .75, "precision": .5, "recall": .5, "f1": .5})

    def test_undefined_empty_metrics(self):
        self.assertEqual(compare([], []), dict.fromkeys(["token_accuracy", "precision", "recall", "f1"]))
        self.assertEqual(compare(["B-PER"], ["O"])["f1"], 0)

    def test_unequal_length(self):
        with self.assertRaises(ValueError):
            compare(["O"], [])
