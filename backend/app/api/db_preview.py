from html import escape
from urllib.parse import urlencode

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from sqlalchemy import MetaData, func, select

from app.db.database import DbSession

router = APIRouter(include_in_schema=False)
ROW_LIMIT = 100


@router.get("/dev/tables", response_class=HTMLResponse)
def preview_tables(session: DbSession, request: Request) -> str:
    metadata = MetaData()
    metadata.reflect(bind=session.connection(), schema="public")
    page_keys = {f"{table.name}_page" for table in metadata.tables.values()}
    selected_pages = {
        key: int(value)
        for key, value in request.query_params.items()
        if key in page_keys and value.isascii() and value.isdecimal() and len(value) <= 10
    }
    sections = []
    for table in sorted(metadata.tables.values(), key=lambda entry: entry.name):
        total = session.scalar(select(func.count()).select_from(table)) or 0
        pages = max(1, (total + ROW_LIMIT - 1) // ROW_LIMIT)
        page_key = f"{table.name}_page"
        current = min(max(1, selected_pages.get(page_key, 1)), pages)
        offset = (current - 1) * ROW_LIMIT
        statement = select(table).order_by(*table.primary_key.columns).offset(offset).limit(ROW_LIMIT)
        rows = session.execute(statement).all()
        headers = "".join(f"<th scope='col'>{escape(column.name)}</th>" for column in table.columns)
        body = "".join(
            "<tr>" + "".join(
                "<td>NULL</td>" if value is None else f"<td>{escape(str(value))}</td>"
                for value in row
            ) + "</tr>"
            for row in rows
        )
        summary = f"Rows {offset + 1}–{offset + len(rows)} of {total}" if rows else "0 rows"
        links = []
        for label, number in (("Previous", current - 1), ("Next", current + 1)):
            if 1 <= number <= pages:
                query = escape(urlencode({**selected_pages, page_key: number}), quote=True)
                links.append(f'<a href="?{query}#{escape(table.name, quote=True)}">{label}</a>')
        sections.append(
            f'<section id="{escape(table.name, quote=True)}"><h2>{escape(table.name)}</h2>'
            f"<p>{summary} {' · '.join(links)}</p>"
            f"<div class='scroll'><table><thead><tr>{headers}</tr></thead>"
            f"<tbody>{body}</tbody></table></div></section>"
        )

    return """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Turium database preview</title>
<style>
body { font: 15px system-ui, sans-serif; margin: 2rem; color: #20332b }
section { margin: 2rem 0 }
.scroll { overflow: auto }
table { border-collapse: collapse; width: 100% }
th, td { padding: .5rem .75rem; border: 1px solid #dce3dc; text-align: left; vertical-align: top }
th { background: #edf3ed }
td { white-space: pre-wrap; overflow-wrap: anywhere }
</style>
</head><body><h1>Database tables</h1><p>Read-only preview</p>""" + "".join(sections) + "</body></html>"
