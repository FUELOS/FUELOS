# FuelOS — Akaryakıt İstasyonları İçin Yeni Nesil SaaS Operasyon, ZK Mutabakat & Lisanslama Platformu
> **Next-Gen Fuel Station Multi-Tenant SaaS, Midnight Zero-Knowledge Proof Reconciliation & License Management Platform**

FuelOS; akaryakıt dağıtım şirketleri ve bayiler için fiziksel pompa, otomasyon ve yazar kasa altyapılarına doğrudan dokunmadan, onların üzerine kurulan yüksek güvenlikli çok kiracılı (multi-tenant) SaaS operasyon, kurumsal lisanslama ve **Midnight Zero-Knowledge (ZK)** kriptografik mutabakat katmanıdır.

---

## 🌟 Temel Yetenekler & Mimari Katmanlar (Core Architecture)

### 1. 🛡️ Midnight Zero-Knowledge (ZK) Kriptografik Mutabakat
- **Veri Mahremiyeti (Privacy-Preserving Reconciliation):**  
  İstasyonların anlık litre satışları, nakit akışları ve işçi bazlı ciroları ticari bir sır olarak korunur.
- **Cardano / Midnight ZK Kanıt Motoru:**  
  Kapanmış vardiyanın özel finansal girdilerinden sıfır bilgi kanıtı üretilir. Midnight üzerindeki kayıt yalnız sonuç sınıfını, toleransı ve taahhütleri açıklar; tutarlar zincirde yayımlanmaz. FuelOS backend'i finansal kaynak kayıtlarını işler ve yetkili uygulama rolleri bu kayıtları görebilir. Preview zincir kaydı kaynak kayıtlarının bağımsız olarak onaylandığı anlamına gelmez.

### 2. 💳 SuperAdmin SaaS Lisanslama & Çoklu Şube Yönetimi
- **Abonelik Seviyeleri (Plans):** `Standart`, `Pro SaaS`, `Kurumsal` lisans paketleri.
- **Otomatik Kilit & Vade Denetimi:** Vadesi geçen istasyonlar arka planda otomatik olarak `past_due` (Ödeme Bekleniyor) statüsüne alınır; gerektiğinde askıya alınır (`suspended`).
- **MRR (Aylık Lisans Geliri) Havuzu:** Platform genelindeki aktif şubelerin toplam aylık abonelik cirosu SuperAdmin panelinde canlı olarak hesaplanır.
- **Tek Tıkla İstasyon & Lisans Yönetimi:** Ana panel üzerinden tek tıkla yeni istasyon açma (`+ Yeni İstasyon Ekle`) ve +30 / +90 gün lisans süresi uzatma modalı.

### 3. 🎭 Kusursuz Rol & Yetki Ayrımı (Strict RBAC)
- **Süper Yönetici (SaaS Platform Sahibi):**  
  Sahadaki pompacının vardiyasını, iç kasa cirosunu veya istasyon pompa satış detaylarını görmez. Menüsünde yalnızca kurumsal modüller yer alır:
  * 🎛️ **Sistem Paneli** (MRR, Canlı Ağ, Lisans Havuzu)
  * 🏢 **İstasyon Yönetimi** (Tüm Şubeler, Lisans Durumu, Yetkili Kadrosu)
  * 👥 **Kullanıcılar** (Müdürler, Kasiyerler)
  * ⚙️ **Ayarlar** (SaaS Lisans Otomasyonu, ZK Parametreleri, Multi-Tenant Güvenliği)
- **İstasyon Müdürü (Saha Yöneticisi):**  
  Kendi şubesine kilitlidir (`📍 Ankara Merkez İstasyonu [ANK-01]` sabit kurumsal rozet). Şubesinin vardiyalarını, satış akışını, ZK mutabakat raporlarını ve **Kasa Mutabakat Toleransını (DEC-001 / K-001)** yönetir.
- **Kasiyer / Ön Saha Personeli:**  
  RFID kartı ile pompaya giriş yapar, satışları kaydeder ve gün sonu nakit/POS kasa teslimi yapar.

### 4. ⚖️ Akıllı Kasa Mutabakatı & Dinamik Tolerans Motoru (DEC-001 / K-001)
- **Kasa Doğrulama Kuralı:**  
  $$\text{Beklenen Kasa} = \text{Açılış Nakdi} + \text{Vardiya İçi Nakit Satışlar}$$
