import logging
import requests
import json
import io
import os
import re  # Biblioteca para contar números e validar padrões
from datetime import datetime, timedelta
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes, CallbackQueryHandler

# ======================================
# CONFIGURAÇÕES GERAIS
# ======================================
TELEGRAM_TOKEN = "8457036474:AAFxpolyUwm7XLylMNimvHJ7cmgZlWrkxSg"
DONO_USERNAME = "@Will27br"

# 🔴 SEU ID DE DONO (Substitua se mudar de conta)
ID_DONO = 1106109926 

IMAGEM_MENU = "https://i.postimg.cc/hvH4tDBt/eb79d742-6e05-4e45-9958-cb22b14a84d7.jpg"

# Nomes dos arquivos de banco de dados
ARQUIVO_USERS = "users.json"
ARQUIVO_GRUPOS = "groups.json"
ARQUIVO_AUTORIZADOS = "autorizados.json"

logging.basicConfig(
    format="%(asctime)s - %(levelname)s - %(message)s",
    level=logging.INFO
)

# ======================================
# SISTEMA DE AUTORIZAÇÃO (VIP)
# ======================================
def carregar_autorizados():
    if not os.path.exists(ARQUIVO_AUTORIZADOS):
        return {}
    try:
        with open(ARQUIVO_AUTORIZADOS, 'r', encoding='utf-8') as f:
            return json.load(f)
    except:
        return {}

def salvar_autorizacao(id_alvo, dias):
    dados = carregar_autorizados()
    try:
        agora = datetime.now()
        # Calcula a data de validade
        validade = (agora + timedelta(days=int(dias))).strftime("%Y-%m-%d %H:%M:%S")
        inicio = agora.strftime("%Y-%m-%d %H:%M:%S")
        
        dados[str(id_alvo)] = {
            "validade": validade,
            "data_inicio": inicio, # Salva quando o plano foi feito
            "ativo": True
        }
        
        with open(ARQUIVO_AUTORIZADOS, 'w', encoding='utf-8') as f:
            json.dump(dados, f, indent=4, ensure_ascii=False)
        return validade
    except Exception as e:
        logging.error(f"Erro ao salvar vip: {e}")
        return None

def remover_autorizacao(id_alvo):
    """Remove um ID da lista de autorizados"""
    dados = carregar_autorizados()
    id_str = str(id_alvo)
    
    if id_str in dados:
        del dados[id_str]
        try:
            with open(ARQUIVO_AUTORIZADOS, 'w', encoding='utf-8') as f:
                json.dump(dados, f, indent=4, ensure_ascii=False)
            return True
        except Exception as e:
            logging.error(f"Erro ao remover vip: {e}")
            return False
    return False

def verificar_acesso(user_id, chat_id):
    # 1. O Dono sempre tem acesso
    if user_id == ID_DONO:
        return True

    dados = carregar_autorizados()
    agora = datetime.now()

    # 2. Verifica se o USUÁRIO (PV) está autorizado
    if str(user_id) in dados:
        info = dados[str(user_id)]
        try:
            data_validade = datetime.strptime(info["validade"], "%Y-%m-%d %H:%M:%S")
            if data_validade > agora:
                return True
        except: pass # Data invalida
    
    # 3. Verifica se o GRUPO (Chat) está autorizado
    if str(chat_id) in dados:
        info = dados[str(chat_id)]
        try:
            data_validade = datetime.strptime(info["validade"], "%Y-%m-%d %H:%M:%S")
            if data_validade > agora:
                return True
        except: pass

    return False

# ======================================
# GERENCIAMENTO DE USUÁRIOS E GRUPOS
# ======================================
def salvar_usuario(user_id, first_name):
    dados = {}
    if os.path.exists(ARQUIVO_USERS):
        try:
            with open(ARQUIVO_USERS, 'r', encoding='utf-8') as f:
                dados = json.load(f)
        except:
            dados = {}

    str_id = str(user_id)
    if str_id not in dados:
        dados[str_id] = {"nome": first_name, "data_entrada": str(datetime.now())}
        try:
            with open(ARQUIVO_USERS, 'w', encoding='utf-8') as f:
                json.dump(dados, f, indent=4, ensure_ascii=False)
            logging.info(f"Novo usuário salvo: {first_name} ({user_id})")
        except Exception as e:
            logging.error(f"Erro ao salvar user: {e}")

def salvar_grupo(chat_id, title):
    dados = {}
    if os.path.exists(ARQUIVO_GRUPOS):
        try:
            with open(ARQUIVO_GRUPOS, 'r', encoding='utf-8') as f:
                dados = json.load(f)
        except:
            dados = {}

    str_id = str(chat_id)
    # Atualiza ou cria o grupo
    if str_id not in dados:
        dados[str_id] = {"titulo": title, "data_entrada": str(datetime.now())}
        try:
            with open(ARQUIVO_GRUPOS, 'w', encoding='utf-8') as f:
                json.dump(dados, f, indent=4, ensure_ascii=False)
            logging.info(f"Novo grupo salvo: {title} ({chat_id})")
        except Exception as e:
            logging.error(f"Erro ao salvar grupo: {e}")

def contar_usuarios():
    if not os.path.exists(ARQUIVO_USERS): return 0
    try:
        with open(ARQUIVO_USERS, 'r', encoding='utf-8') as f:
            return len(json.load(f))
    except: return 0

def contar_grupos():
    if not os.path.exists(ARQUIVO_GRUPOS): return 0
    try:
        with open(ARQUIVO_GRUPOS, 'r', encoding='utf-8') as f:
            return len(json.load(f))
    except: return 0

# ======================================
# LISTA DE APIS
# ======================================
APIS_CPF = [
    ("serasa_2025", "https://apis-brasil.shop/apis/apiserasacpf2025.php?cpf={valor}"),
    ("bigdata_2025", "https://apis-brasil.shop/apis/apicpfbigdata2025.php?CPF={valor}"),
    ("credilink_2025", "https://apis-brasil.shop/apis/apicpfcredilink2025.php?cpf={valor}"),
    ("datasus_2025", "https://apis-brasil.shop/apis/apicpfdatasus.php?cpf={valor}"),
]

APIS_NOME = [
    ("serasa_nome_2025", "https://apis-brasil.shop/apis/apiserasanome2025.php?nome={valor}")
]

APIS_EMAIL = [
    ("serasa_email_2025", "https://apis-brasil.shop/apis/apiserasaemail2025.php?email={valor}")
]

APIS_TELEFONE = [
    ("credilink_telefone_2025", "https://apis-brasil.shop/apis/apitelcredilink2025.php?telefone={valor}")
]

APIS_PLACA = [
    ("credauto", "https://apis-brasil.shop/apis/credauto.php?placa={valor}"),
]

# 🏢 API DE CNPJ (RAIS 2019 - Lista de Funcionários)
APIS_CNPJ = [
    ("rais_2019", "https://apis-brasil.shop/apis/apicnpj35rais2019.php?cnpj={valor}")
]

