#!/usr/bin/env python3
"""CPU-only educational references; no NVIDIA GPU, driver, or network access."""
import cmath
import math
import unittest
from collections import deque


def col_major_gemv(a, rows, cols, lda, x):
    if rows < 1 or cols < 1 or lda < rows or len(x) != cols or len(a) < lda * cols:
        raise ValueError('invalid matrix dimensions or storage')
    return [sum(a[i+j*lda]*x[j] for j in range(cols)) for i in range(rows)]


def dft(x, inverse=False):
    n = len(x)
    if not n:
        raise ValueError('empty transform')
    sign = 1 if inverse else -1
    return [sum(v*cmath.exp(sign*2j*math.pi*k*t/n) for t,v in enumerate(x)) for k in range(n)]


def csr_spmv(offsets, indices, values, x):
    if (not offsets or offsets[0] != 0 or offsets[-1] != len(values) or len(indices) != len(values)
            or any(a > b for a,b in zip(offsets,offsets[1:])) or any(i < 0 or i >= len(x) for i in indices)):
        raise ValueError('invalid CSR')
    return [sum(values[p]*x[indices[p]] for p in range(a,b)) for a,b in zip(offsets,offsets[1:])]


def valid_2of4(row):
    return bool(row) and len(row)%4 == 0 and all(sum(v != 0 for v in row[i:i+4]) <= 2 for i in range(0,len(row),4))


def solve2(a, b):
    (p,q),(r,s) = a
    det = p*s-q*r
    if det == 0:
        raise ValueError('singular matrix')
    return [(s*b[0]-q*b[1])/det,(p*b[1]-r*b[0])/det]


def residual_inf(a, x, b):
    if not a or len(a) != len(b) or any(len(row) != len(x) for row in a):
        raise ValueError('invalid dimensions')
    return max(abs(y-sum(v*z for v,z in zip(row,x))) for row,y in zip(a,b))


def bfs(adj, root):
    if root not in adj or any(v not in adj for neighbors in adj.values() for v in neighbors):
        raise ValueError('unknown vertex')
    d = {root:0}
    queue = deque([root])
    while queue:
        u = queue.popleft()
        for v in adj[u]:
            if v not in d:
                d[v] = d[u]+1
                queue.append(v)
    return {v:d.get(v,None) for v in adj}


def pagerank(adj, damping=.85, steps=100):
    n = len(adj)
    if n == 0 or not 0 <= damping < 1 or steps < 0 or any(v not in adj for ns in adj.values() for v in ns):
        raise ValueError('invalid graph or parameters')
    p = {u:1/n for u in adj}
    for _ in range(steps):
        dangling = sum(p[u] for u,ns in adj.items() if not ns)
        q = {v:(1-damping+damping*dangling)/n for v in adj}
        for u,ns in adj.items():
            for v in ns:
                q[v] += damping*p[u]/len(ns)
        p = q
    return p


def exclusive_scan(xs):
    out = []
    total = 0
    for x in xs:
        out.append(total)
        total += x
    return out


def compact(xs, keep):
    flags = [int(bool(keep(x))) for x in xs]
    out = [None]*sum(flags)
    for i,(flag,pos) in enumerate(zip(flags,exclusive_scan(flags))):
        if flag:
            out[pos] = xs[i]
    return out


def hamming84_encode(value):
    if not 0 <= value < 16:
        raise ValueError('four-bit value required')
    bits = [0]*9
    for i,pos in enumerate((3,5,6,7)):
        bits[pos] = (value>>i)&1
    for p in (1,2,4):
        bits[p] = sum(bits[i] for i in range(1,8) if i&p)%2
    bits[8] = sum(bits[1:8])%2
    return sum(bits[i]<<(i-1) for i in range(1,9))


def hamming84_decode(word):
    if not 0 <= word < 256:
        raise ValueError('eight-bit codeword required')
    bits = [0]+[(word>>i)&1 for i in range(8)]
    syndrome = sum(p for p in (1,2,4) if sum(bits[i] for i in range(1,8) if i&p)%2)
    parity = sum(bits[1:])%2
    if syndrome and not parity:
        return 'detected_double',None
    if parity:
        bits[syndrome or 8] ^= 1
    value = sum(bits[pos]<<i for i,pos in enumerate((3,5,6,7)))
    return ('corrected_single' if parity else 'clean'),value


def transfer_ms(size_bytes, rate_gbps, efficiency=1.0):
    if size_bytes < 0 or rate_gbps <= 0 or not 0 < efficiency <= 1:
        raise ValueError('invalid transfer inputs')
    return 8*size_bytes/(rate_gbps*1e9*efficiency)*1000


def ownership_trace(events):
    owner = 'graphics'
    for event in events:
        if event == 'graphics_done' and owner == 'graphics': owner = 'cuda'
        elif event == 'cuda_done' and owner == 'cuda': owner = 'graphics'
        else: raise ValueError('invalid handoff')
    return owner


def tensor_offset(indices, extents, strides):
    if len(indices) != len(extents) or len(extents) != len(strides) or any(not 0<=i<e or s<=0 for i,e,s in zip(indices,extents,strides)):
        raise ValueError('invalid tensor index or stride')
    return sum(i*s for i,s in zip(indices,strides))


