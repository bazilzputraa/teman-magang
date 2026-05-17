from fastapi import APIRouter, Query, Request
from fastapi.responses import HTMLResponse

from app.database import get_supabase

router = APIRouter(prefix="/search", tags=["search"])


def _render(request, name, **context):
    tmpl = request.app.state.templates
    return tmpl.TemplateResponse(request, name, context)


@router.get("", response_class=HTMLResponse)
def search_companies(
    request: Request,
    q: str = Query(""),
    stipend: str = Query(""),
):
    supabase = get_supabase()
    query = supabase.table("companies").select("*")

    if q:
        query = query.or_(f"name.ilike.%{q}%,description.ilike.%{q}%")

    resp = query.order("name").execute()
    companies = resp.data

    enriched = []
    for c in companies:
        revs = supabase.table("reviews").select("culture_rating, workload_rating, stipend_status").eq("company_id", c["id"]).execute()
        if stipend:
            has_stipend = any(r["stipend_status"] == stipend for r in revs.data)
            if not has_stipend:
                continue
        total = len(revs.data)
        avg = round(sum(r["culture_rating"] + r["workload_rating"] for r in revs.data) / (total * 2), 1) if total else 0
        paid = sum(1 for r in revs.data if r["stipend_status"] == "paid")
        c["avg_rating"] = avg
        c["review_count"] = total
        c["paid_count"] = paid
        enriched.append(c)

    return _render(request, "companies/_list.html", companies=enriched)
