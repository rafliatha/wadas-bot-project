# Bot Telegram Desa Wadas

Bot Telegram untuk informasi dan komunikasi warga desa Wadas. Bot ini menyediakan informasi tentang jadwal posyandu, kerja bakti, pengajian, dan kegiatan PKK.

## Fitur

- **Informasi Jadwal**: Jadwal posyandu, kerja bakti, dan pengajian
- **Sistem Admin**: Admin dapat menambah/menghapus jadwal dan mengirim broadcast
- **Pesan ke Admin**: Warga dapat mengirim pesan langsung ke admin
- **Broadcast Pesan**: Admin dapat mengirim pesan ke semua warga
- **Pendaftaran Otomatis**: Warga dapat mendaftar dengan command `/start`



## Instalasi

1. **Install Python** (versi 3.8 atau lebih baru)

2. **Install dependensi**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Dapatkan Token Bot Telegram**:
   - Buka Telegram, cari @BotFather
   - Kirim `/newbot`
   - Ikuti instruksi untuk membuat bot
   - Salin token yang diberikan

4. **Setup Environment Variables**:
   - Edit file `config.env` dan ganti `your_bot_token_here` dengan token bot Anda:
     ```
     TELEGRAM_TOKEN=TOKEN_BOT_ANDA_DISINI
     ```

## Cara Menjalankan

```bash
python bot.py
```

## Cara Menggunakan

### Untuk Warga:
- Kirim `/start` ke bot untuk mendaftar sebagai penerima broadcast
- Kirim `/help` untuk melihat bantuan

### Untuk Warga:
- `/menu` - Lihat menu utama
- `/posyandu` - Info posyandu
- `/kerjabakti` - Info kerja bakti  
- `/pengajian` - Info pengajian
- `/pkk` - Info kegiatan PKK
- `/pesan_admin` - Kirim pesan ke admin

### Untuk Admin:
- `/addjadwal <jenis> | <tanggal> | <jam> | <lokasi>` - Tambah jadwal
- `/hapusjadwal <jenis>` - Hapus jadwal
- `/broadcast <pesan>` - Kirim pesan ke semua warga
- `/tambahadmin <id>` - Tambah admin baru
- `/hapusadmin <id>` - Hapus admin

## Cara Mendapatkan User ID Admin

1. Buka Telegram, cari @userinfobot
2. Kirim pesan apapun ke bot tersebut
3. Bot akan membalas dengan informasi user, termasuk user ID
4. Salin user ID dan masukkan ke `ADMIN_IDS` di file `.env`

## File yang Dibuat

- `chat_ids.json`: Menyimpan daftar chat ID warga yang terdaftar
- `admins.json`: Menyimpan daftar admin
- `jadwal.json`: Menyimpan jadwal kegiatan
- `bot.py`: File utama bot
- `requirements.txt`: Daftar dependensi
- `config.env`: File environment variables (edit sesuai kebutuhan)

## Keamanan

- File `config.env` berisi token bot yang sensitif
- Token bot disimpan di environment variables, bukan di kode
- Sistem admin dengan validasi user ID

## Troubleshooting

**Error "Token Telegram tidak ditemukan atau belum dikonfigurasi!"**:
- Pastikan file `config.env` sudah dibuat
- Pastikan `TELEGRAM_TOKEN` sudah diisi dengan token yang benar
- Ganti `your_bot_token_here` dengan token bot Anda yang valid

**Error "Invalid token"**:
- Token bot sudah tidak valid atau sudah di-reset
- Buat bot baru di @BotFather dan dapatkan token baru
- Update file `config.env` dengan token baru

**Bot tidak merespon**:
- Cek apakah bot sedang berjalan
- Cek log untuk error
- Pastikan token bot valid
- Pastikan bot sudah diaktifkan di BotFather 