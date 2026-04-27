from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()

class Certificado(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nome_arquivo = db.Column(db.String(200), nullable=False)
    nome_participante = db.Column(db.String(200))
    curso = db.Column(db.String(300))
    carga_horaria = db.Column(db.String(50))
    texto_extraido = db.Column(db.Text)
    data_processamento = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'nome_arquivo': self.nome_arquivo,
            'nome_participante': self.nome_participante,
            'curso': self.curso,
            'carga_horaria': self.carga_horaria,
            'data_processamento': self.data_processamento.strftime('%d/%m/%Y %H:%M')
        }