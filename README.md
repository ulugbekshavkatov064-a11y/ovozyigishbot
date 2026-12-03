# O'quvchilarga ovoz yig'ish Telegram boti

Python (aiogram 3) + SQLite. Ovozlar `data/bot.db` faylida (Railway'da Volume ichida) saqlanadi, shuning uchun bot yangilansa yoki qayta ishga tushirilsa ham ovozlar yo'qolmaydi.

## Bot qanday ishlaydi

1. Foydalanuvchi **/start** bosadi. Kanalga obuna bo'lmagan bo'lsa, kanal havolasi va **«✅ Tekshirish»** tugmasi chiqadi.
2. Obunadan keyin menyu: **🗳 Ovoz berish**, **📊 Umumiy natijalar**, **🏆 Top natijalar**, **⏳ Qolgan vaqt** (tugashiga necha kun, soat, daqiqa qolgani). Qolgan vaqt /start xabarida va natijalar ostida ham ko'rinadi.
3. **Ovoz berish:** Fan tanlash → **1-6 sinf / 7-11 sinf** → o'quvchilar ro'yxati (ism familiya — filial) → o'quvchi kartasi (rasm, ism familiya, fan, sinf, maktab, filial) → **❌ Bekor qilish / ✅ Tasdiqlash** → "Ovozingiz qabul qilindi" va shu fan/sinf natijalari.
4. Bitta foydalanuvchi **har bir fan + sinf guruhi bo'yicha bitta ovoz** beradi (masalan, Matematika 1-6 da bitta, Matematika 7-11 da bitta, Ingliz tili 1-6 da bitta...).
5. `VOTING_DEADLINE` (standart: **20.12.2026 23:59**, Toshkent vaqti) dan keyin ovoz berish yopiladi, natijalarni ko'rish ishlayveradi.
6. **Umumiy natijalar:** fan → sinf → o'quvchilar ovozlari bilan (ko'pidan kamiga).
7. **Top natijalar:** barcha fanlar bo'yicha eng ko'p ovoz olgan 10 ta o'quvchi (ism familiya, fan, sinf).

## Admin buyruqlari

| Buyruq | Vazifasi |
|---|---|
| `/admin` | Barcha admin buyruqlari |
| `/result` | Har bir fan va sinf bo'yicha 1-2-3 o'rinlar, Excel |
| `/resultall` | Barcha o'quvchilar: ovozlar, fan/sinf ichidagi o'rni, ulushi (%), umumiy reyting, Excel |
| `/restart` | Barcha ovozlarni o'chirib 0 dan boshlash (tasdiqlash so'raladi, oldin avtomatik zaxira nusxa olinadi) |
| `/stats` | Statistika |
| `/template` | O'quvchilar uchun Excel namunasi |
| Excel faylni yuborish | O'quvchilarni qo'shish/yangilash |
| `/add Ism Familiya \| Filial \| Maktab \| Fan \| 1-6` | Bitta o'quvchi qo'shish |
| `/students` | O'quvchilar ro'yxati ID lari bilan |
| Rasm + izoh `/photo ID` | O'quvchiga rasm qo'yish |
| `/del ID` | O'quvchini o'chirish |

`/restart` faqat **ovozlarni** nolga tushiradi, o'quvchilar ro'yxati va rasmlar qoladi. O'chirilgan ovozlar `data/backups/` papkada saqlanadi.

## O'quvchilarni kiritish