# ======================================
# FUNÇÕES AUXILIARES E FORMATAÇÃO
# ======================================
def formatar_data(data_str):
    if not data_str or str(data_str) in ["None", "null", "", "False"]:
        return "—"
    try:
        # Tenta formato YYYY-MM-DD (padrão da API RAIS)
        data_limpa = str(data_str).split()[0] 
        if "-" in data_limpa:
            parts = data_limpa.split("-")
            if len(parts) == 3:
                return f"{parts[2]}/{parts[1]}/{parts[0]}"
        return data_limpa
    except:
        return data_str

def formatar_cpf(cpf):
    if not cpf: return "—"
    c = str(cpf).replace(".", "").replace("-", "").strip()
    c = c.zfill(11)
    if len(c) != 11: return cpf
    return f"{c[:3]}.{c[3:6]}.{c[6:9]}-{c[9:]}"

def formatar_cnpj_str(cnpj):
    if not cnpj: return "—"
    c = str(cnpj).replace(".", "").replace("-", "").replace("/", "").strip()
    c = c.zfill(14)
    if len(c) != 14: return cnpj
    return f"{c[:2]}.{c[2:5]}.{c[5:8]}/{c[8:12]}-{c[12:]}"

def formatar_moeda(valor):
    if not valor or str(valor) in ["None", "null", "0", "", "False"]: return "—"
    try:
        val = float(str(valor).replace(",", "."))
        return f"R$ {val:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    except:
        return f"R$ {valor}"

def formatar_bool_sim_nao(valor):
    v = str(valor).upper().strip()
    if v in ['TRUE', '1', 'S', 'SIM', 'Y', 'YES']: return "Sim"
    if v in ['FALSE', '0', 'N', 'NAO', 'NÃO', 'NO']: return "Não"
    return "—"

def formatar_telefone_str(num_str):
    n = str(num_str).strip().replace(" ", "").replace("-", "")
    if not n.isdigit(): return num_str
    if len(n) == 11:
        return f"({n[:2]}) {n[2:7]}-{n[7:]}"
    elif len(n) == 10:
        return f"({n[:2]}) {n[2:6]}-{n[6:]}"
    return n

def limpar_json(texto_bruto):
    texto_bruto = texto_bruto.strip()
    # Remove avisos comuns antes do JSON se houver
    if "Aviso:" in texto_bruto:
        try:
            # Tenta achar onde começa o JSON ( [ ou { )
            idx_obj = texto_bruto.find('{')
            idx_arr = texto_bruto.find('[')
            inicio = -1
            if idx_obj != -1 and idx_arr != -1: inicio = min(idx_obj, idx_arr)
            elif idx_obj != -1: inicio = idx_obj
            elif idx_arr != -1: inicio = idx_arr
            
            if inicio != -1:
                texto_bruto = texto_bruto[inicio:]
        except: pass

    try:
        return json.loads(texto_bruto)
    except json.JSONDecodeError:
        pass
    
    # Tentativa de limpeza extra
    idx_obj = texto_bruto.find('{')
    idx_arr = texto_bruto.find('[')
    inicio = -1
    if idx_obj != -1 and idx_arr != -1:
        inicio = min(idx_obj, idx_arr)
    elif idx_obj != -1:
        inicio = idx_obj
    elif idx_arr != -1:
        inicio = idx_arr
    
    if inicio != -1:
        try:
            return json.loads(texto_bruto[inicio:])
        except json.JSONDecodeError:
            pass
    return None

# ======================================
# FORMATAÇÕES DE RELATÓRIOS
# ======================================
def formatar_relatorio_telefone(obj):
    if isinstance(obj, list) and len(obj) > 0: root = obj[0]
    elif isinstance(obj, dict): root = obj
    else: return ""

    dados_pessoais = {}
    telefones_internos_raw = []
    telefones_externos_objs = []
    enderecos = []

    if "dados_internos" in root or "dados_api_externa" in root:
        di = root.get("dados_internos") or {}
        de = root.get("dados_api_externa") or {}
        if di: dados_pessoais = di
        elif "DADOS" in de: dados_pessoais = de["DADOS"]
        telefones_internos_raw = di.get("TELEFONES", [])
        telefones_externos_objs = de.get("TELEFONE", [])
        enderecos = de.get("ENDERECOS", [])
        if not enderecos and "CIDADE" in di:
            enderecos = [{"CIDADE": di.get("CIDADE"), "UF": di.get("UF"), "BAIRRO": di.get("BAIRRO", "—")}]
    else:
        if "DADOS" in root:
            if isinstance(root["DADOS"], list) and len(root["DADOS"]) > 0: dados_pessoais = root["DADOS"][0]
            elif isinstance(root["DADOS"], dict): dados_pessoais = root["DADOS"]
        if not dados_pessoais: dados_pessoais = root
        telefones_externos_objs = root.get("TELEFONE", [])
        if not telefones_externos_objs and "TELEFONES" in root:
             temp_list = root["TELEFONES"]
             if temp_list and isinstance(temp_list[0], str): telefones_internos_raw = temp_list
             else: telefones_externos_objs = temp_list
        enderecos = root.get("ENDERECOS", [])

    cidade = "—"
    uf = "—"
    if enderecos and isinstance(enderecos, list) and len(enderecos) > 0:
        cidade = enderecos[0].get("CIDADE", "—")
        uf = enderecos[0].get("UF", "—")
    if cidade == "—": cidade = dados_pessoais.get("CIDADE", "—")
    if uf == "—": uf = dados_pessoais.get("UF", "—")

    lista_interna_fmt = []
    lista_externa_fixo = []
    lista_externa_movel = []
    lista_unificada_nums = []

    if telefones_internos_raw:
        for num in telefones_internos_raw:
            fmt = formatar_telefone_str(str(num))
            lista_interna_fmt.append(f"📱 {fmt}")
            lista_unificada_nums.append(fmt)

    if telefones_externos_objs:
        for tel in telefones_externos_objs:
            ddd = str(tel.get("DDD", "")).strip()
            numero = str(tel.get("TELEFONE", "")).strip()
            classificacao = tel.get("CLASSIFICACAO", "")
            tipo = str(tel.get("TIPO_TELEFONE", ""))
            if not numero: continue
            numero_full = f"({ddd}) {numero}"
            linha = f"{numero_full}"
            if classificacao: linha += f" — Classificação {classificacao}"
            is_movel = tipo == '3' or (len(numero) >= 9 and numero.startswith('9'))
            if is_movel: lista_externa_movel.append(f"📱 {linha}")
            else: lista_externa_fixo.append(f"☎️ {linha}")
            lista_unificada_nums.append(numero_full)

    lista_unificada_nums = sorted(list(set(lista_unificada_nums)))

    txt = f"🔎 CONSULTA TELEFONE – CPF {formatar_cpf(dados_pessoais.get('CPF', ''))}\n"
    txt += f"👤 Nome: {dados_pessoais.get('NOME', '—')}\n\n"
    txt += f"📍 Cidade: {cidade} – {uf}\n"
    txt += "📱 TELEFONES (DADOS INTERNOS)\n🔥 Telefones mais recentes e prováveis ativos:\n\n"
    txt += ("\n".join(lista_interna_fmt) + "\n") if lista_interna_fmt else "Nenhum dado interno.\n"
    txt += "\n☎️ TELEFONES (API EXTERNA – SERASA)\n"
    if lista_externa_fixo: txt += "Telefones Fixos:\n" + "\n".join(lista_externa_fixo) + "\n"
    if lista_externa_movel: txt += "Telefones Celulares:\n" + "\n".join(lista_externa_movel) + "\n"
    if not lista_externa_fixo and not lista_externa_movel: txt += "Nenhum telefone externo encontrado.\n"
    txt += "\n🔥 LISTA FINAL UNIFICADA\n"
    finais_cel = [n for n in lista_unificada_nums if len(n.replace(' ', '').replace('(', '').replace(')', '').replace('-', '')) >= 11]
    finais_fix = [n for n in lista_unificada_nums if len(n.replace(' ', '').replace('(', '').replace(')', '').replace('-', '')) < 11]
    if finais_cel: txt += "📱 Celulares (provável uso + internos + externos)\n" + "\n".join([f"{n}" for n in finais_cel]) + "\n"
    if finais_fix: txt += "☎️ Fixos\n" + "\n".join([f"{n}" for n in finais_fix]) + "\n"
    return txt

