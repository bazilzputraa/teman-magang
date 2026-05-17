import os

from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from starlette.templating import Jinja2Templates

from app.auth import get_current_user
from app.database import get_supabase
from app.routers import admin, auth_router, companies, reviews_router, search, upvotes

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

app = FastAPI(title="Teman Magang", version="1.0.0")

templates = Jinja2Templates(directory=os.path.join(BASE_DIR, "templates"))
app.state.templates = templates

static_dir = os.path.join(BASE_DIR, "static")
if os.path.isdir(static_dir) and os.listdir(static_dir):
    app.mount("/static", StaticFiles(directory=static_dir), name="static")

app.include_router(admin.router)
app.include_router(auth_router.router)
app.include_router(companies.router)
app.include_router(reviews_router.router)
app.include_router(upvotes.router)
app.include_router(search.router)


@app.get("/")
def dashboard(request: Request):
    user = get_current_user(request)
    supabase = get_supabase()

    companies_resp = supabase.table("companies").select("*").order("name").execute()
    companies = companies_resp.data

    reviews_resp = supabase.table("reviews").select("*, profiles!inner(display_name), companies!inner(name, id)").order("created_at", desc=True).limit(5).execute()
    latest_reviews = reviews_resp.data

    enriched = []
    for c in companies:
        revs = supabase.table("reviews").select("culture_rating, workload_rating, stipend_status").eq("company_id", c["id"]).execute()
        total = len(revs.data)
        avg = round(sum(r["culture_rating"] + r["workload_rating"] for r in revs.data) / (total * 2), 1) if total else 0
        paid = sum(1 for r in revs.data if r["stipend_status"] == "paid")
        c["avg_rating"] = avg
        c["review_count"] = total
        c["paid_count"] = paid
        enriched.append(c)

    enriched.sort(key=lambda x: x["review_count"], reverse=True)

    return templates.TemplateResponse(
        request,
        "companies/dashboard.html",
        {
            "companies": enriched,
            "latest_reviews": latest_reviews,
            "user": user,
        },
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
