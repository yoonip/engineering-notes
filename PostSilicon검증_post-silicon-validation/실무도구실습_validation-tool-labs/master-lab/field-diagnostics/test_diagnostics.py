import hashlib
import unittest
from diagnostics import pci_config, memory_tlp, boot_markers, registers, coverage, dma_events


class PCI(unittest.TestCase):
    def config(self):
        b = bytearray(256)
        b[0:4] = bytes.fromhex('ee102270')
        b[6] = 0x10
        b[0x34] = 0x40
        b[0x40:0x44] = bytes([0x10, 0x60, 2, 0])
        b[0x4c:0x50] = (0x100022).to_bytes(4, 'little')
        b[0x52:0x54] = (0x2022).to_bytes(2, 'little')
        b[0x60] = 5
        return b

    def test_link(self):
        r = pci_config(self.config())
        self.assertEqual((r['vendor'], r['device']), ('0x10ee', '0x7022'))
        self.assertEqual([c['id'] for c in r['capabilities']], [16, 5])
        self.assertEqual(r['pcie_link']['current_gtps'], 5)
        self.assertEqual(r['pcie_link']['current_width'], 2)
        self.assertTrue(r['pcie_link']['dll_active_report'])

    def test_no_capabilities(self):
        b = self.config(); b[6] = 0
        self.assertEqual(pci_config(b[:64])['capabilities'], [])

    def test_no_link_for_integrated_endpoint(self):
        b = self.config(); b[0x42] = 0x92
        self.assertIsNone(pci_config(b)['pcie_link'])

    def test_truncation(self):
        with self.assertRaises(ValueError): pci_config(self.config()[:65])

    def test_cycle(self):
        b = self.config(); b[0x61] = 0x40
        with self.assertRaises(ValueError): pci_config(b)

    def test_invalid_pointer(self):
        for p in (0x20, 0x41, 0xff):
            b = self.config(); b[0x34] = p
            with self.subTest(p=p), self.assertRaises(ValueError): pci_config(b)

    def test_absent(self):
        with self.assertRaises(ValueError): pci_config(bytes([255])*256)

    def test_no_dll_reporting(self):
        b = self.config(); b[0x4e] = 0
        self.assertIsNone(pci_config(b)['pcie_link']['dll_active_report'])


class TLP(unittest.TestCase):
    def test_read(self):
        r = memory_tlp([1, 0x1234070f, 0x1000])
        self.assertEqual((r['operation'], r['tag8'], r['address']), ('MRd', 7, '0x1000'))

    def test_write64(self):
        r = memory_tlp([0x60000002, 0x123408ff, 1, 0x2000, 0x11111111, 0x22222222])
        self.assertEqual((r['header_dw'], r['address'], r['payload_dw']), (4, '0x100002000', 2))

    def test_boundary(self):
        with self.assertRaises(ValueError): memory_tlp([2, 0xff, 0xffc])
        self.assertEqual(memory_tlp([1, 0xf, 0xffc])['length_dw'], 1)

    def test_zero_length_encoding(self):
        self.assertEqual(memory_tlp([0, 0xff, 0x2000])['length_dw'], 1024)

    def test_bad_header(self):
        for d in ([0, 0], [0x40000001, 0xf, 0], [0x80000001, 0xf, 0],
                  [0x10001, 0xf, 0], [0x8001, 0xf, 0], [1, 0xff, 0], [2, 0xf, 0], [1, 0xf, 1]):
            with self.subTest(d=d), self.assertRaises(ValueError): memory_tlp(d)


class Boot(unittest.TestCase):
    def test_pass(self):
        self.assertEqual(boot_markers(['0,STAGE,ROM', '20,STAGE,KERNEL'], ['ROM', 'KERNEL'])['status'], 'PASS')

    def test_missing(self):
        self.assertEqual(boot_markers(['0,STAGE,ROM'], ['ROM', 'KERNEL'])['status'], 'INCOMPLETE')

    def test_failure(self):
        r = boot_markers(['0,STAGE,ROM', '10,ERROR,ddr', '20,ERROR,other'], ['ROM', 'KERNEL'])
        self.assertEqual((r['status'], r['first_error']['label']), ('FAIL', 'ddr'))

    def test_order(self):
        self.assertEqual(boot_markers(['0,STAGE,KERNEL'], ['ROM', 'KERNEL'])['status'], 'FAIL')
        with self.assertRaises(ValueError): boot_markers(['20,STAGE,ROM', '0,STAGE,KERNEL'], ['ROM', 'KERNEL'])