def formatar_relatorio_email(obj):
    if isinstance(obj, list) and len(obj) > 0: root = obj[0]
    elif isinstance(obj, dict): root = obj
    else: return "" 
    email_meta = root.get("EMAIL", root) if isinstance(root.get("EMAIL"), dict) else root
    dados_pessoais = {}
    if "DADOS" in root:
        if isinstance(root["DADOS"], list) and len(root["DADOS"]) > 0: dados_pessoais = root["DADOS"][0]
        elif isinstance(root["DADOS"], dict): dados_pessoais = root["DADOS"]
    if not dados_pessoais and "NOME" in root: dados_pessoais = root

    telefones = root.get("TELEFONE", [])
    enderecos = root.get("ENDERECOS", [])
    
    txt = "📧 EMAIL – Informações Completas\n"
    txt += f"✉️ E-mail: {email_meta.get('EMAIL', root.get('EMAIL', '—'))}\n\n"
    if email_meta.get('CONTATOS_ID'): txt += f"🆔 Contato ID: {email_meta.get('CONTATOS_ID')}\n"
    txt += f"🟩 Qualidade (Score): {email_meta.get('EMAIL_SCORE') or email_meta.get('QUALIDADE') or '—'}\n"
    txt += f"👤 Pessoal: {formatar_bool_sim_nao(email_meta.get('EMAIL_PESSOAL') or email_meta.get('PESSOAL'))}\n"
    txt += f"🔁 Duplicado: {formatar_bool_sim_nao(email_meta.get('EMAIL_DUPLICADO') or email_meta.get('DUPLICADO'))}\n"
    txt += f"🚫 Blacklist: {formatar_bool_sim_nao(email_meta.get('BLACKLIST'))}\n"
    txt += f"🧩 Estrutura: {email_meta.get('ESTRUTURA', '—')}\n"
    txt += f"🔒 Status Verificação: {email_meta.get('STATUS_VT') or email_meta.get('STATUS') or '—'}\n"
    txt += f"🌐 Domínio: {email_meta.get('DOMINIO', '—')}\n"
    if email_meta.get('MAPAS'): txt += f"🗺️ Mapas: {email_meta.get('MAPAS')}\n"
    if email_meta.get('PESO'): txt += f"⚖️ Peso: {email_meta.get('PESO')}\n"
    txt += f"🗓️ Inclusão: {formatar_data(email_meta.get('DT_INCLUSAO'))}\n"

    txt += "\n🧬 DADOS PESSOAIS\n"
    txt += f"👤 Nome: {dados_pessoais.get('NOME', '—')}\n"
    txt += f"🧾 CPF: {formatar_cpf(dados_pessoais.get('CPF', ''))}\n"
    sexo = dados_pessoais.get('SEXO', '')
    txt += f"🚹 Sexo: {'Masculino' if sexo=='M' else 'Feminino' if sexo=='F' else sexo}\n"
    txt += f"🎂 Nasc.: {formatar_data(dados_pessoais.get('NASC', ''))}\n"
    if dados_pessoais.get('NOME_MAE'): txt += f"👩‍👦 Mãe: {dados_pessoais.get('NOME_MAE')}\n"
    txt += f"⚠️ Situação Cadastral: {dados_pessoais.get('CD_SIT_CAD', '—')}\n"
    txt += f"💰 Renda: {formatar_moeda(dados_pessoais.get('RENDA'))}\n"

    txt += "\n☎️ TELEFONES\n"
    if not telefones: txt += "❌ Nenhum telefone encontrado\n"
    else:
        fixos, moveis = [], []
        for tel in telefones:
            tipo = str(tel.get('TIPO_TELEFONE', ''))
            num = str(tel.get('TELEFONE', ''))
            is_movel = tipo == '3' or (len(num) >= 9 and num.startswith('9'))
            linha = f"({tel.get('DDD')}) {tel.get('TELEFONE')}"
            if tel.get('CLASSIFICACAO'): linha += f" — Classificação {tel.get('CLASSIFICACAO')}"
            if is_movel: moveis.append(f"📱 {linha}")
            else: fixos.append(f"📞 {linha}")
        if fixos: txt += "Telefones fixos:\n" + "\n".join(fixos) + "\n"
        if moveis: txt += "\nTelefones móveis:\n" + "\n".join(moveis) + "\n"

    txt += "\n🏠 ENDEREÇOS (Histórico Completo)\n"
    if not enderecos: txt += "❌ Nenhum endereço encontrado\n"
    else:
        for end in enderecos:
            logr = f"{end.get('LOGR_TIPO', '')} {end.get('LOGR_NOME', '')}, {end.get('LOGR_NUMERO', '')}"
            txt += f"📍 {logr} - {end.get('CIDADE', '')}/{end.get('UF', '')}\n"
            txt += "-----------------------------\n"
    return txt

