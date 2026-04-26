from flask import Flask, render_template, request, redirect, url_for, session
from flask_sqlalchemy import SQLAlchemy
import json
from flask import jsonify
from flask import Flask
from flask_cors import CORS
app = Flask(__name__)
CORS(app)

def depistage_preliminaire(data):

    resultats = []

    langage = data.get('retard_langage') == 'نعم'

    lecture = data.get('reading_level') == 'نعم' or \
              'قراءة' in str(data.get('difficulty', ''))

    attention = data.get('behavior') == 'نعم' or \
                data.get('class_behavior') == 'عدواني' or \
                data.get('fatigue') == 'نعم'

    social = data.get('social') == 'انطوائي'

    score = sum([langage, lecture, attention, social])

    if langage:
        resultats.append("⚠️ تأخر في اللغة")
    if lecture:
        resultats.append("⚠️ صعوبة في القراءة")
    if attention:
        resultats.append("⚠️ ضعف في التركيز")
    if social:
        resultats.append("⚠️ صعوبات اجتماعية")

    if langage and lecture and attention and not social:
        conclusion = "🟣 Profil de type Dys (suspecté)"
    elif langage and lecture and attention and social:
        conclusion = "🔴 Difficultés globales"
    else:
        conclusion = "🟡 Difficultés partielles"

    return resultats, score, conclusion
import pdfkit

config = pdfkit.configuration(
    wkhtmltopdf=r"C:\Program Files\wkhtmltopdf\bin\wkhtmltopdf.exe"
)
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from flask import send_file
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

pdfmetrics.registerFont(TTFont('Arabic', 'fonts/Amiri-Regular.ttf'))
import io, json

#====app = Flask(__name__)
app.secret_key = "secret_key_orthophonie"

