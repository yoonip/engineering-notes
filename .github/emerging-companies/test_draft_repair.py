"""Keep the single correction pass bounded and subject to every evidence gate."""
import copy
import re
import unittest
from unittest.mock import Mock, patch

import llm_research as llm
import test_pipeline as fixtures


class DraftRepairTests(unittest.TestCase):
    def setUp(self):
        fixture=fixtures.GroundingTests('test_exact_evidence_is_required')
        fixture.setUp()
        self.documents=copy.deepcopy(fixture.documents)
        self.draft=copy.deepcopy(fixture.draft)
        self.draft['business_analysis']='수집 장비와 운영 지원을 함께 제공하는 방식은 고객의 초기 설치 부담과 지속적인 관리 수요를 연결할 수 있습니다. 다만 공개 자료에는 계약 단가와 원가 구조가 없으므로 실제 수익성을 추정하지 않습니다. 도입 검토에서는 장비 공급, 데이터 보관, 사용자 교육, 유지 관리의 책임을 구분하고 각각 어떤 계약과 지원 비용으로 이어지는지 확인해야 합니다. 이는 사업 구조를 읽기 위한 질문이며 회사의 실제 계약 조건을 뜻하지 않습니다.'
        self.draft['risks']='기존 장비와 자체 개발 프로그램도 같은 문제를 처리하는 대안이 될 수 있습니다. 제품이 작동한다는 설명만으로 설치 환경의 차이, 고장 대응 시간, 데이터 이전 비용까지 해결됐다고 판단하지 않습니다. 고객은 새 장비로 바꾸면서 필요한 교육과 운영 절차의 변경을 함께 비교해야 합니다. 공개 자료에서 확인하지 못한 조건은 위험 평가의 빈칸으로 남기고, 회사 주장과 반복 운전으로 확인된 결과를 구분하는 것이 필요합니다.'
        self.draft['learning']='공개된 센서 기록을 Python으로 읽고 누락된 행과 시간 간격을 확인하는 작은 분석을 제안합니다. 입력 자료의 단위와 기록 주기를 먼저 정리한 뒤 서로 다른 조건의 기록을 비교하면 수집 문제와 해석 문제를 구분할 수 있습니다. 결과에는 원본 출처, 정리 과정, 제외한 값의 이유를 함께 남깁니다. 이 작업은 측정 자료를 읽는 연습이며 실제 제품의 성능을 재현하거나 검증하는 시험으로 설명하지 않습니다.'
        self.draft['next_checks']='후속 자료에서는 고객이 장비를 어떤 범위에서 사용했는지와 같은 작업을 반복했을 때 결과가 유지되는지 확인해야 합니다. 회사의 소개 자료와 고객이 공개한 사용 기록이 같은 조건을 말하는지도 대조합니다. 비교할 자료가 없다면 확인하지 못한 사항으로 남기고 설치 환경, 관측 기간, 유지 관리의 범위를 다음 조사 질문으로 정리합니다. 외부 검증이 공개되지 않은 상태에서 고객의 성과나 제품의 안정성을 추정하지 않습니다.'
        for index,fact in enumerate(self.draft['facts']):
            fact['evidence']=[{'source_id':'S1' if index<2 else 'S2',
                              'quote':'The company makes a test sensor' if index<2 else 'The project is a pilot'}]
        self.candidate={'id':'Example','company':'Example','topic':'센서데이터수집기','sector':'센서',
                        'allowed_hosts':['example.com','institution.example'],
                        'sources':[{'url':doc['url'],'title':doc['title']} for doc in self.documents]}
        self.approved={'approved':True,'issues':[]}

    def source_fetch(self,url,allowed):
        doc=next(doc for doc in self.documents if doc['url']==url)
        return {'url':url,'sha256':doc['reviewed_sha256'],'text':'<main>'+doc['text']+'</main>'}

    def run_research(self,completion):
        return llm.research(self.candidate,fetcher=self.source_fetch,completion=completion,checked_on='2026-11-15')

    def shallow_draft(self):
        draft=copy.deepcopy(self.draft)
        draft['facts'][0]['explanation']='설명이 부족합니다.'
        return draft

    def test_valid_first_draft_needs_only_generation_and_review(self):
        completion=Mock(side_effect=[self.draft,self.approved])
        record,audit=self.run_research(completion)
        self.assertEqual(completion.call_count,2)
        self.assertEqual(audit['status'],'passed_model_review')
        self.assertNotIn('repair_attempts',audit)
        self.assertGreater(len(record['body']),1800)
        payload=completion.call_args_list[0].args[1]
        self.assertEqual(payload['fact_source_plan'],['S1','S1','S2','S2'])

    def test_invalid_then_corrected_draft_is_reviewed_after_full_validation(self):
        initial=self.shallow_draft()
        completion=Mock(side_effect=[initial,self.draft,self.approved])
        record,audit=self.run_research(completion)
        self.assertEqual(completion.call_count,3)
        self.assertEqual(audit['status'],'passed_model_review')
        self.assertEqual(audit['repair_attempts'],1)
        self.assertEqual(audit['initial_draft'],initial)
        self.assertIn('too shallow',audit['initial_validation_error'])
        self.assertEqual(audit['draft'],self.draft)
        repair_payload=completion.call_args_list[1].args[1]
        first_payload=completion.call_args_list[0].args[1]
        self.assertEqual(repair_payload['sources'],first_payload['sources'])
        self.assertEqual(repair_payload['fact_source_plan'],first_payload['fact_source_plan'])
        self.assertEqual(repair_payload['draft'],initial)
        self.assertEqual(repair_payload['validation_error'],audit['initial_validation_error'])
        self.assertTrue(repair_payload['correction_checklist'])
        self.assertIs(completion.call_args_list[2].args[2],llm.REVIEW_SCHEMA)
        self.assertNotIn('설명이 부족합니다.',record['body'])

    def test_twice_invalid_draft_never_reaches_review_or_rendering(self):
        initial=self.shallow_draft()
        corrected=copy.deepcopy(self.draft)
        corrected['facts'][0]['evidence'][0]['quote']='A fabricated quote that is not in the source.'
        completion=Mock(side_effect=[initial,corrected])
        with patch.object(llm,'render') as render:
            with self.assertRaises(llm.ResearchRejected) as caught:self.run_research(completion)
        self.assertEqual(completion.call_count,2)
        self.assertEqual(caught.exception.audit['status'],'rejected')
        self.assertEqual(caught.exception.audit['repair_attempts'],1)
        self.assertEqual(caught.exception.audit['initial_draft'],initial)
        self.assertEqual(caught.exception.audit['draft'],corrected)
        self.assertIn('quote is not present',str(caught.exception))
        render.assert_not_called()

    def test_ineligible_initial_draft_is_not_corrected_or_forced_eligible(self):
        draft=copy.deepcopy(self.draft)
        draft['eligible']=False
        completion=Mock(return_value=draft)
        with patch.object(llm,'render') as render:
            with self.assertRaises(llm.ResearchRejected) as caught:self.run_research(completion)
        completion.assert_called_once()
        self.assertNotIn('repair_attempts',caught.exception.audit)
        self.assertFalse(caught.exception.audit['draft']['eligible'])
        render.assert_not_called()

    def test_second_model_rejection_after_correction_is_final(self):
        review={'approved':False,'issues':['The cited text does not support the explanation.']}
        completion=Mock(side_effect=[self.shallow_draft(),self.draft,review])
        with patch.object(llm,'render') as render:
            with self.assertRaises(llm.ResearchRejected) as caught:self.run_research(completion)
        self.assertEqual(completion.call_count,3)
        self.assertEqual(caught.exception.audit['stage'],'second_model_review')
        self.assertEqual(caught.exception.audit['model_review'],review)
        self.assertEqual(caught.exception.audit['repair_attempts'],1)
        render.assert_not_called()

    def test_repair_timeout_is_a_runtime_error_with_initial_draft_preserved(self):
        initial=self.shallow_draft()
        completion=Mock(side_effect=[initial,TimeoutError('repair inference timed out')])
        with patch.object(llm,'render') as render:
            with self.assertRaises(llm.ResearchUnavailable) as caught:self.run_research(completion)
        self.assertEqual(completion.call_count,2)
        self.assertEqual(caught.exception.audit['status'],'runtime_error')
        self.assertEqual(caught.exception.audit['stage'],'repairing_draft')
        self.assertEqual(caught.exception.audit['initial_draft'],initial)
        self.assertIn('too shallow',caught.exception.audit['initial_validation_error'])
        render.assert_not_called()

    def test_generation_contract_bounds_facts_and_short_quotes(self):
        facts=llm.DRAFT_SCHEMA['properties']['facts']
        self.assertEqual((facts['minItems'],facts['maxItems']),(4,4))
        explanation=facts['items']['properties']['explanation']
        self.assertEqual((explanation['minLength'],explanation['maxLength']),(65,230))
        evidence=facts['items']['properties']['evidence']
        self.assertEqual((evidence['minItems'],evidence['maxItems']),(1,1))
        quote=evidence['items']['properties']['quote']
        self.assertEqual((quote['minLength'],quote['maxLength']),(20,350))
        self.assertIsNotNone(re.fullmatch(quote['pattern'],'The company makes a test sensor'))
        for invalid in ('only four words here','one two three four five six seven eight nine ten eleven',
                        'one two "quoted" four five',r'one two \path four five','one two\tthree four five'):
            self.assertIsNone(re.fullmatch(quote['pattern'],invalid))
        for key in ('business_analysis','risks','learning','next_checks'):
            field=llm.DRAFT_SCHEMA['properties'][key]
            self.assertEqual((field['minLength'],field['maxLength']),(180,350))
            self.assertTrue(180<=len(self.draft[key])<=350)


if __name__=='__main__':unittest.main()