def formatar_relatorio_completo(obj, tipo_consulta):
    dados = obj.get("DADOS", {})
    emails = obj.get("EMAIL", [])
    telefones = obj.get("TELEFONE", [])
    enderecos = obj.get("ENDERECOS", [])
    
    sexo = dados.get("SEXO", "")
    if sexo == "M": sexo = "Masculino"
    elif sexo == "F": sexo = "Feminino"

    txt = f"🔎 RESULTADO DA CONSULTA — {tipo_consulta}\n"
    txt += "🧬 DADOS PRINCIPAIS\n"
    if dados.get('CONTATOS_ID'): txt += f"🆔 Contato ID: {dados.get('CONTATOS_ID')}\n"
    txt += f"🧾 CPF: {formatar_cpf(dados.get('CPF', ''))}\n"
    txt += f"👤 Nome: {dados.get('NOME', '—')}\n"
    txt += f"🚹 Sexo: {'Masculino' if sexo=='M' else 'Feminino' if sexo=='F' else sexo}\n"
    txt += f"🎂 Nascimento: {formatar_data(dados.get('NASC', ''))}\n"
    if dados.get('CADASTRO_ID'): txt += f"📄 Cadastro ID: {dados.get('CADASTRO_ID')}\n"
    txt += f"⚠️ Situação Cadastral: {dados.get('CD_SIT_CAD', '—')}\n"
    txt += f"📅 Atualização Situação: {formatar_data(dados.get('DT_SIT_CAD', ''))}\n"
    txt += f"💰 Renda Informada: {formatar_moeda(dados.get('RENDA', ''))}\n"
    mosaic = dados.get('CD_MOSAIC', '')
    if mosaic: txt += f"🧩 Mosaic: {mosaic} (Novo: {dados.get('CD_MOSAIC_NOVO','')} / Sec: {dados.get('CD_MOSAIC_SECUNDARIO','')})\n"
    txt += f"📈 Faixa de Renda: {dados.get('FAIXA_RENDA_ID', '—')}\n"

    txt += "\n📧 EMAILS\n"
    if not emails: txt += "❌ Nenhum e-mail encontrado\n"
    else:
        for item in emails:
            if isinstance(item, dict): txt += f"📩 {item.get('EMAIL', '—')}\n"
            else: txt += f"📩 {item}\n"

    txt += "\n☎️ TELEFONES\n"
    if not telefones: txt += "❌ Nenhum telefone encontrado\n"
    else:
        for tel in telefones:
            ddd = tel.get("DDD", "")
            num = tel.get("TELEFONE", "")
            txt += f"📞 ({ddd}) {num}\n"
            if tel.get('CLASSIFICACAO'): txt += f"📄 Classificação: {tel.get('CLASSIFICACAO')}\n"
            txt += "\n"

    txt += "🏠 ENDEREÇOS\n"
    if not enderecos: txt += "❌ Nenhum endereço encontrado\n"
    else:
        for end in enderecos:
            logr = f"{end.get('LOGR_TIPO', '')} {end.get('LOGR_NOME', '')}, {end.get('LOGR_NUMERO', '')}"
            txt += f"📍 {logr} - {end.get('CIDADE', '')}/{end.get('UF', '')}\n"
            txt += "-----------------------------\n"
    return txt

def formatar_relatorio_placa(obj):
    """Formata o JSON de consulta de placa em um relatório legível."""
    
    if isinstance(obj, list) and len(obj) > 0: root = obj[0]
    elif isinstance(obj, dict): root = obj
    else: return "❌ Dados de placa não puderam ser processados."

    data = root.get('data', root) 
    
    if not data or data.get('placaNacional') is None:
         return "❌ Consulta de placa não retornou dados veiculares."

    placa_nac = data.get('placaNacional', '—')
    placa_mer = data.get('placaMercosul', '—')
    chassi = data.get('chassi', '—')
    renavam = data.get('renavam', '—')
    
    circulacao = data.get('circulacao', {})
    municipio = circulacao.get('municipio', '—')
    uf = circulacao.get('uf', '—')
    situacao = circulacao.get('situacaoVeiculo', '—')
    restricoes = data.get('restricoes', [])
    
    caract = data.get('caracteristicas', {})
    marca_modelo = caract.get('marcaModelo', '—')
    cor = caract.get('corVeiculo', '—')
    ano_fab = caract.get('anoFabricacao', '—')
    ano_mod = caract.get('anoModelo', '—')
    combustivel = caract.get('combustivel', '—')
    potencia = caract.get('potencia', '—')
    passageiros = caract.get('capacidPassageiros', '—')

    proprietario = data.get('proprietario', {})
    tipo_prop = proprietario.get('tipo', '—')
    cpf_cnpj = proprietario.get('cpfCnpj', '—')
    
    txt = f"🚗 CONSULTA VEÍCULO – PLACA **{placa_nac}**\n"
    txt += f"📅 Data da Consulta: {formatar_data(root.get('query_date', '—'))}\n"
    txt += "--------------------------------------\n"
    
    txt += "📜 DADOS DO VEÍCULO\n"
    txt += f"• Placa Antiga: `{placa_nac}`\n"
    txt += f"• Placa Mercosul: `{placa_mer}`\n"
    txt += f"• Chassi: `{chassi}`\n"
    txt += f"• Renavam: `{renavam}`\n"
    txt += f"• Situação: **{situacao}**\n"
    txt += f"• Município/UF: {municipio}/{uf}\n"
    txt += "\n"

    txt += "⚙️ CARACTERÍSTICAS\n"
    txt += f"• Marca/Modelo: {marca_modelo}\n"
    txt += f"• Cor: {cor}\n"
    txt += f"• Ano Fab/Mod: {ano_fab}/{ano_mod}\n"
    txt += f"• Combustível: {combustivel}\n"
    txt += f"• Potência: {potencia} HP\n"
    txt += f"• Passageiros: {passageiros}\n"
    txt += "\n"

    txt += "👤 PROPRIETÁRIO\n"
    if tipo_prop == 'FISICA':
        txt += f"• Tipo: **Pessoa Física**\n"
        txt += f"• CPF: {formatar_cpf(cpf_cnpj)}\n"
    elif tipo_prop == 'JURIDICA':
        txt += f"• Tipo: **Pessoa Jurídica**\n"
        txt += f"• CNPJ: {cpf_cnpj}\n"
    else:
        txt += f"• Tipo: {tipo_prop}\n"
    
    txt += "\n⚠️ RESTRIÇÕES\n"
    if restricoes and len(restricoes) > 0:
        txt += "\n".join([f"**- {r}**" for r in restricoes])
    else:
        txt += "✅ Nenhuma restrição encontrada."
        
    return txt

