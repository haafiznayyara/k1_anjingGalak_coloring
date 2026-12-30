% =====================================================================
% prolog_kb.pl — KB Evakuasi Anjing Galak (case_21_anjing_galak.yaml)
% 12 simpul, 25 ruas berarah, 63 fakta dasar, 7 rules
% =====================================================================

% 1. Koordinat & Derajat tak berarah seluruh 12 simpul
lokasi_node(node_0,  koordinat(0.0,  0.0),  derajat(3)). % Gerbang Pemukiman Sektor C (Start)
lokasi_node(node_1,  koordinat(4.0,  5.0),  derajat(4)). % Rumah Pemilik Lalai Mengurung
lokasi_node(node_2,  koordinat(4.0,  0.0),  derajat(5)). % Jalur Anjing Lepas Tali
lokasi_node(node_3,  koordinat(4.0, -5.0),  derajat(4)). % Celah Lubang Tembok Pembatas
lokasi_node(node_4,  koordinat(8.0,  6.0),  derajat(3)). % Persimpangan Pos Penjagaan (Pitbul)
lokasi_node(node_5,  koordinat(8.0,  2.0),  derajat(6)). % Gang Permukiman Padat
lokasi_node(node_6,  koordinat(8.0, -2.0),  derajat(6)). % Titik Pemberian Makan Liar
lokasi_node(node_7,  koordinat(8.0, -6.0),  derajat(3)). % Zona Suspek Rabies & Tanpa Vaksin
lokasi_node(node_8,  koordinat(12.0, 4.0),  derajat(4)). % Pos Pengawasan & Regulasi RT
lokasi_node(node_9,  koordinat(12.0, 0.0),  derajat(5)). % Simpul Tugu & Balai Aduan Warga
lokasi_node(node_10, koordinat(12.0,-4.0),  derajat(4)). % Pos Evakuasi & Kandang Darurat
lokasi_node(node_11, koordinat(16.0, 0.0),  derajat(3)). % Titik Kumpul Safe Zone (Goal)

% 2. Seluruh 25 ruas berarah (bobot & kapasitas asli YAML)
ruas_evakuasi(node_0,  node_1,  bobot(1.0), kapasitas(10.0)).
ruas_evakuasi(node_0,  node_2,  bobot(1.0), kapasitas(10.0)).
ruas_evakuasi(node_0,  node_3,  bobot(1.0), kapasitas(10.0)).
ruas_evakuasi(node_1,  node_2,  bobot(1.0), kapasitas(6.0)).
ruas_evakuasi(node_2,  node_3,  bobot(1.0), kapasitas(6.0)).
ruas_evakuasi(node_1,  node_4,  bobot(1.0), kapasitas(8.0)).
ruas_evakuasi(node_1,  node_5,  bobot(1.0), kapasitas(8.0)).
ruas_evakuasi(node_2,  node_5,  bobot(1.0), kapasitas(7.0)).
ruas_evakuasi(node_2,  node_6,  bobot(1.0), kapasitas(7.0)).
ruas_evakuasi(node_3,  node_6,  bobot(1.0), kapasitas(8.0)).
ruas_evakuasi(node_3,  node_7,  bobot(1.0), kapasitas(6.0)).
ruas_evakuasi(node_4,  node_5,  bobot(1.0), kapasitas(5.0)).
ruas_evakuasi(node_5,  node_6,  bobot(1.0), kapasitas(5.0)).
ruas_evakuasi(node_6,  node_7,  bobot(1.0), kapasitas(5.0)).
ruas_evakuasi(node_4,  node_8,  bobot(1.0), kapasitas(8.0)).
ruas_evakuasi(node_5,  node_8,  bobot(1.0), kapasitas(8.0)).
ruas_evakuasi(node_5,  node_9,  bobot(1.0), kapasitas(9.0)).
ruas_evakuasi(node_6,  node_9,  bobot(1.0), kapasitas(9.0)).
ruas_evakuasi(node_6,  node_10, bobot(1.0), kapasitas(8.0)).
ruas_evakuasi(node_7,  node_10, bobot(1.0), kapasitas(6.0)).
ruas_evakuasi(node_8,  node_9,  bobot(1.0), kapasitas(7.0)).
ruas_evakuasi(node_9,  node_10, bobot(1.0), kapasitas(7.0)).
ruas_evakuasi(node_8,  node_11, bobot(1.0), kapasitas(15.0)).
ruas_evakuasi(node_9,  node_11, bobot(1.0), kapasitas(15.0)).
ruas_evakuasi(node_10, node_11, bobot(1.0), kapasitas(15.0)).

