import streamlit as st
import json
import os
import google.generativeai as genai

# =====================================================================
# CONFIGURATION & API KEY LOADING
# =====================================================================
GOOGLE_API_KEY = os.environ.get("GOOGLE_API_KEY")

if not GOOGLE_API_KEY:
    try:
        if "GOOGLE_API_KEY" in st.secrets:
            GOOGLE_API_KEY = st.secrets["GOOGLE_API_KEY"]
    except Exception:
        pass

if not GOOGLE_API_KEY:
    try:
        from google.colab import userdata
        GOOGLE_API_KEY = userdata.get('GOOGLE_API_KEY')
    except Exception:
        pass

# =====================================================================
# 1. MANAGEMENT DATABASE JSON
# =====================================================================
nama_file = "database_topik.json"

if not os.path.exists(nama_file):
    data = {
        "akademik": [
            {"tanya": "kapan libur", "jawab": "Libur semester dimulai tanggal 20 Desember."},
            {"tanya": "kapan ujian", "jawab": "Ujian Akhir Semester dimulai minggu depan."}
        ],
        "fasilitas": [
            {"tanya": "di mana kantin", "jawab": "Kantin ada di lantai dasar, dekat aula."},
            {"tanya": "di mana perpus", "jawab": "Perpustakaan ada di gedung B lantai 2."}
        ]
    }
    with open(nama_file, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=4, ensure_ascii=False)

with open(nama_file, "r", encoding="utf-8") as file:
    database = json.load(file)

# Konversi database JSON ke format string teks rapi untuk disuntikkan ke prompt Gemini
KONTENS_DATABASE_TEKS = json.dumps(database, indent=2, ensure_ascii=False)

# =====================================================================
# 2. INISIALISASI GEMINI DENGAN KONTEKS PERINTAH UTAMA (System Instruction)
# =====================================================================
chat_model = None

if GOOGLE_API_KEY:
    try:
        genai.configure(api_key=GOOGLE_API_KEY)

        # PROMPT UTAMA: Mengatur kepribadian AI dan menyuntikkan database lokal
        perintah_sistem = f"""
        Kamu adalah 'Smart School Assistant', chatbot sekolah yang cerdas, ramah, dan sangat memahami konteks.

        Berikut adalah DATABASE UTAMA internal sekolah mengenai informasi akademik dan fasilitas:
        {KONTENS_DATABASE_TEKS}
        """

        chat_model = genai.GenerativeModel(
            model_name='gemini-2.5-flash',
            system_instruction=perintah_sistem # Mengikat aturan dan database langsung ke otak Gemini
        )

        # Gunakan satu sesi chat bawaan SDK agar memori obrolan (konteks) terjaga otomatis
        if 'gemini_chat_session' not in st.session_state:
            st.session_state.gemini_chat_session = chat_model.start_chat(history=[])

    except Exception as e:
        st.error(f"Error saat mengonfigurasi Gemini API: {e}")
else:
    st.warning("⚠️ API Key 'GOOGLE_API_KEY' belum terdeteksi di Environment Variable.")

# =====================================================================
# 3. TAMPILAN UTAMA STREAMLIT
# =====================================================================
st.set_page_config(page_title="Smart School Assistant", page_icon="🤖")
st.title("Hallo Zayga")

menu = st.sidebar.radio("Silahkan Pilih Menu:", ["Chatbot", "Lihat Database"])

# ---------------------------------------------------------------------
# 4. MENU CHATBOT (Sistem Chat Murni Mengandalkan Otak Gemini + Context)
# ---------------------------------------------------------------------
if menu == "Chatbot":
    st.header("💬 Ruang Obrolan Pintar")
    st.caption("Bot mengerti konteks percakapan sebelumnya dan memahami isi database internal.")

    if "ui_chat_history" not in st.session_state:
        st.session_state.ui_chat_history = []

    # Tampilkan riwayat obrolan di layar antarmuka
    for pesan in st.session_state.ui_chat_history:
        with st.chat_message(pesan["role"]):
            st.write(pesan["isi"])

    # Input Chat dari user
    pertanyaan = st.chat_input("Ketik pertanyaanmu di sini...")

    if pertanyaan:
        # Tampilkan pesan user ke UI
        with st.chat_message("user"):
            st.write(pertanyaan)
        st.session_state.ui_chat_history.append({"role": "user", "isi": pertanyaan})

        # Mengirim pesan ke Gemini (Gemini akan otomatis mencocokkan dengan database dan konteks obrolan lama)
        if chat_model and 'gemini_chat_session' in st.session_state:
            try:
                response = st.session_state.gemini_chat_session.send_message(pertanyaan)
                jawaban = response.text
            except Exception as e:
                jawaban = f"Maaf, terjadi masalah koneksi: {e}"
        else:
            jawaban = "Maaf, chatbot belum siap karena API Key tidak dikonfigurasi dengan benar."

        # Tampilkan jawaban bot ke UI
        with st.chat_message("assistant"):
            st.write(jawaban)
        st.session_state.ui_chat_history.append({"role": "assistant", "isi": jawaban})

    st.markdown("---")
    if st.button("🗑️ Hapus Riwayat Chat"):
        st.session_state.ui_chat_history = []
        if chat_model:
            # Mengosongkan memori chat session lama
            st.session_state.gemini_chat_session = chat_model.start_chat(history=[])
        st.success("Riwayat obrolan dan ingatan bot berhasil dibersihkan!")
        st.rerun()

# ---------------------------------------------------------------------
# 5. MENU DATABASE
# ---------------------------------------------------------------------
else:
    st.header("📂 Database Sekolah (JSON)")
    st.subheader("Format Mentah (JSON)")
    st.json(database)

    st.subheader("Data dalam Tabel")
    tabel = []
    for topik in database:
        for item in database[topik]:
            tabel.append({
                "Kategori/Topik": topik.upper(),
                "Kata Kunci Pertanyaan": item["tanya"],
                "Jawaban Default": item["jawab"]
            })
    st.table(tabel)