def formatar_relatorio_rais(lista_dados):
    """Formata o JSON de consulta de RAIS (Lista de Funcionários)"""
    
    if not lista_dados or not isinstance(lista_dados, list):
        return "❌ Sem dados de RAIS para este CNPJ."

    # Pega dados da empresa do primeiro registro (eles se repetem)
    primeiro = lista_dados[0]
    empresa = primeiro.get('NOM_RAZAO_', '—').strip()
    cnpj_base = primeiro.get('CNPJ', '—')
    municipio = f"{primeiro.get('MUNICIPIO', '').strip()}-{primeiro.get('UF', '')}"

    txt = f"🏢 **CONSULTA RAIS (FUNCIONÁRIOS)**\n"
    txt += f"🏢 Empresa: {empresa}\n"
    txt += f"🔢 CNPJ: {formatar_cnpj_str(cnpj_base)}\n"
    txt += f"📍 Local: {municipio}\n"
    txt += f"👥 Total Registros: {len(lista_dados)}\n"
    txt += "--------------------------------------\n"

    # Iterar sobre os funcionários
    for func in lista_dados:
        nome = func.get('NOME_TRABALHADOR', '—')
        cpf = formatar_cpf(func.get('CPF', ''))
        pis = func.get('PIS', '—')
        admissao = formatar_data(func.get('ADMISSAO'))
        demissao = func.get('DEMISSAO')
        salario = formatar_moeda(func.get('SALARIO_MENSAL'))
        cbo = func.get('CBO_2002', '—')
        
        txt += f"👤 **{nome}**\n"
        txt += f"   ├ CPF: `{cpf}`\n"
        txt += f"   ├ PIS: `{pis}`\n"
        txt += f"   ├ CBO: {cbo}\n"
        txt += f"   ├ Salário: {salario}\n"
        txt += f"   └ Adm: {admissao}"
        
        if demissao:
             txt += f" | Dem: {formatar_data(demissao)}"
        
        txt += "\n\n"
    
    return txt

# ======================================
# MENUS E COMANDOS
# ======================================
def get_main_menu_keyboard(user_id):
    uid = str(user_id)
    # Embed user ID in callback data
    teclado = [
        [
            InlineKeyboardButton("🆔 CPF", callback_data=f'ajuda_cpf|{uid}'),
            InlineKeyboardButton("👤 Nome", callback_data=f'ajuda_nome|{uid}')
        ],
        [
            InlineKeyboardButton("📧 Email", callback_data=f'ajuda_email|{uid}'),
            InlineKeyboardButton("📞 Telefone", callback_data=f'ajuda_telefone|{uid}')
        ],
        # 🚗 PLACA E CNPJ LADO A LADO
        [
            InlineKeyboardButton("🚘 Placa", callback_data=f'ajuda_placa|{uid}'),
            InlineKeyboardButton("🏢 CNPJ", callback_data=f'ajuda_cnpj|{uid}')
        ],
        # BOTÃO DE COMPRA
        [
            InlineKeyboardButton("💎 COMPRE AQUI", url=f"https://t.me/{DONO_USERNAME.replace('@', '')}")
        ]
    ]
    if user_id == ID_DONO:
        teclado.append([InlineKeyboardButton("⚙️ PAINEL ADMIN", callback_data=f'admin_stats|{uid}')])
    return InlineKeyboardMarkup(teclado)

def get_back_button(user_id):
    return InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Voltar ao Menu", callback_data=f'menu_principal|{user_id}')]])

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    chat = update.effective_chat
    
    # Se for no privado, salva o usuário
    if chat.type == 'private':
        salvar_usuario(user.id, user.first_name)
    # Se for grupo ou supergrupo, salva o grupo
    elif chat.type in ['group', 'supergroup']:
        salvar_grupo(chat.id, chat.title)

    texto = f"🤖 *Bot Consultas Telegram*\n👑 SUPORTE: {DONO_USERNAME}\n\n👇 *Selecione uma opção:*"
    
    # Envia a mensagem com a foto e os botões em QUALQUER CHAT
    await update.message.reply_photo(
        photo=IMAGEM_MENU, 
        caption=texto, 
        parse_mode="Markdown", 
        reply_markup=get_main_menu_keyboard(user.id)
    )

async def users_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ID_DONO: return
    total_users = contar_usuarios()
    total_groups = contar_grupos()
    vips = len(carregar_autorizados())
    
    msg = (
        f"📊 *Estatísticas do Bot*\n\n"
        f"👥 Usuários PV: `{total_users}`\n"
        f"📢 Grupos: `{total_groups}`\n"
        f"🌟 VIPs Ativos: `{vips}`"
    )
    await update.message.reply_text(msg, parse_mode="Markdown")

async def button_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    data_full = query.data
    user_id = query.from_user.id

    if data_full.startswith('delete_'):
        try:
            if user_id == int(data_full.split('_')[1]): await query.message.delete()
            else: await query.answer("❌ Não é seu!", show_alert=True)
        except: pass
        return

    # 🔒 VERIFICAÇÃO DE PROPRIEDADE DO MENU
    action = data_full
    owner_id = None
    
    if '|' in data_full:
        try:
            action, owner_id_str = data_full.split('|')
            owner_id = int(owner_id_str)
        except:
            pass
            
    if owner_id is not None and user_id != owner_id:
        await query.answer("❌ Esse menu não é seu! Use /start para abrir o seu.", show_alert=True)
        return

    # 🔴 LÓGICA DO BOTÃO ADMIN
    if action == 'admin_stats':
        if user_id == ID_DONO:
            total = contar_usuarios()
            grps = contar_grupos()
            vips = len(carregar_autorizados())
            msg = (
                f"⚙️ *PAINEL ADMIN*\n\n"
                f"👥 *Users:* `{total}` | 📢 *Grupos:* `{grps}`\n"
                f"🌟 *VIPs:* `{vips}`\n\n"
                f"📝 *Comandos:*\n"
                f"• `/liberarpv <id> <dias>`\n"
                f"• `/liberargp <id> <dias>`\n"
                f"• `/removerpv <id>`\n"
                f"• `/removergp <id>`\n"
                f"• `/checarplano <id>`\n"
                f"• `/tmpv <msg>` (Broadcast PV)\n"
                f"• `/tmgrupo <msg>` (Broadcast Grupos)\n"
                f"• `/listausers` (Baixar JSON)\n"
            )
            await query.edit_message_caption(caption=msg, parse_mode="Markdown", reply_markup=get_back_button(user_id))
        else: await query.answer("⛔ Acesso negado.", show_alert=True)
        return

    await query.answer() 
    
    # Navegação normal
    if action == 'menu_principal':
        texto = f"🤖 *Bot Consultas Telegram*\n👑 SUPORTE: {DONO_USERNAME}\n\n👇 *Selecione uma opção:*"
        await query.edit_message_caption(caption=texto, parse_mode="Markdown", reply_markup=get_main_menu_keyboard(user_id))
    
    # ===============================================
    # MENSAGENS DE AJUDA PADRONIZADAS
    # ===============================================
    elif action == 'ajuda_cpf': 
        await query.edit_message_caption(
            caption="🆔 *Consulta CPF*\nUse: `/cpf <CPF>`\n(Digite apenas os 11 números)", 
            parse_mode="Markdown", 
            reply_markup=get_back_button(user_id)
        )
    elif action == 'ajuda_nome': 
        await query.edit_message_caption(
            caption="👤 *Consulta Nome*\nUse: `/nome <NOME>`\n(Digite o nome completo)", 
            parse_mode="Markdown", 
            reply_markup=get_back_button(user_id)
        )
    elif action == 'ajuda_email': 
        await query.edit_message_caption(
            caption="📧 *Consulta Email*\nUse: `/email <EMAIL>`\n(Ex: exemplo@gmail.com)", 
            parse_mode="Markdown", 
            reply_markup=get_back_button(user_id)
        )
    elif action == 'ajuda_telefone': 
        await query.edit_message_caption(
            caption="📞 *Consulta Tel*\nUse: `/telefone <NUMERO>`\n(DDD + Número, sem espaços)", 
            parse_mode="Markdown", 
            reply_markup=get_back_button(user_id)
        )
    elif action == 'ajuda_placa': 
        await query.edit_message_caption(
            caption="🚘 *Consulta Placa*\nUse: `/placa <PLACA>`\n(Mercosul ou Antiga, sem traços)", 
            parse_mode="Markdown", 
            reply_markup=get_back_button(user_id)
        )
    elif action == 'ajuda_cnpj': 
        await query.edit_message_caption(
            caption="🏢 *Consulta CNPJ (RAIS)*\nUse: `/cnpj <CNPJ>`\n(Digite apenas os 14 dígitos)", 
            parse_mode="Markdown", 
            reply_markup=get_back_button(user_id)
        )

