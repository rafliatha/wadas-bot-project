import logging
import json
import os
from dotenv import load_dotenv
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, ContextTypes, MessageHandler, filters, CallbackQueryHandler
from datetime import datetime

# === Konfigurasi & Utilitas ===
import os
current_dir = os.path.dirname(os.path.abspath(__file__))
config_path = os.path.join(current_dir, "config.env")

# Load .env file (prioritas utama)
load_dotenv()
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")

# Jika tidak ada di environment, fallback ke config.env
if not TELEGRAM_TOKEN:
    if os.path.exists(config_path):
        with open(config_path, 'r') as f:
            content = f.read()
            for line in content.split('\n'):
                if line.startswith('TELEGRAM_TOKEN='):
                    TELEGRAM_TOKEN = line.split('=', 1)[1].strip()
                    break
            else:
                TELEGRAM_TOKEN = None
    else:
        TELEGRAM_TOKEN = None

# File untuk menyimpan daftar admin
ADMINS_FILE = "admins.json"

# File untuk menyimpan chat_id user
CHAT_IDS_FILE = "chat_ids.json"
JADWAL_FILE = "jadwal.json"

# State management untuk user
USER_STATES = {}

# Daftar dusun di Desa Wadas
DUSUN_LIST = ["WADAS", "JAMBANGAN", "GONDANG", "WATUPUTIH", "JETIS", "WONOSUKO"]

# Jenis jadwal yang tersedia
JADWAL_TYPES = ["posyandu", "kerjabakti", "pengajian", "arisan_pkk"]

# === Fungsi Utilitas ===
def load_admins():
    if os.path.exists(ADMINS_FILE):
        with open(ADMINS_FILE, 'r') as f:
            return set(json.load(f))
    # Jika belum ada, inisialisasi dengan admin lama
    return {1876070387}

def save_admins(admins):
    with open(ADMINS_FILE, 'w') as f:
        json.dump(list(admins), f)

def is_admin(user_id):
    return user_id in load_admins()

def load_chat_ids():
    if os.path.exists(CHAT_IDS_FILE):
        with open(CHAT_IDS_FILE, 'r') as f:
            return set(json.load(f))
    return set()

def save_chat_ids(chat_ids):
    with open(CHAT_IDS_FILE, 'w') as f:
        json.dump(list(chat_ids), f)

def load_jadwal():
    if os.path.exists(JADWAL_FILE):
        with open(JADWAL_FILE, 'r', encoding='utf-8') as f:
            jadwal = json.load(f)
    else:
        jadwal = {}
    
    # Auto cleanup jadwal yang sudah lewat
    now = datetime.now()
    to_delete = []
    for jenis, jadwal_list in jadwal.items():
        if isinstance(jadwal_list, list):
            # Format baru: list of jadwal
            updated_jadwal = []
            for j in jadwal_list:
                try:
                    tanggal_str = j.get('tanggal', '')
                    if tanggal_str:
                        tanggal = datetime.strptime(tanggal_str, "%d-%m-%Y")
                        if tanggal >= now:
                            updated_jadwal.append(j)
                except Exception:
                    updated_jadwal.append(j)
            jadwal[jenis] = updated_jadwal
        else:
            # Format lama: string, hapus jika sudah lewat
            if isinstance(jadwal_list, str) and jadwal_list:
                lines = jadwal_list.split('\n')
                if len(lines) > 1:
                    tanggal_str = lines[1].strip()
                    try:
                        tanggal = datetime.strptime(tanggal_str, "%d-%m-%Y")
                        if tanggal < now:
                            to_delete.append(jenis)
                    except Exception:
                        pass
    
    for jenis in to_delete:
        del jadwal[jenis]
    
    if to_delete:
        save_jadwal(jadwal)
    return jadwal

def save_jadwal(jadwal):
    with open(JADWAL_FILE, 'w', encoding='utf-8') as f:
        json.dump(jadwal, f, ensure_ascii=False, indent=2)

# === MENU TEXT ===
MENU_TEXT = (
    "MENU INFORMASI DESA WADAS\n\n"
    "1. /posyandu - Info & agenda Posyandu\n"
    "2. /kerjabakti - Info & agenda Kerja Bakti\n"
    "3. /pengajian - Info & agenda Pengajian\n"
    "4. /pkk - Info kegiatan PKK\n"
    "5. /pesan_admin - Kirim pesan ke admin\n"
    "6. /broadcast_darurat - Kirim broadcast darurat (untuk warga)\n"
    "? /help - Bantuan"
)

# === ADMIN MENU TEXT ===
ADMIN_MENU_TEXT = (
    "MENU ADMIN DESA WADAS\n\n"
    "1. /tambah_jadwal - Tambah jadwal baru\n"
    "2. /lihat_jadwal - Lihat semua jadwal\n"
    "3. /edit_jadwal - Edit jadwal\n"
    "4. /hapus_jadwal - Hapus jadwal\n"
    "5. /broadcast - Kirim pengumuman\n"
    "6. /tambah_admin - Tambah admin baru\n"
    "7. /hapus_admin - Hapus admin\n"
    "8. /daftar_admin - Lihat daftar admin\n"
    "/menu - Kembali ke menu utama"
)

# === SUBMENU TEXTS ===
POSYANDU_MENU = (
    "MENU POSYANDU\n\n"
    "1. /jadwal_posyandu - Lihat jadwal Posyandu\n"
    "/menu - Kembali ke menu utama"
)

KERJABAKTI_MENU = (
    "MENU KERJA BAKTI\n\n"
    "1. /jadwal_kerjabakti - Lihat jadwal Kerja Bakti\n"
    "/menu - Kembali ke menu utama"
)

PENGAJIAN_MENU = (
    "MENU PENGAJIAN\n\n"
    "1. /jadwal_pengajian - Lihat jadwal Pengajian\n"
    "/menu - Kembali ke menu utama"
)

PKK_MENU = (
    "MENU PKK\n\n"
    "1. /kegiatan_pkk - Info kegiatan PKK\n"
    "/menu - Kembali ke menu utama"
)

# === FUNGSI UTILITAS TAMBAHAN ===

def get_user_state(user_id):
    """Mendapatkan state user"""
    return USER_STATES.get(user_id, {})

def set_user_state(user_id, state):
    """Set state user"""
    USER_STATES[user_id] = state

def clear_user_state(user_id):
    """Hapus state user"""
    if user_id in USER_STATES:
        del USER_STATES[user_id]

def format_jadwal_display(jadwal_data):
    """Format jadwal untuk display"""
    if not jadwal_data:
        return "Tidak ada jadwal yang tersedia saat ini.\n\nSilakan hubungi admin untuk informasi lebih lanjut."
    
    if isinstance(jadwal_data, list):
        # Format baru
        if len(jadwal_data) == 0:
            return "Tidak ada jadwal yang tersedia saat ini.\n\nSilakan hubungi admin untuk informasi lebih lanjut."
        
        result = "DAFTAR JADWAL:\n"
        result += "═" * 10 + "\n\n"
        
        for i, jadwal in enumerate(jadwal_data, 1):
            result += f"JADWAL #{i}\n"
            result += f"   Jenis: {jadwal.get('jenis', '').upper()}\n"
            result += f"   Tanggal: {jadwal.get('tanggal', '')}\n"
            result += f"   Jam: {jadwal.get('jam', '')}\n"
            result += f"   Lokasi: {jadwal.get('lokasi', '')}\n"
            if jadwal.get('tempat'):
                result += f"   Tempat: {jadwal.get('tempat', '')}\n"
            result += "\n"
        return result
    else:
        # Format lama
        if not jadwal_data or jadwal_data.strip() == "":
            return "Tidak ada jadwal yang tersedia saat ini.\n\nSilakan hubungi admin untuk informasi lebih lanjut."
        return jadwal_data

def create_dusun_keyboard():
    """Buat keyboard untuk pilihan dusun"""
    keyboard = []
    for i in range(0, len(DUSUN_LIST), 2):
        row = []
        row.append(InlineKeyboardButton(DUSUN_LIST[i], callback_data=f"dusun_{DUSUN_LIST[i]}"))
        if i + 1 < len(DUSUN_LIST):
            row.append(InlineKeyboardButton(DUSUN_LIST[i+1], callback_data=f"dusun_{DUSUN_LIST[i+1]}"))
        keyboard.append(row)
    return InlineKeyboardMarkup(keyboard)

