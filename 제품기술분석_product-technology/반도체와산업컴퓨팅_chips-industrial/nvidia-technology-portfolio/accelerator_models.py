#!/usr/bin/env python3
"""Independent CPU reference exercises; not NVIDIA SDK or hardware results."""
import math
import random
import unittest
import zlib


def conv_valid(image, kernel):
    h, w = len(image), len(image[0])
    kh, kw = len(kernel), len(kernel[0])
    if kh > h or kw > w or any(len(r) != w for r in image) or any(len(r) != kw for r in kernel):
        raise ValueError('invalid rectangular shapes')
    return [[sum(image[y+i][x+j]*kernel[i][j] for i in range(kh) for j in range(kw))
             for x in range(w-kw+1)] for y in range(h-kh+1)]


def tiled_gemm(a, b, tile):
    m, k, n = len(a), len(a[0]), len(b[0])
    if tile < 1 or len(b) != k or any(len(r) != k for r in a) or any(len(r) != n for r in b):
        raise ValueError('invalid matrix or tile')
    c = [[0]*n for _ in range(m)]
    for ii in range(0,m,tile):
        for jj in range(0,n,tile):
            for kk in range(0,k,tile):
                for i in range(ii,min(ii+tile,m)):
                    for j in range(jj,min(jj+tile,n)):
                        c[i][j] += sum(a[i][p]*b[p][j] for p in range(kk,min(kk+tile,k)))
    return c


def scale_ledger(values, reference_amax, format_max=448):
    """Counts out-of-range scaled inputs, not FP8 casting/rounding."""
    if reference_amax <= 0 or format_max <= 0:
        raise ValueError('positive range required')
    scaled = [x*format_max/reference_amax for x in values]
    return sum(abs(x)>format_max for x in scaled), scaled


def softmax(xs):
    if not xs or any(not math.isfinite(x) for x in xs):
        raise ValueError('finite nonempty vector required')
    ex = [math.exp(x-max(xs)) for x in xs]
    return [x/sum(ex) for x in ex]


def knn(vectors, query, k):
    if not 1 <= k <= len(vectors) or any(len(v) != len(query) for v in vectors):
        raise ValueError('invalid search geometry')
    return sorted(range(len(vectors)),key=lambda i:(sum((a-b)**2 for a,b in zip(vectors[i],query)),i))[:k]


def recall_at_k(exact, candidate):
    if not exact or len(set(exact)) != len(exact) or len(candidate) != len(exact) or len(set(candidate)) != len(candidate):
        raise ValueError('unique equal-size result lists required')
    return len(set(exact)&set(candidate))/len(exact)


def reciprocal_rank(ranked, relevant):
    return next((1/i for i,item in enumerate(ranked,1) if item in relevant),0.0)


def compressed_roundtrip(payload):
    packed = zlib.compress(payload)
    assert zlib.decompress(packed) == payload
    return len(packed), zlib.crc32(payload)


def oscillator(dt, steps, semi_implicit):
    """Unit mass/spring, x=1,v=0; returns dimensionless energy."""
    if dt <= 0 or steps < 0:
        raise ValueError('invalid step')
    x,v = 1.0,0.0
    for _ in range(steps):
        if semi_implicit:
            v -= dt*x
            x += dt*v
        else:
            x,v = x+dt*v,v-dt*x
    return 0.5*(x*x+v*v)


def poisson_residual(dx):
    """Centered second derivative of sin(pi*x) at x=0.5, plus pi^2*u."""
    if dx <= 0:
        raise ValueError('positive dx required')
    u = lambda x: math.sin(math.pi*x)
    return (u(.5+dx)-2*u(.5)+u(.5-dx))/dx**2+math.pi**2*u(.5)


def rgb_to_bgr_rows(buf, width, height, stride):
    if min(width,height) <= 0 or stride < 3*width or len(buf) != height*stride:
        raise ValueError('invalid image shape/stride')
    return bytes(buf[y*stride+3*x+c] for y in range(height) for x in range(width) for c in (2,1,0))