Loyihada `oquvchilar.xlsx` (10 ta filialdan 118 ta o'quvchi) va ularning rasmlari (`photos/`) bor. Baza bo'sh bo'lsa, bot birinchi ishga tushganda ularni avtomatik yuklaydi.

1. Botga `/template` yozing (yoki `oquvchilar_namuna.xlsx` faylini oching).
2. Ustunlar: **Ism familiya, Filial, Maktab, Fan, Sinf, Rasm**.
   - **Sinf**: `1-6`, `7-11` yoki sinf raqami (`5` bo'lsa 1-6 ga, `9` bo'lsa 7-11 ga tushadi).
   - **Rasm**: bo'sh, internet havolasi (`https://...`) yoki loyihadagi `photos/` papkasidagi fayl nomi (`ali.jpg`).
3. Faylni botga (admin akkauntdan) yuboring. Fanlar avtomatik yaratiladi.
4. Rasmlarni qo'yishning eng oson yo'li: `/students` orqali ID ni ko'ring, keyin botga rasm yuborib izohiga `/photo 12` deb yozing.

Bir o'quvchi bir nechta fanda qatnashsa, har bir fan uchun alohida qator yoziladi. Faylni qayta yuborsangiz, mavjud o'quvchilar yangilanadi, ovozlari saqlanadi.

## O'rnatish

### 1. Tayyorgarlik
1. [@BotFather](https://t.me/BotFather) da bot yarating va tokenni oling.
2. Botni kanalingizga **admin** qilib qo'shing (aks holda obunani tekshira olmaydi).
3. O'z Telegram ID ingizni [@userinfobot](https://t.me/userinfobot) orqali bilib oling.
4. `.env.example` faylidan nusxa olib `.env` deb nomlang va to'ldiring:
   ```
   BOT_TOKEN=...
   ADMIN_IDS=123456789
   CHANNELS=@kanal_nomi
   VOTING_DEADLINE=2026-12-20 23:59
   ```
   Yopiq kanal uchun: `CHANNELS=-1001234567890|https://t.me/+taklif_havolasi`

### 2. Railway'ga joylash (tavsiya etiladi)

Loyiha Railway uchun tayyor: `Dockerfile` va `railway.json` bor.

1. [railway.com](https://railway.com) da ro'yxatdan o'ting. **New Project** → **Deploy from GitHub repo** (kodni GitHub'ga yuklang) yoki **Empty Project** qilib, kompyuterdan Railway CLI bilan yuklang:
   ```bash
   npm i -g @railway/cli
   cd ovoz-bot
   railway login
   railway link        # yaratilgan loyihani tanlang
   railway up          # kodni yuklaydi va ishga tushiradi
   ```
2. Servisni oching → **Variables** bo'limiga quyidagilarni qo'shing:
   ```
   BOT_TOKEN=...
   ADMIN_IDS=123456789
   CHANNELS=@alaziz_academy,@abdulaziz_avazovichY
   VOTING_DEADLINE=2026-12-20 23:59
   TIMEZONE=Asia/Tashkent
   ```
3. **MUHIM: Volume ulang**, aks holda har yangilashda ovozlar o'chib ketadi. Servis ustida o'ng tugma (yoki Ctrl/⌘+K) → **Add Volume** → **Mount path: `/bot/data`**. Bot volume'ni o'zi topadi. Volume ulanmasa, bot ishga tushganda adminlarga ogohlantirish yuboradi.
4. **Deploy** tugmasini bosing. **Deployments → View logs** da `Bot ishga tushdi` yozuvi chiqsa, hammasi joyida.

**Yangilash:** GitHub'ga yangi kodni push qiling yoki `railway up` ni qayta bering. Ovozlar va o'quvchilar Volume'da qoladi, tugash vaqti esa Variables'da.

Botda Web/Port sozlash shart emas: bot polling rejimida ishlaydi, unga domen kerak emas.

### 2a. O'z serveringizda Docker orqali
```bash
cd ovoz-bot
cp .env.example .env && nano .env
docker compose up -d --build
docker compose logs -f        # loglarni ko'rish
```
**Yangilash** (ovozlar saqlanib qoladi, chunki `./data` papka konteynerdan tashqarida):
```bash
# yangi kodni ko'chiring (git pull yoki fayllarni almashtiring), keyin:
docker compose up -d --build
```

### 2b. Docker'siz (Ubuntu server)
```bash
sudo mkdir -p /opt/ovoz-bot && sudo cp -r . /opt/ovoz-bot && cd /opt/ovoz-bot
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
cp .env.example .env && nano .env
sudo cp ovoz-bot.service /etc/systemd/system/
sudo systemctl daemon-reload && sudo systemctl enable --now ovoz-bot
journalctl -u ovoz-bot -f     # loglar
```
Yangilash: kod fayllarini almashtiring (`data/` va `.env` ga tegmang), so'ng `sudo systemctl restart ovoz-bot`.

### Kompyuterda sinab ko'rish
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # to'ldiring
python bot.py
```

## Muhim

- **`data/` papkasini (Railway'da Volume'ni) o'chirmang**: unda baza (`bot.db`) va zaxira nusxalar bor. Vaqti-vaqti bilan nusxasini olib qo'yish tavsiya etiladi.
- Muddatni o'zgartirish: `VOTING_DEADLINE` ni (Railway'da Variables bo'limida) o'zgartirib, botni qayta ishga tushiring.
- Adminlar uchun obuna tekshirilmaydi.

## Fayllar tuzilishi
```
bot.py               # ishga tushirish nuqtasi
app/config.py        # .env sozlamalari
app/db.py            # SQLite bazasi
app/user.py          # foydalanuvchi bo'limi (ovoz berish, natijalar)
app/admin.py         # admin buyruqlari
app/excel.py         # Excel eksport/import
app/subscription.py  # majburiy obuna tekshiruvi
app/keyboards.py     # tugmalar
app/texts.py         # xabar matnlari
```
