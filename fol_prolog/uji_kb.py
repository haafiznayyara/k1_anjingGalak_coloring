import os
from pyswip import Prolog

kb_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "prolog_kb.pl")
prolog = Prolog()
prolog.consult(kb_path.replace("\\", "/"))

queries = [
    "titik_konflik(X)",
    "wajib_local_repair(X)",
    "prioritas_evakuasi(node_4)",
    "transisi_lebih_lega(node_4, Y)",
    "konflik_jadwal(X, Y)",
    "prioritas_evakuasi(X)",
    "butuh_intervensi(X, Y)",
]

print("=== VERIFIKASI prolog_kb.pl ===")
for q in queries:
    res = list(prolog.query(q))
    if not res:
        print(f"{q} -> False")
    else:
        uniq = list(dict.fromkeys(str(item) for item in res))
        print(f"{q} -> {uniq}")

aman = list(prolog.query("jadwal_aman_ruas(X, Y)"))
print(f"Total ruas bebas konflik: {len(aman)} / 25")