class Tests(unittest.TestCase):
    def test_conv(self): self.assertEqual(conv_valid([[1,2,3],[4,5,6],[7,8,9]],[[1,0],[0,-1]]),[[-4,-4],[-4,-4]])
    def test_conv_bad(self):
        with self.assertRaises(ValueError): conv_valid([[1]],[[1,2]])
    def test_gemm(self): self.assertEqual(tiled_gemm([[1,2,3],[4,5,6]],[[1,0],[0,1],[1,1]],2),[[4,5],[10,11]])
    def test_gemm_tail(self): self.assertEqual(tiled_gemm([[2,3]],[[4],[5]],4),[[23]])
    def test_scaling(self): self.assertEqual(scale_ledger([1,4,16],4)[0],1)
    def test_current(self): self.assertEqual(scale_ledger([1,4,16],16)[0],0)
    def test_softmax(self): self.assertAlmostEqual(sum(softmax([1000,1001,1002])),1)
    def test_softmax_shift(self): self.assertEqual(softmax([1,2]),softmax([1001,1002]))
    def test_knn(self): self.assertEqual(knn([[0,0],[2,0],[1,0]],[0,0],2),[0,2])
    def test_recall(self): self.assertEqual(recall_at_k([1,2,3,4],[1,2,5,6]),.5)
    def test_rank(self): self.assertEqual(reciprocal_rank([5,2,1],{1}),1/3)
    def test_rank_miss(self): self.assertEqual(reciprocal_rank([5,2],{1}),0)
    def test_compress(self): self.assertLess(compressed_roundtrip(b'abcd'*1024)[0],4096)
    def test_empty_payload(self): self.assertGreater(compressed_roundtrip(b'')[0],0)
    def test_explicit_energy(self): self.assertGreater(oscillator(.1,1000,False),1000)
    def test_semi_energy(self): self.assertLess(abs(oscillator(.1,1000,True)-.5),.04)
    def test_poisson_order(self): self.assertTrue(3.8 < abs(poisson_residual(.1)/poisson_residual(.05)) < 4.1)
    def test_color_stride(self): self.assertEqual(rgb_to_bgr_rows(bytes([1,2,3,99,4,5,6,99]),1,2,4),bytes([3,2,1,6,5,4]))
    def test_bad_stride(self):
        with self.assertRaises(ValueError): rgb_to_bgr_rows(bytes(3),1,1,2)


def main():
    print('CPU-ONLY REFERENCE EXERCISES -- NOT NVIDIA PRODUCT MEASUREMENTS',flush=True)
    print('CNN cross-correlation:',conv_valid([[1,2,3],[4,5,6],[7,8,9]],[[1,0],[0,-1]]))
    print('Tiled GEMM:',tiled_gemm([[1,2,3],[4,5,6]],[[1,0],[0,1],[1,1]],2))
    print('Out-of-range delayed/current:',scale_ledger([1,4,16],4)[0],scale_ledger([1,4,16],16)[0])
    print('Stable softmax:',[round(x,6) for x in softmax([1000,1001,1002])])
    print('Exact kNN:',knn([[0,0],[2,0],[1,0]],[0,0],2))
    print('Synthetic recall@4:',recall_at_k([1,2,3,4],[1,2,5,6]))
    print('Synthetic reciprocal rank:',reciprocal_rank([5,2,1],{1}))
    rng=random.Random(28)
    for name,data in [('repeated',b'abcd'*1024),('random',rng.randbytes(4096))]:
        size,crc=compressed_roundtrip(data)
        print(f'zlib {name}: {len(data)} -> {size} B, CRC32={crc:08x}')
    print(f'Oscillator energy explicit/semi-implicit: {oscillator(.1,1000,False):.6f} / {oscillator(.1,1000,True):.6f}')
    print(f'Poisson residual dx=.1/.05: {poisson_residual(.1):.8f} / {poisson_residual(.05):.8f}')
    print('RGB-to-BGR, padded rows:',list(rgb_to_bgr_rows(bytes([1,2,3,99,4,5,6,99]),1,2,4)),flush=True)
    return 0 if unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests)).wasSuccessful() else 1


if __name__=='__main__':
    raise SystemExit(main())