- **Kuruş / Bozuk Para Yuvarlama Toleransı:**  
  İstasyonlarda bozuk para bulunamaması nedeniyle gerçekleşen küçük yuvarlama farkları kasayı yapay olarak "Açık" veya "Fazla" göstermez.  
  $$|\text{Kasa Farkı}| \le \text{Tolerans Tutarı} \implies \text{EŞLEŞTİ (Matched)}$$
  *(Tolerans ayarı yalnızca İstasyon Müdürü'nün yetkisindedir).*

### 5. 🎨 Çift Tema & Tam İki Dilli (i18n) Destek
- **Obsidian Dark OLED Teması:** Apple / Linear tarzı derin mat siyah (`#090a0f`, `#111218`, `zinc-800` kenarlıklar).
- **Klasik Aydınlık (Light) Tema:** Göz yormayan, temiz kurumsal açık gri/beyaz palet.
- **Tam TR / EN Desteği:** Navbar üzerinden tek tıkla dil değişimi; tüm tablolar, grafikler, ayarlar ve simülatörler anında seçilen dile çevrilir.

### 6. 📟 Sanal Donanım & Ödeme Simülatörleri
- **Geliştirme ortamı:** Bu araçlar `APP_ENV=development` ve `DEBUG=true` ile açılır.
- **Sanal POS Cihazı:** Gerçekçi banka POS cihazı arayüzü, tuş takımı, temassız kart okutma ve banka onay slip dekontu üretimi.
- **Dinamik FAST / QR Transfer:** Dinamik QR kodu üretimi, 120 saniyelik geçerlilik sayacı ve banka dekontu simülasyonu.

### 7. 📒 Dijital Veresiye ve Borç Takip Sistemi
- **Kurumsal veresiye:** Anlaşmalı şirket kaydı (limit/vade opsiyonel), yetkili araç plakaları ve sürücüler; yakıt alım yetkisi tek tıkla sonlandırılabilir.
- **Yakıt alımı doğrulaması:** Plaka sorgulanır, sürücünün T.C. kimlik no'su kayıtla eşleştirilir; doğrulanmadan kurumsal veresiye satışı kaydedilemez (sunucu tarafında zorunlu).
- **Bireysel veresiye:** Ad soyad, T.C. kimlik no, kimlik fotoğrafı, cep telefonu ve plaka ile müşteri kaydı; her müşterinin ayrı dijital veresiye defteri.
- **İmzalı fiş:** Satıştan sonra T.C. no yazılı, imzalı fişin fotoğrafı/PDF'i yüklenir; eksik fişler mutabakatta uyarı olarak görünür.
- **Borç takibi:** Ekstre (borç/alacak/bakiye), araç bazlı yakıt kırılımı, günlük/aylık harcama, tahsilat ve düzeltme (iptal edilebilir), vadesi geçen tutar.
- **Günlük mutabakat:** Nakit, kart, FAST/EFT, kurumsal ve bireysel veresiye birlikte değerlendirilir; satış/otomasyon kayıtları cari defterle karşılaştırılır, eksik/eşleşmeyen işlemler listelenir.
- **Mahremiyet:** T.C. no şifreli (Fernet) + HMAC kör indeksle saklanır, yanıtlarda yalnız maskeli döner; belgeler diskte şifrelidir. Vardiya veresiye defteri için RFC 6962 Merkle kökü ve seçici açıklama kanıtı üretilir — ayrıntı ve güven sınırları: [midnight/VERESIYE_PRIVACY.md](midnight/VERESIYE_PRIVACY.md).

Production'da `backend/.env` içinde ayrı ve kalıcı bir `PII_ENCRYPTION_KEY` tanımlayın (değişirse şifreli T.C. verileri okunamaz). Yüklenen belgeler `backend/uploads/` altında tutulur (git'e girmez).

---

## 🔑 Geliştirme Ortamı Hesapları

Boş bir yerel geliştirme veritabanına demo yönetici oluşturmak için `backend/.env` içinde `APP_ENV=development` ve `SEED_DEMO_DATA=true` kullanın. Demo hesap bilgileri `backend/app/services/seed.py` içinde tanımlıdır.

---

## 🛠️ Teknoloji Yığını (Tech Stack)

### Backend
* **Çekirdek:** Python 3.12, FastAPI
* **Veritabanı ORM:** SQLAlchemy 2.0 (Tam Asenkron / AsyncIO), `asyncpg` sürücüsü
* **Veritabanı & Migrasyon:** PostgreSQL 16, Alembic (`e6f7a8b9c0d1_add_station_subscription_fields`)
* **Kriptografi & Kanıt:** Midnight ZK Entegrasyon Katmanı, bcrypt, JWT
* **Şema & Doğrulama:** Pydantic v2

### Frontend
* **Çekirdek:** React 19, TypeScript
* **Derleyici:** Vite 8
* **Stil & Tasarım:** Tailwind CSS v4, Lucide React Icons, Obsidian Dark OLED Theme
* **Yönlendirme & Durum:** React Router v7, React Context (`LanguageContext`, `AuthContext`, `ThemeContext`)
* **HTTP İstemcisi:** Axios (JWT Bearer Interceptor)

