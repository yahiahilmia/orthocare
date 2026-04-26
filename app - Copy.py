from flask import Flask, render_template, request, session, redirect, url_for
import sqlite3

app = Flask(__name__)
app.secret_key = "secret_key_orthophonie"

# =========================
# DATABASE
# =========================
def connect_db():
    return sqlite3.connect("database.db")

def init_db():
    conn = connect_db()
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS dossiers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        numero_dossier TEXT,
        date_entretien TEXT,
        nom_enfant TEXT,
        date_naissance TEXT,
        age TEXT,
        sexe TEXT,
        adresse TEXT,
        telephone TEXT,
        accompagnateur TEXT,
        relation TEXT
    )
    """)

    conn.commit()
    conn.close()


# =========================
# STEP 1
# =========================
@app.route("/", methods=["GET", "POST"])
def step1():

    if request.method == "POST":

        # Sauvegarde dans session
        session['step1'] = request.form.to_dict()

        return redirect(url_for("step2"))

    return render_template("step1.html")


# =========================
# STEP 2 (temporaire)
# =========================
@app.route("/step2", methods=["GET", "POST"])
def step2():

    if request.method == "POST":
        session['step2'] = request.form.to_dict(flat=False)
        return redirect(url_for("step3"))

    return render_template("step2.html")
# =========================
# STEP 3 (temporaire)
# =========================
@app.route("/step3", methods=["GET", "POST"])
def step3():

    if request.method == "POST":
        session['step3'] = request.form.to_dict(flat=False)
        return redirect(url_for("step4"))

    return render_template("step3.html")
# =========================
# STEP 4 (temporaire)
# =========================
@app.route("/step4", methods=["GET", "POST"])
def step4():

    if request.method == "POST":
        session['step4'] = request.form.to_dict(flat=False)
        return redirect(url_for("step5"))

    return render_template("step4.html")
# =========================
# STEP 5 (temporaire)
# =========================
@app.route("/step5", methods=["GET", "POST"])
def step5():

    if request.method == "POST":
        session['step5'] = request.form.to_dict(flat=False)
        return redirect(url_for("step6"))

    return render_template("step5.html")
# =========================
# STEP 5 (temporaire)
# =========================
@app.route('/step6', methods=['GET', 'POST'])
def step6():
    return render_template('step6.html')
# =========================
# SAVE DATA (optionnel)
# =========================
@app.route("/save")
def save():

    data = session.get("step1")

    if not data:
        return "Aucune donnée"

    conn = connect_db()
    cur = conn.cursor()

    cur.execute("""
    INSERT INTO dossiers (
        numero_dossier, date_entretien, nom_enfant,
        date_naissance, age, sexe,
        adresse, telephone, accompagnateur, relation
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        data.get("numero_dossier"),
        data.get("date_entretien"),
        data.get("nom_enfant"),
        data.get("date_naissance"),
        data.get("age"),
        data.get("sexe"),
        data.get("adresse"),
        data.get("telephone"),
        data.get("accompagnateur"),
        data.get("relation")
    ))

    conn.commit()
    conn.close()

    return "✅ Données enregistrées avec succès"


# =========================
# RUN
# =========================
if __name__ == "__main__":
    init_db()
    app.run(debug=True)