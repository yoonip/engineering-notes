# AMD 심화 모델 검증 기록
2026-12-28. Python 표준 라이브러리로 로컬 실행. AMD 물리 장비의 검증 결과가 아니다.

## 실행
```bash
python amd_core_models.py
```

## 관측 결과
- AMAT: 2.0 ns (가정 모델)
- PCIe Gen2 x2 encoding-only: 1.0 GB/s
- 400G min frame: 595.2380952380953 Mpps (wire occupancy 모델)
- Availability: 99.60159362549801% (MTBF 1000 h, MTTR 4 h 가정)
- SECDED: clean 16, single-bit correction 128, double-bit detection 448: 전수 검사
- unittest: test_amat, test_availability, test_clean, test_dma, test_double, test_jitter, test_network, test_pcie, test_single. 9 tests, OK.
- 실행 전 최초 test_network는 binary floating-point 표현 차이로 strict equality가 실패했다. 정확한 물리 결과를 바꾸지 않고 assertAlmostEqual로 수정 후 전체 재실행 PASS.

Tested Git blob SHA: 54be95d5077c225954fd9aba7209b9d28c4eb2f2. GitHub 업로드 후 fetch_file blob SHA 일치 확인.
실제 FPGA/CPU/GPU, AMD ECC codeword, firmware 및 네트워크는 테스트하지 않았다. 교육용 SECDED는 3-bit 이상 오류의 일반적 검출/정정을 보장하지 않는다. 실물 시험과 analytical bound를 구분한다.
