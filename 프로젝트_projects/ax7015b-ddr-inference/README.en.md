# Reading language model weights from external memory on AX7015B

[한국어](README.md)

Choosing one token reads 15,187,968 weight bytes across 43 matrix products. The accelerator stores one input vector, reads weights in 32-byte bursts and accumulates a row at a time. This bounds on-chip storage independently of the total number of rows.

The input was [Stories15M from a fixed TinyLlamas revision](https://huggingface.co/karpathy/tinyllamas/tree/0bd21da7698eaf29a0d7de3992de8a46ef624add). The [model card](https://huggingface.co/karpathy/tinyllamas) describes the training corpus and architecture. This experiment quantizes each weight row and each input vector separately to signed 8-bit integers. The results apply to that conversion and this run.

![Arm supplies one vector, programmable logic streams weights from external memory and returns signed dot products](dataflow.svg)

## Trace a row

The [matrix engine](core.sv) in the field-programmable gate array (FPGA) computes eight signed products in parallel. It reads 64 bits per transfer and four transfers per burst from external double data rate (DDR) memory. Rows with 288 and 768 terms take 9 and 24 bursts respectively. The public [address table](address.svh) uses byte offsets relative to the first weight.

In the [synthetic test](tb.sv), the first eight products of the first row sum to 37,660. The remaining 280 terms bring the result to 37,520, the first entry in the [sample table](synthetic.csv). With each operand limited to −127 through 127, the largest absolute sum of 768 products is 12,387,072. A signed 25-bit result is sufficient.

## Which processor performs each operation?

An Arm Linux driver submits two vector elements per command and reads each result row back. The circuit performs the query, key, value and output projections and three feedforward products per layer. Six layers and the final 32,000-row vocabulary projection make 43 products per step. Arm handles normalization, rotary position encoding, attention over cached keys and values, the activation function and greedy selection. After the start token, each selected token becomes the next input.

## Measurements

The [per-step records](steps.csv) and [driver counters](driver.csv) describe one run.

| Observation | Result |
|---|---|
| Greedy token choices | 64 out of 64 matched the separate calculation |
| Matrix input and output fingerprints | All 2,752 matched |
| Cumulative weight reads | 972,029,952 bytes |
| Total circuit cycles at nominal 50 MHz | 538,494,134 cycles, 10769.883 ms |
| Instrumented application | 23735.855 ms, about 2.70 tokens/s |
| Driver commands and status reads at the snapshot | 3,687,492 writes and 17,910,278 reads |
| Invalid operations and mappings | 5 rejected operations, 1 read-only mapping |

A separate offline calculation used the same token history for both the quantized and original floating-point models at each step. Their highest-scoring choices agreed at 62 of 64 positions. At positions 45 and 63 the quantized choices ranked third and second in the floating-point calculation. This single starting condition cannot establish general accuracy.

The nominal circuit time includes waiting for weights during each product. Application time includes checking the model image, calling the driver, computing on Arm and logging over the serial connection. Neither timing measures speedup over a CPU baseline or peak memory bandwidth.

The client computed separate ordered 32-bit fingerprints of the input and output of each product. Each step groups the matrix index in one byte and the two fingerprints in four bytes each, little-endian, in call order. SHA-256 (Secure Hash Algorithm 256) summarizes this sequence independently for the reference and the hardware record. The initial 32-bit fingerprints can collide. Element-by-element comparison was carried out separately in digital simulation.

## Replay

The Python 3 standard library is sufficient.

```sh
python -I -B replay.py
```

In [the checker](replay.py), `check_shapes` verifies offsets and alignment for all 43 matrices. `check_dots` generates synthetic vectors and recomputes 32 sample rows across four shapes. `check_board` checks the paired digests, winner comparisons, byte counts, driver calls and cycle bounds recorded in the public tables. Recomputing model inference requires separate access to the weights and the original inputs.

With Vivado XSim, run the full 33,344-row synthetic test from this directory.

```sh
xvlog -sv -i . core.sv tb.sv
xelab tb -s check -mt off -timescale 1ns/1ps
xsim check -runall
python -I -B replay.py sim.csv
```

The testbench stalls memory transfers and checks rejection of an invalid matrix number and a short input. It runs entirely in simulation. AI tools assisted with circuit design, automation, analysis and documentation.
