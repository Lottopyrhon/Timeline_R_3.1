import unittest
from AUDIT_EVENTI_35_STRUTTURALE import flags,values,score,TARGET
class TestAudit(unittest.TestCase):
 def test_no_future(self):
  p=list(range(0,1000,3)); f=flags(p,18,'future');self.assertFalse(f[0][2]);self.assertEqual(f[0][1],0)
 def test_known_34(self):
  # test sintetico per il criterio future e skip, non archivio ASU
  p=list(range(0,2000,3)); self.assertEqual(values(flags(p,18,'future',skip=1)),(8,20,86))
 def test_exact_score(self): self.assertEqual(score(TARGET),(0,9,0))
 def test_insufficient(self): self.assertIsNone(flags([1,2,3],7,'future'))
 def test_blocks(self):
  p=list(range(0,2000,2)); f=flags(p,7,'ref_blocks');self.assertEqual(len(f),91);self.assertTrue(all(x[2] for x in f))
 def test_past(self):
  p=list(range(0,2000,2));f=flags(p,7,'past');self.assertEqual(values(f),(13,25,91))
if __name__=='__main__':unittest.main()
