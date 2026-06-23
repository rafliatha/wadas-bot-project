# 🚀 Panduan Setup Bot Telegram Desa Wadas

## 🔧 Langkah-langkah Memperbaiki Error Token

### 1. Dapatkan Token Bot Baru

1. **Buka Telegram** dan cari **@BotFather**
2. **Kirim pesan** `/newbot`
3. **Ikuti instruksi**:
   - Masukkan nama bot (contoh: "Bot Desa Wadas")
   - Masukkan username bot (contoh: "desa_wadas_bot")
4. **Salin token** yang diberikan (format: `123456789:ABCdefGHIjklMNOpqrsTUVwxyz`)

### 2. Update File Config

1. **Buka file** `config.env`
2. **Ganti** `your_bot_token_here` dengan token baru Anda:
   ```
   TELEGRAM_TOKEN=123456789:ABCdefGHIjklMNOpqrsTUVwxyz
   ```

### 3. Jalankan Bot

```bash
python bot.py
```

## ✅ Verifikasi Setup

Setelah menjalankan bot, Anda akan melihat:
- ✅ "🤖 Bot aktif. Menunggu warga mengetik /start..."
- ❌ Jika masih error, pastikan token sudah benar

## 🔍 Troubleshooting

### Error "Invalid token"
- Token sudah tidak valid
- Buat bot baru di @BotFather
- Dapatkan token baru

### Error "Token Telegram tidak ditemukan"
- File `config.env` belum dibuat
- Token belum diisi dengan benar
- Pastikan format: `TELEGRAM_TOKEN=token_anda_disini`

### Bot tidak merespon
- Cek apakah bot sedang berjalan
- Pastikan bot sudah diaktifkan di BotFather
- Coba kirim `/start` ke bot

## 📱 Test Bot

1. **Buka Telegram**
2. **Cari bot** Anda (username yang dibuat)
3. **Kirim** `/start`
4. **Bot harus membalas** dengan pesan selamat datang

## 🔐 Keamanan

- **Jangan share** token bot ke siapapun
- **Jangan commit** file `config.env` ke git
- **Backup** token di tempat yang aman

## 📞 Bantuan

Jika masih mengalami masalah:
1. Cek log error di terminal
2. Pastikan semua langkah sudah diikuti
3. Coba buat bot baru jika token bermasalah 