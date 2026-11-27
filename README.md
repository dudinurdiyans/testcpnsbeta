# CAT CPNS Simulator (Streamlit + SQLite)

Aplikasi latihan CAT CPNS dengan:
- Mode simulasi campuran 110 soal (30 TWK, 35 TIU, 45 TKP)
- Mode latihan per kategori
- Timer simulasi, navigasi nomor, penanda soal
- Pembahasan dan penilaian
- Riwayat hasil tersimpan di SQLite

## 1. Persyaratan
- Python 3.10 atau lebih baru
- pip

## 2. Instalasi
Buka terminal di folder proyek:

```bash
python -m venv .venv
```

Windows:
```bash
.venv\\Scripts\\activate
```

macOS/Linux:
```bash
source .venv/bin/activate
```

Install library:
```bash
pip install -r requirements.txt
```

## 3. Menjalankan aplikasi
```bash
streamlit run app.py
```

Aplikasi akan terbuka di browser, biasanya pada `http://localhost:8501`.

## 4. Database
Pada saat pertama dijalankan, aplikasi membuat:
`data/cat_cpns.db`

Bank soal awal dibaca dari:
`data/questions.json`

Jika ingin mengulang database dari awal, hentikan aplikasi lalu hapus `data/cat_cpns.db`. Database akan dibuat ulang saat aplikasi dijalankan kembali.

## 5. Struktur folder
```text
cat_cpns_simulator/
├── app.py
├── requirements.txt
├── README.md
└── data/
    └── questions.json
```

## 6. Catatan penilaian
- TWK dan TIU: jawaban benar bernilai 5, salah/kosong 0.
- TKP: setiap opsi memiliki bobot 1–5.
- Durasi awal simulasi 100 menit dan dapat diubah dari halaman mulai ujian.

Pengaturan tersebut adalah konfigurasi latihan aplikasi, bukan pernyataan tentang ketentuan resmi SKD CPNS 2026. Selalu cek pengumuman resmi BKN dan instansi tujuan.
