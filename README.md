# Simulasi & Visualisasi Graph Coloring untuk Penjadwalan Arus Evakuasi Darurat

Project Tugas Besar (TUBES) mata kuliah **Matematika Diskrit** berbasis Python untuk memodelkan, mensimulasikan, menguji performa, dan memvisualisasikan penyelesaian masalah konflik jadwal evakuasi pada jaringan persimpangan menggunakan algoritma **Graph Coloring** (`DSATURDynamicColoring` dan `GreedyColoring`), dilengkapi _baseline_ _pathfinding_ (`StaticDijkstra`) serta antarmuka GUI interaktif berbasis **Flet**.

---

## 1. Identitas Kelompok

- **Nama Project**: Simulasi & Visualisasi Graph Coloring — Skenario Evakuasi Anjing Galak (`K1_anjingGalak_coloring`)
- **Mata Kuliah**: Matematika Diskrit
- **Kelas**: 2D
- **Nama Kelompok**: Kelompok 1 (`K1_anjingGalak_coloring`)
- **Daftar Anggota Kelompok**:

| No  | Nama                          | NIM       |
| --- | ----------------------------- | --------- |
| 1   | Firon Fariz Sahuleka          | 251524101 |
| 2   | Iyantona Ariesta Putra        | 251524106 |
| 3   | Mohammad Haafiz Mawla Nayyara | 251524112 |
| 4   | Raza Mulki Firdaus            | 251524120 |

---

## 2. Tutorial Penggunaan Aplikasi TUBES

### A. Persyaratan Sistem

| Komponen              | Keterangan                                                                          | Sumber                                                       |
| --------------------- | ----------------------------------------------------------------------------------- | ------------------------------------------------------------ |
| **Versi Python**      | Python `3.12` atau lebih baru (teruji pada Python `3.14.0`)                         | `.python-version`                                            |
| **Core & Data**       | `networkx>=3.0`, `pyyaml>=6.0`, `pandas>=2.0.0`, `openpyxl>=3.1.0`                  | `requirements.txt`                                           |
| **Testing**           | `pytest>=7.0.0`                                                                     | `requirements.txt`                                           |
| **Visualisasi & GUI** | `matplotlib` (snapshot graf CLI), `flet` (dashboard GUI interaktif, teruji `1.1.4`) | `core/visualizer.py`, `visualizer/samples/flet_dashboard.py` |

> **Catatan**: `matplotlib` dan `flet` diimpor langsung oleh modul visualisasi namun belum tercantum di `requirements.txt`, sehingga perlu diinstal terpisah saat persiapan lingkungan.

---

### B. Instalasi dan Persiapan

Jalankan seluruh perintah berikut dari terminal (PowerShell/CMD di Windows, atau Bash di Linux/macOS):

1. **Clone atau download repository**:

   ```bash
   git clone <url-repository>
   ```

   _(Atau ekstrak arsip project jika mengunduh secara manual.)_

2. **Masuk ke direktori project**:

   ```bash
   cd K1_anjingGalak_coloring
   ```

3. **Membuat virtual environment**:

   ```bash
   python -m venv venv
   ```

4. **Mengaktifkan virtual environment**:
   - **Windows (PowerShell)**:
     ```powershell
     venv\Scripts\Activate.ps1
     ```
   - **Windows (CMD)**:
     ```cmd
     venv\Scripts\activate.bat
     ```
   - **Linux / macOS**:
     ```bash
     source venv/bin/activate
     ```

5. **Menginstal seluruh dependency**:
   ```bash
   pip install -r requirements.txt
   pip install matplotlib flet
   ```

---

### C. Menjalankan Aplikasi

> **Penting**: File `main.py` pada root project saat ini kosong. Seluruh fitur dijalankan menggunakan `python -m <nama_modul>` dari direktori root project agar _package_ lokal (`algorithms`, `cases`, `core`, `config`, `scripts`, `visualizer`) terbaca dengan benar.

1. **Menjalankan Simulasi & Visualisasi Graf (CLI + Matplotlib)**:

   ```bash
   python -m scripts.run_simulation cases/scenarios/case_21_anjing_galak.yaml -a coloring
   ```

   - **Entry point**: `scripts/run_simulation.py`
   - **Langkah awal**: Program memuat file YAML, menghitung solusi awal, mencetak ringkasan rute ke terminal, dan membuka jendela grafik `matplotlib`. Tutup jendela grafik untuk melanjutkan ke tahap event berikutnya hingga proses ekspor JSON selesai.

2. **Menjalankan Benchmark Performa (CLI)**:

   ```bash
   python -m scripts.run_benchmark cases/scenarios/case_21_anjing_galak.yaml -a dsatur_coloring
   ```

   - **Entry point**: `scripts/run_benchmark.py`
   - **Langkah awal**: Program mengeksekusi simulasi tanpa GUI dan langsung mencetak tabel metrik (`Steps`, `Init (ms)`, `Reroute (ms)`) di terminal.

