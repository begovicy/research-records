import unittest
from reserve import plan,replay

class ReserveTests(unittest.TestCase):
    def test_no_storage(self):
        p=plan([1,4,2],0,0,0,0,0)
        self.assertAlmostEqual(p["cap_kw"],4,places=6)
        self.assertEqual(replay(p,[1,3,1])["charge_kwh"],0)
    def test_terminal_increase(self):
        p=plan([0.,0.],2,1,1,0,1)
        self.assertAlmostEqual(p["cap_kw"],1/(2*.95),places=6)
        self.assertAlmostEqual(replay(p,[0,0])["soc_kwh"][-1],1,places=7)
    def test_no_load_no_required_charge(self):
        p=plan([0],1,1,1,.5,.5)
        self.assertLess(p["cap_kw"],1e-6)
        self.assertEqual(replay(p,[0])["charge_kwh"],0)
    def test_power_limit(self):
        p=plan([10],10,3,1,10,0)
        self.assertAlmostEqual(p["cap_kw"],9,places=6)
    def test_energy_limit(self):
        p=plan([3,3],1,2,3,1,0)
        self.assertAlmostEqual(p["cap_kw"],3-.95/2,places=6)
    def test_replay_dominance(self):
        p=plan([1,3,1,5],4,2,2,2,2)
        a=replay(p,[0,0,0,0]);b=replay(p,[0,0,0,0],True)
        self.assertLessEqual(a["charge_kwh"],b["charge_kwh"]+1e-10)
        self.assertGreaterEqual(a["soc_kwh"][-1],2-1e-8)
    def test_prefix(self):
        p=plan([2,4,3],4,2,2,2,2)
        self.assertEqual(replay(p,[1,0,0])["charge_kw"][0],replay(p,[1,4,3])["charge_kw"][0])
    def test_invalid(self):
        for args in [([],1,1,1,0,0),([-1],1,1,1,0,0),([float("nan")],1,1,1,0,0),
                     ([1],1,-1,1,0,0),([1],1,1,1,0,2),([1],1,0,1,0,1),
                     ([1],1,1,1,float("inf"),0)]:
            with self.subTest(args=args),self.assertRaises(ValueError):plan(*args)
        p=plan([1],1,1,1,.5,.5)
        with self.assertRaises(ValueError):replay(p,[2])
        with self.assertRaises(ValueError):replay(p,[0,1])
if __name__=="__main__":unittest.main()
