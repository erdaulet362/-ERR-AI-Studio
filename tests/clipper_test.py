import unittest
from clipper import suggest
class ClipperTest(unittest.TestCase):
 def test_rank(self):
  s=[dict(start=i,end=i+10,text="example words") for i in range(0,90,10)]
  r=suggest(s,30,2)
  self.assertEqual(len(r),2)
  self.assertTrue(r[0]["end"]<=r[1]["start"] or r[1]["end"]<=r[0]["start"])
 def test_invalid(self):
  with self.assertRaises(ValueError):suggest([dict(start=5,end=2,text="x")])
