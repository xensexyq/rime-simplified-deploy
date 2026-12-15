import unittest

from matching import chinese_codes, english_shortcuts


class MatchingTests(unittest.TestCase):
    def test_bounded_chinese_aliases(self):
        self.assertEqual(list(chinese_codes('ni hao')), ['nihao'])
        self.assertEqual(list(chinese_codes('shouyanbiaoding')), ['shouyanbiaoding'])
        codes = set(chinese_codes('shou yan biao ding'))
        self.assertTrue({'sybd', 'shouybd', 'shouyan', 'souyanbiaoding'} <= codes)
        self.assertFalse({'s', 'sy', 'shou', 'souyanbiaodin'} & codes)
        long_codes = set(chinese_codes('lang tao jin qian gu feng liu ren wu'))
        self.assertIn('ltjqgflrw', long_codes)
        self.assertIn('langtjqgflrw', long_codes)

    def test_exact_before_prefix_before_typo(self):
        entries = [('LeRobot', 'lerobot'), ('LeRobotDataset', 'lerobotdataset'),
                   ('GitHub', 'github'), ('Gith', 'gith'), ('PyTorch', 'pytorch'),
                   ('AI', 'ai')]
        codes = english_shortcuts(entries)
        self.assertEqual(codes['lerob'], 'LeRobot')
        self.assertEqual(codes['lerobot'], 'LeRobot')
        self.assertEqual(codes['gith'], 'Gith')
        self.assertEqual(codes['githb'], 'GitHub')
        self.assertEqual(codes['pytroch'], 'PyTorch')
        self.assertNotIn('ler', codes)
        self.assertNotIn('ia', codes)
