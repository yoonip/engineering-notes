#!/usr/bin/env python3
"""CPU-only educational models; no NVIDIA hardware measurements."""
import math
import unittest


def raw_video_mbps(w, h, fps, bits):
    if min(w,h,fps,bits) <= 0: raise ValueError('positive inputs')
    return w*h*fps*bits/1e6


def serial_copy_ms(size_gb, *rates_gbs):
    if size_gb < 0 or not rates_gbs or min(rates_gbs) <= 0: raise ValueError('invalid transfer')
    return 1000*sum(size_gb/r for r in rates_gbs)


def gemm_flops(m,n,k):
    if min(m,n,k) <= 0: raise ValueError('positive dimensions')
    return 2*m*n*k


def graph_break_even(setup_ms, eager_ms, replay_ms):
    if setup_ms < 0 or replay_ms < 0 or eager_ms <= replay_ms: raise ValueError('no valid break-even')
    return math.floor(setup_ms/(eager_ms-replay_ms))+1


def pipeline_efficiency(stages, microbatches):
    if min(stages,microbatches) <= 0: raise ValueError('positive counts')
    return microbatches/(microbatches+stages-1)


def checkpoint_interval_s(write_s, mtbf_s):
    if min(write_s,mtbf_s) <= 0: raise ValueError('positive inputs')
    return math.sqrt(2*write_s*mtbf_s)


def gpu_hours(count, seconds):
    if min(count,seconds) < 0: raise ValueError('nonnegative inputs')
    return count*seconds/3600


def halo_bytes(nx,ny,nz,bytes_per_cell):
    if min(nx,ny,nz,bytes_per_cell) <= 0: raise ValueError('positive inputs')
    return 2*(nx*ny+ny*nz+nx*nz)*bytes_per_cell


def wer(reference, hypothesis):
    if not reference: raise ValueError('reference must be nonempty')
    row=list(range(len(hypothesis)+1))
    for i,a in enumerate(reference,1):
        new=[i]
        for j,b in enumerate(hypothesis,1):
            new.append(min(row[j]+1,new[-1]+1,row[j-1]+(a!=b)))
        row=new
    return row[-1]/len(reference)


def rtf(processing_s,audio_s):
    if processing_s < 0 or audio_s <= 0: raise ValueError('invalid durations')
    return processing_s/audio_s


class TestModels(unittest.TestCase):
    def test_video(self): self.assertAlmostEqual(raw_video_mbps(3840,2160,60,24),11943.936)
    def test_copy(self): self.assertAlmostEqual(serial_copy_ms(1,8,16),187.5)
    def test_gemm(self): self.assertEqual(gemm_flops(2,3,4),48)
    def test_graph(self): self.assertEqual(graph_break_even(100,2,1),101)
    def test_pipeline(self): self.assertAlmostEqual(pipeline_efficiency(4,8),8/11)
    def test_checkpoint(self): self.assertEqual(checkpoint_interval_s(20,1000),200)
    def test_gpu_hours(self): self.assertEqual(gpu_hours(8,7200),16)
    def test_halo(self): self.assertEqual(halo_bytes(64,64,64,4),98304)
    def test_wer_identity(self): self.assertEqual(wer(['a'],['a']),0)
    def test_wer_edits(self): self.assertEqual(wer(['a','b','c','d'],['a','x','d','e']),.75)
    def test_rtf(self): self.assertEqual(rtf(.2,1),.2)
    def test_invalid(self):
        for fn,args in [(raw_video_mbps,(0,1,1,1)),(serial_copy_ms,(1,0)),(gemm_flops,(0,1,1)),(graph_break_even,(1,1,1)),(pipeline_efficiency,(0,1)),(checkpoint_interval_s,(0,1)),(gpu_hours,(-1,1)),(halo_bytes,(1,0,1,1)),(wer,([],[])),(rtf,(1,0))]:
            with self.assertRaises(ValueError): fn(*args)


def main():
    print('SYNTHETIC MODELS ONLY')
    print(f'4K60 RGB24 raw: {raw_video_mbps(3840,2160,60,24):.3f} Mbps')
    print(f'1 GB serial copy at 8 and 16 GB/s: {serial_copy_ms(1,8,16):.3f} ms')
    print(f'4096-square GEMM: {gemm_flops(4096,4096,4096):,} FLOP')
    print(f'Graph strict break-even iterations: {graph_break_even(100,2,1)}')
    print(f'4-stage 8-microbatch ideal efficiency: {pipeline_efficiency(4,8):.3%}')
    print(f'Checkpoint interval approximation: {checkpoint_interval_s(20,1000):.1f} s')
    print(f'8 GPUs x 2 hours: {gpu_hours(8,7200):.1f} GPU-hours')
    print(f'64^3 cube one-cell six-face halo: {halo_bytes(64,64,64,4)} bytes')
    print(f'Synthetic WER: {wer(["a","b","c","d"],["a","x","d","e"]):.1%}')
    print(f'Synthetic RTF: {rtf(.2,1):.2f}')
    return 0 if unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(TestModels)).wasSuccessful() else 1


if __name__=='__main__': raise SystemExit(main())