3. **Menjalankan Dashboard GUI Interaktif (Flet)**:

   ```bash
   python -m visualizer.samples.flet_dashboard
   ```

   - **Entry point**: `visualizer/samples/flet_dashboard.py`
   - **Langkah awal**: Jendela aplikasi desktop Flet akan terbuka otomatis dan langsung memuat simulasi `case_21_anjing_galak.yaml` untuk algoritma `DSATURDynamicColoring` (16 step) dan `GreedyColoring` (44 step).

---

### D. Tutorial Fitur Aplikasi

#### Fitur 1: Simulasi CLI & Visualisasi Matplotlib (`scripts/run_simulation.py`)

- **Tujuan**: Mensimulasikan skenario graf dari file YAML, memvisualisasikan perubahan rute/graf per tahap, dan menyimpan jejak eksekusi ke `output/output_<case_id>.json`.
- **Opsi Argumen CLI**:
  - `scenarios` (opsional): Path file `.yaml`/`.yml` atau folder skenario. Jika kosong, menjalankan default `cases/scenarios/case_08_warga_nonton.yaml`.
  - `--all`: Menjalankan seluruh skenario di `cases/scenarios/`.
  - `-a` / `--algorithm`: Memilih algoritma dari `AlgorithmRegistry`:
    - `dsatur_coloring` (atau alias `coloring`) — DSATUR + Incremental Local Repair.
    - `greedy_coloring` — Sequential Greedy Coloring + Full Re-coloring.
    - `static_dijkstra` (atau alias `pathfinding`) — Dijkstra (default jika tidak ditentukan).
- **Format Input YAML**:
  File skenario harus memiliki field berikut:
  ```yaml
  case_id: "case_21_anjing_galak"
  title: "Judul Kasus"
  description: "Deskripsi singkat"
  nodes:
    - id: 0
      label: "Nama Lokasi"
      pos: [0.0, 0.0]
  edges:
    - from: 0
      to: 1
      weight: 1.0
      capacity: 10.0
  execution_plan:
    start_node: 0
    goal_node: 11
    events:
      - step: 1
        type: "CONFLICT_NODE_TRIGGER" # atau DYNAMIC_EDGE_WEIGHT / DYNAMIC_EDGE_CAPACITY
        target_node: 4
        description: "Deskripsi kejadian dinamis"
  ```
- **Contoh Perintah**:
  ```bash
  python -m scripts.run_simulation cases/scenarios/case_21_anjing_galak.yaml -a greedy_coloring
  ```
- **Contoh Output Terminal**:

  ```text
  === RUNNING SIMULATION: Pengaturan Arus Evakuasi: Anjing Penjaga Lepas di Persimpangan Rute ===
  Algorithm: GreedyColoring
  -> Rute Awal  : [0, 1, 4, 8, 11] (Cost: 3.0)

  [EVENT INJECTED] Anjing Penjaga Ras Pitbul Lepas di Persimpangan Pos Penjagaan (Node 4)! ...
  -> Rute Baru  : [0, 1, 5, 8, 11] (Cost: 4.0)
  ...
  [SUCCESS] Quantitative Trace Log exported to: ...\output\output_case_21_anjing_galak.json
  ```

#### Fitur 2: Benchmark Performa Algoritma (`scripts/run_benchmark.py`)

- **Tujuan**: Mengukur efisiensi jumlah langkah (_step count_) dan waktu eksekusi (`Init (ms)` serta `Reroute (ms)`).
- **Langkah Penggunaan**: Jalankan `python -m scripts.run_benchmark <path_yaml> -a <algoritma>`.
- **Contoh Input**:
  ```bash
  python -m scripts.run_benchmark cases/scenarios/case_21_anjing_galak.yaml -a dsatur_coloring
  python -m scripts.run_benchmark cases/scenarios/case_21_anjing_galak.yaml -a greedy_coloring
  ```
- **Contoh Output Aktual**:

  ```text
  ------------------------- BENCHMARK RESULTS -------------------------
   Case                           Algorithm           Steps    Init (ms)   Reroute (ms)
   -----------------------------------------------------------------------------------
   case_21_anjing_galak           DSATURDynamicColoring     16       0.3333         0.0472
   -----------------------------------------------------------------------------------
   Total scenario: 1
  ----------------------------------------------------------------------

  ------------------------- BENCHMARK RESULTS -------------------------
   Case                           Algorithm           Steps    Init (ms)   Reroute (ms)
   -----------------------------------------------------------------------------------
   case_21_anjing_galak           GreedyColoring         44       0.1131         0.1556
   -----------------------------------------------------------------------------------
   Total scenario: 1
  ----------------------------------------------------------------------
  ```

#### Fitur 3: Dashboard GUI Interaktif Flet (`visualizer/samples/flet_dashboard.py`)

