from pyswip import Prolog

prolog = Prolog()

# --- Rules (Premis 1, 2, 3) ---
prolog.assertz("sulit_dilacak(X) :- anonim(X)")            # Premis 1: A -> L
prolog.assertz("anonim(X) :- menyebarkan_hoax(X)")         # Premis 2: H -> A
prolog.assertz("sulit_diberantas(X) :- sulit_dilacak(X)")  # Premis 3: L -> B

# --- Fakta Spesifik (Akun1 menyebarkan hoax) ---
prolog.assertz("akun(akun1)")
prolog.assertz("menyebarkan_hoax(akun1)")

# --- Uji Inferensi Rantai 3 Langkah ---
print("=== HASIL INFERENSI MODUL 8 TUGAS A (HOAX) ===")
hasil = list(prolog.query("sulit_diberantas(akun1)"))
print(f"Query sulit_diberantas(akun1) -> {bool(hasil)}")
print(f"Raw output pyswip: {hasil}")

# --- Cleanup ---
for p in [
    "sulit_dilacak(_)", "anonim(_)", "sulit_diberantas(_)",
    "akun(_)", "menyebarkan_hoax(_)",
]:
    prolog.retractall(p)