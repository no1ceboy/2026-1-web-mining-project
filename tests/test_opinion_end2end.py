import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from opinion_common import load_lexicon
from opinion_end2end import categories, chunks


class CharacterTokenizer:
    def __call__(self, text, **kwargs):
        return {'offset_mapping': [(i, i + 1) for i, c in enumerate(text) if not c.isspace()]}


class EndToEndDevelopmentTests(unittest.TestCase):
    def test_predicted_terms_map_or_remain_unmapped(self):
        lexicon = load_lexicon()
        self.assertIn('performance_stability', categories('crash', lexicon))
        self.assertEqual([], categories('unmapped_987654', lexicon))

    def test_long_clauses_are_split_with_original_offsets(self):
        text = 'crash! no bugs but music.'
        result = list(chunks(text, CharacterTokenizer(), max_tokens=3))
        self.assertGreater(len(result), 1)
        for start, end, chunk in result:
            self.assertEqual(text[start:end], chunk)
            self.assertLessEqual(sum(not c.isspace() for c in chunk), 3)


if __name__ == '__main__':
    unittest.main()
