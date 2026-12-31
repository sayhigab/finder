import unittest
from experiments import diodon_modality_metadata_preflight as e

class ModalityProxyTests(unittest.TestCase):
    def test_missing_annotation_is_not_alive(self):
        sig=e.signals({'description':'Peixe encontrado na praia','annotations':[]})
        self.assertFalse(e.accepted(sig,'alive_only'))
        self.assertFalse(e.accepted(sig,'alive_or_text_positive'))
        self.assertFalse(e.accepted(sig,'not_explicitly_dead'))

    def test_text_positive_languages_and_negative_precedence(self):
        for text in ('Scuba dive','fotografia subaquática no mergulho','Plongée','Buceando'):
            sig=e.signals({'description':text,'annotations':[],'tags':[]})
            self.assertTrue(e.accepted(sig,'text_positive_only'))
            self.assertFalse(e.accepted(sig,'alive_and_text_positive'))
        sig=e.signals({'description':'Underwater on a previous dive but found washed ashore','annotations':[]})
        self.assertFalse(e.accepted(sig,'alive_or_text_positive'))

    def test_alive_dead_conflict_fail_closed(self):
        sig=e.signals({'description':'Underwater',
          'annotations':[{'controlled_attribute_id':17,'controlled_value_id':18},{'controlled_attribute_id':17,'controlled_value_id':19}]})
        self.assertFalse(e.accepted(sig,'alive_or_text_positive'))
        sig=e.signals({'description':'underwater', 'annotations':[{'controlled_attribute_id':17,'controlled_value_id':18}]})
        self.assertTrue(e.accepted(sig,'alive_and_text_positive'))

    def test_uncertain_annotation_is_not_alive(self):
        sig=e.signals({'description':'diving','annotations':[{'controlled_attribute_id':17,'controlled_value_id':20}]})
        self.assertFalse(e.accepted(sig,'alive_or_text_positive'))
