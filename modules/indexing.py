import json
import os
import re
from pathlib import Path

import click
from pypdf import PdfReader

from modules.azure import SEARCH_API, ServiceError, request_json, search_index_path, setting
from modules.pipeline import search_document


def read_manifest(path):
    specs = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(specs, list) or not specs:
        raise ValueError("Manifest must contain a nonempty list of documents")
    ids = set()
    for spec in specs:
        document_id = spec["document_id"]
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,80}", document_id) or document_id in ids:
            raise ValueError("Invalid or duplicate document_id")
        ids.add(document_id)
        source = path.parent / spec["file"]
        if source.suffix.lower() == ".pdf":
            reader = PdfReader(source)
            raw = "\n".join(page.extract_text() or "" for page in reader.pages)
        elif source.suffix.lower() == ".txt":
            raw = source.read_text(encoding="utf-8-sig")
        else:
            raise ValueError("Expected a PDF or UTF-8 TXT file")
        raw = " ".join(raw.split())
        if not raw:
            raise ValueError(f"Empty document or OCR required: {document_id}")
        for offset in range(0, len(raw), 1150):
            chunk = search_document({**spec, "id": f"{document_id}-{offset}",
                                     "content": raw[offset:offset + 1300]})
            if chunk is None:
                raise ValueError(f"Invalid document metadata: {document_id}")
            yield chunk
            if offset + 1300 >= len(raw):
                break


def register_index_command(app):
    @app.cli.command("publish-index")
    @click.argument("manifest", type=click.Path(exists=True, dir_okay=False, path_type=Path))
    @click.option("--new-index", required=True, help="A new, unused Search index name.")
    @click.option("--dry-run", is_flag=True, help="Validate and chunk locally without writing to Azure.")
    def publish_index(manifest, new_index, dry_run):
        """Upload a reviewed snapshot of official documents to a fresh Azure Search index."""
        try:
            index_path = search_index_path(new_index)
            chunks = list(read_manifest(manifest))
        except (KeyError, TypeError, ValueError, OSError) as exc:
            raise click.ClickException(str(exc)) from exc
        click.echo(f"Validated {len(chunks)} chunks across {len({item['document_id'] for item in chunks})} documents.")
        if dry_run:
            return
        endpoint = setting("AZURE_SEARCH_ENDPOINT").rstrip("/")
        key = os.getenv("AZURE_SEARCH_ADMIN_KEY")
        if not endpoint or not key:
            raise click.ClickException("AZURE_SEARCH_ENDPOINT and AZURE_SEARCH_ADMIN_KEY are required.")
        fields = [
            {"name": name, "type": "Edm.String", "key": name == "id",
             "searchable": name in ("title", "content"), "filterable": name in ("category", "document_id"),
             **({"analyzer": "ko.microsoft"} if name in ("title", "content") else {})}
            for name in ("id", "document_id", "title", "url", "collected_at", "category", "bank", "content")
        ]
        headers = {"api-key": key}
        version = f"?api-version={SEARCH_API}"
        try:
            request_json("search_create", endpoint + "/indexes" + version, headers,
                         {"name": new_index, "fields": fields})
            for offset in range(0, len(chunks), 200):
                records = [{"@search.action": "upload", **chunk} for chunk in chunks[offset:offset + 200]]
                result = request_json("search_upload", endpoint + index_path + "/docs/index" + version,
                                      headers, {"value": records})
                rows = result.get("value", [])
                if {row.get("key") for row in rows if row.get("status") is True} != {item["id"] for item in records}:
                    raise ServiceError("search_upload")
        except ServiceError as exc:
            raise click.ClickException(f"{exc.service} failed ({exc.status or 'invalid response'}). "
                                       "Keep the existing runtime index and inspect the new index.") from None
        click.echo(f"Uploaded {len(chunks)} chunks. Verify search on {new_index} before switching AZURE_SEARCH_INDEX.")