def create_jadwal_type_keyboard():
    """Buat keyboard untuk pilihan jenis jadwal"""
    keyboard = []
    for i in range(0, len(JADWAL_TYPES), 2):
        row = []
        row.append(InlineKeyboardButton(JADWAL_TYPES[i].upper(), callback_data=f"type_{JADWAL_TYPES[i]}"))
        if i + 1 < len(JADWAL_TYPES):
            row.append(InlineKeyboardButton(JADWAL_TYPES[i+1].upper(), callback_data=f"type_{JADWAL_TYPES[i+1]}"))
        keyboard.append(row)
    return InlineKeyboardMarkup(keyboard)

# === HANDLER ===

# /start
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    chat_ids = load_chat_ids()
    chat_ids.add(chat_id)
    save_chat_ids(chat_ids)
    
    user_id = update.effective_user.id
    is_user_admin = is_admin(user_id)
    
    welcome_text = (
        "🤖 SELAMAT DATANG DI BOT INFORMASI DESA WADAS!\n\n"
        "Bot ini menyediakan informasi lengkap tentang kegiatan desa:\n\n"
        "🏥 POSYANDU - Jadwal dan info Posyandu\n"
        "🏗️ KERJA BAKTI - Jadwal kerja bakti desa\n"
        "🕌 PENGAJIAN - Jadwal pengajian rutin\n"
        "👥 PKK - Info kegiatan PKK\n\n"
        "✨ FITUR UTAMA:\n"
        "• Lihat jadwal kegiatan desa\n"
        "• Info terbaru dari admin\n"
        "• Kirim pesan ke admin\n"
        "• Notifikasi pengumuman penting\n\n"
        "📋 CARA PENGGUNAAN:\n"
        "• Ketik /menu untuk melihat menu utama\n"
        "• Pilih menu sesuai kebutuhan\n"
        "• Gunakan /help untuk panduan lengkap\n\n"
    )
    
    if is_user_admin:
        welcome_text += (
            "👨‍💼 SELAMAT DATANG ADMIN!\n"
            "Anda dapat mengakses menu admin dengan mengetik /admin\n\n"
        )
    
    welcome_text += (
        "💡 TIP:\n"
        "Gunakan /help untuk melihat panduan lengkap penggunaan bot\n\n"
        "📞 KONTAK:\n"
        "Untuk pertanyaan atau bantuan, hubungi admin via /pesan_admin\n\n"
        "ℹ️ INFO:\n"
        "Bot ini dikelola oleh admin Desa Wadas untuk memberikan informasi terbaru kepada seluruh warga."
    )
    
    await update.message.reply_text(welcome_text)

# /menu
async def menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    text = MENU_TEXT
    if is_admin(user_id):
        text += "\n\n👨‍💼 Anda adalah admin. Ketik /admin untuk membuka menu admin."
    await update.message.reply_text(text)

# /admin
async def admin_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if not is_admin(user_id):
        await update.message.reply_text("❌ Maaf, hanya admin yang dapat mengakses menu ini.")
        return
    await update.message.reply_text(ADMIN_MENU_TEXT)

# Category Menus
async def posyandu_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(POSYANDU_MENU)

async def kerjabakti_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(KERJABAKTI_MENU)

async def pengajian_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(PENGAJIAN_MENU)

async def pkk_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(PKK_MENU)

# /help
async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    is_user_admin = is_admin(user_id)
    
    help_text = (
        "🤖 PANDUAN PENGGUNAAN BOT DESA WADAS\n\n"
        "📋 MENU UTAMA:\n"
        "• /start - Memulai bot\n"
        "• /menu - Menu utama\n"
        "• /help - Bantuan ini\n\n"
        "🏥 MENU POSYANDU:\n"
        "• /posyandu - Menu Posyandu\n"
        "• /jadwal_posyandu - Lihat jadwal Posyandu\n"
        "\n"
        "🏗️ MENU KERJA BAKTI:\n"
        "• /kerjabakti - Menu Kerja Bakti\n"
        "• /jadwal_kerjabakti - Lihat jadwal Kerja Bakti\n\n"
        "🕌 MENU PENGAJIAN:\n"
        "• /pengajian - Menu Pengajian\n"
        "• /jadwal_pengajian - Lihat jadwal Pengajian\n\n"
        "👥 MENU PKK:\n"
        "• /pkk - Menu PKK\n"
        "• /kegiatan_pkk - Info kegiatan PKK\n\n"
        "💬 FITUR LAIN:\n"
        "• /pesan_admin - Kirim pesan ke admin\n"
        "• /broadcast_darurat - Kirim broadcast darurat ke semua warga\n\n"
    )
    
    if is_user_admin:
        help_text += (
            "👨‍💼 MENU ADMIN:\n"
            "• /admin - Menu admin\n"
            "• /tambah_jadwal - Tambah jadwal baru\n"
            "• /edit_jadwal - Edit jadwal yang ada\n"
            "• /lihat_jadwal - Lihat semua jadwal\n"
            "• /hapus_jadwal - Hapus jadwal\n"
            "• /broadcast - Kirim pengumuman ke semua warga\n"
            "• /tambah_admin - Tambah admin baru\n"
            "• /hapus_admin - Hapus admin\n"
            "• /daftar_admin - Lihat daftar admin\n\n"
        )
    
    help_text += (
        "📝 CARA PENGGUNAAN:\n\n"
        "1️⃣ Untuk Warga:\n"
        "• Ketik /start untuk memulai\n"
        "• Ketik /menu untuk melihat menu utama\n"
        "• Pilih menu yang diinginkan (posyandu, kerja bakti, dll)\n"
        "• Lihat jadwal kegiatan yang tersedia\n"
        "• Gunakan /pesan_admin jika ada pertanyaan\n"
        "• Gunakan /broadcast_darurat untuk mengirim pesan darurat ke semua warga (misal: kebakaran, bencana, dll)\n\n"
    )
    
    if is_user_admin:
        help_text += (
            "2️⃣ Untuk Admin:\n"
            "• Ketik /admin untuk membuka menu admin\n"
            "• Tambah jadwal: /tambah_jadwal → ikuti langkah-langkah\n"
            "• Edit jadwal: /edit_jadwal → pilih jenis → pilih nomor → input data baru\n"
            "• Hapus jadwal: /hapus_jadwal <jenis>\n"
            "• Broadcast: /broadcast <pesan>\n"
            "• Kelola admin: /tambah_admin <id> atau /hapus_admin <id>\n\n"
        )
    
    help_text += (
        "❓ PERTANYAAN UMUM:\n\n"
        "Q: Bagaimana cara melihat jadwal?\n"
        "A: Ketik /jadwal_posyandu, /jadwal_kerjabakti, /jadwal_pengajian, atau /jadwal_arisan_pkk\n\n"
        "Q: Bagaimana cara menghubungi admin?\n"
        "A: Ketik /pesan_admin lalu ketik pesan Anda\n\n"
        "Q: Jadwal tidak muncul?\n"
        "A: Mungkin belum ada jadwal yang diinput admin. Hubungi admin via /pesan_admin\n\n"
        "Q: Saya admin tapi tidak bisa akses menu admin?\n"
        "A: Hubungi admin utama untuk ditambahkan ke daftar admin\n\n"
        "📞 KONTAK:\n"
        "Untuk bantuan lebih lanjut, hubungi admin via /pesan_admin\n\n"
        "🔗 INFO:\n"
        "Bot ini dikelola oleh admin Desa Wadas untuk memberikan informasi kegiatan desa kepada warga."
    )
    
    await update.message.reply_text(help_text)

