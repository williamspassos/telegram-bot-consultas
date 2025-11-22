
# Deploy no Render - Bot Telegram

Este pacote contém tudo o que você precisa para hospedar seu bot no Render.

## 📌 Arquivos incluídos
- bot.py — seu bot
- requirements.txt — dependências
- Procfile — define o processo worker
- startup.sh — inicia o bot
- README.md — instruções

---

## 🚀 Como fazer deploy no Render

### 1. Crie uma conta no Render
Acesse: https://render.com

### 2. Crie um novo repositório no GitHub
Envie o conteúdo deste ZIP para um repositório, por exemplo:
```
telegram-bot-consultas
```

### 3. No Render:
- Clique em **New → Web Service**
- Conecte sua conta do GitHub
- Escolha o repositório enviado

### 4. Configure assim:

- **Environment:** `Python 3`
- **Build Command:**  
  ```
  pip install -r requirements.txt
  ```
- **Start Command:**  
  ```
  sh startup.sh
  ```

### 5. Clique em Deploy e aguarde

Seu bot ficará rodando 24h, mesmo com o terminal fechado!

### ❗ IMPORTANTE
Este bot usa *polling* e precisa ser criado como **Worker**, não como Web Service**.

Se o Render pedir tipo de serviço:
👉 Escolha **Background Worker**

---

Pronto! Seu bot estará funcionando sem parar.

Se quiser que eu crie seu repositório GitHub automaticamente e gere o deploy mais rápido, posso fazer isso também!
