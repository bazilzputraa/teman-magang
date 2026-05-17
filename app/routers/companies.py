from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from app.auth import get_current_user
from app.database import get_supabase

router = APIRouter(prefix="/companies", tags=["companies"])


def _render(request, name, **context):
    tmpl = request.app.state.templates
    return tmpl.TemplateResponse(request, name, context)


@router.get("", response_class=HTMLResponse)
def list_companies(request: Request):
    supabase = get_supabase()
    resp = supabase.table("companies").select("*").order("name").execute()
    companies = resp.data
    return _render(request, "companies/dashboard.html", companies=companies)


@router.get("/{company_id}", response_class=HTMLResponse)
def company_detail(request: Request, company_id: str):
    supabase = get_supabase()
    user = get_current_user(request)
    user_id = user.get("user_id") if user else None

    company_resp = supabase.table("companies").select("*").eq("id", company_id).single().execute()
    company = company_resp.data
    if not company:
        return _render(request, "companies/detail.html", error="Perusahaan tidak ditemukan.")

    reviews_resp = (
        supabase.table("reviews")
        .select("*, profiles!inner(display_name)")
        .eq("company_id", company_id)
        .order("created_at", desc=True)
        .execute()
    )
    reviews = reviews_resp.data

    counts = {"total": len(reviews), "paid": 0, "unpaid": 0}
    culture_sum = 0
    workload_sum = 0
    for r in reviews:
        counts["paid" if r["stipend_status"] == "paid" else "unpaid"] += 1
        culture_sum += r["culture_rating"]
        workload_sum += r["workload_rating"]

    avg_culture = round(culture_sum / counts["total"], 1) if counts["total"] else 0
    avg_workload = round(workload_sum / counts["total"], 1) if counts["total"] else 0
    avg_overall = round((culture_sum + workload_sum) / (counts["total"] * 2), 1) if counts["total"] else 0
    paid_pct = round(counts["paid"] / counts["total"] * 100) if counts["total"] else 0

    user_review = None
    if user_id:
        ur = supabase.table("reviews").select("*").eq("user_id", user_id).eq("company_id", company_id).execute()
        if ur.data:
            user_review = ur.data[0]

    for rev in reviews:
        uv = supabase.table("upvotes").select("id", count="exact").eq("review_id", rev["id"]).execute()
        rev["upvote_count"] = uv.count if hasattr(uv, "count") else len(uv.data)
        rev["user_upvoted"] = False
        if user_id:
            uu = supabase.table("upvotes").select("id").eq("review_id", rev["id"]).eq("user_id", user_id).execute()
            rev["user_upvoted"] = len(uu.data) > 0

    reviews.sort(key=lambda r: r["upvote_count"], reverse=True)

    return _render(
        request,
        "companies/detail.html",
        company=company,
        reviews=reviews,
        avg_culture=avg_culture,
        avg_workload=avg_workload,
        avg_overall=avg_overall,
        paid_pct=paid_pct,
        counts=counts,
        user=user,
        user_review=user_review,
    )