# Lihat Jadwal
async def lihat_jadwal(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if not is_admin(user_id):
        await update.message.reply_text("❌ Maaf, hanya admin yang dapat mengakses menu ini.")
        return
    
    jadwal = load_jadwal()
    if not jadwal:
        await update.message.reply_text(
            "DAFTAR JADWAL\n\n"
            "Tidak ada jadwal yang tersimpan saat ini.\n\n"
            "Gunakan /tambah_jadwal untuk menambahkan jadwal baru."
        )
        return
    
    result = "DAFTAR SEMUA JADWAL\n"
    result += "═" * 10 + "\n\n"
    has_jadwal = False
    
    for jenis, jadwal_list in jadwal.items():
        if isinstance(jadwal_list, list) and jadwal_list:
            has_jadwal = True
            result += f"{jenis.upper()}\n"
            result += "─" * 6 + "\n"
            for i, j in enumerate(jadwal_list, 1):
                result += f"  {i}. {j.get('tanggal', '')} | {j.get('jam', '')} | {j.get('lokasi', '')}\n"
                if j.get('tempat'):
                    result += f"     Tempat: {j.get('tempat', '')}\n"
            result += "\n"
        elif isinstance(jadwal_list, str) and jadwal_list and jadwal_list.strip():
            has_jadwal = True
            result += f"{jenis.upper()}\n"
            result += "─" * 6 + "\n"
            result += f"{jadwal_list}\n\n"
    
    if not has_jadwal:
        result = "DAFTAR JADWAL\n\nTidak ada jadwal yang tersimpan saat ini.\n\nGunakan /tambah_jadwal untuk menambahkan jadwal baru."
    
    await update.message.reply_text(result)

# Jadwal untuk warga
async def jadwal_posyandu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    jadwal = load_jadwal()
    jadwal_data = jadwal.get("posyandu", [])
    await update.message.reply_text(
        f"JADWAL POSYANDU\n\n{format_jadwal_display(jadwal_data)}"
    )

async def jadwal_kerjabakti(update: Update, context: ContextTypes.DEFAULT_TYPE):
    jadwal = load_jadwal()
    jadwal_data = jadwal.get("kerjabakti", [])
    await update.message.reply_text(
        f"JADWAL KERJA BAKTI\n\n{format_jadwal_display(jadwal_data)}"
    )

async def jadwal_pengajian(update: Update, context: ContextTypes.DEFAULT_TYPE):
    jadwal = load_jadwal()
    jadwal_data = jadwal.get("pengajian", [])
    await update.message.reply_text(
        f"JADWAL PENGAJIAN\n\n{format_jadwal_display(jadwal_data)}"
    )

async def jadwal_arisan_pkk(update: Update, context: ContextTypes.DEFAULT_TYPE):
    jadwal = load_jadwal()
    jadwal_data = jadwal.get("arisan_pkk", [])
    await update.message.reply_text(
        f"JADWAL ARISAN PKK\n\n{format_jadwal_display(jadwal_data)}"
    )

# Info Kegiatan
async def kegiatan_pkk(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Kegiatan PKK diadakan setiap tanggal 7, di balai desa, jam 2 siang.\n"
        "Pertemuan rutin ibu kader sebulan sekali."
    )

# Tambah Jadwal Step-by-Step (Admin)
async def tambah_jadwal(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if not is_admin(user_id):
        await update.message.reply_text("❌ Maaf, hanya admin yang dapat menambah jadwal.")
        return
    
    # Mulai proses step-by-step
    set_user_state(user_id, {
        'action': 'tambah_jadwal',
        'step': 'pilih_jenis',
        'data': {}
    })
    
    await update.message.reply_text(
        "📅 TAMBAH JADWAL BARU\n\n"
        "Pilih jenis jadwal:",
        reply_markup=create_jadwal_type_keyboard(),
        parse_mode='Markdown'
    )

# Callback handler untuk keyboard
async def button_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    user_id = query.from_user.id
    if not is_admin(user_id):
        await query.edit_message_text("❌ Maaf, hanya admin yang dapat mengakses fitur ini.")
        return
    
    state = get_user_state(user_id)
    if not state:
        await query.edit_message_text("❌ Sesi telah berakhir. Silakan mulai lagi dengan /tambah_jadwal")
        return
    
    data = query.data
    
    if state['action'] == 'tambah_jadwal':
        if state['step'] == 'pilih_jenis' and data.startswith('type_'):
            jenis = data.replace('type_', '')
            state['data']['jenis'] = jenis
            state['step'] = 'input_tanggal'
            set_user_state(user_id, state)
            
            await query.edit_message_text(
                f"📅 TAMBAH JADWAL {jenis.upper()}\n\n"
                f"Masukkan tanggal (format: DD-MM-YYYY)\n"
                f"Contoh: 25-07-2024\n\n"
                f"Ketik tanggal sekarang:"
            )
        
        elif state['step'] == 'pilih_dusun' and data.startswith('dusun_'):
            dusun = data.replace('dusun_', '')
            state['data']['lokasi'] = dusun
            state['step'] = 'input_tempat'
            set_user_state(user_id, state)
            
            await context.bot.send_message(
                chat_id=query.from_user.id,
                text=(
                    f"🏠 MASUKKAN TEMPAT SPESIFIK\n\n"
                    f"Masukkan tempat spesifik kegiatan\n"
                    f"Contoh: Rumah Ibu Siti, SDN 02 Wadas, Balai Desa, dll\n\n"
                    f"Ketik tempat sekarang:"
                )
            )

# Handler untuk input step-by-step
async def handle_jadwal_input(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    state = get_user_state(user_id)
    
    if not state or state['action'] != 'tambah_jadwal':
        return
    
    text = update.message.text.strip()
    
    if state['step'] == 'input_tanggal':
        # Validasi tanggal
        try:
            tanggal = datetime.strptime(text, "%d-%m-%Y")
            if tanggal < datetime.now():
                await update.message.reply_text("❌ Tanggal tidak boleh di masa lalu. Masukkan tanggal yang valid:")
                return
        except ValueError:
            await update.message.reply_text("❌ Format tanggal salah! Gunakan DD-MM-YYYY\nContoh: 25-07-2024")
            return
        
        state['data']['tanggal'] = text
        state['step'] = 'input_jam'
        set_user_state(user_id, state)
        
        await update.message.reply_text(
            f"🕐 MASUKKAN JAM\n\n"
            f"Masukkan jam (format: HH.MM)\n"
            f"Contoh: 08.00 atau 14.30\n\n"
            f"Ketik jam sekarang:"
        )
    
    elif state['step'] == 'input_jam':
        # Validasi jam
        try:
            jam_parts = text.split('.')
            if len(jam_parts) != 2:
                raise ValueError()
            jam = int(jam_parts[0])
            menit = int(jam_parts[1])
            if jam < 0 or jam > 23 or menit < 0 or menit > 59:
                raise ValueError()
        except ValueError:
            await update.message.reply_text("❌ Format jam salah! Gunakan HH.MM\nContoh: 08.00 atau 14.30")
            return
        
        state['data']['jam'] = text
        state['step'] = 'pilih_dusun'
        set_user_state(user_id, state)
        
        await update.message.reply_text(
            f"📍 PILIH LOKASI\n\n"
            f"Pilih dusun lokasi kegiatan:",
            reply_markup=create_dusun_keyboard()
        )
    
    elif state['step'] == 'input_tempat':
        # Validasi tempat
        if len(text.strip()) < 3:
            await update.message.reply_text("❌ Tempat terlalu pendek! Masukkan tempat yang lebih spesifik.")
            return
        
        state['data']['tempat'] = text.strip()
        state['step'] = 'konfirmasi'
        set_user_state(user_id, state)
        
        # Tampilkan konfirmasi
        jadwal_data = state['data']
        await update.message.reply_text(
            f"✅ KONFIRMASI JADWAL\n\n"
            f"📋 Jenis: {jadwal_data['jenis'].upper()}\n"
            f"📅 Tanggal: {jadwal_data['tanggal']}\n"
            f"🕐 Jam: {jadwal_data['jam']}\n"
            f"📍 Lokasi: {jadwal_data['lokasi']}\n"
            f"🏠 Tempat: {jadwal_data['tempat']}\n\n"
            f"Apakah data sudah benar?\n\n"
            f"Ketik 'ya' untuk simpan atau 'batal' untuk membatalkan."
        )
    
    elif state['step'] == 'konfirmasi':
        if text.lower() == 'ya':
            # Simpan jadwal
            jadwal_data = state['data']
            jadwal = load_jadwal()
            
            # Inisialisasi list jika belum ada
            if jadwal_data['jenis'] not in jadwal:
                jadwal[jadwal_data['jenis']] = []
            
            # Tambah jadwal baru
            jadwal[jadwal_data['jenis']].append({
                'jenis': jadwal_data['jenis'],
                'tanggal': jadwal_data['tanggal'],
                'jam': jadwal_data['jam'],
                'lokasi': jadwal_data['lokasi'],
                'tempat': jadwal_data['tempat'],
                'created_by': user_id,
                'created_at': datetime.now().strftime("%d-%m-%Y %H:%M")
            })
            
            save_jadwal(jadwal)
            clear_user_state(user_id)
            
            await update.message.reply_text(
                f"JADWAL BERHASIL DITAMBAHKAN!\n\n"
                f"Jenis: {jadwal_data['jenis'].upper()}\n"
                f"Tanggal: {jadwal_data['tanggal']}\n"
                f"Jam: {jadwal_data['jam']}\n"
                f"Lokasi: {jadwal_data['lokasi']}\n"
                f"Tempat: {jadwal_data['tempat']}\n\n"
                f"Apakah ingin broadcast ke semua warga?\n"
                f"Ketik 'ya' untuk broadcast atau 'tidak' untuk skip."
            )
            
            # Set state untuk broadcast confirmation
            set_user_state(user_id, {
                'action': 'broadcast_confirmation',
                'jadwal_data': jadwal_data
            })
            
        elif text.lower() == 'batal':
            clear_user_state(user_id)
            await update.message.reply_text("❌ Penambahan jadwal dibatalkan.")
        else:
            await update.message.reply_text("❌ Ketik 'ya' untuk simpan atau 'batal' untuk membatalkan.")
    
    elif state['action'] == 'broadcast_confirmation':
        if text.lower() == 'ya':
            jadwal_data = state['jadwal_data']
            chat_ids = load_chat_ids()
            tanggal_broadcast = datetime.now().strftime("%d-%m-%Y %H:%M")
            broadcast_message = (
                "📢 *PENGUMUMAN JADWAL BARU* 📢\n"
                "===\n\n"
                f"*Jenis:* {jadwal_data['jenis'].upper()}\n"
                f"*Tanggal:* {jadwal_data['tanggal']}\n"
                f"*Jam:* {jadwal_data['jam']}\n"
                f"*Lokasi:* {jadwal_data['lokasi']}\n"
                f"*Tempat:* {jadwal_data['tempat']}\n\n"
                "Dari Admin Desa Wadas\n"
                "==="
            )
            
            sukses = 0
            gagal = 0
            for cid in chat_ids:
                try:
                    await context.bot.send_message(
                        chat_id=cid, 
                        text=broadcast_message,
                        parse_mode='Markdown'
                    )
                    sukses += 1
                except Exception:
                    gagal += 1
            
            clear_user_state(user_id)
            await update.message.reply_text(
                f"BROADCAST BERHASIL TERKIRIM!\n\n"
                f"Terkirim ke {sukses} warga\n"
                f"Gagal: {gagal} warga\n\n"
                f"Jenis: {jadwal_data['jenis'].upper()}\n"
                f"Tanggal: {jadwal_data['tanggal']}\n"
                f"Jam: {jadwal_data['jam']}\n"
                f"Lokasi: {jadwal_data['lokasi']}\n"
                f"Tempat: {jadwal_data['tempat']}"
            )
            
        elif text.lower() == 'tidak':
            clear_user_state(user_id)
            await update.message.reply_text(
                "Jadwal berhasil ditambahkan tanpa broadcast.\n\n"
                "Warga dapat melihat jadwal melalui menu jadwal yang tersedia."
            )
        else:
            await update.message.reply_text("Ketik 'ya' untuk broadcast atau 'tidak' untuk skip.")
    
    elif state['action'] == 'broadcast_hapus_confirmation':
        if text.lower() == 'ya':
            jenis = state['jenis']
            chat_ids = load_chat_ids()
            tanggal_broadcast = datetime.now().strftime("%d-%m-%Y %H:%M")
            broadcast_message = (
                "📢 *PENGUMUMAN PENGHAPUSAN JADWAL* 📢\n"
                "===\n\n"
                f"*Jenis:* {jenis.upper()}\n"
                "Semua jadwal untuk jenis ini telah dihapus.\n\n"
                "Dari Admin Desa Wadas\n"
                "==="
            )
            
            sukses = 0
            gagal = 0
            for cid in chat_ids:
                try:
                    await context.bot.send_message(
                        chat_id=cid, 
                        text=broadcast_message,
                        parse_mode='Markdown'
                    )
                    sukses += 1
                except Exception:
                    gagal += 1
            
            clear_user_state(user_id)
            await update.message.reply_text(
                f"BROADCAST PENGHAPUSAN BERHASIL TERKIRIM!\n\n"
                f"Terkirim ke {sukses} warga\n"
                f"Gagal: {gagal} warga\n\n"
                f"Jenis: {jenis.upper()}\n"
                f"Status: Semua jadwal telah dihapus"
            )
            
        elif text.lower() == 'tidak':
            clear_user_state(user_id)
            await update.message.reply_text(
                "Jadwal berhasil dihapus tanpa broadcast.\n\n"
                "Warga akan mengetahui perubahan saat melihat menu jadwal."
            )
        else:
            await update.message.reply_text("Ketik 'ya' untuk broadcast atau 'tidak' untuk skip.")

# Hapus Jadwal (Admin)
async def hapus_jadwal(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if not is_admin(user_id):
        await update.message.reply_text("❌ Maaf, hanya admin yang dapat menghapus jadwal.")
        return
    if not context.args:
        await update.message.reply_text(
            "🗑️ HAPUS JADWAL\n\nPilih jenis jadwal yang ingin dihapus:",
            reply_markup=create_jadwal_type_keyboard()
        )
        # Set state agar tahu admin sedang hapus jadwal
        set_user_state(user_id, {
            'action': 'hapus_jadwal',
            'step': 'pilih_jenis'
        })
        return
    
    jenis = context.args[0].lower().replace(' ', '')
    if jenis not in JADWAL_TYPES:
        await update.message.reply_text(
            f"Jenis jadwal tidak valid!\n\n"
            f"Jenis yang tersedia:\n"
            f"• posyandu\n"
            f"• kerjabakti\n"
            f"• pengajian\n"
            f"• arisan_pkk"
        )
        return
    
    jadwal = load_jadwal()
    if jenis in jadwal:
        # Hapus semua jadwal untuk jenis tersebut
        del jadwal[jenis]
        save_jadwal(jadwal)
        await update.message.reply_text(
            f"JADWAL BERHASIL DIHAPUS!\n\n"
            f"Jenis: {jenis.upper()}\n"
            f"Semua jadwal untuk jenis ini telah dihapus.\n\n"
            f"Apakah ingin broadcast pengumuman penghapusan jadwal?\n"
            f"Ketik 'ya' untuk broadcast atau 'tidak' untuk skip."
        )
        
        # Set state untuk broadcast confirmation
        set_user_state(user_id, {
            'action': 'broadcast_hapus_confirmation',
            'jenis': jenis
        })
    else:
        await update.message.reply_text(
            f"JADWAL TIDAK DITEMUKAN\n\n"
            f"Tidak ada jadwal {jenis.upper()} yang tersimpan."
        )

# Broadcast (Admin)
async def broadcast(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if not is_admin(user_id):
        await update.message.reply_text("❌ Maaf, hanya admin yang dapat mengirim broadcast.")
        return

    # Step-by-step mode jika tidak ada argumen
    if not context.args:
        set_user_state(user_id, {
            'action': 'broadcast_step',
            'step': 'input_pesan'
        })
        await update.message.reply_text(
            "📢 KIRIM BROADCAST KE WARGA\n\n"
            "Silakan ketik pesan yang ingin Anda broadcast ke semua warga.\n\n"
            "Contoh:\nPengumuman penting untuk seluruh warga Desa Wadas."
        )
        return

    # Tetap dukung mode lama (langsung /broadcast <pesan>)
    pesan = ' '.join(context.args)
    chat_ids = load_chat_ids()
    
    if not chat_ids:
        await update.message.reply_text(
            "❌ TIDAK ADA WARGA TERDAFTAR\n\n"
            "Belum ada warga yang mengirim /start ke bot.",
            parse_mode='Markdown'
        )
        return
    
    tanggal_broadcast = datetime.now().strftime("%d-%m-%Y %H:%M")
    broadcast_message = (
        "📢 *PENGUMUMAN PENTING* 📢\n"
        "===\n\n"
        f"Pesan:\n{pesan}\n\n"
        "Dari Admin Desa Wadas\n"
        "==="
    )
    
    sukses = 0
    gagal = 0
    for cid in chat_ids:
        try:
            await context.bot.send_message(
                chat_id=cid, 
                text=broadcast_message,
                parse_mode='Markdown'
            )
            sukses += 1
        except Exception:
            gagal += 1
    
    await update.message.reply_text(
        f"✅ BROADCAST BERHASIL!\n\n"
        f"📤 Terkirim ke {sukses} warga\n"
        f"❌ Gagal: {gagal} warga\n\n"
        f"📝 Pesan: {pesan[:50]}{'...' if len(pesan) > 50 else ''}"
    )

# Pesan ke Admin
async def pesan_admin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    set_user_state(user_id, {
        'action': 'pesan_admin',
        'step': 'input_pesan'
    })
    await update.message.reply_text("💬 Silakan ketik pesan yang ingin Anda kirim ke admin.")

async def handle_pesan_admin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    state = get_user_state(user_id)
    
    if state and state['action'] == 'pesan_admin':
        pesan = update.message.text
        admin_id = 1876070387
        nama = update.effective_user.full_name
        
        await context.bot.send_message(
            chat_id=admin_id, 
            text=f"💬 PESAN DARI WARGA\n\n👤 Dari: {nama}\n🆔 ID: {user_id}\n📝 Pesan: {pesan}"
        )
        
        await update.message.reply_text(
            "✅ Pesan Anda sudah dikirim ke admin. Terima kasih!"
        )
        
        clear_user_state(user_id)

# Tambah Admin
async def tambah_admin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if not is_admin(user_id):
        await update.message.reply_text("❌ Maaf, hanya admin yang dapat menambah admin.")
        return
    if not context.args:
        set_user_state(user_id, {
            'action': 'tambah_admin',
            'step': 'input_id'
        })
        await update.message.reply_text(
            "Silakan masukkan ID Telegram admin baru yang ingin ditambahkan.\n\n💡 Cara dapat ID Telegram:\n1. Chat dengan @userinfobot\n2. Bot akan membalas dengan ID Anda"
        )
        return
    try:
        new_admin = int(context.args[0])
    except ValueError:
        await update.message.reply_text("❌ ID harus berupa angka.\n\nContoh: /tambahadmin 123456789")
        return
    admins = load_admins()
    if new_admin in admins:
        await update.message.reply_text(
            f"❌ ADMIN SUDAH ADA\n\nID {new_admin} sudah terdaftar sebagai admin."
        )
        return
    admins.add(new_admin)
    save_admins(admins)
    await update.message.reply_text(
        f"✅ ADMIN BERHASIL DITAMBAHKAN!\n\n👤 ID: {new_admin}\n🎯 Status: Admin baru"
    )
    # Tampilkan daftar admin terbaru
    daftar = list(load_admins())
    daftar_text = "\n".join([f"{i+1}. {aid}" for i, aid in enumerate(daftar)])
    await update.message.reply_text(f"DAFTAR ADMIN SAAT INI:\n{daftar_text}")

# Hapus Admin
async def hapus_admin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if not is_admin(user_id):
        await update.message.reply_text("❌ Maaf, hanya admin yang dapat menghapus admin.")
        return
    if not context.args:
        admins = list(load_admins())
        if len(admins) == 1:
            await update.message.reply_text(
                "❌ Tidak bisa menghapus admin terakhir! Harus ada minimal 1 admin dalam sistem."
            )
            return
        daftar_text = "\n".join([f"{i+1}. {aid}" for i, aid in enumerate(admins)])
        set_user_state(user_id, {
            'action': 'hapus_admin',
            'step': 'input_nomor',
            'admin_list': admins
        })
        await update.message.reply_text(
            f"DAFTAR ADMIN SAAT INI:\n{daftar_text}\n\nSilakan masukkan nomor admin yang ingin dihapus:"
        )
        return
    try:
        del_admin = int(context.args[0])
    except ValueError:
        await update.message.reply_text("❌ ID harus berupa angka.\n\nContoh: /hapus_admin 123456789")
        return
    admins = load_admins()
    if del_admin not in admins:
        await update.message.reply_text(
            f"❌ ADMIN TIDAK DITEMUKAN\n\nID {del_admin} tidak terdaftar sebagai admin."
        )
        return
    if len(admins) == 1:
        await update.message.reply_text(
            "❌ Tidak bisa menghapus admin terakhir! Harus ada minimal 1 admin dalam sistem."
        )
        return
    admins.remove(del_admin)
    save_admins(admins)
    await update.message.reply_text(
        f"✅ ADMIN BERHASIL DIHAPUS!\n\n👤 ID: {del_admin}\n🗑️ Status: Admin dihapus"
    )
    # Tampilkan daftar admin terbaru
    daftar = list(load_admins())
    daftar_text = "\n".join([f"{i+1}. {aid}" for i, aid in enumerate(daftar)])
    await update.message.reply_text(f"DAFTAR ADMIN SAAT INI:\n{daftar_text}")

# Tambah/Edit Jadwal Step-by-Step (Admin)
async def edit_jadwal(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if not is_admin(user_id):
        await update.message.reply_text("❌ Maaf, hanya admin yang dapat mengedit jadwal.")
        return
    # Mulai proses step-by-step
    set_user_state(user_id, {
        'action': 'edit_jadwal',
        'step': 'pilih_jenis',
        'data': {}
    })
    # Pilih jenis jadwal
    await update.message.reply_text(
        "✏️ EDIT JADWAL\n\nPilih jenis jadwal yang ingin diedit:",
        reply_markup=create_jadwal_type_keyboard()
    )

async def handle_edit_jadwal_input(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    state = get_user_state(user_id)
    if not state or state['action'] != 'edit_jadwal':
        return
    text = update.message.text.strip()
    if state['step'] == 'pilih_nomor':
        try:
            nomor = int(text)
        except ValueError:
            await update.message.reply_text("❌ Masukkan nomor jadwal yang valid!")
            return
        jadwal = load_jadwal()
        jenis = state['data']['jenis']
        jadwal_list = jadwal.get(jenis, [])
        if nomor < 1 or nomor > len(jadwal_list):
            await update.message.reply_text("❌ Nomor jadwal tidak valid!")
            return
        state['data']['nomor'] = nomor - 1
        state['step'] = 'input_tanggal'
        set_user_state(user_id, state)
        await update.message.reply_text(
            f"📅 Masukkan tanggal baru (format: DD-MM-YYYY):\nContoh: 25-07-2024\n\nKetik tanggal sekarang:"
        )
    elif state['step'] == 'input_tanggal':
        try:
            tanggal = datetime.strptime(text, "%d-%m-%Y")
            if tanggal < datetime.now():
                await update.message.reply_text("❌ Tanggal tidak boleh di masa lalu. Masukkan tanggal yang valid:")
                return
        except ValueError:
            await update.message.reply_text("❌ Format tanggal salah! Gunakan DD-MM-YYYY\nContoh: 25-07-2024")
            return
        state['data']['tanggal'] = text
        state['step'] = 'input_jam'
        set_user_state(user_id, state)
        await update.message.reply_text(
            f"🕐 Masukkan jam baru (format: HH.MM):\nContoh: 08.00 atau 14.30\n\nKetik jam sekarang:"
        )
    elif state['step'] == 'input_jam':
        try:
            jam_parts = text.split('.')
            if len(jam_parts) != 2:
                raise ValueError()
            jam = int(jam_parts[0])
            menit = int(jam_parts[1])
            if jam < 0 or jam > 23 or menit < 0 or menit > 59:
                raise ValueError()
        except ValueError:
            await update.message.reply_text("❌ Format jam salah! Gunakan HH.MM\nContoh: 08.00 atau 14.30")
            return
        state['data']['jam'] = text
        state['step'] = 'pilih_dusun'
        set_user_state(user_id, state)
        await update.message.reply_text(
            f"📍 Pilih dusun lokasi baru:",
            reply_markup=create_dusun_keyboard()
        )
    elif state['step'] == 'input_tempat':
        # Validasi tempat
        if len(text.strip()) < 3:
            await update.message.reply_text("❌ Tempat terlalu pendek! Masukkan tempat yang lebih spesifik.")
            return
        
        state['data']['tempat'] = text.strip()
        state['step'] = 'konfirmasi'
        set_user_state(user_id, state)
        
        # Tampilkan konfirmasi
        jadwal_data = state['data']
        await update.message.reply_text(
            f"✅ KONFIRMASI EDIT JADWAL\n\n"
            f"📋 Jenis: {jadwal_data['jenis'].upper()}\n"
            f"📅 Tanggal: {jadwal_data['tanggal']}\n"
            f"🕐 Jam: {jadwal_data['jam']}\n"
            f"📍 Lokasi: {jadwal_data['lokasi']}\n"
            f"🏠 Tempat: {jadwal_data['tempat']}\n\n"
            f"Apakah data sudah benar?\n\n"
            f"Ketik 'ya' untuk simpan atau 'batal' untuk membatalkan."
        )
    elif state['step'] == 'konfirmasi':
        if text.lower() == 'ya':
            jadwal = load_jadwal()
            jenis = state['data']['jenis']
            nomor = state['data']['nomor']
            jadwal_list = jadwal.get(jenis, [])
            if nomor < 0 or nomor >= len(jadwal_list):
                await update.message.reply_text("❌ Nomor jadwal tidak valid!")
                clear_user_state(user_id)
                return
            jadwal_list[nomor]['tanggal'] = state['data']['tanggal']
            jadwal_list[nomor]['jam'] = state['data']['jam']
            jadwal_list[nomor]['lokasi'] = state['data']['lokasi']
            jadwal_list[nomor]['tempat'] = state['data']['tempat'] # Update tempat
            jadwal_list[nomor]['updated_by'] = user_id
            jadwal_list[nomor]['updated_at'] = datetime.now().strftime("%d-%m-%Y %H:%M")
            jadwal[jenis] = jadwal_list
            save_jadwal(jadwal)
            clear_user_state(user_id)
            await update.message.reply_text("✅ Jadwal berhasil diupdate!")
        elif text.lower() == 'batal':
            clear_user_state(user_id)
            await update.message.reply_text("❌ Edit jadwal dibatalkan.")
        else:
            await update.message.reply_text("❌ Ketik 'ya' untuk simpan atau 'batal' untuk membatalkan.")

# Callback handler untuk edit jadwal
async def button_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    state = get_user_state(user_id)
    if not state:
        await query.edit_message_text("❌ Sesi telah berakhir. Silakan mulai lagi dengan /tambah_jadwal atau /edit_jadwal")
        return
    data = query.data
    # Tambah jadwal
    if state['action'] == 'tambah_jadwal':
        if state['step'] == 'pilih_jenis' and data.startswith('type_'):
            jenis = data.replace('type_', '')
            state['data']['jenis'] = jenis
            state['step'] = 'input_tanggal'
            set_user_state(user_id, state)
            await query.edit_message_text(
                f"📅 TAMBAH JADWAL {jenis.upper()}\n\n"
                f"Masukkan tanggal (format: DD-MM-YYYY)\n"
                f"Contoh: 25-07-2024\n\n"
                f"Ketik tanggal sekarang:"
            )
        elif state['step'] == 'pilih_dusun' and data.startswith('dusun_'):
            dusun = data.replace('dusun_', '')
            state['data']['lokasi'] = dusun
            state['step'] = 'input_tempat'
            set_user_state(user_id, state)
            await context.bot.send_message(
                chat_id=query.from_user.id,
                text=(
                    f"🏠 MASUKKAN TEMPAT SPESIFIK\n\n"
                    f"Masukkan tempat spesifik kegiatan\n"
                    f"Contoh: Rumah Ibu Siti, SDN 02 Wadas, Balai Desa, dll\n\n"
                    f"Ketik tempat sekarang:"
                )
            )
    # Edit jadwal
    elif state['action'] == 'edit_jadwal':
        if state['step'] == 'pilih_jenis' and data.startswith('type_'):
            jenis = data.replace('type_', '')
            jadwal = load_jadwal()
            jadwal_list = jadwal.get(jenis, [])
            if not jadwal_list:
                await query.edit_message_text(f"Tidak ada jadwal {jenis.upper()} yang bisa diedit.")
                clear_user_state(user_id)
                return
            state['data']['jenis'] = jenis
            state['step'] = 'pilih_nomor'
            set_user_state(user_id, state)
            # Tampilkan daftar jadwal
            text = f"Daftar jadwal {jenis.upper()}:\n"
            for i, j in enumerate(jadwal_list, 1):
                text += f"{i}. {j.get('tanggal', '')} - {j.get('jam', '')} - {j.get('lokasi', '')}\n"
            text += "\nKetik nomor jadwal yang ingin diedit:"
            await query.edit_message_text(text)
        elif state['step'] == 'pilih_dusun' and data.startswith('dusun_'):
            dusun = data.replace('dusun_', '')
            state['data']['lokasi'] = dusun
            state['step'] = 'input_tempat'
            set_user_state(user_id, state)
            await context.bot.send_message(
                chat_id=query.from_user.id,
                text=(
                    f"🏠 MASUKKAN TEMPAT SPESIFIK\n\n"
                    f"Masukkan tempat spesifik kegiatan\n"
                    f"Contoh: Rumah Ibu Siti, SDN 02 Wadas, Balai Desa, dll\n\n"
                    f"Ketik tempat sekarang:"
                )
            )
        elif state['step'] == 'pilih_nomor':
            # Setelah pilih nomor, tampilkan box pilihan dusun
            nomor = int(data) if data.isdigit() else None
            if nomor is not None:
                state['data']['nomor'] = nomor - 1
                state['step'] = 'pilih_dusun'
                set_user_state(user_id, state)
                await query.edit_message_text(
                    f"📍 PILIH DUSUN LOKASI BARU:\n\nPilih dusun lokasi kegiatan:",
                    reply_markup=create_dusun_keyboard()
                )
    # Hapus jadwal
    elif state['action'] == 'hapus_jadwal':
        if state['step'] == 'pilih_jenis' and data.startswith('type_'):
            jenis = data.replace('type_', '')
            jadwal = load_jadwal()
            jadwal_list = jadwal.get(jenis, [])
            if not jadwal_list:
                clear_user_state(user_id)
                await query.edit_message_text(
                    f"JADWAL TIDAK DITEMUKAN\n\nTidak ada jadwal {jenis.upper()} yang tersimpan."
                )
                return
            state['data'] = {'jenis': jenis}
            state['step'] = 'pilih_nomor'
            set_user_state(user_id, state)
            # Tampilkan daftar jadwal yang bisa dihapus
            text = f"Daftar jadwal {jenis.upper()} yang bisa dihapus:\n"
            for i, j in enumerate(jadwal_list, 1):
                text += f"{i}. {j.get('tanggal', '')} - {j.get('jam', '')} - {j.get('lokasi', '')}\n"
            text += "\nKetik nomor jadwal yang ingin dihapus:"
            await query.edit_message_text(text)
        elif state['step'] == 'pilih_nomor':
            nomor = int(data) if data.isdigit() else None
            jenis = state['data']['jenis']
            jadwal = load_jadwal()
            jadwal_list = jadwal.get(jenis, [])
            if nomor is None or nomor < 1 or nomor > len(jadwal_list):
                await query.edit_message_text("❌ Nomor jadwal tidak valid!")
                return
            state['data']['nomor'] = nomor - 1
            state['step'] = 'konfirmasi'
            set_user_state(user_id, state)
            j = jadwal_list[nomor-1]
            detail = (
                f"🗑️ KONFIRMASI HAPUS JADWAL\n\n"
                f"Jenis: {jenis.upper()}\n"
                f"Tanggal: {j.get('tanggal', '')}\n"
                f"Jam: {j.get('jam', '')}\n"
                f"Lokasi: {j.get('lokasi', '')}\n"
                f"Tempat: {j.get('tempat', '')}\n\n"
                f"Ketik 'ya' untuk hapus atau 'batal' untuk membatalkan."
            )
            await query.edit_message_text(detail)
    # Hapus jadwal
    elif state['action'] == 'hapus_jadwal':
        if state['step'] == 'pilih_jenis' and data.startswith('type_'):
            jenis = data.replace('type_', '')
            jadwal = load_jadwal()
            if jenis in jadwal:
                del jadwal[jenis]
                save_jadwal(jadwal)
                clear_user_state(user_id)
                await query.edit_message_text(
                    f"JADWAL BERHASIL DIHAPUS!\n\nJenis: {jenis.upper()}\nSemua jadwal untuk jenis ini telah dihapus."
                )
            else:
                clear_user_state(user_id)
                await query.edit_message_text(
                    f"JADWAL TIDAK DITEMUKAN\n\nTidak ada jadwal {jenis.upper()} yang tersimpan."
                )
    else:
        await query.edit_message_text("❌ Sesi callback tidak valid atau sudah berakhir.")

# Handler untuk text input (jadwal dan pesan admin)
async def handle_text_input(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    state = get_user_state(user_id)
    
    # Jika user sedang dalam proses tambah jadwal
    if state and state['action'] == 'tambah_jadwal':
        await handle_jadwal_input(update, context)
    # Jika user sedang dalam proses pesan admin
    elif state and state['action'] == 'pesan_admin':
        await handle_pesan_admin(update, context)
    # Jika user sedang dalam proses broadcast confirmation
    elif state and state['action'] == 'broadcast_confirmation':
        await handle_jadwal_input(update, context)
    # Jika user sedang dalam proses edit jadwal
    elif state and state['action'] == 'edit_jadwal':
        await handle_edit_jadwal_input(update, context)
    # Jika user sedang dalam proses broadcast confirmation untuk penghapusan jadwal
    elif state and state['action'] == 'broadcast_hapus_confirmation':
        await handle_jadwal_input(update, context)
    # Jika user sedang dalam proses broadcast step-by-step
    elif state and state['action'] == 'broadcast_step':
        await handle_broadcast_step(update, context)
    # Handler untuk broadcast darurat warga
    elif state and state['action'] == 'broadcast_darurat':
        await handle_broadcast_darurat(update, context)
    # Handler untuk hapus jadwal step-by-step
    elif state and state['action'] == 'hapus_jadwal':
        await handle_hapus_jadwal_input(update, context)
    # Tambahkan di handle_text_input agar step-by-step tambah admin bisa jalan
    elif state and state['action'] == 'tambah_admin':
        await handle_tambah_admin_input(update, context)
    # Tambahkan di handle_text_input agar step-by-step hapus admin bisa jalan
    elif state and state['action'] == 'hapus_admin':
        await handle_hapus_admin_input(update, context)

# Tambahkan fungsi baru untuk handle step-by-step broadcast
async def handle_broadcast_step(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    state = get_user_state(user_id)
    text = update.message.text.strip()

    if state['step'] == 'input_pesan':
        # Simpan pesan, lanjut ke preview
        state['pesan'] = text
        state['step'] = 'preview'
        set_user_state(user_id, state)
        tanggal_broadcast = datetime.now().strftime("%d-%m-%Y %H:%M")
        preview_message = (
            "📢 *PENGUMUMAN PENTING* 📢\n"
            "===\n\n"
            f"Pesan:\n{text}\n\n"
            "==="
        )
        await update.message.reply_text(
            f"Berikut adalah preview pesan broadcast Anda:\n\n"
            f"{preview_message}\n\n"
            "Kirim broadcast ini ke semua warga? (ketik 'ya' untuk kirim, 'tidak' untuk batal)"
            , parse_mode='Markdown'
        )
        return
    elif state['step'] == 'preview':
        if text.lower() == 'ya':
            pesan = state['pesan']
            chat_ids = load_chat_ids()
            tanggal_broadcast = datetime.now().strftime("%d-%m-%Y %H:%M")
            broadcast_message = (
                "📢 *PENGUMUMAN PENTING* 📢\n"
                "===\n\n"
                f"Pesan:\n{pesan}\n\n"
                "==="
            )
            sukses = 0
            gagal = 0
            for cid in chat_ids:
                try:
                    await context.bot.send_message(
                        chat_id=cid, 
                        text=broadcast_message,
                        parse_mode='Markdown'
                    )
                    sukses += 1
                except Exception:
                    gagal += 1
            clear_user_state(user_id)
            await update.message.reply_text(
                f"✅ BROADCAST BERHASIL!\n\n"
                f"📤 Terkirim ke {sukses} warga\n"
                f"❌ Gagal: {gagal} warga\n\n"
                f"📝 Pesan: {pesan[:50]}{'...' if len(pesan) > 50 else ''}"
            )
        elif text.lower() == 'tidak':
            clear_user_state(user_id)
            await update.message.reply_text("❌ Broadcast dibatalkan.")
        else:
            await update.message.reply_text("Ketik 'ya' untuk kirim broadcast, atau 'tidak' untuk batal.")

# Handler untuk broadcast darurat warga
async def handle_broadcast_darurat(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    state = get_user_state(user_id)
    text = update.message.text.strip()

    if state['step'] == 'input_pesan':
        # Simpan pesan, lanjut ke preview
        state['pesan'] = text.upper()
        state['step'] = 'preview'
        set_user_state(user_id, state)
        tanggal_broadcast = datetime.now().strftime("%d-%m-%Y %H:%M")
        preview_message = (
            "🚨 *BROADCAST DARURAT WARGA* 🚨\n"
            "===\n\n"
            f"Pesan: {text}\n\n"
            f"👤 Dari warga ID: {user_id}\n"
            "==="
        )
        await update.message.reply_text(
            f"Berikut adalah preview pesan broadcast darurat Anda:\n\n"
            f"{preview_message}\n\n"
            "Kirim broadcast darurat ini ke semua warga? (ketik 'ya' untuk kirim, 'tidak' untuk batal)"
            , parse_mode='Markdown'
        )
        return
    elif state['step'] == 'preview':
        if text.lower() == 'ya':
            pesan = state['pesan']
            chat_ids = load_chat_ids()
            tanggal_broadcast = datetime.now().strftime("%d-%m-%Y %H:%M")
            broadcast_message = (
                "🚨 *BROADCAST DARURAT WARGA* 🚨\n"
                "===\n\n"
                f"Pesan: {pesan}\n\n"
                f"👤 Dari warga ID: {user_id}\n"
                "==="
            )
            sukses = 0
            gagal = 0
            for cid in chat_ids:
                try:
                    await context.bot.send_message(
                        chat_id=cid,
                        text=broadcast_message,
                        parse_mode='Markdown'
                    )
                    sukses += 1
                except Exception:
                    gagal += 1
            clear_user_state(user_id)
            await update.message.reply_text(
                f"✅ BROADCAST DARURAT TERKIRIM!\n\nTerkirim ke {sukses} warga\nGagal: {gagal} warga"
            )
        elif text.lower() == 'tidak':
            clear_user_state(user_id)
            await update.message.reply_text("❌ Broadcast darurat dibatalkan.")
        else:
            await update.message.reply_text("Ketik 'ya' untuk kirim broadcast darurat, atau 'tidak' untuk batal.")

# Handler untuk hapus jadwal step-by-step
async def handle_hapus_jadwal_input(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    state = get_user_state(user_id)
    text = update.message.text.strip()
    if state['step'] == 'pilih_jenis':
        jenis = text.lower().replace(' ', '')
        if jenis not in JADWAL_TYPES:
            await update.message.reply_text(
                f"Jenis jadwal tidak valid!\n\nJenis yang tersedia:\n• posyandu\n• kerjabakti\n• pengajian\n• arisan_pkk"
            )
            return
        jadwal = load_jadwal()
        jadwal_list = jadwal.get(jenis, [])
        if not jadwal_list:
            clear_user_state(user_id)
            await update.message.reply_text(
                f"JADWAL TIDAK DITEMUKAN\n\nTidak ada jadwal {jenis.upper()} yang tersimpan."
            )
            return
        state['data'] = {'jenis': jenis}
        state['step'] = 'pilih_nomor'
        set_user_state(user_id, state)
        text_jadwal = f"Daftar jadwal {jenis.upper()} yang bisa dihapus:\n"
        for i, j in enumerate(jadwal_list, 1):
            text_jadwal += f"{i}. {j.get('tanggal', '')} - {j.get('jam', '')} - {j.get('lokasi', '')}\n"
        text_jadwal += "\nKetik nomor jadwal yang ingin dihapus:"
        await update.message.reply_text(text_jadwal)
    elif state['step'] == 'pilih_nomor':
        nomor = int(text) if text.isdigit() else None
        jenis = state['data']['jenis']
        jadwal = load_jadwal()
        jadwal_list = jadwal.get(jenis, [])
        if nomor is None or nomor < 1 or nomor > len(jadwal_list):
            await update.message.reply_text("❌ Nomor jadwal tidak valid!")
            return
        state['data']['nomor'] = nomor - 1
        state['step'] = 'konfirmasi'
        set_user_state(user_id, state)
        j = jadwal_list[nomor-1]
        detail = (
            f"🗑️ KONFIRMASI HAPUS JADWAL\n\n"
            f"Jenis: {jenis.upper()}\n"
            f"Tanggal: {j.get('tanggal', '')}\n"
            f"Jam: {j.get('jam', '')}\n"
            f"Lokasi: {j.get('lokasi', '')}\n"
            f"Tempat: {j.get('tempat', '')}\n\n"
            f"Ketik 'ya' untuk hapus atau 'batal' untuk membatalkan."
        )
        await update.message.reply_text(detail)
    elif state['step'] == 'konfirmasi':
        if text.lower() == 'ya':
            jenis = state['data']['jenis']
            nomor = state['data']['nomor']
            jadwal = load_jadwal()
            jadwal_list = jadwal.get(jenis, [])
            if nomor < 0 or nomor >= len(jadwal_list):
                clear_user_state(user_id)
                await update.message.reply_text("❌ Nomor jadwal tidak valid!")
                return
            jadwal_list.pop(nomor)
            jadwal[jenis] = jadwal_list
            save_jadwal(jadwal)
            clear_user_state(user_id)
            await update.message.reply_text("✅ Jadwal berhasil dihapus!")
        elif text.lower() == 'batal':
            clear_user_state(user_id)
            await update.message.reply_text("❌ Hapus jadwal dibatalkan.")
        else:
            await update.message.reply_text("Ketik 'ya' untuk hapus atau 'batal' untuk membatalkan.")

# Handler untuk tambah admin step-by-step
async def handle_tambah_admin_input(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    state = get_user_state(user_id)
    text = update.message.text.strip()
    if state['step'] == 'input_id':
        try:
            new_admin = int(text)
        except ValueError:
            await update.message.reply_text("❌ ID harus berupa angka.\n\nSilakan masukkan ID Telegram admin baru:")
            return
        admins = load_admins()
        if new_admin in admins:
            await update.message.reply_text(
                f"❌ ADMIN SUDAH ADA\n\nID {new_admin} sudah terdaftar sebagai admin."
            )
            clear_user_state(user_id)
            return
        state['new_admin'] = new_admin
        state['step'] = 'konfirmasi'
        set_user_state(user_id, state)
        await update.message.reply_text(
            f"Konfirmasi penambahan admin:\n\nID: {new_admin}\n\nKetik 'ya' untuk menambah, atau 'batal' untuk membatalkan."
        )
    elif state['step'] == 'konfirmasi':
        if text.lower() == 'ya':
            new_admin = state['new_admin']
            admins = load_admins()
            admins.add(new_admin)
            save_admins(admins)
            clear_user_state(user_id)
            await update.message.reply_text(
                f"✅ ADMIN BERHASIL DITAMBAHKAN!\n\n👤 ID: {new_admin}\n🎯 Status: Admin baru"
            )
            # Tampilkan daftar admin terbaru
            daftar = list(load_admins())
            daftar_text = "\n".join([f"{i+1}. {aid}" for i, aid in enumerate(daftar)])
            await update.message.reply_text(f"DAFTAR ADMIN SAAT INI:\n{daftar_text}")
        elif text.lower() == 'batal':
            clear_user_state(user_id)
            await update.message.reply_text("❌ Penambahan admin dibatalkan.")
        else:
            await update.message.reply_text("Ketik 'ya' untuk menambah admin, atau 'batal' untuk membatalkan.")

# Handler untuk broadcast darurat warga (entry point)
async def broadcast_darurat(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    set_user_state(user_id, {
        'action': 'broadcast_darurat',
        'step': 'input_pesan'
    })
    await update.message.reply_text(
        "🚨 BROADCAST DARURAT 🚨\n\n"
        "Silakan ketik pesan darurat yang ingin Anda broadcast ke semua warga.\n\n"
        "Contoh:\nAda kebakaran di Dusun Jetis! Mohon bantuan segera!"
    )

# Tambahkan handler untuk /daftar_admin
async def daftar_admin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if not is_admin(user_id):
        await update.message.reply_text("❌ Maaf, hanya admin yang dapat melihat daftar admin.")
        return
    admins = load_admins()
    # Coba ambil nama jika pernah chat ke bot
    admin_list = []
    for aid in admins:
        try:
            member = await context.bot.get_chat(aid)
            nama = member.full_name
        except Exception:
            nama = "-"
        admin_list.append(f"{aid} ({nama})")
    daftar_text = "\n".join([f"{i+1}. {row}" for i, row in enumerate(admin_list)])
    await update.message.reply_text(f"DAFTAR ADMIN SAAT INI:\n{daftar_text}")

# Tambahkan handler baru untuk step-by-step hapus admin
async def handle_hapus_admin_input(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    state = get_user_state(user_id)
    text = update.message.text.strip()
    if state['step'] == 'input_nomor':
        try:
            nomor = int(text)
        except ValueError:
            await update.message.reply_text("❌ Masukkan nomor admin yang valid dari daftar di atas:")
            return
        admin_list = state['admin_list']
        if nomor < 1 or nomor > len(admin_list):
            await update.message.reply_text("❌ Nomor admin tidak valid!")
            return
        del_admin = admin_list[nomor-1]
        if len(admin_list) == 1:
            await update.message.reply_text(
                "❌ Tidak bisa menghapus admin terakhir! Harus ada minimal 1 admin dalam sistem."
            )
            clear_user_state(user_id)
            return
        state['del_admin'] = del_admin
        state['step'] = 'konfirmasi'
        set_user_state(user_id, state)
        await update.message.reply_text(
            f"Konfirmasi penghapusan admin:\n\nID: {del_admin}\n\nKetik 'ya' untuk hapus, atau 'batal' untuk membatalkan."
        )
    elif state['step'] == 'konfirmasi':
        if text.lower() == 'ya':
            del_admin = state['del_admin']
            admins = load_admins()
            admins.remove(del_admin)
            save_admins(admins)
            clear_user_state(user_id)
            await update.message.reply_text(
                f"✅ ADMIN BERHASIL DIHAPUS!\n\n👤 ID: {del_admin}\n🗑️ Status: Admin dihapus"
            )
            # Tampilkan daftar admin terbaru
            daftar = list(load_admins())
            daftar_text = "\n".join([f"{i+1}. {aid}" for i, aid in enumerate(daftar)])
            await update.message.reply_text(f"DAFTAR ADMIN SAAT INI:\n{daftar_text}")
        elif text.lower() == 'batal':
            clear_user_state(user_id)
            await update.message.reply_text("❌ Penghapusan admin dibatalkan.")
        else:
            await update.message.reply_text("Ketik 'ya' untuk hapus admin, atau 'batal' untuk membatalkan.")

# === MAIN ===
def main():
    logging.basicConfig(format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO)
    
    # Validasi token
    if not TELEGRAM_TOKEN or TELEGRAM_TOKEN == "your_bot_token_here":
        print("❌ Error: Token Telegram tidak ditemukan atau belum dikonfigurasi!")
        print("📝 Silakan edit file 'config.env' dan ganti 'your_bot_token_here' dengan token bot Anda yang valid.")
        print("🔗 Dapatkan token dari @BotFather di Telegram")
        return
    
    application = Application.builder().token(TELEGRAM_TOKEN).build()
    
    # Handler untuk warga
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("menu", menu))
    application.add_handler(CommandHandler("posyandu", posyandu_menu))
    application.add_handler(CommandHandler("kerjabakti", kerjabakti_menu))
    application.add_handler(CommandHandler("pengajian", pengajian_menu))
    application.add_handler(CommandHandler("pkk", pkk_menu))
    application.add_handler(CommandHandler("jadwal_posyandu", jadwal_posyandu))
    application.add_handler(CommandHandler("jadwal_kerjabakti", jadwal_kerjabakti))
    application.add_handler(CommandHandler("jadwal_pengajian", jadwal_pengajian))
    application.add_handler(CommandHandler("jadwal_arisan_pkk", jadwal_arisan_pkk))
    application.add_handler(CommandHandler("kegiatan_pkk", kegiatan_pkk))
    application.add_handler(CommandHandler("pesan_admin", pesan_admin))
    application.add_handler(CommandHandler("broadcast_darurat", broadcast_darurat))
    
    # Handler untuk admin
    application.add_handler(CommandHandler("admin", admin_menu))
    application.add_handler(CommandHandler("tambah_jadwal", tambah_jadwal))
    application.add_handler(CommandHandler("lihat_jadwal", lihat_jadwal))
    application.add_handler(CommandHandler("hapus_jadwal", hapus_jadwal))
    application.add_handler(CommandHandler("hapusjadwal", hapus_jadwal))  # Backup untuk kompatibilitas
    application.add_handler(CommandHandler("broadcast", broadcast))
    application.add_handler(CommandHandler("tambah_admin", tambah_admin))
    application.add_handler(CommandHandler("hapus_admin", hapus_admin))
    application.add_handler(CommandHandler("edit_jadwal", edit_jadwal))
    
    # Handler untuk callback dan input
    application.add_handler(CallbackQueryHandler(button_callback))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text_input))
    
    # Tambahkan handler untuk /daftar_admin
    application.add_handler(CommandHandler("daftar_admin", daftar_admin))
    
    print("🤖 Bot aktif. Menunggu warga mengetik /start...")
    application.run_polling()

if __name__ == "__main__":
    main()

