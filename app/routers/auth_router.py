from fastapi import APIRouter, Form, Request
from fastapi.responses import RedirectResponse

from app.auth import (
    create_session_token,
    get_current_user,
    is_admin_email,
)
from app.database import get_authenticated_client, get_supabase

router = APIRouter(prefix="/auth", tags=["auth"])


@router.get("/signup")
def signup_page(request: Request):
    if get_current_user(request):
        return RedirectResponse(url="/", status_code=302)
    return templates(request, "auth/signup.html")


@router.post("/signup")
def signup(
    request: Request,
    email: str = Form(...),
    password: str = Form(...),
):
    try:
        supabase = get_supabase()
        result = supabase.auth.sign_up({"email": email, "password": password})
        session = result.session
        if session:
            is_admin = is_admin_email(email)
            if is_admin:
                auth_sb = get_authenticated_client(session.access_token)
                auth_sb.table("profiles").update({"is_admin": True}).eq("id", str(result.user.id)).execute()

            token = create_session_token({
                "access_token": session.access_token,
                "refresh_token": session.refresh_token,
                "user_id": str(result.user.id),
                "email": email,
                "is_admin": is_admin,
            })
            resp = RedirectResponse(url="/", status_code=302)
            resp.set_cookie(
                key="teman_magang_session",
                value=token,
                httponly=True,
                secure=False,
                samesite="lax",
                max_age=30 * 24 * 3600,
            )
            return resp
        return templates(request, "auth/signup.html", error="Pendaftaran gagal. Coba lagi.")
    except Exception as e:
        msg = str(e)
        if "already registered" in msg.lower():
            error = "Email sudah terdaftar. Silakan login."
        else:
            error = msg
        return templates(request, "auth/signup.html", error=error)


@router.get("/login")
def login_page(request: Request):
    if get_current_user(request):
        return RedirectResponse(url="/", status_code=302)
    return templates(request, "auth/login.html")


@router.post("/login")
def login(
    request: Request,
    email: str = Form(...),
    password: str = Form(...),
):
    try:
        supabase = get_supabase()
        result = supabase.auth.sign_in_with_password({"email": email, "password": password})
        session = result.session
        is_admin = is_admin_email(email)
        if is_admin:
            auth_sb = get_authenticated_client(session.access_token)
            auth_sb.table("profiles").update({"is_admin": True}).eq("id", str(result.user.id)).execute()

        token = create_session_token({
            "access_token": session.access_token,
            "refresh_token": session.refresh_token,
            "user_id": str(result.user.id),
            "email": email,
            "is_admin": is_admin,
        })
        resp = RedirectResponse(url="/", status_code=302)
        resp.set_cookie(
            key="teman_magang_session",
            value=token,
            httponly=True,
            secure=False,
            samesite="lax",
            max_age=30 * 24 * 3600,
        )
        return resp
    except Exception as e:
        return templates(request, "auth/login.html", error="Email atau password salah.")


@router.post("/logout")
def logout(request: Request):
    try:
        user = get_current_user(request)
        if user:
            supabase = get_supabase()
            supabase.auth.sign_out()
    except Exception:
        pass
    resp = RedirectResponse(url="/auth/login", status_code=302)
    resp.set_cookie(
        key="teman_magang_session",
        value="",
        httponly=True,
        secure=False,
        samesite="lax",
        max_age=0,
    )
    return resp


def templates(request, name, **context):
    from starlette.templating import _TemplateResponse
    tmpl = request.app.state.templates
    return tmpl.TemplateResponse(request, name, context)