# ================= DATABASE =================
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# ================= MODEL patient=================
class Patient(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    nom = db.Column(db.String(100))
    age = db.Column(db.String(50))

    data = db.Column(db.Text)  # JSON
    ortho_id = db.Column(db.Integer, db.ForeignKey('orthophoniste.id'))

    current_step = db.Column(db.Integer, default=1)
# ================= MODEL orthophoniste=================
class Orthophoniste(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nom = db.Column(db.String(100))
    prenom = db.Column(db.String(100))
    email = db.Column(db.String(120), unique=True)
    password = db.Column(db.String(200))
# ================= JSON FILTER =================
@app.template_filter('loads')
def json_loads(s):
    return json.loads(s)

# ================= ROUTES =================

@app.route('/')
def home():
    return redirect('/step1')
#=================Route INSCRIPTION==========
from werkzeug.security import generate_password_hash

@app.route('/register', methods=['GET','POST'])
def register():
    if request.method == 'POST':
        ortho = Orthophoniste(
            nom=request.form['nom'],
            prenom=request.form['prenom'],
            email=request.form['email'],
            password=generate_password_hash(request.form['password'])
        )
        db.session.add(ortho)
        db.session.commit()

        return redirect('/login')

    return render_template('register.html')

#============Route LOGIN==============
from werkzeug.security import check_password_hash

@app.route('/login', methods=['GET', 'POST'])
def login():

    if request.method == 'POST':

        email = request.form.get('email')
        password = request.form.get('password')

        user = Orthophoniste.query.filter_by(email=email).first()

        # ✅ vérifier utilisateur
        if user and check_password_hash(user.password, password):

            session['ortho_id'] = user.id
            return redirect('/dashboard')

        else:
            return "❌ Email ou mot de passe incorrect"

    return render_template('login.html')
#=============Dashboard (après login)=================
@app.route('/api/login', methods=['POST'])
def api_login():
    data = request.get_json()

    email = data.get('email')
    password = data.get('password')

    ortho = Orthophoniste.query.filter_by(email=email).first()

    if ortho and check_password_hash(ortho.password, password):
        return jsonify({
            "status": "success",
            "ortho_id": ortho.id,
            "nom": ortho.nom
        })
    else:
        return jsonify({
            "status": "error",
            "message": "Email ou mot de passe incorrect"
        }), 401
#========================================================
@app.route('/dashboard')
def dashboard():
    if 'ortho_id' not in session:
        return redirect('/login')

    return render_template('dashboard.html')
#==============================
@app.route('/delete/<int:id>', methods=['POST'])
def delete_patient(id):

    if 'ortho_id' not in session:
        return redirect('/login')

    patient = Patient.query.get(id)

    if patient and patient.ortho_id == session['ortho_id']:
        db.session.delete(patient)
        db.session.commit()

    return redirect('/patients')
# ===== STEP 1 =====
@app.route('/step1', methods=['GET', 'POST'])
def step1():
    if request.method == 'POST':

        import json

        data = request.form.to_dict()
        for key in data:
            if not data[key]:
                data[key] = ""

        # ✅ sauvegarde session
        session['nom_enfant'] = data.get('nom_enfant')
        session['age'] = data.get('age')

        # 🔥 AJOUT IMPORTANT
        patient = Patient(
            nom=data.get('nom_enfant'),
            age=data.get('age'),
            data=json.dumps(data, ensure_ascii=False),
            ortho_id=session.get('ortho_id')  # ✅ AJOUTER ICI
        )

        db.session.add(patient)
        db.session.commit()

        session['patient_id'] = patient.id

        return redirect('/step2')

    return render_template('step1.html')
#@app.route('/step1', methods=['GET', 'POST'])
#def step1():

    if request.method == 'POST':
        print("🔥 POST WORKS")
        print(request.form)

        return "OK STEP1 WORKS"

    return render_template('step1.html')#

# ===== STEP 2 =====
@app.route('/step2', methods=['GET', 'POST'])
def step2():

    if 'patient_id' not in session:
        return redirect('/step1')

    import json

    patient = Patient.query.get(session['patient_id'])

    if request.method == 'POST':

        # 🟢 données existantes
        old_data = json.loads(patient.data) if patient.data else {}

        # 🟢 nouvelles données
        new_data = request.form.to_dict()

        print("STEP2 DATA =", new_data)  # 🔍 DEBUG IMPORTANT

        # 🟢 fusion
        old_data.update(new_data)

        # 🟢 sauvegarde
        patient.data = json.dumps(old_data, ensure_ascii=False)
        db.session.commit()

        return redirect('/step3')

    return render_template('step2.html')
# ===== STEP 3 =====
@app.route('/step3', methods=['GET', 'POST'])
def step3():
    if request.method == 'POST':

        patient = Patient.query.get(session['patient_id'])

        old_data = json.loads(patient.data)
        new_data = request.form.to_dict(flat=False)

        for key, value in new_data.items():
            if isinstance(value, list):
                new_data[key] = ", ".join(value)

# remplir les champs vides
        for key in new_data:
            if not new_data[key]:
             new_data[key] = ""
        
        # دمج البيانات
        old_data.update(new_data)

        patient.data = json.dumps(old_data, ensure_ascii=False)
        patient.current_step = 2

        db.session.commit()

        return redirect('/step4')

    return render_template('step3.html')

# ===== STEP 4 =====
@app.route('/step4', methods=['GET', 'POST'])
def step4():
    if request.method == 'POST':

        patient = Patient.query.get(session['patient_id'])

        old_data = json.loads(patient.data)
        new_data = request.form.to_dict(flat=False)

        for key, value in new_data.items():
            if isinstance(value, list):
                new_data[key] = ", ".join(value)

# remplir les champs vides
        for key in new_data:
            if not new_data[key]:
             new_data[key] = ""

        # دمج البيانات
        old_data.update(new_data)

        patient.data = json.dumps(old_data, ensure_ascii=False)
        patient.current_step = 2

        db.session.commit()

        return redirect('/step5')

    return render_template('step4.html')

# ===== STEP 5 =====
@app.route('/step5', methods=['GET', 'POST'])
def step5():
    if request.method == 'POST':

        patient = Patient.query.get(session['patient_id'])

        old_data = json.loads(patient.data)
        new_data = request.form.to_dict(flat=False)

        for key, value in new_data.items():
            if isinstance(value, list):
                new_data[key] = ", ".join(value)

# remplir les champs vides
        for key in new_data:
            if not new_data[key]:
             new_data[key] = ""

        # دمج البيانات
        old_data.update(new_data)

        patient.data = json.dumps(old_data, ensure_ascii=False)
        patient.current_step = 2

        db.session.commit()

        return redirect('/step6')

    return render_template('step5.html')

# ===== STEP 6 =====
@app.route('/step6', methods=['GET', 'POST'])
def step6():

    # 🔴 تحقق من وجود patient_id
    if 'patient_id' not in session:
        return redirect('/step1')

    # ✅ تعريف patient أولاً
    patient = Patient.query.get(session['patient_id'])

    if request.method == 'POST':

        import json

        # 🟢 جلب البيانات القديمة
        old_data = json.loads(patient.data) if patient.data else {}

        # 🟢 جلب البيانات الجديدة
        new_data = request.form.to_dict(flat=False)

        for key, value in new_data.items():
            if isinstance(value, list):
                new_data[key] = ", ".join(value)

# remplir les champs vides
        for key in new_data:
            if not new_data[key]:
             new_data[key] = ""

        # 🟢 دمج البيانات
        old_data.update(new_data)

        # 🟢 حفظ
        patient.data = json.dumps(old_data, ensure_ascii=False)

        db.session.commit()

        return redirect('/result')  # أو patient_detail

    return render_template('step6.html')

# ===== RESULT (SAVE ALL DATA) =====
@app.route('/result')
def result():

    if 'patient_id' not in session:
        return redirect('/step1')

    # ✅ juste redirection
    return redirect('/patients')

# ===== VIEW ALL PATIENTS =====
@app.route('/patients')
def patients():
    all_patients = Patient.query.all()
    return render_template("patients.html", patients=all_patients)

# ===== PATIENT DETAIL =====
import json

@app.route('/patient/<int:id>')
def patient_detail(id):

    patient = Patient.query.get(id)

    import json
    saved_data = json.loads(patient.data) if patient.data else {}

    # 🟢 🔥 toutes les clés avec valeurs par défaut
    default_data = {
        "nom_enfant": "-",
        "age": "-",
        "sexe": "-",
        "adresse": "-",
        "telephone": "-",
        "date_naissance": "-",
        "numero_dossier": "-",
        # step2
        "nb_freres": "-",
        "rang": "-",
        # step3
        "grossesse": "-",
        # step4
        "langage": "-",
        # step5
        "memoire": "-",
        # step6
        "evaluation": "-"
    }
    # 🟢 fusion des données
    default_data.update(saved_data)
    print("FINAL DATA =", default_data)
    # 🧠 DEPistage
    resultats, score, conclusion = depistage_preliminaire(default_data)
    return render_template(
    "patient_detail.html",
    data=default_data,
    patient=patient,
    resultats=resultats,
    score=score,
    conclusion=conclusion
)
#============================
# ================= API PATIENTS =================
@app.route('/api/patients', methods=['GET'])
def api_patients():
    patients = Patient.query.all()

    result = []
    for p in patients:
        result.append({
            "id": p.id,
            "nom": p.nom,
            "age": p.age
        })

    return jsonify(result)
#============================
# ================= API PATIENT BY ID =================
@app.route('/api/patients/<int:id>', methods=['GET'])
def api_patient_by_id(id):
    patient = Patient.query.get(id)

    if not patient:
        return jsonify({"error": "Patient non trouvé"}), 404

    import json
    data = json.loads(patient.data) if patient.data else {}

    return jsonify({
        "id": patient.id,
        "nom": patient.nom,
        "age": patient.age,
        "data": data
    })
#===============================================

# from flask import make_response
# import pdfkit

# @app.route('/pdf/<int:id>')
# def generate_pdf_v2(id):

    patient = Patient.query.get(id)
    data = json.loads(patient.data)

    rendered = render_template(
        "patient_detail.html",
        patient=patient,
        data=data
    )

    pdf = pdfkit.from_string(rendered, False, configuration=config)

    response = make_response(pdf)
    response.headers['Content-Type'] = 'application/pdf'
    response.headers['Content-Disposition'] = f'inline; filename=rapport_{id}.pdf'

    return response#
#================================================pdf=======================
import arabic_reshaper
from bidi.algorithm import get_display
@app.route('/pdf/<int:id>')
def generate_pdf(id):

    patient = Patient.query.get(id)
    data = json.loads(patient.data)

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer)

    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont

    pdfmetrics.registerFont(TTFont('Arabic', 'fonts/Amiri-Regular.ttf'))
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

    styles = getSampleStyleSheet()

    arabic_style = ParagraphStyle(
    name='Arabic',
    fontName='Arabic',
    fontSize=12,
    leading=14
)
    elements = []

    def fix_arabic(text):
        reshaped = arabic_reshaper.reshape(text)
        return get_display(reshaped)

    def add(title, key):
        value = data.get(key) or "-"
        text = f"{title}: {value}"
        text = fix_arabic(text)
        elements.append(Paragraph(text, arabic_style))

    # ===== TITLE =====
    elements.append(Paragraph(fix_arabic("🧠 تقرير تشخيص اضطرابات التعلم"), arabic_style))
    elements.append(Spacer(1, 15))

    # ===== STEP 1 =====
    elements.append(Paragraph(fix_arabic("أولا: المعلومات الإدارية"), arabic_style))
    add("رقم الملف", "numero_dossier")
    add("اسم الطفل", "nom_enfant")
    add("العمر", "age")
    add("الجنس", "sexe")
    add("العنوان", "adresse")
    add("الهاتف", "telephone")
    elements.append(Spacer(1, 10))

    # ===== STEP 2 =====
    elements.append(Paragraph(fix_arabic("ثانيا: التاريخ العائلي"), arabic_style))
    add("عدد أفراد الأسرة", "nombre_famille")
    add("ترتيب الطفل", "ordre_enfant")
    add("تعليم الأب", "education_pere")
    add("تعليم الأم", "education_mere")
    elements.append(Spacer(1, 10))

    # ===== STEP 3 =====
    elements.append(Paragraph(fix_arabic("ثالثا: التطور الحسي الحركي"), arabic_style))
    add("الحمل", "grossesse")
    add("نوع الولادة", "type_naissance")
    add("تأخر لغوي", "retard_langage")
    elements.append(Spacer(1, 10))

    # ===== STEP 4 =====
    elements.append(Paragraph(fix_arabic("رابعا: التاريخ الطبي"), arabic_style))
    add("أمراض", "maladie")
    add("استشفاء", "hospitalisation")
    add("أدوية", "medicaments")
    elements.append(Spacer(1, 10))

    # ===== STEP 5 =====
    elements.append(Paragraph(fix_arabic("خامسا: سبب الإحالة"), arabic_style))
    add("مصدر الإحالة", "referral")
    add("الذاكرة", "mem1")
    add("اللغة", "lang1")
    elements.append(Spacer(1, 10))

    # ===== STEP 6 =====
    elements.append(Paragraph(fix_arabic("سادسا: الأداء المدرسي"), arabic_style))
    add("المستوى الدراسي", "current_level")
    add("الصعوبات", "difficulty")
    add("سلوك القسم", "class_behavior")
    elements.append(Spacer(1, 10))

    # ===== BUILD =====
    doc.build(elements)

    buffer.seek(0)

    return send_file(buffer, as_attachment=True, download_name="rapport.pdf", mimetype='application/pdf')
# ================= RUN =================
if __name__ == "__main__":
    with app.app_context():
        db.create_all()

    #====app.run(debug=True)
    app.run(host="0.0.0.0", port=5000, debug=True)


#===if __name__ == "__main__":
    #====app.run(host="0.0.0.0", port=5000)
