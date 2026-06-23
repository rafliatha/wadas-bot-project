# 👨‍💼 Panduan Admin Desa Wadas

## 🎯 **Fitur Admin yang Tersedia**

### **1️⃣ Menu Admin**
Ketik `/admin` untuk mengakses menu admin dengan fitur:
- 📅 Tambah jadwal baru
- 👁️ Lihat semua jadwal
- ✏️ Edit jadwal
- 🗑️ Hapus jadwal
- 📢 Kirim pengumuman
- 👥 Kelola admin
- 📊 Lihat statistik

### **2️⃣ Sistem Step-by-Step**
Bot akan memandu admin secara bertahap:
1. **Pilih jenis jadwal** (dengan tombol)
2. **Masukkan tanggal** (format: DD-MM-YYYY)
3. **Masukkan jam** (format: HH.MM)
4. **Pilih lokasi** (dengan tombol dusun)
5. **Konfirmasi data**
6. **Pilih broadcast** (ya/tidak)

## 📋 **Jenis Jadwal yang Tersedia**
- 🏥 **POSYANDU** - Kegiatan posyandu
- 🏗️ **KERJABAKTI** - Kerja bakti desa
- 🕌 **PENGAJIAN** - Pengajian rutin
- 👥 **ARISAN_PKK** - Arisan PKK

## 🏘️ **Dusun di Desa Wadas**
- **WADAS** - Dusun Wadas
- **JAMBANGAN** - Dusun Jambangan
- **GONDANG** - Dusun Gondang
- **WATUPUTIH** - Dusun Watu Putih
- **JETIS** - Dusun Jetis
- **WONOSUKO** - Dusun Wonosuko

## 🚀 **Cara Menggunakan**

### **A. Tambah Jadwal Baru**
1. Ketik `/admin`
2. Pilih "1️⃣ Tambah jadwal baru"
3. Ikuti panduan step-by-step:
   - Pilih jenis jadwal dari tombol
   - Masukkan tanggal (contoh: 25-07-2024)
   - Masukkan jam (contoh: 08.00)
   - Pilih dusun dari tombol
   - Konfirmasi dengan ketik "ya"
   - Pilih broadcast dengan ketik "ya" atau "tidak"

### **B. Lihat Semua Jadwal**
1. Ketik `/admin`
2. Pilih "2️⃣ Lihat semua jadwal"
3. Bot akan menampilkan semua jadwal aktif

### **C. Kirim Pengumuman**
1. Ketik `/admin`
2. Pilih "5️⃣ Kirim pengumuman"
3. Ketik pesan yang ingin disampaikan
4. Bot akan broadcast ke semua warga

### **D. Kelola Admin**
1. Ketik `/admin`
2. Pilih "6️⃣ Tambah admin baru" atau "7️⃣ Hapus admin"
3. Masukkan ID Telegram admin

## ⚙️ **Fitur Otomatis**

### **Auto Cleanup**
- Jadwal yang sudah lewat akan otomatis dihapus
- Tidak perlu manual cleanup

### **Manual Approval Broadcast**
- Setelah tambah jadwal, admin bisa pilih:
  - "ya" = broadcast ke semua warga
  - "tidak" = simpan tanpa broadcast

### **Validasi Input**
- Tanggal tidak boleh di masa lalu
- Format tanggal: DD-MM-YYYY
- Format jam: HH.MM
- Validasi otomatis untuk semua input

## 📱 **Contoh Penggunaan**

### **Menambah Jadwal Posyandu**
```
Admin: /admin
Bot: 👨‍💼 MENU ADMIN DESA WADAS
     1️⃣ /tambah_jadwal - Tambah jadwal baru
     ...

Admin: /tambah_jadwal
Bot: 📅 TAMBAH JADWAL BARU
     Pilih jenis jadwal:
     [POSYANDU] [KERJABAKTI]
     [PENGAJIAN] [ARISAN_PKK]

Admin: [klik POSYANDU]
Bot: 📅 TAMBAH JADWAL POSYANDU
     Masukkan tanggal (format: DD-MM-YYYY)
     Contoh: 25-07-2024
     Ketik tanggal sekarang:

Admin: 25-07-2024
Bot: 🕐 MASUKKAN JAM
     Masukkan jam (format: HH.MM)
     Contoh: 08.00 atau 14.30
     Ketik jam sekarang:

Admin: 08.00
Bot: 📍 PILIH LOKASI
     Pilih dusun lokasi kegiatan:
     [WADAS] [JAMBANGAN]
     [GONDANG] [WATUPUTIH]
     [JETIS] [WONOSUKO]

Admin: [klik WADAS]
Bot: ✅ KONFIRMASI JADWAL
     📋 Jenis: POSYANDU
     📅 Tanggal: 25-07-2024
     🕐 Jam: 08.00
     📍 Lokasi: WADAS
     Apakah data sudah benar?
     Ketik 'ya' untuk simpan atau 'batal' untuk membatalkan.

Admin: ya
Bot: ✅ JADWAL BERHASIL DITAMBAHKAN!
     📋 POSYANDU
     📅 25-07-2024
     🕐 08.00
     📍 WADAS
     Apakah ingin broadcast ke semua warga?
     Ketik 'ya' untuk broadcast atau 'tidak' untuk skip.

Admin: ya
Bot: ✅ BROADCAST BERHASIL!
     📤 Terkirim ke 150 warga
     ❌ Gagal: 2 warga
```

## 🔧 **Troubleshooting**

### **Bot tidak merespon**
- Pastikan bot sedang berjalan
- Cek koneksi internet
- Restart bot jika perlu

### **Input tidak diterima**
- Pastikan format input benar
- Ikuti contoh yang diberikan
- Ketik ulang jika salah format

### **Menu tidak muncul**
- Ketik `/admin` untuk menu admin
- Ketik `/menu` untuk menu utama
- Pastikan Anda adalah admin

## 📞 **Bantuan**

Jika mengalami masalah:
1. Cek panduan ini
2. Hubungi developer bot
3. Coba restart bot
4. Pastikan semua input sesuai format

---

**🎉 Selamat menggunakan Bot Admin Desa Wadas!** 