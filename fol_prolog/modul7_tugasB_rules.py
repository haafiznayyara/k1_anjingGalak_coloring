from pyswip import Prolog

prolog = Prolog()

# 1. 5 Facts Predikat n-ary (Modul 7 Tugas A - sesuai case_21_anjing_galak.yaml)
prolog.assertz("ancaman_anjing(node_4, pitbul)")
prolog.assertz("ancaman_anjing(node_7, rabies)")
prolog.assertz("pengawasan(node_1, lalai)")
prolog.assertz("kondisi_pembatas(node_3, berlubang)")
prolog.assertz("aktivitas_warga(node_6, beri_makan)")

# 2. 5 Facts Struktur / Fungtor Kuantitatif
prolog.assertz("ruas_evakuasi(node_4, node_5, bobot(1.0), kapasitas(5.0))")
prolog.assertz("ruas_evakuasi(node_5, node_9, bobot(1.0), kapasitas(9.0))")
prolog.assertz("ruas_evakuasi(node_3, node_7, bobot(1.0), kapasitas(6.0))")
prolog.assertz("pos_penanganan(node_10, alat(minim), respon(lambat))")
prolog.assertz("zona_regulasi(node_8, vaksin(rendah), sanksi(minim))")

# 3. 3 Rules Relasional (masing-masing memakai minimal 2 variabel X dan Y)
# Rule 1: Simpul berlubang X terhubung langsung ke simpul ancaman anjing Y
prolog.assertz(
    "risiko_akses(X, Y) :- kondisi_pembatas(X, berlubang), "
    "ruas_evakuasi(X, Y, _, _), ancaman_anjing(Y, _)"
)

# Rule 2: Perpindahan 2 langkah X -> T -> Y dengan kapasitas ruas kedua lebih besar
prolog.assertz(
    "transisi_lebih_lega(X, Y) :- ruas_evakuasi(X, T, _, kapasitas(K1)), "
    "ruas_evakuasi(T, Y, _, kapasitas(K2)), K2 > K1"
)

# Rule 3: Pos penanganan minim X butuh intervensi regulasi dari pos Y
prolog.assertz(
    "butuh_intervensi(X, Y) :- pos_penanganan(X, alat(minim), respon(lambat)), "
    "zona_regulasi(Y, vaksin(rendah), sanksi(minim)), X \\= Y"
)

# 4. Uji Query Eksistensial
print("=== HASIL QUERY MODUL 7 TUGAS B ===")
for q in ["risiko_akses(X, Y)", "transisi_lebih_lega(X, Y)", "butuh_intervensi(X, Y)"]:
    print(f"{q} -> {list(prolog.query(q))}")

# 5. Cleanup memori KB
for p in [
    "ancaman_anjing(_, _)", "pengawasan(_, _)", "kondisi_pembatas(_, _)",
    "aktivitas_warga(_, _)", "ruas_evakuasi(_, _, _, _)",
    "pos_penanganan(_, _, _)", "zona_regulasi(_, _, _)",
    "risiko_akses(_, _)", "transisi_lebih_lega(_, _)", "butuh_intervensi(_, _)",
]:
    prolog.retractall(p)