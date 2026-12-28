# 36. NeMo Retriever·Reranking NIM — 멀티모달 문서 검색 및 RAG 검증

기준일 2026-12-28. NVIDIA 공개 Retriever 문서 기반 독립 engineering review. 실제 모델 download, NIM 서버, GPU embedding 및 사내 문서 처리 실행은 NOT_RUN. [목차](README.md).

## 1. RAG는 모델에 검색 결과를 붙이는 것보다 넓은 시스템 문제다

NeMo Retriever는 document extraction, embedding/indexing, retrieval/reranking을 지원하는 microservice collection이다 [1]. Embedding은 text 또는 image를 vector representation으로 바꾸고 reranking은 query와 candidate passage 사이 관련성을 재평가한다 [2,3]. 검색이 정확하다고 generator가 항상 근거를 올바르게 인용하는 것은 아니다.

~~~mermaid
flowchart TD
    A[Permitted document set] --> B[Extraction and document structure]
    B --> C[Chunk or page units + provenance]
    C --> D[Embedding / indexing]
    Q[User query] --> E[Candidate search]
    D --> E
    E --> F[Reranking]
    F --> G[Allowed evidence context]
    G --> H[Generator and citation validation]
    P[Access and provenance policy] -.-> C
    P -.-> G
~~~

## 2. 텍스트, 표, 차트를 같은 방식으로 처리하면 안 되는 이유

| 자료 | extraction에 필요한 정보 | 평가 |
|---|---|---|
| text | paragraph order, heading, language | exact text / relevant passage |
| table | row-column relation, units, header | cell value and association |
| chart | axis, units, legend, time | plotted data and interpretation |
| diagram | labels and relation | entity and relationship accuracy |
| scanned page | image quality, OCR confidence | page location and errors |

Page image embedding과 OCR text embedding은 서로 보완될 수 있다. 모든 multi-modal model이 동일 input limit, embedding dimension 또는 language support를 갖는 것은 아니다. 2.5 documentation에 나타나는 1B/8B path, 32K-token input 및 language evaluation 수치는 해당 model/release의 조건을 따르며 이 연구에서 실제 모델을 검증하지 않았다 [2].

## 3. Embedding index의 크기

가상 문서 1 million chunks, D=768, FP32이면 raw vectors 3.072 GB. 1,536 dimensions면 6.144 GB. Index structure, original text/images, metadata, replica 및 storage overhead는 제외한다.

Chunk overlap을 늘리면 경계 부분을 놓칠 위험이 줄어들 수 있으나 중복된 evidence와 storage/compute cost가 커진다. 문서의 heading, section boundary, table, source page를 보존하는 chunking을 우선 고려한다.

## 4. Retrieval와 Reranking 평가

| metric | 정의와 범위 |
|---|---|
| Recall@k | relevant IDs 또는 exact neighbor와의 overlap; denominator 명시 |
| MRR | first relevant result의 reciprocal rank 평균 |
| nDCG | relevance grade와 rank discount를 반영 |
| citation correctness | cited evidence supports claim |
| answer correctness | independently verified task answer |
| abstention | insufficient evidence일 때 appropriate behavior |

### 실제 CPU reference

Ranked IDs [5,2,1], relevant={1} → reciprocal rank 1/3. Relevant 결과가 없으면 0. [실행 코드](accelerator_models.py)에서 확인했다. 단일 synthetic example은 실제 Retriever MRR이 아니다.

검색 후보의 Recall@k와 document relevance를 구별한다. Exact embedding neighbor가 사용자의 질문에 항상 가장 적합한 문서는 아니다. 검색 기준의 relevance judgment와 downstream answer reference를 별도로 구축한다.

## 5. Latency 및 quality-cost tradeoff

가상 직렬 latency:
- query embedding 8 ms
- vector search 12 ms
- reranking 25 ms
- generation 300 ms
- total 345 ms (network/queue 제외)

Reranker의 candidate 수를 100에서 20으로 줄이면 compute가 줄 수 있지만 관련 문서가 후보에 없으면 순위를 복구할 수 없다. First-stage recall, second-stage precision, generator citation correctness를 모두 기록한다.

~~~mermaid
flowchart LR
    A[Candidate retrieval] --> B[Top K candidates]
    B --> C[Query-passage rerank]
    C --> D[Top M evidence]
    D --> E[Claim-level support checks]
~~~

## 6. 데이터 권한과 source traceability

문서 권한을 확인하고 권한 있는 corpus에만 index와 retrieval을 적용한다. 검색된 내용을 외부 명령으로 실행하지 않고 data로 취급한다. Access policy, document ACL, removal/refresh, audit 및 sensitive-data handling은 app/data owners의 책임이다. 모델의 relevance score가 접근 권한을 대신하지 않는다.

| lifecycle | evidence |
|---|---|
| ingest | allowed source, document version |
| extraction | page/region identifier |
| indexing | embedding model/version |
| retrieval | query, candidate IDs, permission checks |
| generation | cited passages and output |
| deletion/update | stale index detection and policy |

실제 private corpus나 외부 서비스에 연결하지 않았다.

## 7. Qualification matrix

| ID | 시험 | evidence |
|---|---|---|
| RT01 | extraction | labeled documents including tables |
| RT02 | embedding | shape, dtype, model version |
| RT03 | exact search | fixed metric baseline |
| RT04 | ANN | Recall@k vs exact |
| RT05 | ranking | MRR/nDCG, human relevance |
| RT06 | multilingual | Korean/English test split |
| RT07 | citations | claim support and source region |
| RT08 | abstention | insufficient-evidence cases |
| RT09 | access | approved corpus and filters |
| RT10 | SLA | stage latency, cost and quality |

## 출처
- [1] [NeMo Retriever 26.3.0 overview](https://docs.nvidia.com/nemo/retriever/26.3.0/index.html)
- [2] [Retriever Embedding NIM](https://docs.nvidia.com/nim/nemo-retriever/embedding/latest/overview.html)
- [3] [Retriever Reranking NIM](https://docs.nvidia.com/nim/nemo-retriever/reranking/latest/overview.html)
