import unittest
from fractions import Fraction as F
from bhf_toolkit import *
class R04(unittest.TestCase):
    def test_stratified(self):
        c=[1,2,2,4];w=[8,1,9,3];g=['A','A','B','B'];B=9
        lo,hi=stratified_coupling_bounds(c,w,g,B)
        curves=[curve(c,[a,b,d,e],B) for a,b in [(8,1),(1,8)] for d,e in [(9,3),(3,9)]]
        self.assertEqual(list(lo),list(map(min,zip(*curves))))
        self.assertEqual(list(hi),list(map(max,zip(*curves))))
    def test_split(self):
        c=[1,3];w=[11,10];beta=F(3,5);C=sum(w)
        for k in [1,2,5,10]:
            a=split_curve(c,w,k,int(beta*len(c)*k))
            b=curve([1]*k+[3]*k,[11]*k+[10]*k,len(a)-1)
            self.assertEqual(list(a),list(b))
            z=ihfi(a,k*C,k*len(c),beta);u=fractional_integrated(c,w,beta)
            self.assertTrue(0<=u-z<=F(max(w),k*C))
    def test_fractional_full_and_empty(self):
        self.assertEqual(fractional_integrated([2],[4],F(4)),F(3,4))
        with self.assertRaises(ValueError): fractional_integrated([1],[1],0)
if __name__=='__main__':unittest.main()
