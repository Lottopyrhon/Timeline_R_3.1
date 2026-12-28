import unittest
from datetime import date,timedelta
from timeline_r import candidati,terna,ranghi,profili,misura,calcola
class TestTimeline(unittest.TestCase):
 def setUp(self):
  self.rows=[(date(2026,1,1)+timedelta(days=i),tuple(range(1,6))) for i in range(432)]
 def test_860(self):
  p=candidati((1,2,3,4,5))
  self.assertEqual(len(p),860)
  self.assertEqual(len(set(p)),860)
  self.assertIn((1,2,90),p)
  self.assertNotIn((1,6,90),p)
 def test_terna(self):
  self.assertEqual(terna("64-11-63"),(11,63,64))
  with self.assertRaises(ValueError): terna("1-1-2")
 def test_ranghi(self):
  self.assertEqual(ranghi([1,1,3,2]),[1,1,4,3])
  self.assertEqual(ranghi([1,1,3,2],"desc"),[3,3,1,2])
 def test_misure(self):
  rev,p=profili(self.rows,6)
  s,t,w=misura((1,2,6),rev,p,(5,12,24,36,48,72))
  self.assertEqual(s,[5,12,24,36,48,72])
  self.assertEqual(t,[60,144,288,432,576,864])
  self.assertEqual(w,[10,10,None])
 def test_matrice(self):
  r,n=calcola(self.rows,6)
  self.assertEqual((len(r),n),(860,860))
  self.assertTrue(all(x["VS_STIMATO"] is None for x in r))
if __name__=="__main__": unittest.main()
