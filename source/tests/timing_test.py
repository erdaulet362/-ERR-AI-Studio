import unittest
from timing import visemes
class TimingTest(unittest.TestCase):
 def test_lips(self):
  v=visemes([('m',10),('ɑ',10),('o',10)],30,240,8)
  self.assertEqual(v,[[0,0]]*5+[[23,23],[12,18],[0,0]])
 def test_invalid(self):
  with self.assertRaises(ValueError):visemes([('a',99)],100,240,10)
