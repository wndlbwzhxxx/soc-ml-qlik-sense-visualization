"""Offline sanity checks on the instructor-provided SHAP export."""
import unittest
import numpy as np

from data import TEAM, THRESHOLD, load, card_explanation, origins, kind
from charts import waterfall_figure, top_figure, global_figure


class TestTeam33(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cards, cls.shap, cls.fields, cls.team, cls.team_global, cls.all_global = load()

    def test_package_shape(self):
        self.assertEqual(len(self.cards), 320)
        self.assertEqual(len(self.fields), 73)
        self.assertEqual(len(self.team), 8)
        self.assertEqual(self.team.outcome.value_counts().to_dict(), {"FN":2,"FP":2,"TN":2,"TP":2})

    def test_all_eight_cards(self):
        for eid in self.team.EntityId:
            with self.subTest(entity_id=eid):
                item = card_explanation(int(eid))
                self.assertLessEqual(item['diff'], 1e-6)
                self.assertEqual(len(item['top']), 10)
                self.assertEqual(len(item['contrib']), 73)
                self.assertAlmostEqual(item['raw'], item['base'] + item['top'].sum() + item['other'], places=10)
                prediction = item['proba'] >= THRESHOLD
                self.assertEqual(prediction, item['outcome'] in ('TP','FP'))
                wf = waterfall_figure(item)
                self.assertEqual(wf.data[0].type, 'waterfall')
                self.assertEqual(len(wf.data[0].y), 13)
                self.assertEqual(top_figure(item).data[0].type, 'bar')

    def test_engineered_origins(self):
        self.assertEqual(origins('src_is_private'), ('src',))
        self.assertEqual(origins('freq_Наименование'), ('Наименование',))
        self.assertEqual(origins('len_src'), ('src',))
        self.assertEqual(kind('src_is_private'), 'Расчётный')
        self.assertEqual(kind('Алерт'), 'Поле карточки')

    def test_global(self):
        self.assertEqual(len(self.team_global), 73)
        self.assertEqual(len(self.all_global), 73)
        self.assertEqual(global_figure(self.team_global).data[0].type, 'bar')


if __name__ == '__main__':
    unittest.main()