---

## 🚦 Kurulum ve Çalıştırma (Quickstart Guide)

### 1. PostgreSQL Veritabanı (Docker)
Proje kök dizininde veritabanını başlatın:
```bash
docker compose up -d
```
*(PostgreSQL `5432` portunda `fuelos_db` veritabanı ile çalışır).*

### 2. Backend Başlatma
```bash
cd backend

# İlk yerel kurulumda .env.example dosyasını .env olarak kopyalayın.
# SECRET_KEY alanını doldurun. Demo hesap için SEED_DEMO_DATA=true ayarlayın.

# Sanal ortamı aktive edin (Windows PowerShell)
.\venv\Scripts\Activate.ps1

# Bağımlılıkları yükleyin
pip install -r requirements.txt

# Veritabanı şemasını güncelleyin (Alembic)
alembic upgrade head

# API sunucusunu başlatın
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```
* **API Adresi:** `http://127.0.0.1:8000`
* **Swagger API Belgeleri:** `http://127.0.0.1:8000/docs`

#### Şifre sıfırlama e-postası
Şifre sıfırlama özelliğini etkinleştirmek için backend ortam değişkenlerini (veya `backend/.env` dosyasını) yapılandırın:

```env
FRONTEND_URL=http://localhost:5173
SMTP_HOST=smtp.gmail.com
SMTP_PORT=465
SMTP_USERNAME=your-gmail-address
SMTP_PASSWORD=your-google-app-password
SMTP_FROM_EMAIL=your-gmail-address
SMTP_USE_TLS=false
SMTP_USE_SSL=true
```

SMTP kimlik bilgilerini kaynak koduna veya Git'e eklemeyin. Gmail için normal hesap şifresi yerine Google Uygulama Şifresi kullanın. Başka sağlayıcılarda SMTP host/port ve TLS ayarlarını sağlayıcının verdiği değerlere göre değiştirin. Şifre sıfırlama bağlantıları 30 dakika geçerlidir.

#### Canlı ortam ayarları

- `APP_ENV=production`, `DEBUG=false`, `SEED_DEMO_DATA=false` ve uygulamanın tarayıcıdan açıldığı HTTPS adresini `FRONTEND_URL` olarak ayarlayın. Tarayıcıdan gelen çapraz kaynak istekleri bu adresle sınırlandırılır.
- API ters vekil (reverse proxy) arkasındaysa Uvicorn'u `--proxy-headers --forwarded-allow-ips="<vekil-IP-veya-CIDR>"` ile başlatın; listeye yalnızca güvenilir vekillerin IP adreslerini yazın (`*` kullanmayın). Vekil, dış istemciden gelen `X-Forwarded-For` başlığını yeniden oluşturmalı ve API'ye dışarıdan doğrudan erişim kapalı olmalıdır. Böylece giriş sınırı Uvicorn'un doğruladığı `request.client.host` değerini kullanır.
- Giriş denemeleri PostgreSQL'de ortak sayılır. 15 dakikada aynı e-posta ve IP için 5, aynı IP genelinde 30 başarısız veya devam eden deneme sınırı vardır. Sınırı aşan istekler, yeniden deneme süresiyle birlikte HTTP 429 alır.
- Backend'i güncellemeden önce hedef veritabanını yedekleyin ve `backend` dizininde `python -m alembic upgrade head` çalıştırın. E-posta normalizasyonu için PostgreSQL'de `und-x-icu` karşılaştırma düzeni gerekir. Geçiş çakışan kullanıcı e-postaları bulursa durur. Hesapların sahipliğini doğrulayıp çakışmaları çözün ve komutu yeniden çalıştırın.
- `SECRET_KEY` ve `PII_ENCRYPTION_KEY` için birbirinden farklı, kalıcı rastgele değerler kullanın. Yeni değer gerektiğinde `python -c "import secrets; print(secrets.token_hex(32))"` komutunu her anahtar için ayrı çalıştırın. Anahtarları sunucunun gizli ayarlarında saklayın.
- Mevcut veriler `PII_ENCRYPTION_KEY` tanımlı olmadan yazıldıysa önceki `SECRET_KEY` değeri şifreleme için de kullanılmıştır. Eski anahtarı güvenli şekilde saklayın. Yedek üzerinde kayıt ve belgelerin okunabilirliğini doğrulayın. Güvenli bir önceki anahtar varsa JWT anahtarını yenileyip önceki değeri PII anahtarı olarak taşıyabilirsiniz. Önceki değer herkese açık veya zayıfsa canlıya geçmeden önce kayıtları ve belgeleri yeni anahtarla yeniden şifreleyip T.C. kimlik arama özetlerini güncelleyin.
- Daha önce oluşturulmuş demo hesapları devre dışı bırakın veya parolalarını değiştirin. Boş canlı veritabanı için ilk yetkili hesabı dağıtım sırasında güvenli şekilde oluşturun.

