import math
import unittest
from evidence import latency, power, axi, shmoo, counter_delta, ber_zero

class EvidenceTests(unittest.TestCase):
    def test_latency(self):
        rows=[{"status":"OK","latency_us":i} for i in range(1,101)]+[{"status":"TIMEOUT"}]
        r=latency(rows)
        self.assertEqual((r["total"],r["p50_us"],r["p95_us"],r["p99_us"],r["TIMEOUT"]),(101,50,95,99,1))
    def test_latency_all_failed(self):
        self.assertIsNone(latency([{"status":"ERROR"}])["p99_us"])
    def test_latency_bad(self):
        for rows in ([],[{"status":"OK","latency_us":"nan"}],[{"status":"OK","latency_us":-1}],[{"status":"PASS"}]):
            with self.subTest(rows=rows), self.assertRaises(ValueError): latency(rows)
    def test_power(self):
        rows=[dict(seconds=i,volts=2,amps=i+1) for i in range(3)]
        r=power(rows); self.assertEqual((r["energy_j"],r["mean_w"]),(8,4))
    def test_power_bad_time(self):
        with self.assertRaises(ValueError): power([dict(seconds=0,volts=1,amps=1)]*2)
    def test_power_nonfinite(self):
        with self.assertRaises(ValueError): power([dict(seconds=0,volts="inf",amps=1),dict(seconds=1,volts=1,amps=1)])
    @staticmethod
    def row(c,v,r,d,reset=1,last=0):
        return dict(cycle=c,valid=v,ready=r,data=hex(d),strb="0xf",last=last,reset_n=reset)
    def test_axi_good(self):
        a=self.row; r=axi([a(0,1,0,7),a(1,1,0,7),a(2,1,1,7)])
        self.assertEqual((r["handshakes"],r["violations_at_cycles"]),(1,[]))
    def test_axi_bad_data(self):
        a=self.row; self.assertEqual(axi([a(0,1,0,7),a(1,1,1,8)])["violations_at_cycles"],[1])
    def test_axi_bad_valid(self):
        a=self.row; self.assertEqual(axi([a(0,1,0,7),a(1,0,1,7)])["violations_at_cycles"],[1])
    def test_axi_reset(self):
        a=self.row; self.assertEqual(axi([a(0,1,0,7),a(1,0,0,0,0),a(2,1,1,8)])["violations_at_cycles"],[])
    def test_axi_gap(self):
        a=self.row
        with self.assertRaises(ValueError): axi([a(0,1,0,7),a(2,1,1,7)])
    def test_axi_end(self):
        self.assertTrue(axi([self.row(0,1,0,7)])["trailing_stall_unresolved"])
    def test_shmoo(self):
        def r(s,v=1): return dict(volts=v,mhz=100,temp_c=25,status=s)
        result=shmoo([r("PASS"),r("FAIL"),r("PASS",2),r("BLOCKED",2),r("PASS",3)])
        self.assertEqual([x["status"] for x in result],["FAIL","INCOMPLETE","PASS"])
    def test_shmoo_bad(self):
        with self.assertRaises(ValueError): shmoo([dict(volts=1,mhz=1,temp_c=1,status="UNKNOWN")])
    def test_counter(self):
        self.assertEqual(counter_delta(100,105),5)
        self.assertEqual(counter_delta(255,2,8),3)
        with self.assertRaises(ValueError): counter_delta(255,2)
        with self.assertRaises(ValueError): counter_delta(256,2,8)
    def test_ber(self):
        self.assertAlmostEqual(ber_zero(1),.95)
        self.assertTrue(math.isclose(ber_zero(3750000000000),7.988619396e-13,rel_tol=1e-8))
        with self.assertRaises(ValueError): ber_zero(0)

if __name__=="__main__": unittest.main()