class Registers(unittest.TestCase):
    def spec(self):
        return [{'name': 'STATUS', 'width': 32, 'mask': '0x3', 'expected': '0x1', 'read_safe': True},
                {'name': 'FIFO', 'width': 32, 'mask': '0xff', 'expected': 0, 'read_safe': False}]

    def test_mask(self):
        self.assertEqual(registers(self.spec(), {'STATUS': '0xf1'})['status'], 'PASS')
        self.assertEqual(registers(self.spec(), {'STATUS': '0xf3'})['rows'][0]['diff'], '0x2')

    def test_missing(self):
        self.assertEqual(registers(self.spec(), {})['status'], 'INCOMPLETE')

    def test_skip_only(self):
        self.assertEqual(registers(self.spec()[1:], {})['status'], 'INCOMPLETE')

    def test_bad_width(self):
        with self.assertRaises(ValueError): registers(self.spec(), {'STATUS': 1 << 32})

    def test_duplicate(self):
        with self.assertRaises(ValueError): registers(self.spec()*2, {})


class Coverage(unittest.TestCase):
    def test_missing(self):
        r = coverage(['A', 'B', 'C'], [{'id': 'A', 'status': 'PASS'}, {'id': 'X', 'status': 'PASS'}])
        self.assertEqual((r['status'], r['passed'], r['required'], r['unexpected']), ('INCOMPLETE', 1, 3, ['X']))

    def test_fail_priority(self):
        self.assertEqual(coverage(['A', 'B'], [{'id': 'A', 'status': 'FAIL'}])['status'], 'FAIL')

    def test_skip(self):
        self.assertEqual(coverage(['A'], [{'id': 'A', 'status': 'SKIP'}])['status'], 'INCOMPLETE')

    def test_pass(self):
        self.assertEqual(coverage(['A'], [{'id': 'A', 'status': 'PASS'}])['status'], 'PASS')

    def test_duplicate(self):
        with self.assertRaises(ValueError): coverage(['A', 'A'], [])
        with self.assertRaises(ValueError): coverage(['A'], [{'id': 'A', 'status': 'PASS'}]*2)


class DMA(unittest.TestCase):
    sha = hashlib.sha256(b'golden').hexdigest()
    def submit(self, k='A', t=0):
        return dict(id=k, time_us=t, kind='submit', bytes=6, sha256=self.sha, deadline_us=10)
    def complete(self, k='A', t=5, **overrides):
        return dict(dict(id=k, time_us=t, kind='complete', bytes=6, sha256=self.sha, device_status='OK'), **overrides)

    def test_success(self):
        self.assertEqual(dma_events([self.submit(), self.complete()])['status'], 'PASS')

    def test_out_of_order_ids(self):
        r = dma_events([self.submit(), self.submit('B', 1), self.complete('B', 2), self.complete('A', 3)])
        self.assertEqual([x['id'] for x in r['rows']], ['B', 'A'])
        self.assertEqual(r['status'], 'PASS')

    def test_all_failure_reasons(self):
        r = dma_events([self.submit(), self.complete(t=11, bytes=5, sha256='0'*64, device_status='ERROR')])
        self.assertEqual(r['rows'][0]['issues'], ['SHORT_OR_LONG', 'DATA_MISMATCH', 'DEADLINE', 'DEVICE_ERROR'])

    def test_missing(self):
        self.assertEqual(dma_events([self.submit()])['status'], 'INCOMPLETE')
        r = dma_events([self.submit(), self.submit('B', 11)])
        self.assertEqual(r['rows'][0]['issues'], ['DEADLINE'])

    def test_duplicate_and_orphan(self):
        for events in ([self.submit(), self.submit()], [self.complete()], [self.submit(), self.complete(), self.complete()]):
            with self.subTest(events=events), self.assertRaises(ValueError): dma_events(events)

    def test_empty(self):
        self.assertEqual(dma_events([])['status'], 'INCOMPLETE')

    def test_bad_digest(self):
        with self.assertRaises(ValueError): dma_events([dict(self.submit(), sha256='bad')])

    def test_nonmonotonic(self):
        with self.assertRaises(ValueError): dma_events([self.submit(t=5), self.complete(t=4)])


if __name__ == '__main__':
    unittest.main()
