# 🎓 Teman Magang

**Platform ulasan tempat magang untuk mahasiswa Indonesia.**

Lihat dan bagikan pengalaman magang di berbagai perusahaan Indonesia secara anonim. Temukan tempat magang impianmu dari ulasan jujur para alumni.

## Fitur

- 🔍 **Cari perusahaan** — Cari berdasarkan nama atau filter status stipend (dibayar/tidak dibayar)
- ⭐ **Rating 1–100** — Nilai kultur kerja dan beban tugas dengan skala detail
- 💰 **Info stipend** — Laporkan nominal uang saku yang diterima
- 👍 **Upvote ulasan** — Bantu ulasan terbermanfaat naik ke atas
- 🛡️ **Anonim** — Identitas asli disembunyikan, pakai nama tampilan anonim
- 🔐 **Admin panel** — Kelola perusahaan, ulasan, dan pengguna

## Tech Stack

[![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Supabase](https://img.shields.io/badge/Supabase-3ECF8E?style=for-the-badge&logo=supabase&logoColor=white)](https://supabase.com/)
[![HTMX](https://img.shields.io/badge/HTMX-3366CC?style=for-the-badge&logo=htmx&logoColor=white)](https://htmx.org/)
[![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-38B2AC?style=for-the-badge&logo=tailwind-css&logoColor=white)](https://tailwindcss.com/)
[![Vercel](https://img.shields.io/badge/Vercel-000000?style=for-the-badge&logo=vercel&logoColor=white)](https://vercel.com/)

- **Backend**: Python 3.10 + FastAPI + Jinja2
- **Frontend**: Tailwind CSS (CDN) + HTMX + Brutalist UI
- **Database**: Supabase (PostgreSQL + Row Level Security)
- **Auth**: Custom JWT sessions (python-jose HS256)

## Cara Mulai

```bash
# Clone
git clone https://github.com/bazilzputraa/teman-magang.git
cd teman-magang

# Setup environment
python -m venv venv
venv\Scripts\activate    # Windows
# source venv/bin/activate  # Linux/Mac

# Install dependencies
pip install -r requirements.txt

# Setup database
# Jalankan supabase-schema.sql di Supabase SQL Editor

# Konfigurasi
cp .env.example .env   # Isi SUPABASE_URL, SUPABASE_ANON_KEY, SESSION_SECRET_KEY, ADMIN_EMAILS

# Jalankan
uvicorn app.main:app --reload
# → http://localhost:8000
```

## Struktur Proyek

```
app/
├── main.py              # Entrypoint FastAPI
├── config.py            # Konfigurasi dari env
├── database.py          # Supabase client (anon + autentikasi)
├── auth.py              # Helper JWT session
├── routers/
│   ├── auth_router.py   # Signup, login, logout
│   ├── companies.py     # Daftar & detail perusahaan
│   ├── reviews_router.py# Buat ulasan
│   ├── upvotes.py       # Toggle upvote (HTMX)
│   ├── search.py        # Pencarian (HTMX)
│   └── admin.py         # Admin panel CRUD
└── templates/           # Jinja2 templates (Brutalist UI)
```

## Lisensi

MIT
