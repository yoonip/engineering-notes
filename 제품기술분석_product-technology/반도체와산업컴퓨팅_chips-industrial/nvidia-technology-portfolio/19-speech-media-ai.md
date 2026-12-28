# 19. Riva·Nemotron Speech·Maxine: 음성·미디어 AI 실시간 시스템

확인일 2026-12-28. 공개 NVIDIA speech/media developer 문서 기반 독립 review. 실제 model/SDK inference, audio recordings 및 human-subject evaluations는 NOT_RUN. [목차](README.md).

## 1. Speech AI 구성

NVIDIA Nemotron Speech developer page [S1]는 ASR(Automatic Speech Recognition), TTS(Text-to-Speech), NMT(Neural Machine Translation), speech-to-speech model family와 Riva 기반 deployment를 설명한다. 지원 언어 약 40개라는 portfolio-level 설명을 모든 individual model의 동일한 언어 지원으로 해석하지 않는다.

~~~mermaid
flowchart LR
    A[Microphone / permitted audio] --> B[Preprocess and VAD]
    B --> C[ASR]
    C --> D[Text / agent processing]
    D --> E[TTS or translation]
    E --> F[Audio output]
    G[Timing, confidence and quality] -.-> C
    G -.-> E
~~~

| 구성 | 역할 | 평가 |
|---|---|---|
| VAD | voice activity detection | false start/end, silence handling |
| ASR | speech → text | WER/CER, partial/final delay |
| NMT | language translation | semantic correctness, latency |
| TTS | text → speech | intelligibility, naturalness, first audio |
| Diarization | speaker segment labeling | speaker assignment errors |
| ITN | spoken text normalization | numbers/dates/context correctness |

Streaming ASR은 partial transcript를 이후 수정할 수 있다. UI의 partial text와 final transcript를 동일 committed text로 취급하지 않는다. Riva ASR [S2]는 streaming/offline, timestamps, confidence, punctuation 등 features를 설명하며 backend/model에 따라 support가 달라진다.

## 2. Audio data rate와 latency

PCM mono 16 kHz, 16-bit sample이면 256 kb/s = 32 kB/s. 20 ms chunk는 320 samples, 640 bytes. 48 kHz stereo 16-bit PCM은 1.536 Mb/s. packet overhead와 compression 제외.

가상 streaming request latency: chunk collection 20 ms + network 15 ms + preprocessing 5 ms + ASR 50 ms = 90 ms. 실제 ASR latency는 lookahead, utterance end detection 및 queue에 의존한다. partial transcript delay와 finalization delay를 분리한다.

## 3. WER, CER, RTF

Word Error Rate = (substitutions + deletions + insertions) / reference word count. WER은 insertion이 많으면 100%를 초과할 수 있다. Korean은 tokenization/spacing 및 text normalization에 따라 WER이 크게 달라질 수 있으므로 CER이나 한국어 평가 기준도 함께 명시한다.

교육용 reference [a,b,c,d], hypothesis [a,x,d,e]의 edit distance는 3, WER 75%. [platform_models.py](platform_models.py)가 Levenshtein distance를 동적 계획법으로 직접 계산하고 테스트했다. 실제 speech model accuracy가 아니다.

Real-Time Factor(RTF)=processing duration/audio duration. 1초 audio를 0.2초에 처리한다면 RTF=0.2. 다수 streaming sessions의 latency, capture time, queue 및 end-of-utterance를 보장하는 수치는 아니다.

| metric | 주의 |
|---|---|
| WER/CER | matched reference, language normalization |
| partial latency | first/intermediate transcript |
| final latency | utterance end to final result |
| first-audio latency | text input to first playable audio |
| RTF | offline processing speed |
| concurrent streams | p99 with active workload |
| speaker error | assignment and overlapping speech |

## 4. Maxine NIM과 streaming media

Maxine NIM documentation [S3]는 self-hosted GPU inference microservices를 통해 영상/음성 enhancement, relighting, lip sync, noise removal, super resolution 및 analysis를 제공한다고 설명한다. 적용하는 모델의 I/O, license, GPU requirements와 intended use를 각각 확인한다.

~~~mermaid
flowchart LR
    A[Authorized media input] --> B[Decode and frame/audio buffers]
    B --> C[Maxine supported inference effect]
    C --> D[Temporal / audio-video synchronization]
    D --> E[Encode and presentation]
~~~

영상의 눈 방향, 조명, lip sync 등 외형을 변경하는 기능은 사용자 동의, disclosure, artifact 및 identity preservation을 평가해야 한다. 이 문서는 실제 인물 사칭, 허위 identity 생성 또는 무단 얼굴/음성 복제 절차를 다루지 않는다.

## 5. 실시간 quality의 tradeoff

Noise suppression을 강하게 적용하면 배경 잡음은 줄 수 있으나 speech 성분이 왜곡될 수 있다. Video super resolution은 visual clarity를 개선할 수 있으나 hallucinated detail 또는 temporal flicker가 생길 수 있다. Model output의 plausibility와 source fidelity를 구별한다.

| 조건 | 평가 |
|---|---|
| quiet speech | clean reference |
| noise variation | intelligibility and false removal |
| multiple speakers | diarization and overlap |
| accent/language | stratified WER/CER |
| network interruption | buffering and safe recovery |
| video motion | temporal consistency |
| audio/video | timestamp drift |
| consent and provenance | permitted input and disclosure |

## 6. Qualification plan

| ID | 영역 | evidence |
|---|---|---|
| SP01 | model version | checkpoint/container/language |
| SP02 | sample format | sample rate/channels/encoding |
| SP03 | ASR | reference WER/CER |
| SP04 | streaming | partial/final timestamps |
| SP05 | VAD | false start/end |
| SP06 | TTS | intelligibility and first audio |
| SP07 | translation | semantic human evaluation |
| SP08 | A/V sync | offset and drift |
| SP09 | concurrency | resource utilization and tail latency |
| SP10 | noise | held-out permitted recordings |
| SP11 | privacy | consent/retention and data access |
| SP12 | release | versioned quality regression |

## 7. 결론

Speech AI에서 GPU의 가치는 neural inference speed뿐 아니라 낮은 tail latency, 다양한 언어의 정확성, streaming state management와 안전한 데이터 처리에 있다. 단순 RTF 또는 평균 WER만으로 실제 voice agent의 품질을 판단하지 않는다. Riva/Maxine 실물 inference는 이 작업의 범위에 포함되지 않았다.

## 원문
- [S1] [Nemotron Speech / Riva developer overview](https://developer.nvidia.com/topics/ai/generative-ai/riva)
- [S2] [Riva ASR overview](https://docs.nvidia.com/deeplearning/riva/user-guide/docs/public/asr/asr-overview.html)
- [S3] [Maxine NIM overview](https://docs.nvidia.com/nim/maxine)
