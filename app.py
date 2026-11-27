import json
import sqlite3
import time
from pathlib import Path
from datetime import datetime
import streamlit as st
import pandas as pd

APP_DIR = Path(__file__).parent
DATA_DIR = APP_DIR / "data"
DB_PATH = DATA_DIR / "cat_cpns.db"
QUESTIONS_PATH = DATA_DIR / "questions.json"

st.set_page_config(page_title="CAT CPNS Simulator", page_icon="📝", layout="wide")

# ---------- Database ----------
def get_conn():
    DATA_DIR.mkdir(exist_ok=True)
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS questions (
            id INTEGER PRIMARY KEY,
            category TEXT NOT NULL,
            question TEXT NOT NULL,
            options_json TEXT NOT NULL,
            answer INTEGER NOT NULL,
            explanation TEXT NOT NULL
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS attempts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            mode TEXT NOT NULL,
            started_at TEXT NOT NULL,
            finished_at TEXT NOT NULL,
            duration_seconds INTEGER NOT NULL,
            total_questions INTEGER NOT NULL,
            twk_score INTEGER NOT NULL,
            tiu_score INTEGER NOT NULL,
            tkp_score INTEGER NOT NULL,
            total_score INTEGER NOT NULL
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS attempt_answers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            attempt_id INTEGER NOT NULL,
            question_id INTEGER NOT NULL,
            selected_index INTEGER,
            earned_score INTEGER NOT NULL,
            FOREIGN KEY(attempt_id) REFERENCES attempts(id)
        )
    """)
    count = cur.execute("SELECT COUNT(*) FROM questions").fetchone()[0]
    if count == 0:
        if not QUESTIONS_PATH.exists():
            raise FileNotFoundError("data/questions.json tidak ditemukan.")
        items = json.loads(QUESTIONS_PATH.read_text(encoding="utf-8"))
        for q in items:
            cur.execute(
                "INSERT INTO questions(id, category, question, options_json, answer, explanation) VALUES(?,?,?,?,?,?)",
                (q["id"], q["category"], q["question"], json.dumps(q["options"], ensure_ascii=False),
                 q["answer"], q["explanation"])
            )
    conn.commit()
    conn.close()

def load_questions(category=None):
    conn = get_conn()
    if category:
        rows = conn.execute("SELECT * FROM questions WHERE category=? ORDER BY id", (category,)).fetchall()
    else:
        rows = conn.execute("SELECT * FROM questions ORDER BY CASE category WHEN 'TWK' THEN 1 WHEN 'TIU' THEN 2 ELSE 3 END, id").fetchall()
    conn.close()
    result = []
    for r in rows:
        result.append({
            "id": r["id"], "category": r["category"], "question": r["question"],
            "options": json.loads(r["options_json"]), "answer": r["answer"],
            "explanation": r["explanation"]
        })
    return result

def save_attempt(mode, started_at, questions, answers, elapsed):
    twk = tiu = tkp = 0
    conn = get_conn()
    cur = conn.cursor()
    for q in questions:
        selected = answers.get(str(q["id"]))
        earned = 0
        if selected is not None:
            earned = q["options"][selected]["score"]
        if q["category"] == "TWK":
            twk += earned
        elif q["category"] == "TIU":
            tiu += earned
        else:
            tkp += earned
    total = twk + tiu + tkp
    finished = datetime.now().isoformat(timespec="seconds")
    cur.execute("""INSERT INTO attempts(mode, started_at, finished_at, duration_seconds,
        total_questions, twk_score, tiu_score, tkp_score, total_score)
        VALUES(?,?,?,?,?,?,?,?,?)""",
        (mode, started_at, finished, elapsed, len(questions), twk, tiu, tkp, total))
    attempt_id = cur.lastrowid
    for q in questions:
        selected = answers.get(str(q["id"]))
        earned = q["options"][selected]["score"] if selected is not None else 0
        cur.execute("INSERT INTO attempt_answers(attempt_id, question_id, selected_index, earned_score) VALUES(?,?,?,?)",
                    (attempt_id, q["id"], selected, earned))
    conn.commit()
    conn.close()
    return {"id": attempt_id, "twk": twk, "tiu": tiu, "tkp": tkp, "total": total}

def load_history():
    conn = get_conn()
    rows = conn.execute("SELECT * FROM attempts ORDER BY id DESC LIMIT 30").fetchall()
    conn.close()
    return [dict(r) for r in rows]

init_db()

# ---------- Styling ----------
st.markdown("""
<style>
.stApp { background: #f4f7fb; }
.block-container { padding-top: 1.4rem; max-width: 1250px; }
.cat-header { background: #153b70; color: white; padding: 20px 24px; border-radius: 14px; margin-bottom: 18px; }
.cat-header h1 { color: white; margin: 0; font-size: 28px; }
.cat-header p { color: #dbeafe; margin: 5px 0 0 0; }
.question-card { background: white; border: 1px solid #e5eaf2; border-radius: 12px; padding: 18px; margin: 8px 0 16px 0; }
.small-muted { color: #64748b; font-size: 13px; }
div.stButton > button { border-radius: 8px; }
</style>
""", unsafe_allow_html=True)

def header():
    st.markdown('<div class="cat-header"><h1>CAT CPNS Simulator</h1><p>Latihan TWK · TIU · TKP | Bank soal lokal berbasis SQLite</p></div>', unsafe_allow_html=True)

def fmt_time(seconds):
    seconds = max(0, int(seconds))
    return f"{seconds//3600:02d}:{(seconds%3600)//60:02d}:{seconds%60:02d}"

def reset_exam():
    for key in ["exam_questions", "exam_answers", "exam_index", "exam_started", "exam_duration", "exam_mode", "exam_submitted", "exam_result"]:
        st.session_state.pop(key, None)

header()

# Sidebar navigation
page = st.sidebar.radio("MENU", ["Beranda", "Simulasi CAT 110 Soal", "Latihan per Kategori", "Riwayat Hasil", "Tentang"])
st.sidebar.markdown("---")
st.sidebar.caption("Versi 1.0 • Data tersimpan di data/cat_cpns.db")
st.sidebar.caption("Soal latihan orisinal, bukan soal resmi/bocoran.")

if page == "Beranda":
    all_q = load_questions()
    counts = pd.Series([q["category"] for q in all_q]).value_counts().to_dict()
    st.subheader("Dashboard")
    c1,c2,c3,c4 = st.columns(4)
    c1.metric("Total Soal", len(all_q))
    c2.metric("TWK", counts.get("TWK",0))
    c3.metric("TIU", counts.get("TIU",0))
    c4.metric("TKP", counts.get("TKP",0))
    st.markdown("### Mulai latihan")
    a,b = st.columns(2)
    with a:
        st.info("**Simulasi CAT**\n\n110 soal campuran dengan timer dan navigasi nomor.")
        if st.button("Mulai Simulasi CAT", use_container_width=True):
            st.session_state["go_cat"] = True
            st.rerun()
    with b:
        st.success("**Latihan per kategori**\n\nPilih TWK, TIU, atau TKP dan pelajari pembahasannya.")
        if st.button("Buka Latihan Kategori", use_container_width=True):
            st.session_state["go_practice"] = True
            st.rerun()
    st.markdown("### Alur pengerjaan")
    st.write("Pilih mode → jawab soal → tinjau jawaban → akhiri → lihat skor dan pembahasan.")
    if st.session_state.pop("go_cat", False):
        st.session_state["start_cat_requested"] = True
    if st.session_state.pop("go_practice", False):
        st.session_state["start_practice_requested"] = True

elif page == "Simulasi CAT 110 Soal":
    st.subheader("Simulasi CAT • 110 Soal")
    if "exam_questions" not in st.session_state:
        st.write("Simulasi terdiri dari 30 TWK, 35 TIU, dan 45 TKP.")
        duration = st.number_input("Durasi simulasi (menit)", min_value=10, max_value=240, value=100, step=5)
        st.caption("Durasi 100 menit adalah pengaturan awal aplikasi, bukan klaim ketentuan resmi.")
        if st.button("Mulai Ujian", type="primary"):
            qs = load_questions()
            st.session_state["exam_questions"] = qs
            st.session_state["exam_answers"] = {}
            st.session_state["exam_index"] = 0
            st.session_state["exam_started"] = time.time()
            st.session_state["exam_started_iso"] = datetime.now().isoformat(timespec="seconds")
            st.session_state["exam_duration"] = int(duration) * 60
            st.session_state["exam_mode"] = "CAT"
            st.rerun()
    else:
        qs = st.session_state["exam_questions"]
        answers = st.session_state["exam_answers"]
        idx = st.session_state["exam_index"]
        elapsed = int(time.time() - st.session_state["exam_started"])
        remaining = st.session_state["exam_duration"] - elapsed
        if remaining <= 0:
            st.warning("Waktu habis. Ujian perlu diakhiri untuk menyimpan hasil.")
            if st.button("Akhiri dan lihat hasil", type="primary"):
                result = save_attempt("CAT", st.session_state["exam_started_iso"], qs, answers, elapsed)
                st.session_state["exam_result"] = result
                st.session_state["exam_submitted"] = True
                st.rerun()
        else:
            c1,c2,c3 = st.columns(3)
            c1.metric("Sisa Waktu", fmt_time(remaining))
            c2.metric("Terjawab", f"{len(answers)}/{len(qs)}")
            c3.metric("Nomor Soal", f"{idx+1}/{len(qs)}")
            st.progress((idx+1)/len(qs))
            q = qs[idx]
            st.markdown(f"**{q['category']} · Soal {idx+1}**")
            st.markdown(f'<div class="question-card">{q["question"]}</div>', unsafe_allow_html=True)
            current = answers.get(str(q["id"]))
            labels = [f"{chr(65+i)}. {o['text']}" for i,o in enumerate(q["options"])]
            selected_label = labels[current] if current is not None else None
            choice = st.radio("Pilih jawaban", labels, index=(labels.index(selected_label) if selected_label else None),
                              key=f"cat_choice_{q['id']}", label_visibility="collapsed")
            if choice:
                answers[str(q["id"])] = labels.index(choice)
                st.session_state["exam_answers"] = answers
            col1,col2,col3,col4 = st.columns(4)
            with col1:
                if st.button("← Sebelumnya", disabled=(idx==0), use_container_width=True):
                    st.session_state["exam_index"] -= 1
                    st.rerun()
            with col2:
                if st.button("Tandai / Hapus", use_container_width=True):
                    marks = st.session_state.setdefault("exam_marks", [])
                    if q["id"] in marks: marks.remove(q["id"])
                    else: marks.append(q["id"])
                    st.rerun()
            with col3:
                if st.button("Berikutnya →", disabled=(idx==len(qs)-1), use_container_width=True):
                    st.session_state["exam_index"] += 1
                    st.rerun()
            with col4:
                if st.button("Daftar Soal", use_container_width=True):
                    st.session_state["show_question_grid"] = not st.session_state.get("show_question_grid", False)
                    st.rerun()
            if st.session_state.get("show_question_grid"):
                st.markdown("#### Navigasi nomor")
                cols = st.columns(10)
                for n in range(len(qs)):
                    with cols[n%10]:
                        label = f"✓ {n+1}" if str(qs[n]["id"]) in answers else str(n+1)
                        if qs[n]["id"] in st.session_state.get("exam_marks", []):
                            label = "⚑ " + str(n+1)
                        if st.button(label, key=f"nav_{n}", use_container_width=True):
                            st.session_state["exam_index"] = n
                            st.rerun()
            marked = st.session_state.get("exam_marks", [])
            if q["id"] in marked:
                st.warning("Soal ini ditandai untuk ditinjau kembali.")
            st.markdown("---")
            unanswered = len(qs) - len(answers)
            st.caption(f"Belum dijawab: {unanswered} · Ditandai: {len(marked)}")
            if st.button("Akhiri Ujian", type="primary"):
                if unanswered and not st.session_state.get("confirm_finish"):
                    st.session_state["confirm_finish"] = True
                    st.warning(f"Masih ada {unanswered} soal belum dijawab. Klik Akhiri Ujian sekali lagi untuk konfirmasi.")
                else:
                    result = save_attempt("CAT", st.session_state["exam_started_iso"], qs, answers, elapsed)
                    st.session_state["exam_result"] = result
                    st.session_state["exam_submitted"] = True
                    st.rerun()
            st.caption("Timer diperbarui saat halaman dirender ulang. Jawaban tersimpan dalam sesi browser selama ujian berlangsung.")
        if st.session_state.get("exam_submitted"):
            result = st.session_state["exam_result"]
            st.success("Ujian selesai dan hasil tersimpan ke SQLite.")
            c1,c2,c3,c4 = st.columns(4)
            c1.metric("Total Skor", result["total"])
            c2.metric("TWK", result["twk"])
            c3.metric("TIU", result["tiu"])
            c4.metric("TKP", result["tkp"])
            if st.button("Lihat pembahasan semua soal"):
                st.session_state["show_cat_review"] = True
            if st.session_state.get("show_cat_review"):
                for q in qs:
                    selected = answers.get(str(q["id"]))
                    correct_text = q["options"][q["answer"]]["text"] if q["category"] != "TKP" else "Pilihan dengan bobot tertinggi"
                    st.markdown(f"**{q['category']} · {q['id']}. {q['question']}**")
                    if selected is None:
                        st.write("Jawaban: tidak dijawab")
                    else:
                        st.write(f"Jawaban kamu: {q['options'][selected]['text']}")
                    st.write(f"Pembahasan: {q['explanation']}")
                    st.caption(f"Skor soal: {q['options'][selected]['score'] if selected is not None else 0}")
                    st.divider()
            if st.button("Kembali ke halaman awal"):
                reset_exam()
                st.rerun()

elif page == "Latihan per Kategori":
    st.subheader("Latihan per Kategori")
    category = st.selectbox("Pilih kategori", ["TWK", "TIU", "TKP"])
    qs = load_questions(category)
    if "practice_category" != category:
        pass
    if st.button("Acak urutan soal"):
        import random
        random.shuffle(qs)
    if "practice_answers" not in st.session_state or st.session_state.get("practice_cat") != category:
        st.session_state["practice_answers"] = {}
        st.session_state["practice_cat"] = category
    for i,q in enumerate(qs):
        with st.expander(f"Soal {i+1} · {q['category']}", expanded=(i==0)):
            st.write(q["question"])
            labels = [f"{chr(65+j)}. {o['text']}" for j,o in enumerate(q["options"])]
            key = f"practice_{category}_{q['id']}"
            selected = st.radio("Jawaban", labels, index=None, key=key)
            if selected:
                selected_idx = labels.index(selected)
                st.session_state["practice_answers"][str(q["id"])] = selected_idx
                if st.button("Periksa jawaban", key=f"check_{category}_{q['id']}"):
                    earned = q["options"][selected_idx]["score"]
                    st.info(f"Skor pilihan: {earned}")
                    st.success(q["explanation"])
                    if category != "TKP":
                        if selected_idx == q["answer"]:
                            st.success("Jawaban benar.")
                        else:
                            st.error(f"Jawaban yang benar: {chr(65+q['answer'])}. {q['options'][q['answer']]['text']}")
                    else:
                        st.caption("TKP dinilai berdasarkan bobot respons; pilihan dengan skor tertinggi paling sesuai dengan prinsip pelayanan, integritas, dan profesionalisme.")
    st.caption("Mode latihan menampilkan pembahasan setelah kamu memeriksa jawaban.")

elif page == "Riwayat Hasil":
    st.subheader("Riwayat Hasil Ujian")
    history = load_history()
    if not history:
        st.info("Belum ada hasil ujian. Selesaikan simulasi CAT untuk melihat riwayat.")
    else:
        df = pd.DataFrame(history)
        show = df[["id","mode","finished_at","duration_seconds","total_questions","twk_score","tiu_score","tkp_score","total_score"]].copy()
        show.columns = ["ID","Mode","Waktu selesai","Durasi (detik)","Jumlah soal","TWK","TIU","TKP","Total"]
        st.dataframe(show, use_container_width=True, hide_index=True)
        st.markdown("### Grafik perkembangan skor")
        chart_df = df.sort_values("id")[["id","twk_score","tiu_score","tkp_score","total_score"]].set_index("id")
        st.line_chart(chart_df)
        st.caption("Riwayat disimpan secara lokal pada file data/cat_cpns.db.")

elif page == "Tentang":
    st.subheader("Tentang aplikasi")
    st.write("""
    **CAT CPNS Simulator** adalah aplikasi latihan mandiri dengan bank soal orisinal.

    - 30 soal TWK, 35 soal TIU, dan 45 soal TKP.
    - SQLite untuk menyimpan bank soal dan riwayat ujian.
    - Mode simulasi campuran dan latihan per kategori.
    - Skor TWK/TIU: 5 untuk benar, 0 untuk salah/kosong.
    - Skor TKP: bobot 1–5 sesuai opsi.

    **Penting:** aplikasi ini untuk latihan. Jumlah soal, durasi, bobot, dan ambang batas bukan representasi resmi ketentuan SKD CPNS 2026. Periksa pengumuman BKN dan instansi untuk ketentuan aktual.
    """)