# ======================================
# COMANDOS DE ADMINISTRAÇÃO
# ======================================
async def liberarpv(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ID_DONO: return # 🔴 SOMENTE DONO
    
    if len(context.args) < 2:
        await update.message.reply_text("⚠️ **Comando Incompleto!**\nUse: `/liberarpv <ID> <DIAS>`\nEx: `/liberarpv 12345678 30`", parse_mode="Markdown")
        return
    
    alvo_id = context.args[0]
    dias_str = context.args[1]

    if not dias_str.isdigit():
        await update.message.reply_text("❌ **Erro:** O valor de 'dias' deve ser apenas números.\nEx: `/liberarpv 12345678 30`", parse_mode="Markdown")
        return

    validade = salvar_autorizacao(alvo_id, dias_str)
    if validade:
        await update.message.reply_text(f"✅ **Usuário Liberado!**\n👤 ID: `{alvo_id}`\n📅 Validade: `{validade}`", parse_mode="Markdown")
    else:
        await update.message.reply_text("❌ Erro ao salvar dados.")

async def liberargp(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ID_DONO: return # 🔴 SOMENTE DONO

    if len(context.args) < 2:
        await update.message.reply_text("⚠️ **Comando Incompleto!**\nUse: `/liberargp <ID> <DIAS>`\nEx: `/liberargp -100123456 30`", parse_mode="Markdown")
        return

    alvo_id = context.args[0]
    dias_str = context.args[1]

    if not dias_str.isdigit():
        await update.message.reply_text("❌ **Erro:** O valor de 'dias' deve ser apenas números.\nEx: `/liberargp -100123456 30`", parse_mode="Markdown")
        return

    validade = salvar_autorizacao(alvo_id, dias_str)
    if validade:
        await update.message.reply_text(f"✅ **Grupo Liberado!**\n💬 ID: `{alvo_id}`\n📅 Validade: `{validade}`", parse_mode="Markdown")
    else:
        await update.message.reply_text("❌ Erro ao salvar dados.")

async def removerpv(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Remove VIP de um Usuário"""
    if update.effective_user.id != ID_DONO: return # 🔴 SOMENTE DONO
    
    if len(context.args) < 1:
        await update.message.reply_text("⚠️ Use: `/removerpv <ID>`", parse_mode="Markdown")
        return
    
    alvo_id = context.args[0]
    if remover_autorizacao(alvo_id):
        await update.message.reply_text(f"✅ **VIP Removido!**\n👤 Usuário: `{alvo_id}`", parse_mode="Markdown")
    else:
        await update.message.reply_text(f"❌ ID `{alvo_id}` não encontrado na lista de VIPs.", parse_mode="Markdown")

async def removergp(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Remove VIP de um Grupo"""
    if update.effective_user.id != ID_DONO: return # 🔴 SOMENTE DONO
    
    if len(context.args) < 1:
        await update.message.reply_text("⚠️ Use: `/removergp <ID>`", parse_mode="Markdown")
        return
    
    alvo_id = context.args[0]
    if remover_autorizacao(alvo_id):
        await update.message.reply_text(f"✅ **VIP Removido!**\n💬 Grupo: `{alvo_id}`", parse_mode="Markdown")
    else:
        await update.message.reply_text(f"❌ ID `{alvo_id}` não encontrado na lista de VIPs.", parse_mode="Markdown")

async def checarplano(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Verifica o status do plano de um usuário ou grupo"""
    if update.effective_user.id != ID_DONO: return # 🔴 SOMENTE DONO

    if len(context.args) < 1:
        await update.message.reply_text("⚠️ Use: `/checarplano <ID>`", parse_mode="Markdown")
        return

    target_id = context.args[0]
    dados = carregar_autorizados()

    if str(target_id) not in dados:
        await update.message.reply_text(f"❌ ID `{target_id}` não possui plano ativo.", parse_mode="Markdown")
        return

    info = dados[str(target_id)]
    validade_str = info.get('validade')
    data_inicio = info.get('data_inicio', 'Anterior à atualização') # Pega data inicio ou aviso se não tiver
    
    if not validade_str:
        await update.message.reply_text("❌ Erro: Data de validade corrompida.")
        return

    try:
        validade_dt = datetime.strptime(validade_str, "%Y-%m-%d %H:%M:%S")
        agora = datetime.now()
        remaining = validade_dt - agora

        if remaining.total_seconds() < 0:
            status = "🔴 Expirado"
            dias_restantes = 0
            horas_restantes = 0
        else:
            status = "🟢 Ativo"
            dias_restantes = remaining.days
            horas_restantes = remaining.seconds // 3600

        if data_inicio != 'Anterior à atualização':
             try:
                 dt_ini = datetime.strptime(data_inicio, "%Y-%m-%d %H:%M:%S")
                 data_inicio = dt_ini.strftime("%d/%m/%Y às %H:%M")
             except: pass
        
        msg = (
            f"📊 **Relatório de Plano**\n"
            f"🆔 ID: `{target_id}`\n"
            f"🏳️ Status: {status}\n\n"
            f"📅 Feito em: `{data_inicio}`\n"
            f"🏁 Vence em: `{validade_dt.strftime('%d/%m/%Y às %H:%M')}`\n\n"
            f"⏳ **Restam:** {dias_restantes} dias e {horas_restantes} horas."
        )
        await update.message.reply_text(msg, parse_mode="Markdown")

    except Exception as e:
        await update.message.reply_text(f"❌ Erro ao processar data: {e}")

async def listausers(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Envia o arquivo users.json"""
    if update.effective_user.id != ID_DONO: return # 🔴 SOMENTE DONO
    
    if not os.path.exists(ARQUIVO_USERS):
        await update.message.reply_text("📂 Arquivo `users.json` ainda não existe.", parse_mode="Markdown")
        return
        
    try:
        await update.message.reply_document(
            document=open(ARQUIVO_USERS, 'rb'),
            caption="📂 **Backup de Usuários (users.json)**",
            parse_mode="Markdown"
        )
    except Exception as e:
        await update.message.reply_text(f"❌ Erro ao enviar arquivo: {e}")

# ======================================
# COMANDOS DE TRANSMISSÃO (BROADCAST)
# ======================================
async def tmpv(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ID_DONO: return # 🔴 SOMENTE DONO
    
    mensagem = " ".join(context.args)
    if not mensagem:
        await update.message.reply_text("⚠️ Use: `/tmpv <MENSAGEM>`", parse_mode="Markdown")
        return

    if not os.path.exists(ARQUIVO_USERS):
        await update.message.reply_text("❌ Nenhum usuário registrado ainda.")
        return

    await update.message.reply_text("🚀 Iniciando transmissão para **PVs**...")
    
    sucessos = 0
    falhas = 0
    users_removidos = 0

    with open(ARQUIVO_USERS, 'r', encoding='utf-8') as f:
        users = json.load(f)

    # Cria cópia da lista para iterar
    for user_id in list(users.keys()):
        try:
            await context.bot.send_message(chat_id=int(user_id), text=mensagem, parse_mode="Markdown")
            sucessos += 1
        except Exception as e:
            falhas += 1
            # Se o erro for "Bot foi bloqueado", remove da lista
            if "Forbidden" in str(e):
                del users[user_id]
                users_removidos += 1
    
    # Atualiza a lista removendo quem bloqueou o bot
    if users_removidos > 0:
        with open(ARQUIVO_USERS, 'w', encoding='utf-8') as f:
            json.dump(users, f, indent=4, ensure_ascii=False)

    await update.message.reply_text(
        f"✅ **Transmissão PV Finalizada!**\n\n"
        f"📤 Enviados: `{sucessos}`\n"
        f"❌ Falhas: `{falhas}`\n"
        f"🗑️ Removidos (bloquearam): `{users_removidos}`",
        parse_mode="Markdown"
    )

async def tmgrupo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ID_DONO: return # 🔴 SOMENTE DONO
    
    mensagem = " ".join(context.args)
    if not mensagem:
        await update.message.reply_text("⚠️ Use: `/tmgrupo <MENSAGEM>`", parse_mode="Markdown")
        return

    if not os.path.exists(ARQUIVO_GRUPOS):
        await update.message.reply_text("❌ Nenhum grupo registrado ainda.")
        return

    await update.message.reply_text("🚀 Iniciando transmissão para **GRUPOS**...")
    
    sucessos = 0
    falhas = 0
    grupos_removidos = 0

    with open(ARQUIVO_GRUPOS, 'r', encoding='utf-8') as f:
        grupos = json.load(f)

    for chat_id in list(grupos.keys()):
        try:
            await context.bot.send_message(chat_id=int(chat_id), text=mensagem, parse_mode="Markdown")
            sucessos += 1
        except Exception as e:
            falhas += 1
            # Se o bot foi removido do grupo
            if "Forbidden" in str(e) or "Chat not found" in str(e):
                del grupos[chat_id]
                grupos_removidos += 1

    # Salva a limpeza de grupos inválidos
    if grupos_removidos > 0:
        with open(ARQUIVO_GRUPOS, 'w', encoding='utf-8') as f:
            json.dump(grupos, f, indent=4, ensure_ascii=False)

    await update.message.reply_text(
        f"✅ **Transmissão Grupos Finalizada!**\n\n"
        f"📤 Enviados: `{sucessos}`\n"
        f"❌ Falhas: `{falhas}`\n"
        f"🗑️ Removidos (kick): `{grupos_removidos}`",
        parse_mode="Markdown"
    )

# ======================================
# FUNÇÃO DE CONSULTA PRINCIPAL
# ======================================
async def consultar_arquivo(update: Update, apis: list, valor: str, tipo: str):
    user_id = update.effective_user.id
    chat_id = update.effective_chat.id

    # 🔴 VERIFICAÇÃO DE ACESSO (VIP)
    if not verificar_acesso(user_id, chat_id):
        await update.message.reply_text("⛔ **Sem permissão.**\nFale com o dono para adquirir acesso.", parse_mode="Markdown")
        return

    msg_espera = await update.message.reply_text(f"🔍 Consultando {tipo}: `{valor}`...\nAguarde...", parse_mode="Markdown")
    conteudo_final = ""
    dados_ja_processados = False 

    for nome_api, url_template in apis:
        # Se for CPF, NOME, PLACA ou CNPJ, busca o mais completo e ignora os demais.
        if dados_ja_processados and tipo in ["CPF", "NOME", "PLACA", "CNPJ"]: continue 
        url = url_template.format(valor=valor)
        try:
            r = requests.get(url, timeout=25)
            data = limpar_json(r.text)
            if data:
                if tipo == "TELEFONE":
                    if isinstance(data, list) or isinstance(data, dict):
                        relatorio = formatar_relatorio_telefone(data)
                        if relatorio:
                            conteudo_final += relatorio + "\n\n"
                            dados_ja_processados = True
                elif tipo == "EMAIL":
                    if isinstance(data, list) or isinstance(data, dict):
                        relatorio = formatar_relatorio_email(data)
                        if relatorio and "E-mail: —" not in relatorio:
                            conteudo_final += relatorio + "\n\n"
                            dados_ja_processados = True
                # 🚗 PLACA
                elif tipo == "PLACA":
                    if isinstance(data, list) or isinstance(data, dict):
                        relatorio = formatar_relatorio_placa(data)
                        if relatorio and "❌ Dados" not in relatorio and "❌ Consulta" not in relatorio:
                            conteudo_final += relatorio + "\n\n"
                            dados_ja_processados = True
                # 🏢 CNPJ (LÓGICA RAIS)
                elif tipo == "CNPJ":
                    # Verifica se é uma lista de funcionários (RAIS)
                    if isinstance(data, list) and len(data) > 0:
                        # Confirma se tem cara de RAIS
                        if "NOME_TRABALHADOR" in data[0] or "ADMISSAO" in data[0]:
                            relatorio = formatar_relatorio_rais(data)
                            if relatorio:
                                conteudo_final += relatorio + "\n\n"
                                dados_ja_processados = True
                    # Se não for lista ou for outra estrutura, tenta formatação genérica (backup)
                    elif isinstance(data, dict):
                         pass # Nenhuma formatação genérica implementada para dict de CNPJ por enquanto
                else: # CPF/NOME (Relatório Completo)
                    obj_complexo = None
                    if isinstance(data, list) and len(data) > 0 and "DADOS" in data[0]: obj_complexo = data[0]
                    elif isinstance(data, dict) and "DADOS_RELACIONADOS" in data: obj_complexo = data["DADOS_RELACIONADOS"]["DADOS"][0]
                    elif isinstance(data, dict) and "DADOS" in data: obj_complexo = data
                    if obj_complexo:
                        relatorio = formatar_relatorio_completo(obj_complexo, tipo)
                        conteudo_final += relatorio + "\n\n"
                        dados_ja_processados = True
        except Exception as e:
            logging.error(f"Erro API: {e}")

    await msg_espera.delete()

    if not conteudo_final.strip(): conteudo_final = "❌ Nenhum registro encontrado."
    valor_limpo = str(valor).replace(' ', '_').replace('.', '').replace('-', '').replace('@', '_').replace('/', '')
    arquivo = io.BytesIO(conteudo_final.encode('utf-8'))
    arquivo.name = f"resultado_{valor_limpo}.txt"
    keyboard = InlineKeyboardMarkup([[InlineKeyboardButton("🗑️ Apagar Resultado", callback_data=f'delete_{user_id}')]])
    await update.message.reply_document(document=arquivo, caption=f"📂 Resultado para: `{valor}`", parse_mode="Markdown", reply_markup=keyboard)

# ======================================
# COMANDOS DE CONSULTA (COM VALIDAÇÃO)
# ======================================
async def cpf(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("Use: `/cpf <CPF>`\nEx: `/cpf 12345678901`", parse_mode="Markdown")
        return
    
    raw_input = context.args[0]
    digits = re.sub(r'\D', '', raw_input) # Remove tudo que não for número
    
    if len(digits) != 11:
        await update.message.reply_text("⚠️ **CPF inválido!**\nDigite exatamente **11 números**.\nEx: `/cpf 12345678901`", parse_mode="Markdown")
        return

    await consultar_arquivo(update, APIS_CPF, raw_input, "CPF")

async def cnpj(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("Use: `/cnpj <CNPJ>`\nEx: `/cnpj 12345678000190`", parse_mode="Markdown")
        return

    raw_input = context.args[0]
    # Remove pontos, barras e traços para enviar limpo para API, mas valida comprimento
    digits = re.sub(r'\D', '', raw_input) 
    
    if len(digits) != 14:
        await update.message.reply_text("⚠️ **CNPJ inválido!**\nDigite exatamente **14 números**.\nEx: `/cnpj 12345678000190`", parse_mode="Markdown")
        return

    await consultar_arquivo(update, APIS_CNPJ, digits, "CNPJ")

async def telefone(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("Use: `/telefone <NUMERO>`\nEx: `/telefone 11999998888`", parse_mode="Markdown")
        return

    raw_input = context.args[0]
    digits = re.sub(r'\D', '', raw_input)
    
    if len(digits) < 10 or len(digits) > 11:
        await update.message.reply_text("⚠️ **Telefone inválido!**\nDigite o DDD + Número (10 ou 11 dígitos).\nEx: `/telefone 11999998888`", parse_mode="Markdown")
        return

    await consultar_arquivo(update, APIS_TELEFONE, raw_input, "TELEFONE")

async def placa(update: Update, context: ContextTypes.DEFAULT_TYPE): 
    if not context.args:
        await update.message.reply_text("Use: `/placa <PLACA>`\nEx: `/placa ABC1234`", parse_mode="Markdown")
        return

    raw_input = context.args[0].upper().replace('-', '').strip()
    
    if len(raw_input) != 7:
        await update.message.reply_text("⚠️ **Placa inválida!**\nA placa deve ter **7 caracteres**.\nEx: `/placa ABC1234`", parse_mode="Markdown")
        return

    await consultar_arquivo(update, APIS_PLACA, raw_input, "PLACA")

async def email(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("Use: `/email <EMAIL>`\nEx: `/email exemplo@gmail.com`", parse_mode="Markdown")
        return
    
    raw_input = context.args[0]
    # Validação simples de email (contém @ e .)
    if "@" not in raw_input or "." not in raw_input:
        await update.message.reply_text("⚠️ **Email inválido!**\nVerifique o formato.\nEx: `/email exemplo@gmail.com`", parse_mode="Markdown")
        return

    await consultar_arquivo(update, APIS_EMAIL, raw_input, "EMAIL")

async def nome(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("Use: `/nome <NOME COMPLETO>`\nEx: `/nome JOAO SILVA`", parse_mode="Markdown")
        return
    
    # Junta todos os argumentos em uma string (ex: JOAO DA SILVA)
    raw_input = " ".join(context.args).upper()
    
    if len(raw_input) < 3:
        await update.message.reply_text("⚠️ **Nome muito curto!**\nDigite pelo menos 3 letras.\nEx: `/nome JOAO SILVA`", parse_mode="Markdown")
        return

    await consultar_arquivo(update, APIS_NOME, raw_input, "NOME")

# ======================================
# OUTROS HANDLERS
# ======================================
async def id_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(f"🆔 ID: `{update.effective_user.id}`\n💬 Chat: `{update.effective_chat.id}`", parse_mode="Markdown")
async def ping(update: Update, context: ContextTypes.DEFAULT_TYPE): await update.message.reply_text("pong 🟢")

def main():
    logging.info("Iniciando bot...")
    app = ApplicationBuilder().token(TELEGRAM_TOKEN).build()
    
    # Comandos de Início e Admin
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("menu", start)) 
    app.add_handler(CommandHandler("users", users_command))
    app.add_handler(CommandHandler("listausers", listausers)) 
    
    # Comandos de Admin (liberação/remoção VIP)
    app.add_handler(CommandHandler("liberarpv", liberarpv))
    app.add_handler(CommandHandler("liberargp", liberargp))
    app.add_handler(CommandHandler("removerpv", removerpv))
    app.add_handler(CommandHandler("removergp", removergp))
    
    # Novo comando de checagem
    app.add_handler(CommandHandler("checarplano", checarplano))

    # Comandos de Transmissão (NOVOS)
    app.add_handler(CommandHandler("tmpv", tmpv))
    app.add_handler(CommandHandler("tmgrupo", tmgrupo))
    
    # Comandos de Consulta
    app.add_handler(CommandHandler("id", id_command))
    app.add_handler(CommandHandler("ping", ping))
    app.add_handler(CommandHandler("cpf", cpf))
    app.add_handler(CommandHandler("nome", nome))
    app.add_handler(CommandHandler("email", email))
    app.add_handler(CommandHandler("telefone", telefone))
    app.add_handler(CommandHandler("placa", placa)) 
    app.add_handler(CommandHandler("cnpj", cnpj))

    # Handler para botões inline
    app.add_handler(CallbackQueryHandler(button_callback))

    # Inicia o bot
    app.run_polling(poll_interval=1)

if __name__ == '__main__':
    main()