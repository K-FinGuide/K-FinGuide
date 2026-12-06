"""
답변 생성 
담당: 유지원
"""
import json
import os

from openai import AzureOpenAI

from modules.prompts import build_messages, build_sources

_client = None


def _get_client():
    global _client
    if _client is None:
        _client = AzureOpenAI(
            api_key=os.getenv("AZURE_OPENAI_KEY"),
            azure_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT"),
            api_version=os.getenv("AZURE_OPENAI_API_VERSION", "2024-10-21"),
        )
    return _client


def generate(question_original, question_ko, docs, lang):
    """검색 문서를 근거로 사용자 언어 답변을 만든다.

    반환: {"status": "ok"|"no_source"|"out_of_scope", "answer": str, "sources": [...]}
    """
    resp = _get_client().chat.completions.create(
        model=os.getenv("AZURE_OPENAI_DEPLOYMENT"),
        messages=build_messages(question_original, question_ko, docs, lang),
        temperature=0,                            # 언어 간 일관성을 위해 0
        response_format={"type": "json_object"},  # JSON만 받기
    )
    result = json.loads(resp.choices[0].message.content)
    status = result.get("status")
    if status not in ("ok", "no_source", "out_of_scope"):
        status = "no_source"
    return {
        "status": status,
        "answer": result.get("answer", ""),
        # 출처는 모델이 쓴 URL이 아니라, 검색 결과에서 번호로 찾아 붙인다
        "sources": build_sources(docs, result.get("used_sources", [])) if status == "ok" else [],
    }
