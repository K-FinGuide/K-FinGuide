"""
docs.json → Azure AI Search 인덱스 생성 + 임베딩 + 업로드
사용법:
  pip install azure-search-documents openai python-dotenv
  .env 파일 작성 후  python upload_index.py
"""
import json
import os
from pathlib import Path

from dotenv import load_dotenv
from openai import AzureOpenAI
from azure.core.credentials import AzureKeyCredential
from azure.search.documents import SearchClient
from azure.search.documents.indexes import SearchIndexClient
from azure.search.documents.indexes.models import (
    SearchIndex, SimpleField, SearchableField, SearchField, SearchFieldDataType,
    VectorSearch, HnswAlgorithmConfiguration, VectorSearchProfile,
)

load_dotenv()
SEARCH_ENDPOINT = os.environ["AZURE_SEARCH_ENDPOINT"]      # https://<이름>.search.windows.net
SEARCH_KEY = os.environ["AZURE_SEARCH_ADMIN_KEY"]
INDEX_NAME = os.getenv("AZURE_SEARCH_INDEX", "kfinguide-docs")
AOAI_ENDPOINT = os.environ["AZURE_OPENAI_ENDPOINT"]
AOAI_KEY = os.environ["AZURE_OPENAI_API_KEY"]
EMBED_DEPLOYMENT = os.getenv("AZURE_OPENAI_EMBED_DEPLOYMENT", "text-embedding-3-small")
EMBED_DIM = 1536  # text-embedding-3-small 기준

aoai = AzureOpenAI(azure_endpoint=AOAI_ENDPOINT, api_key=AOAI_KEY, api_version="2024-06-01")
cred = AzureKeyCredential(SEARCH_KEY)


def create_index():
    fields = [
        SimpleField(name="id", type=SearchFieldDataType.String, key=True),
        SimpleField(name="source_id", type=SearchFieldDataType.String, filterable=True),
        SearchableField(name="bank", type=SearchFieldDataType.String, filterable=True, facetable=True),
        SearchableField(name="category", type=SearchFieldDataType.String, filterable=True, facetable=True),
        SearchableField(name="title", type=SearchFieldDataType.String, analyzer_name="ko.microsoft"),
        SearchableField(name="content", type=SearchFieldDataType.String, analyzer_name="ko.microsoft"),
        SimpleField(name="source_name", type=SearchFieldDataType.String),
        SimpleField(name="source_url", type=SearchFieldDataType.String),
        SimpleField(name="page", type=SearchFieldDataType.Int32),
        SimpleField(name="published", type=SearchFieldDataType.String, filterable=True, sortable=True),
        SimpleField(name="collected_at", type=SearchFieldDataType.String, filterable=True, sortable=True),
        SearchField(
            name="content_vector",
            type=SearchFieldDataType.Collection(SearchFieldDataType.Single),
            searchable=True,
            vector_search_dimensions=EMBED_DIM,
            vector_search_profile_name="vec-profile",
        ),
    ]
    vector_search = VectorSearch(
        algorithms=[HnswAlgorithmConfiguration(name="hnsw")],
        profiles=[VectorSearchProfile(name="vec-profile", algorithm_configuration_name="hnsw")],
    )
    idx = SearchIndex(name=INDEX_NAME, fields=fields, vector_search=vector_search)
    SearchIndexClient(SEARCH_ENDPOINT, cred).create_or_update_index(idx)
    print(f"index '{INDEX_NAME}' ready")


def embed(texts):
    res = aoai.embeddings.create(model=EMBED_DEPLOYMENT, input=texts)
    return [d.embedding for d in res.data]


def upload():
    docs = json.loads(Path(__file__).with_name("docs.json").read_text(encoding="utf-8"))
    client = SearchClient(SEARCH_ENDPOINT, INDEX_NAME, cred)
    batch = 16
    for i in range(0, len(docs), batch):
        chunk = docs[i:i + batch]
        vecs = embed([f"{d['title']}\n{d['content']}" for d in chunk])
        for d, v in zip(chunk, vecs):
            d["content_vector"] = v
            if d["page"] is None:
                d.pop("page")
        r = client.upload_documents(chunk)
        print(f"{i + len(chunk)}/{len(docs)} uploaded, ok={all(x.succeeded for x in r)}")


if __name__ == "__main__":
    create_index()
    upload()
