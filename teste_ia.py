import google.generativeai as genai

# Substitua pela sua chave real
API_KEY = "AIzaSyBcAll9nOnSfSSnX5WJhguTjmDpC7IceJM"  

genai.configure(api_key=API_KEY)
model = genai.GenerativeModel('gemini-1.5-flash')
response = model.generate_content("Explique o que é um certificado em uma frase.")

print("✅ Conexão OK")
print("Resposta:", response.text)