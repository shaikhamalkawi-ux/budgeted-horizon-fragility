import unittest, json
from pathlib import Path
from fractions import Fraction
from bhf_toolkit import scaled_weights,curve,audit,classify,critical,ihfi,inverse_area,coupling_bounds
class TestToolkit(unittest.TestCase):
    def test_benchmark(self):
        for r in json.loads((Path(__file__).resolve().parent/'synthetic_benchmark.json').read_text()):
            with self.subTest(r['id']):
                c=r['cost']; w,s=scaled_weights(r['capacity_decimal']); B=r['budget']; C=sum(map(int,w)); self.assertEqual(s,r['capacity_scale'])
                a=curve(c,w,sum(c)); self.assertEqual(list(a),r['exact_envelope_scaled'])
                V,E,A=audit(c,w,B); self.assertEqual({'V':V,'E':E,'A':A},r['conditional_values_scaled'])
                lo,hi=coupling_bounds(c,w,sum(c));self.assertEqual(list(lo),r['coupling_lower_scaled']);self.assertEqual(list(hi),r['coupling_upper_scaled'])
                self.assertEqual(str(ihfi(a,C,len(w),Fraction(1,2))),r['IHFI_beta_half'])
                self.assertEqual(ihfi(a,C,len(w),Fraction(1,2)),inverse_area(a,C,len(w),Fraction(1,2)))
    def test_ties_and_zero(self):
        w,s=scaled_weights(['1','1']); self.assertEqual(s,1);V,E,A=audit([1,1],w,1)
        self.assertEqual(classify(V,E,A,1),([True,True],[False,False]));self.assertEqual(audit([1,1],w,0),(0,[0,0],[None,None]))
        with self.assertRaises(ValueError):classify(0,[0],[None],0)
    def test_decimal_and_bounds(self):
        w,s=scaled_weights(['0.12345678901234567890123456789','2.01']);self.assertEqual(str(Fraction(int(w[0]),s)),'12345678901234567890123456789/100000000000000000000000000000')
        # capacity for one cheap slot, exact sorted controls
        lo,hi=coupling_bounds([1,3],[1,10],3);self.assertEqual(int(lo[1]),1);self.assertEqual(int(hi[1]),10)
    def test_invalid(self):
        for values in [['0'],['NaN'],['-3']]:
            with self.assertRaises(ValueError):scaled_weights(values)
        with self.assertRaises(ValueError):curve([0],[1],1)
        with self.assertRaises(ValueError):curve([1],[1],-1)
if __name__=='__main__':unittest.main()
