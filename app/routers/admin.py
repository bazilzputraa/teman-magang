from fastapi import APIRouter, Form, Request
from fastapi.responses import RedirectResponse

from app.auth import get_current_user
from app.database import get_authenticated_client, get_supabase

router = APIRouter(prefix="/admin", tags=["admin"])


def _render(request, name, **context):
    tmpl = request.app.state.templates
    return tmpl.TemplateResponse(request, name, context)


def require_admin(request: Request):
    user = get_current_user(request)
    if not user or not user.get("is_admin"):
        return None
    return user


@router.get("/")
def admin_dashboard(request: Request):
    user = require_admin(request)
    if not user:
        return RedirectResponse(url="/auth/login", status_code=302)

    supabase = get_supabase()

    companies = supabase.table("companies").select("*", count="exact").execute()
    total_companies = companies.count if hasattr(companies, "count") else len(companies.data)

    reviews = supabase.table("reviews").select("*", count="exact").execute()
    total_reviews = reviews.count if hasattr(reviews, "count") else len(reviews.data)

    profiles = supabase.table("profiles").select("*", count="exact").execute()
    total_users = profiles.count if hasattr(profiles, "count") else len(profiles.data)

    latest = supabase.table("reviews").select("*, profiles!inner(display_name), companies!inner(name)").order("created_at", desc=True).limit(10).execute()

    return _render(
        request,
        "admin/dashboard.html",
        total_companies=total_companies,
        total_reviews=total_reviews,
        total_users=total_users,
        latest_reviews=latest.data,
        user=user,
    )


@router.get("/companies")
def admin_companies(request: Request):
    user = require_admin(request)
    if not user:
        return RedirectResponse(url="/auth/login", status_code=302)

    supabase = get_supabase()
    companies = supabase.table("companies").select("*").order("name").execute()

    enriched = []
    for c in companies.data:
        revs = supabase.table("reviews").select("id", count="exact").eq("company_id", c["id"]).execute()
        c["review_count"] = revs.count if hasattr(revs, "count") else len(revs.data)
        enriched.append(c)

    return _render(request, "admin/companies.html", companies=enriched, user=user)


@router.get("/companies/new")
def new_company_form(request: Request):
    user = require_admin(request)
    if not user:
        return RedirectResponse(url="/auth/login", status_code=302)
    return _render(request, "admin/company_form.html", company=None, user=user)


@router.post("/companies/new")
def create_company(
    request: Request,
    name: str = Form(...),
    description: str = Form(""),
    location: str = Form(""),
    website: str = Form(""),
):
    user = require_admin(request)
    if not user:
        return RedirectResponse(url="/auth/login", status_code=302)

    supabase = get_authenticated_client(user["access_token"])
    supabase.table("companies").insert({
        "name": name,
        "description": description,
        "location": location,
        "website": website,
    }).execute()

    return RedirectResponse(url="/admin/companies", status_code=302)


@router.get("/companies/{company_id}/edit")
def edit_company_form(request: Request, company_id: str):
    user = require_admin(request)
    if not user:
        return RedirectResponse(url="/auth/login", status_code=302)

    supabase = get_supabase()
    company = supabase.table("companies").select("*").eq("id", company_id).single().execute()
    if not company.data:
        return RedirectResponse(url="/admin/companies", status_code=302)

    return _render(request, "admin/company_form.html", company=company.data, user=user)


@router.post("/companies/{company_id}/edit")
def update_company(
    request: Request,
    company_id: str,
    name: str = Form(...),
    description: str = Form(""),
    location: str = Form(""),
    website: str = Form(""),
):
    user = require_admin(request)
    if not user:
        return RedirectResponse(url="/auth/login", status_code=302)

    supabase = get_authenticated_client(user["access_token"])
    supabase.table("companies").update({
        "name": name,
        "description": description,
        "location": location,
        "website": website,
    }).eq("id", company_id).execute()

    return RedirectResponse(url="/admin/companies", status_code=302)


@router.post("/companies/{company_id}/delete")
def delete_company(request: Request, company_id: str):
    user = require_admin(request)
    if not user:
        return RedirectResponse(url="/auth/login", status_code=302)

    supabase = get_authenticated_client(user["access_token"])
    supabase.table("companies").delete().eq("id", company_id).execute()

    return RedirectResponse(url="/admin/companies", status_code=302)


@router.get("/reviews")
def admin_reviews(request: Request):
    user = require_admin(request)
    if not user:
        return RedirectResponse(url="/auth/login", status_code=302)

    supabase = get_supabase()
    reviews = supabase.table("reviews").select("*, profiles!inner(display_name), companies!inner(name)").order("created_at", desc=True).execute()

    return _render(request, "admin/reviews.html", reviews=reviews.data, user=user)


@router.post("/reviews/{review_id}/delete")
def delete_review(request: Request, review_id: str):
    user = require_admin(request)
    if not user:
        return RedirectResponse(url="/auth/login", status_code=302)

    supabase = get_authenticated_client(user["access_token"])
    supabase.table("reviews").delete().eq("id", review_id).execute()

    return RedirectResponse(url="/admin/reviews", status_code=302)


@router.get("/users")
def admin_users(request: Request):
    user = require_admin(request)
    if not user:
        return RedirectResponse(url="/auth/login", status_code=302)

    supabase = get_supabase()
    profiles = supabase.table("profiles").select("*").order("created_at", desc=True).execute()
    data = profiles.data

    enriched = []
    for p in data:
        revs = supabase.table("reviews").select("id", count="exact").eq("user_id", p["id"]).execute()
        p["review_count"] = revs.count if hasattr(revs, "count") else len(revs.data)
        enriched.append(p)

    return _render(request, "admin/users.html", users=enriched, user=user)


@router.post("/users/{user_id}/toggle-admin")
def toggle_admin(request: Request, user_id: str):
    admin_user = require_admin(request)
    if not admin_user:
        return RedirectResponse(url="/auth/login", status_code=302)

    supabase = get_authenticated_client(admin_user["access_token"])
    target = supabase.table("profiles").select("is_admin, email").eq("id", user_id).single().execute()
    if not target.data:
        return RedirectResponse(url="/admin/users", status_code=302)

    new_val = not target.data["is_admin"]
    supabase.table("profiles").update({"is_admin": new_val}).eq("id", user_id).execute()

    return RedirectResponse(url="/admin/users", status_code=302)


@router.post("/users/{user_id}/delete")
def delete_user(request: Request, user_id: str):
    admin_user = require_admin(request)
    if not admin_user:
        return RedirectResponse(url="/auth/login", status_code=302)

    supabase = get_authenticated_client(admin_user["access_token"])
    supabase.table("profiles").delete().eq("id", user_id).execute()

    return RedirectResponse(url="/admin/users", status_code=302)
