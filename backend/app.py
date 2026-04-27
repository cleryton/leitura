import os
import re
import uuid
from flask import Flask, request, jsonify, render_template, send_from_directory
from flask_cors import CORS
from werkzeug.utils import secure_filename
from pdf2image import convert_from_path
import easyocr
from models import db, Certificado
from rapidfuzz import fuzz
import google.generativeai as genai

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "AIzaSyBcAll9nOnSfSSnX5WJhguTjmDpC7IceJM")
genai.configure(api_key=GEMINI_API_KEY)
gemini_model = genai.GenerativeModel('gemini-1.5-flash')
app = Flask(__name__, 
            static_folder='../frontend/static',
            template_folder='../frontend/templates')
CORS(app)

basedir = os.path.abspath(os.path.dirname(__file__))
app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{os.path.join(basedir, "instance", "certificados.db")}'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = os.path.join(basedir, 'uploads')
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(os.path.join(basedir, 'instance'), exist_ok=True)

db.init_app(app)
with app.app_context():
    db.create_all()
    print("✅ Banco de dados SQLite criado/verificado")

print("🔄 Carregando EasyOCR...")
reader = easyocr.Reader(['pt', 'en'], gpu=False)
print("✅ EasyOCR pronto.")

# ---------- Funções de extração (mesmas de antes) ----------
def extrair_texto_pdf(caminho):
    imagens = convert_from_path(caminho, first_page=1, last_page=1)
    if not imagens:
        return ""
    temp_img = os.path.join(app.config['UPLOAD_FOLDER'], f"temp_{uuid.uuid4().hex}.png")
    imagens[0].save(temp_img, 'PNG')
    texto = " ".join(reader.readtext(temp_img, detail=0, paragraph=True))
    os.remove(temp_img)
    return texto

def extrair_texto_imagem(caminho):
    return " ".join(reader.readtext(caminho, detail=0, paragraph=True))

def extrair_campos(texto):
    campos = {"nome_participante": "", "curso": "", "carga_horaria": ""}
    padroes_nome = [
        r'(?:certificamos que|certifica que|concluiu com êxito)\s+([A-Z][a-zçãáíóúâêô]+(?:\s+[A-Z][a-zçãáíóúâêô]+)+)',
        r'(?:nome|participante)[:\s]+([A-Z][a-zçãáíóúâêô]+(?:\s+[A-Z][a-zçãáíóúâêô]+)+)'
    ]
    for p in padroes_nome:
        m = re.search(p, texto, re.IGNORECASE)
        if m:
            campos["nome_participante"] = m.group(1).strip()
            break
    padroes_curso = [
        r'(?:curso|treinamento|capacitação)[:\s]+([^\n.,!;]+)',
        r'concluiu o curso de\s+([^\n.,!;]+)'
    ]
    for p in padroes_curso:
        m = re.search(p, texto, re.IGNORECASE)
        if m:
            campos["curso"] = m.group(1).strip()
            break
    m = re.search(r'(\d+)\s*h(?:oras?)?', texto, re.IGNORECASE)
    if m:
        campos["carga_horaria"] = m.group(1) + " horas"
    return campos

def processar_arquivo(caminho):
    ext = os.path.splitext(caminho)[1].lower()
    texto = extrair_texto_pdf(caminho) if ext == '.pdf' else extrair_texto_imagem(caminho)
    if len(texto.strip()) < 10:
        return None, "Texto insuficiente extraído."
    return extrair_campos(texto), texto

# ---------- Rotas da API ----------
@app.route('/api/upload', methods=['POST'])
def upload():
    if 'certificado' not in request.files:
        return jsonify({'erro': 'Nenhum arquivo enviado'}), 400
    file = request.files['certificado']
    if file.filename == '':
        return jsonify({'erro': 'Arquivo sem nome'}), 400
    ext = file.filename.rsplit('.', 1)[-1].lower()
    if ext not in ['png', 'jpg', 'jpeg', 'pdf']:
        return jsonify({'erro': 'Formato não suportado'}), 400

    nome_seguro = secure_filename(f"{uuid.uuid4().hex}.{ext}")
    caminho = os.path.join(app.config['UPLOAD_FOLDER'], nome_seguro)
    file.save(caminho)

    try:
        campos, texto = processar_arquivo(caminho)
        if campos is None:
            return jsonify({'erro': texto}), 400
        cert = Certificado(
            nome_arquivo=file.filename,
            nome_participante=campos['nome_participante'],
            curso=campos['curso'],
            carga_horaria=campos['carga_horaria'],
            texto_extraido=texto[:1000]
        )
        db.session.add(cert)
        db.session.commit()
        return jsonify(cert.to_dict()), 201
    except Exception as e:
        return jsonify({'erro': str(e)}), 500
    finally:
        if os.path.exists(caminho):
            os.remove(caminho)

@app.route('/api/ia', methods=['POST'])
def consultar_ia():
    data = request.json
    pergunta = data.get('pergunta', '')
    if not pergunta:
        return jsonify({'erro': 'Envie uma pergunta'}), 400
    try:
        response = gemini_model.generate_content(pergunta)
        return jsonify({'resposta': response.text})
    except Exception as e:
        return jsonify({'erro': str(e)}), 500

@app.route('/api/certificados', methods=['GET'])
def listar():
    certs = Certificado.query.order_by(Certificado.data_processamento.desc()).all()
    return jsonify([c.to_dict() for c in certs])

@app.route('/api/certificado/<int:id>', methods=['GET'])
def obter(id):
    cert = Certificado.query.get_or_404(id)
    return jsonify(cert.to_dict())

@app.route('/api/validar', methods=['POST'])
def validar():
    data = request.json
    cert_id = data.get('certificado_id')
    curso_esperado = data.get('curso_esperado')
    if not cert_id or not curso_esperado:
        return jsonify({'erro': 'Dados incompletos'}), 400
    cert = Certificado.query.get(cert_id)
    if not cert:
        return jsonify({'erro': 'Certificado não encontrado'}), 404
    curso_extraido = cert.curso or ""
    sim = fuzz.ratio(curso_esperado.lower(), curso_extraido.lower())    compativel = sim >= 0.6
    return jsonify({
        'id': cert.id,
        'curso_extraido': curso_extraido,
        'curso_esperado': curso_esperado,
        'similaridade': round(sim * 100, 1),
        'compativel': compativel
    })

# ---------- Rotas para servir o frontend ----------
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/resultado.html')
def resultado():
    return render_template('resultado.html')

@app.route('/validar.html')
def validar_page():
    return render_template('validar.html')

@app.route('/static/<path:filename>')
def serve_static(filename):
    return send_from_directory(app.static_folder, filename)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)