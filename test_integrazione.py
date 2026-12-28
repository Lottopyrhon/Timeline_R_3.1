import unittest, tempfile, csv
from pathlib import Path
from datetime import date,timedelta
import timeline_r as m
import dim06_verificata as d
from integrazione import top10
class Integration(unittest.TestCase):
 def setUp(self):
  self.rows=[(date(2026,1,1)+timedelta(days=i),tuple(range(1,6))) for i in range(432)]
 def test_direct_vs_bridge(self):
  rev,p=m.profili(self.rows,6); p=d.prepara(p)
  self.assertEqual(m.misura((1,2,6),rev,p,d.F,6),d.misura((1,2,6),p))
  self.assertEqual(m.misura((1,2,6),rev,p,d.F,6),([5,12,24,36,48,72],[60,144,288,432,576,864],[10,10,None]))
 def test_dim07(self):
  rev,p=m.profili(self.rows,7)
  self.assertEqual(m.misura((1,2,6),rev,p,m.FINESTRE[7],7)[0],[12,24,36,48,60,232])
 def test_top(self):
  r,n=m.calcola(self.rows,6)
  with tempfile.TemporaryDirectory() as tmp:
   f=Path(tmp)/'out.csv';m.scrivi_csv(f,r);t=top10(f,r)
   with open(t,encoding='utf-8-sig') as h: data=list(csv.DictReader(h,delimiter=';'))
   self.assertEqual(len(data),10);self.assertEqual(data[0]['POSIZIONE'],'1')
   self.assertEqual(data[0]['VS_AUTORE'],'')
 def test_reference(self):
  r=d.calcola_righe([x[1] for x in reversed(self.rows)],(1,2,6))
  self.assertEqual(r,([5,12,24,36,48,72],[60,144,288,432,576,864],None))