class Tests(unittest.TestCase):
    def test_gemv(self): self.assertEqual(col_major_gemv([1,3,99,2,4,99],2,2,3,[5,6]),[17,39])
    def test_gemv_bad(self):
        with self.assertRaises(ValueError): col_major_gemv([1],2,1,1,[2])
    def test_fft_dc(self): self.assertAlmostEqual(abs(dft([1]*8)[0]),8)
    def test_fft_roundtrip(self):
        x=[1,2,3,4,5]
        self.assertLess(max(abs(a-b/len(x)) for a,b in zip(x,dft(dft(x),True))),1e-10)
    def test_csr(self): self.assertEqual(csr_spmv([0,2,2,3],[0,2,1],[2,3,4],[1,2,3]),[11,0,8])
    def test_csr_bad(self):
        with self.assertRaises(ValueError): csr_spmv([0,1],[4],[2],[1])
    def test_sparse_valid(self): self.assertTrue(valid_2of4([1,0,2,0,0,0,0,3]))
    def test_sparse_invalid(self): self.assertFalse(valid_2of4([1,2,3,0]))
    def test_solver(self): self.assertEqual(solve2([[4,1],[1,3]],[1,2]),[1/11,7/11])
    def test_singular(self):
        with self.assertRaises(ValueError): solve2([[1,2],[2,4]],[1,2])
    def test_residual(self): self.assertLess(residual_inf([[4,1],[1,3]],solve2([[4,1],[1,3]],[1,2]),[1,2]),1e-14)
    def test_bfs(self): self.assertEqual(bfs({0:[1,2],1:[3],2:[3],3:[],4:[]},0),{0:0,1:1,2:1,3:2,4:None})
    def test_pagerank_cycle(self): self.assertAlmostEqual(pagerank({0:[1],1:[0]})[0],.5)
    def test_pagerank_dangling(self): self.assertAlmostEqual(sum(pagerank({0:[1],1:[]}).values()),1)
    def test_scan(self): self.assertEqual(exclusive_scan([1,0,1,1]),[0,1,1,2])
    def test_compact(self): self.assertEqual(compact([3,4,1,8],lambda x:x%2==0),[4,8])
    def test_ecc_clean(self):
        for v in range(16): self.assertEqual(hamming84_decode(hamming84_encode(v)),('clean',v))
    def test_ecc_single(self):
        for v in range(16):
            for bit in range(8): self.assertEqual(hamming84_decode(hamming84_encode(v)^(1<<bit)),('corrected_single',v))
    def test_ecc_double(self):
        for v in range(16):
            for i in range(8):
                for j in range(i+1,8): self.assertEqual(hamming84_decode(hamming84_encode(v)^(1<<i)^(1<<j)),('detected_double',None))
    def test_transfer(self): self.assertAlmostEqual(transfer_ms(1_000_000_000,400,.8),25)
    def test_handoff(self): self.assertEqual(ownership_trace(['graphics_done','cuda_done']),'graphics')
    def test_handoff_invalid(self):
        with self.assertRaises(ValueError): ownership_trace(['cuda_done'])
    def test_tensor_offset(self): self.assertEqual(tensor_offset([1,2,3],[2,3,4],[1,2,6]),23)
    def test_tensor_bounds(self):
        with self.assertRaises(ValueError): tensor_offset([2],[2],[1])


def main():
    print('CPU-ONLY EDUCATIONAL REFERENCES; NOT NVIDIA HARDWARE MEASUREMENTS',flush=True)
    print('Padded column-major GEMV:',col_major_gemv([1,3,99,2,4,99],2,2,3,[5,6]))
    x=[1,2,3,4,5]
    print(f'DFT normalized round-trip max error: {max(abs(a-b/len(x)) for a,b in zip(x,dft(dft(x),True))):.3e}')
    print('CSR SpMV including empty row:',csr_spmv([0,2,2,3],[0,2,1],[2,3,4],[1,2,3]))
    print('2:4 validity (valid/invalid):',valid_2of4([1,0,2,0]),valid_2of4([1,2,3,0]))
    a,b=[[4,1],[1,3]],[1,2]
    print('2x2 solution:',solve2(a,b),'residual:',residual_inf(a,solve2(a,b),b))
    print('BFS:',bfs({0:[1,2],1:[3],2:[3],3:[],4:[]},0))
    print('PageRank dangling node:',{k:round(v,6) for k,v in pagerank({0:[1],1:[]}).items()})
    print('Exclusive scan:',exclusive_scan([1,0,1,1]),'stable compact:',compact([3,4,1,8],lambda x:x%2==0))
    print('Toy SECDED exhaustive cases: 16 clean, 128 single-bit, 448 double-bit')
    print('Hypothetical 1 GB @ 400 Gb/s, 80% efficiency:',transfer_ms(1_000_000_000,400,.8),'ms')
    print('Toy ownership cycle:',ownership_trace(['graphics_done','cuda_done']))
    print('Tensor offset:',tensor_offset([1,2,3],[2,3,4],[1,2,6]),flush=True)
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
    return 0 if result.wasSuccessful() else 1


if __name__ == '__main__':
    raise SystemExit(main())
