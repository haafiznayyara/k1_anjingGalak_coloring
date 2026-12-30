# Untuk menjalankan aplikasi ini:
# 1. Pastikan SWI-Prolog dan Streamlit terinstal.
# 2. Pastikan file 'prolog_kb.pl' berada di folder yang sama.
# 3. Jalankan di terminal: streamlit run Template_streamlit.py

import streamlit as st
from pyswip import Prolog

# Nama file Knowledge Base Prolog
KB_FILE = 'prolog_kb.pl'

# --- 1. SETUP DAN INISIALISASI PROLOG ---
if 'prolog' not in st.session_state:
    try:
        # Inisialisasi Prolog dan memuat KB
        prolog = Prolog()
        prolog.consult(KB_FILE) 
        
        st.session_state.prolog = prolog
        st.session_state.kb_loaded = True
        
    except Exception as e:
        st.error(f"Gagal memuat SWI-Prolog atau file '{KB_FILE}'. Pastikan SWI-Prolog terinstal dan file KB ada.")
        st.error(f"Error detail: {e}")
        st.stop()

prolog = st.session_state.prolog

# --- 2. DEFINISI INFERENSI/QUERY ---

# List 5 Inferensi yang disesuaikan dengan dokumen Modul 8 (Firon Fariz Sahuleka)
inferensi_list = [
    {
        "nama": "Inferensi 1: Titik Konflik",
        "query": "titik_konflik(X)",
        "deskripsi": "Uji Rule 1. Simpul mana saja yang memiliki ancaman anjing dan menerima ruas langsung dari sumber pemicu? (Modus Ponens Konjungsi)"
    },
    {
        "nama": "Inferensi 2: Wajib Local Repair DSATUR",
        "query": "wajib_local_repair(X)",
        "deskripsi": "Uji Rule 2. Titik konflik mana yang wajib menjalani Local Repair saat dsatur_local_repair aktif? (Hypothetical Syllogism - Rantai 2 Langkah)"
    },
    {
        "nama": "Inferensi 3: Prioritas Evakuasi Node 4",
        "query": "prioritas_evakuasi(node_4)",
        "deskripsi": "Uji Rule 3. Apakah node_4 menjadi prioritas evakuasi darurat menuju Safe Zone (node_11)? (Rantai Inferensi 3 Langkah)"
    },
    {
        "nama": "Inferensi 4: Transisi Lebih Lega",
        "query": "transisi_lebih_lega(node_4, Y)",
        "deskripsi": "Uji Rule 4. Node mana saja yang memberikan transisi ruas berkapasitas lebih besar dari node_4? (Konjungsi & Perbandingan Aritmetika)"
    },
    {
        "nama": "Inferensi 5: Uji Fakta Negatif (Konflik Jadwal)",
        "query": "konflik_jadwal(X, Y)",
        "deskripsi": "Uji fakta yang diharapkan False (Closed-World Assumption): Apakah ada dua simpul bertetangga dengan slot_waktu identik?"
    }
]

def run_query(query):
    """Menjalankan query Prolog dan memformat hasilnya."""
    try:
        results = list(prolog.query(query))
        
        if not results:
            return "Kesimpulan: TIDAK VALID / TIDAK DITEMUKAN (False)"
        
        # Memformat hasil untuk variabel terikat
        if results and isinstance(results[0], dict):
            formatted_results = ", ".join([f"{k} = {v}" for item in results for k, v in item.items()])
            return f"Kesimpulan: VALID. Hasil: {formatted_results}"
        
        # Jika hasilnya hanya True
        return "Kesimpulan: VALID. Proposisi terbukti benar (True)."

    except Exception as e:
        return f"ERROR: Terjadi kesalahan sintaks Prolog: {e}"

# --- 3. TAMPILAN APLIKASI STREAMLIT ---

st.set_page_config(layout="wide")
st.title("🤖 Logic Programming GUI: KB Evakuasi Anjing Galak")
st.markdown(f"Status KB: **File `{KB_FILE}`** berhasil dimuat.")
st.markdown("---")

col_kb, col_query = st.columns([1, 2])

with col_kb:
    st.header("Knowledge Base (KB)")
    st.markdown("KB dimuat dari file eksternal `prolog_kb.pl`")
    
    st.subheader("Struktur Prolog (.pl)")
    # Membaca isi file prolog_kb.pl untuk ditampilkan
    try:
        with open(KB_FILE, 'r') as f:
            kb_content = f.read()
        st.code(kb_content, language="prolog")
    except FileNotFoundError:
        st.warning(f"File {KB_FILE} tidak ditemukan. Mohon pastikan file KB ada di direktori yang sama.")

with col_query:
    st.header("Uji Inferensi Rantai Penalaran (FOL)")
    st.info("Pilih salah satu dari 5 Inferensi yang telah Anda rancang:")

    for i, item in enumerate(inferensi_list):
        with st.expander(f"{item['nama']} (Uji Query)", expanded=False):
            st.markdown(f"**Tujuan:** {item['deskripsi']}")
            st.code(item['query'], language="prolog")
            
            if st.button(f"UJI INFERENSI {i+1}", key=f"btn_{i}"):
                result = run_query(item['query'])
                st.success("Hasil Inferensi Ditemukan:")
                st.markdown(f"**Query:** `{item['query']}`")
                st.markdown(f"**Hasil:** {result}")

    st.markdown("---")
    st.subheader("Uji Query Kustom")
    custom_query = st.text_input("Masukkan Query Prolog Anda (cth: butuh_intervensi(X, Y) atau prioritas_evakuasi(X) )")
    if st.button("JALANKAN QUERY KUSTOM"):
        if custom_query:
            result = run_query(custom_query)
            st.markdown(f"**Hasil Query Kustom:** {result}")