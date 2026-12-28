import unittest
from AUDIT_EVENTI_36 import independent
from AUDIT_EVENTI_35_STRUTTURALE import flags,values
class TestIndependent(unittest.TestCase):
 def test_equivalence(self):
  rev=[{1} if i%3==0 else set() for i in range(1000)]
  for l in range(1,20):
   for lag in range(4):
    for skip in range(3):
     f=values(flags(list(range(0,1000,3)),l,'future',lag=lag,skip=skip))
     self.assertEqual(f,tuple(independent(rev,1,l,lag,skip,k) for k in (13,25,91)))
if __name__=='__main__':unittest.main()
