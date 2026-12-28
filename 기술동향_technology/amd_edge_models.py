#!/usr/bin/env python3
"""Educational models only. No hardware access or AMD-specific measurements."""
import itertools
import math
import unittest


def fold_bn(w, b, mu, var, gamma, beta, eps=0.0):
    if var + eps <= 0:
        raise ValueError('positive variance plus epsilon required')
    a = gamma / math.sqrt(var + eps)
    return a*w, a*(b-mu)+beta


def conv_macs(h, w, cin, cout, kh, kw, groups=1):
    if min(h,w,cin,cout,kh,kw,groups) < 1 or cin % groups or cout % groups:
        raise ValueError('invalid convolution geometry')
    return h*w*cout*kh*kw*(cin//groups)


def sdf_repetitions(p, c):
    if min(p,c) < 1:
        raise ValueError('positive rates required')
    d = math.gcd(p,c)
    return c//d, p//d


def sdf_schedule(p, c, capacity, schedule):
    if min(p,c,capacity) < 1:
        raise ValueError('positive rates and capacity required')
    occupancy = 0
    trace = []
    for op in schedule:
        if op not in ('P','C'):
            raise ValueError('unknown firing')
        nxt = occupancy + (p if op == 'P' else -c)
        if not 0 <= nxt <= capacity:
            raise BufferError('blocked firing')
        occupancy = nxt
        trace.append(nxt)
    return trace


def pipeline_cycles(items, stages):
    if items < 1 or not stages or min(stages) < 1:
        raise ValueError('invalid pipeline')
    return sum(stages)+(items-1)*max(stages)


def ui_ps(bit_rate_gbps, bits_per_symbol):
    if min(bit_rate_gbps,bits_per_symbol) <= 0:
        raise ValueError('positive rates required')
    return 1000*bits_per_symbol/bit_rate_gbps


def reflection(z0, zl):
    if min(z0,zl) <= 0:
        raise ValueError('positive resistive impedances required')
    return (zl-z0)/(zl+z0)


def toy_dfe(bits, tap=.25):
    """Noiseless two-tap toy channel, not an AMD receiver emulator."""
    prev_input = prev_decision = 0
    result = []
    for x in bits:
        if x not in (-1,1):
            raise ValueError('bipolar symbols required')
        y = x + tap*prev_input
        decision = 1 if y-tap*prev_decision >= 0 else -1
        result.append(decision)
        prev_input, prev_decision = x, decision
    return result


def nv12_bytes(w, h):
    if min(w,h) < 2 or w%2 or h%2:
        raise ValueError('positive even tightly packed dimensions required')
    return w*h*3//2


def psnr(mse, max_value=255):
    if mse < 0 or max_value <= 0:
        raise ValueError('invalid error or full scale')
    return math.inf if mse == 0 else 10*math.log10(max_value**2/mse)


def response_time(c, deadline, higher, blocking=0):
    """Single-core ideal fixed-priority model. None denotes deadline exceeded."""
    if min(c,deadline) <= 0 or blocking < 0 or any(min(x,t)<=0 for x,t in higher):
        raise ValueError('invalid task parameters')
    r = c+blocking
    while r <= deadline:
        nxt = c+blocking+sum(math.ceil(r/t)*x for x,t in higher)
        if nxt == r:
            return r
        r = nxt
    return None


def target_impedance(dv, di):
    if dv < 0 or di <= 0:
        raise ValueError('invalid load-step model')
    return dv/di


def thermal_pair(r11,r12,r21,r22,p1,p2):
    return r11*p1+r12*p2, r21*p1+r22*p2


class Models(unittest.TestCase):
    def test_bn(self):
        w,b = fold_bn(2,1,3,4,4,.5)
        self.assertEqual((w,b),(4,-3.5))
        for x in range(-10,11):
            self.assertAlmostEqual(w*x+b,4*((2*x+1)-3)/2+.5)

    def test_conv(self):
        self.assertEqual(conv_macs(64,64,16,32,3,3),18_874_368)
        self.assertEqual(conv_macs(64,64,16,32,3,3,2),9_437_184)

    def test_partition(self):
        self.assertAlmostEqual(20/(18/10+2+1.5),20/5.3)

    def test_sdf(self):
        self.assertEqual(sdf_repetitions(3,2),(2,3))
        self.assertEqual(sdf_schedule(3,2,4,'PCPCC'),[3,1,4,2,0])
        with self.assertRaises(BufferError): sdf_schedule(3,2,3,'PCPCC')
        with self.assertRaises(BufferError): sdf_schedule(3,2,4,'C')

    def test_pipeline(self):
        self.assertEqual(pipeline_cycles(1000,[3,5,2]),5005)
        self.assertAlmostEqual(pipeline_cycles(1000,[3,5,2])/200e6*1e6,25.025)

    def test_ui(self):
        self.assertAlmostEqual(ui_ps(6.25,1),160)
        self.assertAlmostEqual(ui_ps(112,2),17.857142857142858)
        self.assertAlmostEqual(1/ui_ps(112,2),.056)

    def test_channel(self):
        self.assertAlmostEqual(reflection(100,120),1/11)
        self.assertAlmostEqual(-20*math.log10(abs(reflection(100,120))),20.8278537032)

    def test_equalizer(self):
        for bits in itertools.product((-1,1),repeat=8):
            self.assertEqual(toy_dfe(bits),list(bits))

    def test_ethernet_clock(self):
        self.assertAlmostEqual(4*25.78125*64/66,100)
        self.assertAlmostEqual(100e6*100e-6,10000)
        self.assertAlmostEqual(1000/10000,.1)

    def test_optical(self):
        self.assertAlmostEqual(100*1.47/299792458*1e6,.4903392199)
        self.assertEqual(0-3-(-8),5)
        self.assertAlmostEqual(800e9*5e-12,4)

    def test_video(self):
        self.assertEqual(3840*2160*60,497664000)
        self.assertEqual(nv12_bytes(3840,2160),12441600)
        self.assertEqual(nv12_bytes(3840,2160)*60*4,2985984000)
        self.assertEqual(3840*2160*120*30,29859840000)

    def test_psnr_backlog(self):
        self.assertAlmostEqual(psnr(4),42.1102036954)
        self.assertTrue(math.isinf(psnr(0)))
        self.assertEqual(30/(60-50),3)

    def test_response(self):
        self.assertEqual(response_time(1,5,[]),1)
        self.assertEqual(response_time(2,10,[(1,5)]),3)
        self.assertEqual(response_time(4,20,[(1,5),(2,10)]),8)
        self.assertIsNone(response_time(4,5,[(2,5)]))

    def test_drift(self):
        self.assertAlmostEqual(40e-6*60*1000,2.4)

    def test_pdn(self):
        self.assertAlmostEqual(target_impedance(.020,100),.0002)
        self.assertAlmostEqual(100e-12*1e9,.1)
        self.assertAlmostEqual(1/(2*math.pi*math.sqrt(100e-9*.5e-9))/1e6,22.5079079039)

    def test_thermal(self):
        self.assertEqual(thermal_pair(.2,.05,.05,.3,100,40),(22,17))
        self.assertAlmostEqual(.2*10,2)
        self.assertAlmostEqual(1-math.exp(-1),.6321205588)
        self.assertAlmostEqual(.1*4180*5,2090)
        self.assertAlmostEqual(30*10e-6*50*1000,15)

    def test_invalid(self):
        with self.assertRaises(ValueError): fold_bn(1,0,0,0,1,0)
        with self.assertRaises(ValueError): nv12_bytes(3,2)
        with self.assertRaises(ValueError): response_time(1,5,[(0,5)])


if __name__ == '__main__':
    print('Educational models only; no hardware execution', flush=True)
    unittest.main(verbosity=2)
