from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from app.auth import get_current_user
from app.database import get_authenticated_client, get_supabase

router = APIRouter(prefix="/upvotes", tags=["upvotes"])


@router.post("/toggle/{review_id}", response_class=HTMLResponse)
def toggle_upvote(request: Request, review_id: str):
    user = get_current_user(request)
    if not user:
        return HTMLResponse("")

    access_token = user.get("access_token")
    if not access_token:
        return HTMLResponse("")

    supabase = get_authenticated_client(access_token)

    existing = supabase.table("upvotes").select("id").eq("user_id", user["user_id"]).eq("review_id", review_id).execute()

    if existing.data:
        supabase.table("upvotes").delete().eq("user_id", user["user_id"]).eq("review_id", review_id).execute()
    else:
        supabase.table("upvotes").insert({"user_id": user["user_id"], "review_id": review_id}).execute()

    sb = get_supabase()
    uv = sb.table("upvotes").select("id", count="exact").eq("review_id", review_id).execute()
    count = uv.count if hasattr(uv, "count") else len(uv.data)

    return HTMLResponse(str(count))
