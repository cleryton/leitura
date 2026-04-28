import os
import google.generativeai as genai

# Tenta obter a chave da variável de ambiente (mais seguro)
API_KEY = os.environ.get("GEMINI_API_KEY", "AIzaSyBcAll9nOnSfSSnX5WJhguTjmDpC7IceJM")

genai.configure(api_key=API_KEY)

# Modelo mais recente e estável
model = genai.GenerativeModel('gemini-1.5-flash')

try:
    response = model.generate_content("Explique o que é um certificado em uma frase.")
    print("✅ Conexão OK")
    print("Resposta:", response.text)
except Exception as e:
    print("❌ Erro:", e)