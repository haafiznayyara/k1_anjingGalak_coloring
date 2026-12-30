from pyswip import Prolog

prolog = Prolog()

# --- 10 Facts Sederhana (dari Fishbone) ---
facts = [
    "anjing_pitbul",
    "anjing_rabies",
    "pemilik_lalai",
    "tembok_berlubang",
    "warga_beri_makan",
    "dekat_pemukiman",
    "respon_lambat",
    "alat_minim",
    "vaksinasi_rendah",
    "sanksi_minim",
]

for f in facts:
    prolog.assertz(f)
    
prolog.assertz("bahaya_serangan :- anjing_pitbul, pemilik_lalai, dekat_pemukiman")
prolog.assertz("risiko_rabies :- anjing_rabies, warga_beri_makan, vaksinasi_rendah, sanksi_minim")
prolog.assertz("jalur_bahaya :- bahaya_serangan, tembok_berlubang, respon_lambat, alat_minim")


queries = ["bahaya_serangan", "risiko_rabies", "jalur_bahaya"]

print("=== HASIL INFERENSI MODUL 6 ===")
for q in queries:
    hasil = bool(list(prolog.query(q)))
    print(f"Query {q}: {hasil}")

for f in facts + queries:
    prolog.retractall(f)