### 3. Frontend Başlatma
```bash
cd frontend
npm install
npm run dev
```
* **Kullanıcı Arayüzü:** `http://localhost:5173`
* **Üretim Derlemesi:** `npm run build`

---

## 📡 Temel API Endpoint Haritası

| Kategori | Metot & Yol | Rol | Açıklama |
|---|---|---|---|
| **Kimlik** | `POST /api/auth/login` | Herkes | JWT token üretir |
| **Kimlik** | `POST /api/auth/forgot-password` | Herkes | Kayıtlı e-postaya 30 dakika geçerli şifre sıfırlama bağlantısı gönderir |
| **Kimlik** | `POST /api/auth/reset-password` | Herkes | Geçerli sıfırlama bağlantısıyla yeni şifre belirler |
| **Kimlik** | `GET /api/auth/me` | Herkes | Oturum açan kullanıcının yetki ve şube profili |
| **SaaS Panel** | `GET /api/admin/dashboard` | SuperAdmin | Tüm şubelerin konsolide lisans, MRR ve vardiya özeti |
| **İstasyon** | `GET /api/stations` | Herkes | İstasyon listesi (Role göre yetkilendirilmiş) |
| **İstasyon** | `POST /api/stations` | SuperAdmin | Yeni istasyon kaydı ve başlangıç SaaS paketi tanımlama |
| **Abonelik** | `PATCH /api/stations/{id}/subscription` | SuperAdmin | İstasyon lisansını askıya alma / aktifleştirme ve gün uzatma |
| **Kullanıcı** | `GET /api/users` | Admin/Müdür | Şirket / istasyon çalışanlarını listele |
| **Kullanıcı** | `POST /api/users` | Admin/Müdür | Yeni istasyon müdürü veya kasiyer oluştur |
| **Pompalar** | `GET /api/pumps/station/{id}` | Herkes | İstasyona bağlı fiziksel pompalar |
| **Pompalar** | `POST /api/pumps` | Admin/Müdür | Yeni pompa / ada tanımlama |
| **Vardiya** | `POST /api/shifts/open` | Müdür/Kasiyer | Yeni vardiya açılışı (RFID & açılış nakdi) |
| **Vardiya** | `POST /api/shifts/{id}/close` | Müdür/Kasiyer | Vardiya kapanışı & Midnight ZK mutabakat mühürleme |
| **Ayarlar** | `GET/PUT /api/settings/tolerance` | Müdür | Kasa mutabakat bozuk para tolerans limiti (DEC-001) |
| **Veresiye** | `GET/POST /api/veresiye/companies`, `.../vehicles`, `.../drivers`, `.../authorization` | Müdür (kasiyer: okuma) | Kurumsal şirket, araç, sürücü ve yakıt alım yetkisi |
| **Veresiye** | `POST /api/veresiye/verify` | Herkes | Plaka + sürücü T.C. doğrulaması |
| **Veresiye** | `GET/POST /api/veresiye/customers`, `.../id-photo` | Herkes | Bireysel müşteri kaydı ve kimlik fotoğrafı |
| **Veresiye** | `POST /api/transactions` (`payment_method=veresiye` + `credit`) | Herkes | Veresiye satış — cari hesap zorunlu |
| **Veresiye** | `POST /api/veresiye/sales/{id}/receipt` | Herkes | İmzalı fiş yükleme |
| **Veresiye** | `GET .../companies/{id}/statement`, `POST /api/veresiye/payments` | Müdür | Ekstre, tahsilat, düzeltme |
| **Veresiye** | `GET /api/veresiye/reconciliation/daily` | Müdür | Günlük çok kanallı mutabakat |
| **Veresiye** | `GET /api/veresiye/proofs/shifts/{id}`, `.../proofs/sales/{id}` | Müdür | Merkle defter kökü ve dahil olma kanıtı |

---

## 🧪 Test Doğrulaması

Sistem testlerini çalıştırmak için:
```bash
cd backend
.\venv\Scripts\python.exe test_full_flow.py
```
*Tüm test adımları (Kimlik doğrulama, RBAC rol izolasyonu, İstasyon & Pompa CRUD, Vardiya açma/kapatma, Tolerans motoru ve Dashboard API) %100 başarıyla tamamlanmaktadır.*

---

&copy; 2026 **FuelOS Platform Katmanı**. Tüm hakları saklıdır.
