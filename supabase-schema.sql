-- Jalankan SQL ini di Supabase SQL Editor (https://supabase.com/dashboard/project/nfvtadckqffxwxcttqav/sql/new)

-- ===================== TABEL =====================

-- 1. PROFILES (memperluas auth.users bawaan Supabase)
CREATE TABLE IF NOT EXISTS public.profiles (
  id UUID PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
  email TEXT UNIQUE NOT NULL,
  display_name TEXT NOT NULL, -- nama anonim, misal "Mahasiswa IT Angkatan '24"
  is_admin BOOLEAN DEFAULT false,
  created_at TIMESTAMPTZ DEFAULT now()
);

-- Trigger: buat profile otomatis setelah user sign up
CREATE OR REPLACE FUNCTION public.handle_new_user()
RETURNS TRIGGER AS $$
BEGIN
  INSERT INTO public.profiles (id, email, display_name, is_admin)
  VALUES (
    NEW.id,
    NEW.email,
    'Mahasiswa Angkatan ''' || TO_CHAR(NOW(), 'YY') || '''',
    false
  );
  RETURN NEW;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

DROP TRIGGER IF EXISTS on_auth_user_created ON auth.users;
CREATE TRIGGER on_auth_user_created
  AFTER INSERT ON auth.users
  FOR EACH ROW EXECUTE FUNCTION public.handle_new_user();

-- Tambah kolom is_admin jika belum ada (migrasi dari skema lama)
ALTER TABLE public.profiles ADD COLUMN IF NOT EXISTS is_admin BOOLEAN DEFAULT false;

-- Migrasi rating dari skala 1-5 ke 1-100 (kalau masih data lama)
ALTER TABLE public.reviews DROP CONSTRAINT IF EXISTS reviews_culture_rating_check;
ALTER TABLE public.reviews ADD CONSTRAINT reviews_culture_rating_check CHECK (culture_rating >= 1 AND culture_rating <= 100);
ALTER TABLE public.reviews DROP CONSTRAINT IF EXISTS reviews_workload_rating_check;
ALTER TABLE public.reviews ADD CONSTRAINT reviews_workload_rating_check CHECK (workload_rating >= 1 AND workload_rating <= 100);

-- Jadikan admin: jalankan setelah daftarkan email admin
-- UPDATE public.profiles SET is_admin = true WHERE email = 'admin@example.com';

-- 2. COMPANIES
CREATE TABLE IF NOT EXISTS public.companies (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  name TEXT NOT NULL,
  description TEXT DEFAULT '',
  logo_url TEXT DEFAULT '',
  website TEXT DEFAULT '',
  location TEXT DEFAULT '',
  created_at TIMESTAMPTZ DEFAULT now()
);

-- 3. REVIEWS
CREATE TABLE IF NOT EXISTS public.reviews (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
  company_id UUID NOT NULL REFERENCES public.companies(id) ON DELETE CASCADE,
  culture_rating SMALLINT NOT NULL CHECK (culture_rating >= 1 AND culture_rating <= 100),
  workload_rating SMALLINT NOT NULL CHECK (workload_rating >= 1 AND workload_rating <= 100),
  stipend_status TEXT NOT NULL CHECK (stipend_status IN ('paid', 'unpaid')),
  stipend_amount INTEGER CHECK (stipend_amount IS NULL OR stipend_amount >= 0),
  review_text TEXT DEFAULT '',
  created_at TIMESTAMPTZ DEFAULT now(),
  -- Cegah review ganda untuk perusahaan yang sama oleh user yang sama
  UNIQUE(user_id, company_id)
);

-- 4. UPVOTES
CREATE TABLE IF NOT EXISTS public.upvotes (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
  review_id UUID NOT NULL REFERENCES public.reviews(id) ON DELETE CASCADE,
  created_at TIMESTAMPTZ DEFAULT now(),
  UNIQUE(user_id, review_id)
);

-- ===================== INDEX =====================
CREATE INDEX IF NOT EXISTS idx_reviews_company_id ON public.reviews(company_id);
CREATE INDEX IF NOT EXISTS idx_reviews_user_id ON public.reviews(user_id);
CREATE INDEX IF NOT EXISTS idx_upvotes_review_id ON public.upvotes(review_id);
CREATE INDEX IF NOT EXISTS idx_companies_name ON public.companies(name);

-- ===================== ROW LEVEL SECURITY =====================
ALTER TABLE public.profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.companies ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.reviews ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.upvotes ENABLE ROW LEVEL SECURITY;

-- Profiles: siapa pun bisa baca, hanya user sendiri yang bisa update
DROP POLICY IF EXISTS "Profiles bisa dibaca semua orang" ON public.profiles;
CREATE POLICY "Profiles bisa dibaca semua orang"
  ON public.profiles FOR SELECT USING (true);

DROP POLICY IF EXISTS "User bisa update profile sendiri" ON public.profiles;
CREATE POLICY "User bisa update profile sendiri"
  ON public.profiles FOR UPDATE USING (auth.uid() = id);

DROP POLICY IF EXISTS "Admin bisa update profile" ON public.profiles;
CREATE POLICY "Admin bisa update profile"
  ON public.profiles FOR UPDATE USING (
    EXISTS (SELECT 1 FROM public.profiles WHERE id = auth.uid() AND is_admin = true)
  );

DROP POLICY IF EXISTS "Admin bisa delete profile" ON public.profiles;
CREATE POLICY "Admin bisa delete profile"
  ON public.profiles FOR DELETE USING (
    EXISTS (SELECT 1 FROM public.profiles WHERE id = auth.uid() AND is_admin = true)
  );

-- Companies: siapa pun bisa baca, admin bisa insert/update/delete
DROP POLICY IF EXISTS "Companies bisa dibaca semua orang" ON public.companies;
CREATE POLICY "Companies bisa dibaca semua orang"
  ON public.companies FOR SELECT USING (true);

DROP POLICY IF EXISTS "Admin bisa insert company" ON public.companies;
CREATE POLICY "Admin bisa insert company"
  ON public.companies FOR INSERT WITH CHECK (
    EXISTS (SELECT 1 FROM public.profiles WHERE id = auth.uid() AND is_admin = true)
  );

DROP POLICY IF EXISTS "Admin bisa update company" ON public.companies;
CREATE POLICY "Admin bisa update company"
  ON public.companies FOR UPDATE USING (
    EXISTS (SELECT 1 FROM public.profiles WHERE id = auth.uid() AND is_admin = true)
  );

DROP POLICY IF EXISTS "Admin bisa delete company" ON public.companies;
CREATE POLICY "Admin bisa delete company"
  ON public.companies FOR DELETE USING (
    EXISTS (SELECT 1 FROM public.profiles WHERE id = auth.uid() AND is_admin = true)
  );

-- Reviews: siapa pun bisa baca, hanya user login yang bisa insert/update punya sendiri
DROP POLICY IF EXISTS "Reviews bisa dibaca semua orang" ON public.reviews;
CREATE POLICY "Reviews bisa dibaca semua orang"
  ON public.reviews FOR SELECT USING (true);

DROP POLICY IF EXISTS "User bisa insert review" ON public.reviews;
CREATE POLICY "User bisa insert review"
  ON public.reviews FOR INSERT WITH CHECK (auth.uid() = user_id);

DROP POLICY IF EXISTS "User bisa update review sendiri" ON public.reviews;
CREATE POLICY "User bisa update review sendiri"
  ON public.reviews FOR UPDATE USING (auth.uid() = user_id);

DROP POLICY IF EXISTS "Admin bisa delete review" ON public.reviews;
CREATE POLICY "Admin bisa delete review"
  ON public.reviews FOR DELETE USING (
    EXISTS (SELECT 1 FROM public.profiles WHERE id = auth.uid() AND is_admin = true)
  );

-- Upvotes: siapa pun bisa baca, hanya user login yang bisa insert/delete
DROP POLICY IF EXISTS "Upvotes bisa dibaca semua orang" ON public.upvotes;
CREATE POLICY "Upvotes bisa dibaca semua orang"
  ON public.upvotes FOR SELECT USING (true);

DROP POLICY IF EXISTS "User bisa upvote" ON public.upvotes;
CREATE POLICY "User bisa upvote"
  ON public.upvotes FOR INSERT WITH CHECK (auth.uid() = user_id);

DROP POLICY IF EXISTS "User bisa hapus upvote sendiri" ON public.upvotes;
CREATE POLICY "User bisa hapus upvote sendiri"
  ON public.upvotes FOR DELETE USING (auth.uid() = user_id);

-- ===================== SAMPLE DATA =====================
INSERT INTO public.companies (name, description, logo_url, website, location) VALUES
('PT Gojek Indonesia', 'Perusahaan teknologi penyedia layanan on-demand terkemuka di Asia Tenggara.', '', 'https://gojek.com', 'Jakarta Selatan'),
('PT Bukalapak', 'Marketplace online terkemuka di Indonesia dengan fokus pada UMKM.', '', 'https://bukalapak.com', 'Jakarta Pusat'),
('PT Tokopedia', 'Platform e-commerce terbesar di Indonesia.', '', 'https://tokopedia.com', 'Jakarta Pusat'),
('PT Traveloka Indonesia', 'Platform pemesanan tiket pesawat dan hotel terkemuka di Asia Tenggara.', '', 'https://traveloka.com', 'Jakarta Selatan'),
('PT Shopee Indonesia', 'Platform belanja online terdepan di Asia Tenggara.', '', 'https://shopee.co.id', 'Jakarta Selatan'),
('PT Bank Mandiri (Persero) Tbk', 'Bank BUMN terbesar di Indonesia.', '', 'https://bankmandiri.co.id', 'Jakarta Pusat'),
('PT Bank Central Asia Tbk', 'Bank swasta terbesar di Indonesia.', '', 'https://bca.co.id', 'Jakarta Barat'),
('PT Telkom Indonesia', 'Perusahaan telekomunikasi terbesar di Indonesia.', '', 'https://telkom.co.id', 'Bandung'),
('PT Kalbe Farma Tbk', 'Perusahaan farmasi terbesar di Indonesia.', '', 'https://kalbe.co.id', 'Jakarta Utara'),
('PT Unilever Indonesia Tbk', 'Perusahaan barang konsumen cepat saji multinasional.', '', 'https://unilever.co.id', 'Tangerang');
