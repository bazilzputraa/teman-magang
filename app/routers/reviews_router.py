from fastapi import APIRouter, Form, Request
from fastapi.responses import RedirectResponse

from app.auth import get_current_user
from app.database import get_authenticated_client, get_supabase

router = APIRouter(prefix="/reviews", tags=["reviews"])


def _render(request, name, **context):
    tmpl = request.app.state.templates
    return tmpl.TemplateResponse(request, name, context)


@router.get("/new/{company_id}")
def new_review_form(request: Request, company_id: str):
    user = get_current_user(request)
    if not user:
        return RedirectResponse(url="/auth/login", status_code=302)

    supabase = get_supabase()
    company = supabase.table("companies").select("*").eq("id", company_id).single().execute()
    if not company.data:
        return _render(request, "reviews/form.html", error="Perusahaan tidak ditemukan.")

    existing = supabase.table("reviews").select("id").eq("user_id", user["user_id"]).eq("company_id", company_id).execute()
    if existing.data:
        return _render(request, "reviews/form.html", company=company.data, error="Kamu sudah pernah mereview perusahaan ini.")

    return _render(request, "reviews/form.html", company=company.data)


@router.post("/new/{company_id}")
def submit_review(
    request: Request,
    company_id: str,
    culture_rating: int = Form(...),
    workload_rating: int = Form(...),
    stipend_status: str = Form(...),
    stipend_amount: str = Form(""),
    review_text: str = Form(""),
):
    user = get_current_user(request)
    if not user:
        return RedirectResponse(url="/auth/login", status_code=302)

    access_token = user.get("access_token")
    if not access_token:
        return RedirectResponse(url="/auth/login", status_code=302)

    supabase = get_authenticated_client(access_token)

    existing = supabase.table("reviews").select("id").eq("user_id", user["user_id"]).eq("company_id", company_id).execute()
    if existing.data:
        company = supabase.table("companies").select("*").eq("id", company_id).single().execute()
        return _render(request, "reviews/form.html", company=company.data, error="Kamu sudah pernah mereview perusahaan ini.")

    data = {
        "user_id": user["user_id"],
        "company_id": company_id,
        "culture_rating": culture_rating,
        "workload_rating": workload_rating,
        "stipend_status": stipend_status,
        "stipend_amount": int(stipend_amount) if stipend_status == "paid" and stipend_amount else None,
        "review_text": review_text,
    }

    try:
        supabase.table("reviews").insert(data).execute()
    except Exception:
        pass

    return RedirectResponse(url=f"/companies/{company_id}", status_code=302)
