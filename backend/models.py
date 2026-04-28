from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()

class Certificado(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nome_arquivo = db.Column(db.String(200), nullable=False)
    nome_participante = db.Column(db.String(200), nullable=True)
    curso = db.Column(db.String(300), nullable=True)
    carga_horaria = db.Column(db.String(50), nullable=True)
    texto_extraido = db.Column(db.Text, nullable=True)
    data_processamento = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'nome_arquivo': self.nome_arquivo,
            'nome_participante': self.nome_participante or '',
            'curso': self.curso or '',
            'carga_horaria': self.carga_horaria or '',
            'data_processamento': self.data_processamento.strftime('%d/%m/%Y %H:%M') if self.data_processamento else ''
        }

    def __repr__(self):
        return f'<Certificado {self.id} - {self.nome_participante}>'