- **Tujuan**: Menyediakan antarmuka visual interaktif untuk membandingkan `DSATURDynamicColoring` vs `GreedyColoring` pada skenario `case_21_anjing_galak.yaml`.
- **Navigasi Antarmuka & Komponen Utama**:
  1. **Tabel Komparasi Kuantitatif (Bagian 1)**: Menampilkan perbandingan jumlah total langkah, proses _re-coloring_ saat event, jumlah node yang berubah saat _repair_, dan _chromatic number_ (4 slot waktu: Slot 0–3).
  2. **Panel Kontrol Simulasi (Bagian 2)**:
     - **Radio Button Algoritma**: Beralih antara `DSATUR + Local Repair (16 Step)` dan `Greedy Coloring (44 Step)`.
     - **Tombol Lompat ke Tahap**: `Kondisi Normal`, `Event 1: Pitbul (Node 4)`, dan `Event 2: Rabies (Node 7)`.
     - **Switch `Tampilkan Nama Lokasi`**: Mengaktifkan/menonaktifkan label teks lokasi pada kanvas graf.
     - **Step-by-Step Scrubber**: Tombol `◀ Prev Step`, `Next Step ▶`, dan _slider_ untuk menelusuri mutasi pewarnaan tiap langkah.
  3. **Kanvas Graf & Legenda Visual**:
     - Warna simpul menunjukkan alokasi waktu: **Slot 0 (Biru)**, **Slot 1 (Hijau)**, **Slot 2 (Oranye)**, **Slot 3 (Ungu)**.
     - **Lingkaran Merah**: Titik konflik anjing galak.
     - **Panah Hijau**: Jalur evakuasi aman aktif dari Node 0 ke Node 11.
     - **Ring Hitam**: Simpul yang sedang dipilih untuk diinspeksi.
  4. **Panel Trace Eksekusi Algoritma**: Daftar (`ListView`) berisi log setiap step; klik baris mana saja untuk langsung melompat ke kondisi graf pada step tersebut.
  5. **Inspektor Detail Vertex & Tabel Jadwal (Bagian 3)**:
     - Tombol `Node 0` sampai `Node 11` untuk memilih persimpangan yang ingin diperiksa.
     - Menampilkan status keamanan lokasi, koordinat peta, **derajat persimpangan (_degree_)**, serta daftar simpul bertetangga beserta slot waktunya.
     - **Tabel Jadwal Evakuasi**: Ringkasan seluruh 12 node beserta slot waktu dan statusnya (_RUTE EVAKUASI_, _KONFLIK ANJING_, atau _Aman / Terisolasi_).

#### Fitur 4: Pengujian Otomatis (`tests/`)

- **Tujuan**: Memastikan seluruh skenario YAML di `cases/scenarios/` valid dan kontrak dasar algoritma berjalan tanpa error.
- **Langkah Penggunaan**:
  ```bash
  python -m pytest -v
  ```
- **Contoh Output**:
  ```text
  35 passed, 1 warning in 1.21s
  ```

---

### E. Contoh Penggunaan (Skenario End-to-End `case_21_anjing_galak`)

Berikut alur lengkap menjalankan skenario utama kelompok dari terminal hingga inspeksi visual:

1. **Jalankan benchmark untuk membandingkan efisiensi kedua algoritma coloring**:

   ```bash
   python -m scripts.run_benchmark cases/scenarios/case_21_anjing_galak.yaml -a dsatur_coloring
   python -m scripts.run_benchmark cases/scenarios/case_21_anjing_galak.yaml -a greedy_coloring
   ```

   Hasil menunjukkan `DSATURDynamicColoring` menyelesaikan kondisi awal dan 2 event konflik dalam **16 langkah**, sedangkan `GreedyColoring` membutuhkan **44 langkah** karena melakukan _full reset_ setiap kali event konflik muncul.

2. **Jalankan simulasi penuh untuk menghasilkan file trace JSON**:

   ```bash
   python -m scripts.run_simulation cases/scenarios/case_21_anjing_galak.yaml -a dsatur_coloring
   ```

   Tutup jendela `matplotlib` yang muncul untuk setiap fase (Kondisi Normal, Event 1 Node 4, Event 2 Node 7). Setelah selesai, trace tersimpan di `output/output_case_21_anjing_galak.json`.

3. **Buka Dashboard Interaktif Flet untuk eksplorasi visual**:

   ```bash
   python -m visualizer.samples.flet_dashboard
   ```

   - Pilih radio `DSATUR + Local Repair (16 Step)`.
   - Klik tombol **Event 1: Pitbul (Node 4)**, amati jalur evakuasi hijau bergeser menghindari Node 4.
   - Klik tombol **Event 2: Rabies (Node 7)**, lalu klik tombol **Node 7** di bagian Inspektor Detail Vertex untuk memverifikasi bahwa semua simpul tetangganya (Node 3, 6, 10) memiliki slot waktu yang berbeda.
