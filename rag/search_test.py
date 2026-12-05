"""
하이브리드 검색 함수 + Hit@3 평가
- search_docs()는 백엔드(Flask)에 그대로 넘겨줘도 되는 함수
- python search_test.py  로 테스트 질문 세트 평가
"""
from azure.search.documents import SearchClient
from azure.search.documents.models import VectorizedQuery

from upload_index import SEARCH_ENDPOINT, INDEX_NAME, cred, embed

client = SearchClient(SEARCH_ENDPOINT, INDEX_NAME, cred)


def search_docs(query_ko: str, category: str | None = None, top: int = 3):
    """한국어로 번역된 질문을 받아 키워드+벡터 하이브리드 검색.
    category: ML 분류 결과(계좌개설/예적금/해외송금). None이면 필터 없음."""
    vq = VectorizedQuery(vector=embed([query_ko])[0], k_nearest_neighbors=10,
                         fields="content_vector")
    flt = f"category eq '{category}'" if category else None
    results = client.search(
        search_text=query_ko, vector_queries=[vq], filter=flt, top=top,
        select=["id", "title", "content", "bank", "category", "source_name",
                "source_url", "page", "published"],
    )
    return [dict(r) for r in results]


# 질문 → 정답 문서 id(들). 20~30개로 늘려가기
TESTSET = [
    # ---------------- 계좌개설 (10) ----------------
    ("외국인이 은행에서 통장 만들 때 뭘 가져가야 돼?", ["fss_guidebook_p021", "fss_guidebook_p020"], "계좌개설"),
    ("은행 가서 계좌 만드는 순서 알려줘", ["fss_guidebook_p021"], "계좌개설"),
    ("모바일 외국인등록증으로 계좌 개설할 수 있어?", ["fsc_mobile_arc_01", "mobile_id_guide_01"], "계좌개설"),
    ("모바일 외국인등록증은 어떻게 발급받아?", ["fsc_mobile_arc_01"], "계좌개설"),
    ("은행 창구에서 모바일 외국인등록증 제출하는 방법", ["mobile_id_guide_01"], "계좌개설"),
    ("모바일 외국인등록증 쓸 수 있는 은행이 어디야?", ["fsc_mobile_arc_01", "fsc_mobile_arc_02", "fsc_mobile_arc_03"], "계좌개설"),
    ("카카오뱅크 외국인 통장은 몇 살부터 만들 수 있어?", ["kakaobank_foreign_01"], "계좌개설"),
    ("여권으로 카카오뱅크 외국인통장 만들 수 있어?", ["kakaobank_foreign_01"], "계좌개설"),
    ("인터넷뱅킹 가입은 어떻게 해?", ["fss_guidebook_p028", "fss_guidebook_p027"], "계좌개설"),
    ("보안카드랑 OTP가 뭐야?", ["fss_guidebook_p029"], "계좌개설"),
    # ---------------- 예적금 (10) ----------------
    ("정기예금이랑 정기적금 차이가 뭐야?", ["fss_guidebook_p053"], "예적금"),
    ("금리 높은 적금 어떻게 찾아?", ["fss_guidebook_p054", "fss_guidebook_p057"], "예적금"),
    ("외국인도 주택청약종합저축 가입할 수 있어?", ["fss_guidebook_p056", "fss_guidebook_p055"], "예적금"),
    ("세금 혜택 있는 저축상품 있어?", ["fss_guidebook_p055"], "예적금"),
    ("외국인 전용 적금 상품 있어?", ["kb_globalstar_01"], "예적금"),
    ("KB Global Star 적금 한 달에 얼마까지 넣을 수 있어?", ["kb_globalstar_01"], "예적금"),
    ("KB Global Star 적금 우대금리 받는 조건", ["kb_globalstar_02"], "예적금"),
    ("적금 중간에 해지하면 이자 어떻게 돼?", ["kb_globalstar_03"], "예적금"),
    ("외국인 적금도 예금자보호 돼?", ["kb_globalstar_04", "fss_guidebook_p056"], "예적금"),
    ("적금 자동이체 다른 은행 계좌에서도 돼?", ["kb_globalstar_05"], "예적금"),
    # ---------------- 해외송금 (10) ----------------
    ("고향에 있는 가족한테 돈 보내려면 어떻게 해?", ["fss_guidebook_p109", "fss_guidebook_p110", "fss_guidebook_p111"], "해외송금"),
    ("은행 창구에서 해외송금할 때 필요한 서류", ["fss_guidebook_p111", "fss_guidebook_p112"], "해외송금"),
    ("외국인 근로자가 월급을 본국에 송금할 때 필요한 서류", ["fss_guidebook_p112"], "해외송금"),
    ("해외송금 1년에 얼마까지 증빙 없이 보낼 수 있어?", ["fss_guidebook_p109"], "해외송금"),
    ("모바일 앱으로 해외송금하는 방법", ["fss_guidebook_p120", "fss_guidebook_p119", "fss_guidebook_p121"], "해외송금"),
    ("해외송금 수수료 싸게 보내는 방법", ["fss_guidebook_p119", "fss_guidebook_p125", "fss_guidebook_p127", "fss_guidebook_p110"], "해외송금"),
    ("웨스턴유니온으로 돈 보내는 방법", ["fss_guidebook_p122", "fss_guidebook_p123"], "해외송금"),
    ("ATM으로 해외송금 할 수 있어?", ["fss_guidebook_p124"], "해외송금"),
    ("소액해외송금 업체 믿을 수 있는지 확인하는 방법", ["fss_guidebook_p128", "fss_guidebook_p129"], "해외송금"),
    ("환전 수수료 제일 싼 은행 찾는 방법", ["fss_guidebook_p108", "fss_guidebook_p105"], "해외송금"),
]


def evaluate(use_filter: bool):
    hit = 0
    for q, answers, cat in TESTSET:
        ids = [r["id"] for r in search_docs(q, cat if use_filter else None)]
        ok = any(a in ids for a in answers)
        hit += ok
        print(("O" if ok else "X"), q, "->", ids)
    print(f"Hit@3 ({'카테고리 필터 O' if use_filter else '필터 X'}): {hit}/{len(TESTSET)}\n")


if __name__ == "__main__":
    evaluate(use_filter=False)   # ML 없이
    evaluate(use_filter=True)    # ML 분류가 완벽하다고 가정한 상한선
