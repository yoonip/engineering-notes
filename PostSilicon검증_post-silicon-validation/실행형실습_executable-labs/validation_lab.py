"""Host calculations and synthetic protocol models; never hardware measurements."""
import math
import unittest
from pathlib import Path
import tempfile


def ber_upper_zero(bits, confidence=0.95):
    """Exact one-sided binomial upper bound for zero observed errors."""
    if not isinstance(bits, int) or bits <= 0 or not 0 < confidence < 1:
        raise ValueError('invalid observation')
    return -math.expm1(math.log1p(-confidence) / bits)


def shmoo_holes(rows):
    """Interior FAIL with four PASS neighbors; synthetic grid only."""
    if not rows or not rows[0] or any(len(r) != len(rows[0]) for r in rows):
        raise ValueError('invalid rectangular grid')
    if any(v not in ('P', 'F', '?') for r in rows for v in r):
        raise ValueError('invalid status')
    return [(i,j) for i in range(1,len(rows)-1) for j in range(1,len(rows[0])-1)
            if rows[i][j]=='F' and all(rows[x][y]=='P' for x,y in
                ((i-1,j),(i+1,j),(i,j-1),(i,j+1)))]


def reset_sequence(events):
    """Toy bring-up contract: rail stable -> clock locked -> reset released -> IO."""
    expected = ['rail_stable','clock_locked','reset_released','io_ready']
    return list(events) == expected


def setup_hold(data_max, data_min, period, setup, hold, skew=0):
    """Single-clock simplified timing, skew = capture minus launch clock."""
    return period + skew - setup - data_max, data_min - skew - hold


def energy_joules(samples):
    """Trapezoidal integral of (seconds, volts, amperes); measured inputs needed for real power."""
    if len(samples) < 2 or any(not all(math.isfinite(v) for v in row) for row in samples):
        raise ValueError('invalid samples')
    total = 0.0
    for (t,v,i),(u,w,j) in zip(samples,samples[1:]):
        if u <= t: raise ValueError('timestamps must increase')
        total += (u-t)*(v*i+w*j)/2
    return total


def classify(expected, actual, timeout=False):
    if timeout: return 'TIMEOUT'
    if actual is None: return 'MISSING'
    return 'PASS' if expected == actual else 'MISMATCH'


def correlate(ate, slt):
    """Synthetic same-device bin correlation; does not estimate production yield."""
    if set(ate) != set(slt) or not ate: raise ValueError('unmatched device IDs')
    if any(x not in ('P','F') for x in list(ate.values())+list(slt.values())):
        raise ValueError('invalid bin')
    bins = {p:0 for p in ('PP','PF','FP','FF')}
    for k in ate: bins[ate[k]+slt[k]] += 1
    return bins


def check_sequence(expected, observed):
    """Detect loss, duplicate, reorder and unexpected IDs without losing first divergence."""
    for i,(a,b) in enumerate(zip(expected, observed)):
        if a != b: return i
    return min(len(expected),len(observed)) if len(expected)!=len(observed) else None


def parity(data):
    return data.bit_count() & 1


def fifo_model(ops, capacity):
    """Synchronous abstract FIFO; not a CDC or metastability model."""
    if capacity <= 0: raise ValueError('invalid capacity')
    q, out = [], []
    for op,value in ops:
        if op == 'push':
            if len(q)==capacity: out.append('FULL')
            else: q.append(value)
        elif op == 'pop':
            out.append(q.pop(0) if q else 'EMPTY')
        else: raise ValueError('invalid operation')
    return out


def pci_inventory(root=Path('/sys/bus/pci/devices')):
    """Read-only Linux sysfs inventory. No config writes, BAR mapping or driver unbind."""
    result=[]
    if not root.is_dir(): return result
    for dev in sorted(root.iterdir()):
        try:
            fields = {k:(dev/k).read_text().strip() for k in ('vendor','device','class')}
        except OSError:
            continue  # hot-unplug or inaccessible device
        result.append({'bdf':dev.name, **fields})
    return result


class ValidationTests(unittest.TestCase):
    def test_ber(self):
        self.assertAlmostEqual(ber_upper_zero(10**12)*10**12, 2.995732, places=5)
        self.assertAlmostEqual(ber_upper_zero(1), 0.95)
        with self.assertRaises(ValueError): ber_upper_zero(0)
    def test_shmoo(self):
        self.assertEqual(shmoo_holes(['PPP','PFP','PPP']),[(1,1)])
        self.assertEqual(shmoo_holes(['P?P','PFP','PPP']),[])
        with self.assertRaises(ValueError): shmoo_holes(['PP','P'])
    def test_reset(self):
        good=['rail_stable','clock_locked','reset_released','io_ready']
        self.assertTrue(reset_sequence(good))
        self.assertFalse(reset_sequence(good[1:]))
        self.assertFalse(reset_sequence([good[1],good[0],*good[2:]]))
    def test_timing(self):
        self.assertEqual(setup_hold(8,2,10,1,1),(1,1))
        self.assertEqual(setup_hold(11,0,10,1,1),(-2,-1))
        self.assertEqual(setup_hold(8,2,10,1,1,1),(2,0))
    def test_energy(self):
        self.assertEqual(energy_joules([(0,5,1),(2,5,1)]),10)
        self.assertEqual(energy_joules([(0,2,1),(1,2,3)]),4)
        with self.assertRaises(ValueError): energy_joules([(0,1,1),(0,1,1)])
    def test_result(self):
        self.assertEqual(classify(1,1),'PASS')
        self.assertEqual(classify(1,2),'MISMATCH')
        self.assertEqual(classify(1,None),'MISSING')
        self.assertEqual(classify(1,1,True),'TIMEOUT')
    def test_correlation(self):
        self.assertEqual(correlate({'a':'P','b':'F'},{'a':'F','b':'F'}),{'PP':0,'PF':1,'FP':0,'FF':1})
        with self.assertRaises(ValueError): correlate({'a':'P'},{'b':'P'})
    def test_sequence(self):
        self.assertIsNone(check_sequence([0,1],[0,1]))
        self.assertEqual(check_sequence([0,1],[0,0]),1)
        self.assertEqual(check_sequence([0,1],[0]),1)
        self.assertEqual(check_sequence([0,1],[1,0]),0)
    def test_parity(self):
        self.assertEqual(parity(0b1011),1)
        self.assertNotEqual(parity(0b1011),parity(0b1010))
        self.assertEqual(parity(0b1011),parity(0b1000))  # two-bit error missed
    def test_fifo(self):
        self.assertEqual(fifo_model([('pop',None),('push',1),('push',2),('push',3),('pop',None),('pop',None)],2),['EMPTY','FULL',1,2])
        with self.assertRaises(ValueError): fifo_model([],0)
    def test_pci_inventory(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); d=root/'0000:01:00.0'; d.mkdir()
            for k,v in {'vendor':'0x10ee','device':'0x7022','class':'0x120000'}.items():
                (d/k).write_text(v+'\n')
            (root/'incomplete').mkdir()
            self.assertEqual(pci_inventory(root),[{'bdf':d.name,'vendor':'0x10ee','device':'0x7022','class':'0x120000'}])
            self.assertEqual(pci_inventory(root/'absent'),[])


if __name__ == '__main__':
    unittest.main(verbosity=2)
