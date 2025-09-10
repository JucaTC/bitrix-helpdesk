# app.py
import os
from flask import Flask, request, jsonify
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from dotenv import load_dotenv

load_dotenv()  # carrega .env em dev local

app = Flask(__name__)

# Config via env
SMTP_HOST = os.getenv("SMTP_HOST")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER = os.getenv("SMTP_USER")
SMTP_PASS = os.getenv("SMTP_PASS")
SENDER_EMAIL = os.getenv("SENDER_EMAIL", SMTP_USER)
HELPDESK_EMAIL = os.getenv("HELPDESK_EMAIL", "helpdesk.ti@seudominio.com")
SECRET_TOKEN = os.getenv("SECRET_TOKEN", "")

def send_email(client_email, subject, body):
    msg = MIMEMultipart()
    msg["From"] = SENDER_EMAIL
    msg["To"] = HELPDESK_EMAIL
    if client_email:
        msg["Cc"] = client_email
        msg["Reply-To"] = client_email
    msg["Subject"] = subject or "(sem assunto)"
    msg.attach(MIMEText(body or "", "plain"))

    recipients = [HELPDESK_EMAIL]
    if client_email:
        recipients.append(client_email)

    server = smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=20)
    server.starttls()
    server.login(SMTP_USER, SMTP_PASS)
    server.sendmail(SENDER_EMAIL, recipients, msg.as_string())
    server.quit()


@app.route("/bitrix-handler", methods=["POST"])
def bitrix_handler():
    # Opcional: checar token via query param ?token=xxx ou header
    token = request.args.get("token", "")
    if SECRET_TOKEN and token != SECRET_TOKEN:
        return jsonify({"error": "invalid token"}), 401

    # Aceita JSON ou form-data
    data = request.get_json(silent=True) or request.form.to_dict()

    # Ajuste os nomes conforme o que o seu bot envia no body
    # Exemplo: { "email": "...", "assunto": "...", "solicitacao": "..." }
    client_email = data.get("email") or data.get("email_cliente") or data.get("from")
    subject = data.get("assunto") or data.get("subject")
    solicitacao = data.get("solicitacao") or data.get("descricao") or data.get("message")

    if not solicitacao:
        return jsonify({"status": "error", "message": "campo 'solicitacao' faltando"}), 400

    try:
        send_email(client_email, subject, solicitacao)
        return jsonify({"status": "ok", "message": "e-mail enviado"})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "5000")))