% 3. Fakta Akar Masalah Fishbone & Event YAML
ancaman_anjing(node_4, pitbul).          % Event 1
ancaman_anjing(node_7, rabies).          % Event 2

pengawasan(node_1, lalai).
pengawasan(node_2, lepas_tali).
kondisi_pembatas(node_3, berlubang).
aktivitas_warga(node_6, beri_makan).
status_vaksin(node_7, tanpa_vaksin).

sumber_pemicu(node_1, pemilik_lalai).
sumber_pemicu(node_2, lepas_tali).
sumber_pemicu(node_3, tembok_berlubang).
sumber_pemicu(node_6, beri_makan_liar).

pos_penanganan(node_10, alat(minim), respon(lambat)).
zona_regulasi(node_8, vaksin(rendah), sanksi(minim)).

% 4. Slot Waktu 4-Coloring Valid (Ganti angka di bawah bila hasil_dsatur.json berbeda)
slot_waktu(node_0,  3).
slot_waktu(node_1,  1).
slot_waktu(node_2,  2).
slot_waktu(node_3,  0).
slot_waktu(node_4,  2).
slot_waktu(node_5,  0).
slot_waktu(node_6,  1).
slot_waktu(node_7,  2).
slot_waktu(node_8,  1).
slot_waktu(node_9,  2).
slot_waktu(node_10, 0).
slot_waktu(node_11, 3).

algoritma_aktif(dsatur_local_repair).

% =====================================================================
% 7 RULES INFERENSI (Bervariabel & >= 2 predikat di body)
% =====================================================================

% Rule 1 (Langkah 1): Ancaman anjing X yang terhubung dari sumber pemicu S
titik_konflik(X) :-
    ancaman_anjing(X, _),
    ruas_evakuasi(S, X, _, _),
    sumber_pemicu(S, _).

% Rule 2 (Langkah 2): Titik konflik saat DSATUR aktif wajib Local Repair
wajib_local_repair(X) :-
    titik_konflik(X),
    algoritma_aktif(dsatur_local_repair).

% Rule 3 (Langkah 3): Wajib Local Repair + terhubung ke pos menuju Safe Zone
prioritas_evakuasi(X) :-
    wajib_local_repair(X),
    ruas_evakuasi(X, Pos, _, _),
    ruas_evakuasi(Pos, node_11, _, kapasitas(15.0)).

% Rule 4 (Relasional): Perpindahan 2 langkah dengan kapasitas meningkat
transisi_lebih_lega(X, Y) :-
    ruas_evakuasi(X, T, _, kapasitas(K1)),
    ruas_evakuasi(T, Y, _, kapasitas(K2)),
    K2 > K1.

% Rule 5 (Relasional): Pos penanganan minim butuh intervensi regulasi
butuh_intervensi(X, Y) :-
    pos_penanganan(X, alat(minim), respon(lambat)),
    zona_regulasi(Y, vaksin(rendah), sanksi(minim)),
    X \= Y.

% Rule 6 (Validasi Pewarnaan Graf): Ruas aman jika kedua simpul beda slot
jadwal_aman_ruas(X, Y) :-
    ruas_evakuasi(X, Y, _, _),
    slot_waktu(X, SX),
    slot_waktu(Y, SY),
    SX \= SY.

% Rule 7 (Deteksi Pelanggaran Warna): Konflik jika kedua simpul sama slot
konflik_jadwal(X, Y) :-
    ruas_evakuasi(X, Y, _, _),
    slot_waktu(X, S),
    slot_waktu(Y, S).