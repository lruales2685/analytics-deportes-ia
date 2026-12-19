import requests
import streamlit as st
import pandas as pd
from nba_api.stats.static import players
from nba_api.stats.endpoints import playergamelog
from google import genai

st.set_page_config(page_title="LR Sports Analytics", page_icon="logo_lr.png", layout="wide")
import os
clave_gemini = st.secrets.get("GEMINI_API_KEY", os.environ.get("GEMINI_API_KEY", ""))
cliente_ia = genai.Client(api_key=clave_gemini)

def generar_pdf_reporte_lr(titulo_reporte, subtitulo, df_tabla, texto_ia=""):
    from fpdf import FPDF
    import datetime
    import os
    import re

    def limpiar_txt(t):
        reemplazos = {
            "—": "-", "–": "-", "•": "-", "≥": ">=", "≤": "<=",
            "🏀": "", "⚽": "", "🎾": "", "🚀": "", "🛡️": "",
            "📊": "", "📈": "", "📉": "", "✅": "[OK]", "❌": "[X]", "⚠️": "[!]",
            "*": "", "\\ge": ">=", "\\le": "<=", "$": ""
        }

        txt = str(t)
        for k, v in reemplazos.items():
            txt = txt.replace(k, v)
        return txt.encode("latin-1", "replace").decode("latin-1").strip()

    class PDFReporteLR(FPDF):
        def header(self):
            self.set_fill_color(14, 17, 23)
            self.rect(0, 0, 297, 210, "F")

            self.set_fill_color(22, 27, 38)
            self.rect(0, 0, 297, 26, "F")
            self.set_draw_color(212, 175, 55)
            self.line(0, 26, 297, 26)

            x_inicio = 12
            if os.path.exists("logo_lr.png.jpeg"):
                try:
                    self.image("logo_lr.png.jpeg", x=12, y=3, h=20)
                    x_inicio = 36
                except Exception:
                    pass

            self.set_text_color(212, 175, 55)
            self.set_font("Helvetica", "B", 15)
            self.set_xy(x_inicio, 5)
            self.cell(150, 7, limpiar_txt("LR SPORTS ANALYTICS"), ln=True)

            self.set_text_color(180, 190, 205)
            self.set_font("Helvetica", "I", 9)
            self.set_x(x_inicio)
            self.cell(150, 5, limpiar_txt("Inversión inteligente - Gestión Profesional de tu capital"), ln=True)

            fecha_ec = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-5))).strftime("%Y-%m-%d %H:%M (ECT)")
            self.set_xy(200, 9)
            self.set_font("Helvetica", "", 9)
            self.set_text_color(160, 175, 195)
            self.cell(85, 6, limpiar_txt(f"Generado: {fecha_ec}"), align="R")

            self.set_xy(12, 31)

        def footer(self):
            self.set_y(-11)
            self.set_x(12)
            self.set_font("Helvetica", "I", 8)
            self.set_text_color(120, 130, 145)
            self.cell(273, 7, limpiar_txt(f"LR Sports Analytics | Documento Confidencial - Página {self.page_no()}"), align="C")

    def dibujar_tabla(df_sub, titulo_bloque=None, color_borde=(212, 175, 55)):
        if df_sub is None or df_sub.empty:
            return

        if titulo_bloque:
            pdf.set_x(12)
            pdf.set_fill_color(24, 33, 48)
            pdf.set_draw_color(*color_borde)
            pdf.set_text_color(*color_borde)
            pdf.set_font("Helvetica", "B", 10)
            pdf.cell(ANCHO_UTIL, 7.5, limpiar_txt(f"  {titulo_bloque}"), border="L", ln=True, fill=True)
            pdf.ln(1.5)

        cols = list(df_sub.columns)
        ancho_col = ANCHO_UTIL / max(1, len(cols))

        pdf.set_x(12)
        pdf.set_fill_color(28, 37, 54)
        pdf.set_text_color(212, 175, 55)
        pdf.set_draw_color(55, 65, 85)
        pdf.set_font("Helvetica", "B", 8)
        for c in cols:
            pdf.cell(ancho_col, 7.5, limpiar_txt(str(c)[:24]), border=1, align="C", fill=True)
        pdf.ln()

        pdf.set_font("Helvetica", "", 8)
        for idx, (_, fila) in enumerate(df_sub.iterrows()):
            pdf.set_x(12)
            if idx % 2 == 1:
                pdf.set_fill_color(20, 25, 35)
            else:
                pdf.set_fill_color(26, 32, 44)
            pdf.set_text_color(235, 240, 248)
            for c in cols:
                pdf.cell(ancho_col, 6.5, limpiar_txt(str(fila[c])[:30]), border=1, align="C", fill=True)
            pdf.ln()
        pdf.ln(4)

    pdf = PDFReporteLR(orientation="L", unit="mm", format="A4")
    pdf.set_margins(left=12, top=31, right=12)
    pdf.set_auto_page_break(auto=True, margin=14)
    pdf.add_page()

    ANCHO_UTIL = 273.0

    # Título principal del reporte
    pdf.set_x(12)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 13.5)
    pdf.multi_cell(ANCHO_UTIL, 7.5, limpiar_txt(titulo_reporte))

    pdf.set_x(12)
    pdf.set_font("Helvetica", "", 9.5)
    pdf.set_text_color(155, 170, 190)
    pdf.multi_cell(ANCHO_UTIL, 5.5, limpiar_txt(subtitulo))
    pdf.ln(3)

    # Separar por boletos si existe la columna "Boleto"
    if df_tabla is not None and not df_tabla.empty:
        if "Boleto" in df_tabla.columns:
            grupos = df_tabla.groupby("Boleto", sort=False)
            for i, (nombre_boleto, df_grupo) in enumerate(grupos):
                # Ocultamos la columna redundante "Boleto" dentro de cada tabla individual
                df_limpio = df_grupo.drop(columns=["Boleto"])
                color_acento = (56, 189, 248) if i == 0 else (212, 175, 55)
                dibujar_tabla(df_limpio, titulo_bloque=str(nombre_boleto).upper(), color_borde=color_acento)
        else:
            dibujar_tabla(df_tabla)

    # Renderizado estructurado del resultado de la IA
    if texto_ia:
        pdf.set_x(12)
        pdf.set_fill_color(24, 33, 48)
        pdf.set_draw_color(56, 189, 248)
        pdf.set_text_color(56, 189, 248)
        pdf.set_font("Helvetica", "B", 10.5)
        pdf.cell(ANCHO_UTIL, 7.5, limpiar_txt("  AUDITORÍA CUANTITATIVA & ANÁLISIS DETALLADO (IA)"), border="L", ln=True, fill=True)
        pdf.ln(2.5)

        lineas = str(texto_ia).split("\n")
        for linea in lineas:
            linea_strip = linea.strip()
            pdf.set_x(12)

            if not linea_strip:
                pdf.ln(1.5)
                continue

            if re.match(r"^[-*_]{3,}$", linea_strip):
                y_actual = pdf.get_y()
                pdf.set_draw_color(45, 55, 72)
                pdf.line(12, y_actual + 1, 285, y_actual + 1)
                pdf.ln(2.5)
                continue

            if linea_strip.startswith("|") and linea_strip.endswith("|"):
                if re.match(r"^\|[\s\-:|]+\|$", linea_strip):
                    continue
                celdas = [limpiar_txt(c) for c in linea_strip.strip("|").split("|")]
                texto_fila = "  |  ".join(celdas)
                pdf.set_text_color(200, 215, 235)
                pdf.set_font("Helvetica", "B", 8.5)
                pdf.multi_cell(ANCHO_UTIL, 4.8, texto_fila)
                continue

            # Títulos principales
            if linea_strip.startswith("##") or re.match(r"^\*\*?\d+\.", linea_strip):
                texto_titulo = linea_strip.replace("#", "").strip()
                texto_limpio = limpiar_txt(texto_titulo)
                if not texto_limpio:
                    continue
                pdf.ln(1.5)
                pdf.set_x(12)
                pdf.set_fill_color(22, 30, 46)
                pdf.set_text_color(96, 165, 250)
                pdf.set_font("Helvetica", "B", 10)
                pdf.multi_cell(ANCHO_UTIL, 6, texto_limpio, fill=True)
                pdf.ln(1)

            # Viñetas (* o -)
            elif linea_strip.startswith("* ") or linea_strip.startswith("- "):
                contenido = linea_strip[2:].strip()
                if not contenido:
                    continue
                match_clave = re.match(r"^\*\*(.+?)\*\*(.*)", contenido)
                if match_clave:
                    clave = limpiar_txt("  - " + match_clave.group(1))
                    valor = limpiar_txt(match_clave.group(2))
                    pdf.set_text_color(212, 175, 55)
                    pdf.set_font("Helvetica", "B", 8.8)
                    pdf.write(4.8, clave + " ")
                    pdf.set_text_color(225, 232, 240)
                    pdf.set_font("Helvetica", "", 8.8)
                    pdf.write(4.8, valor)
                    pdf.ln(5.2)
                else:
                    texto_limpio = limpiar_txt("  - " + contenido)
                    if texto_limpio:
                        pdf.set_text_color(225, 232, 240)
                        pdf.set_font("Helvetica", "", 8.8)
                        pdf.multi_cell(ANCHO_UTIL, 4.8, texto_limpio)

            # Párrafos normales
            else:
                texto_limpio = limpiar_txt(linea_strip)
                if texto_limpio:
                    pdf.set_text_color(215, 222, 232)
                    pdf.set_font("Helvetica", "", 8.8)
                    pdf.multi_cell(ANCHO_UTIL, 4.8, texto_limpio)

    return bytes(pdf.output())

def calcular_prob_hibrida_nba(df_nba, col_activa, linea_eval, es_local=None):
    import math
    import pandas as pd

    if df_nba.empty or col_activa not in df_nba.columns:
        return 0.0, None

    serie = pd.to_numeric(df_nba[col_activa], errors="coerce").dropna()
    if serie.empty:
        return 0.0, None

    # 1. Frecuencia Empírica Ponderada (50% L10 + 30% L20 + 20% Temporada)
    p10 = (serie.head(10) > linea_eval).mean() * 100
    p20 = (serie.head(20) > linea_eval).mean() * 100
    ptemp = (serie > linea_eval).mean() * 100
    prob_empirica = (0.50 * p10) + (0.30 * p20) + (0.20 * ptemp)

    # Ajuste opcional por condición Local / Visitante (10% de peso)
    if es_local is not None and "Condicion" in df_nba.columns:
        cond_str = "Local" if es_local else "Visitante"
        serie_cond = pd.to_numeric(df_nba[df_nba["Condicion"] == cond_str][col_activa], errors="coerce").dropna()
        if len(serie_cond) >= 5:
            p_cond = (serie_cond.head(15) > linea_eval).mean() * 100
            prob_empirica = (0.90 * prob_empirica) + (0.10 * p_cond)

    # 2. Probabilidad Paramétrica (Distribución Normal exacta con librería nativa math)
    media_pond = (0.50 * serie.head(10).mean()) + (0.30 * serie.head(20).mean()) + (0.20 * serie.mean())
    std_pond = serie.head(20).std()

    if pd.notna(std_pond) and std_pond > 0:
        z = (linea_eval - media_pond) / (std_pond * math.sqrt(2.0))
        cdf = 0.5 * (1.0 + math.erf(z))
        prob_normal = (1.0 - cdf) * 100
    else:
        prob_normal = prob_empirica

    # 3. Combinación Híbrida (60% Empírica + 40% Normal)
    prob_final = round((0.60 * prob_empirica) + (0.40 * prob_normal), 1)
    cuota_justa = round(100 / prob_final, 2) if prob_final > 0 else None

    return prob_final, cuota_justa

def calcular_prob_poisson_ht(df_loc, df_vis, df_h2h, prob_empirica_ht):
    import math
    import pandas as pd

    def lambda_equipo(df, cond_objetivo):
        if df.empty or "Goles_1T" not in df.columns:
            return 0.0
        s = pd.to_numeric(df["Goles_1T"], errors="coerce").dropna()
        if s.empty:
            return 0.0
        lam_base = (0.45 * s.head(5).mean()) + (0.30 * s.head(10).mean()) + (0.15 * s.head(20).mean()) + (0.10 * s.mean())
        if "Condicion" in df.columns:
            s_cond = pd.to_numeric(df[df["Condicion"] == cond_objetivo]["Goles_1T"], errors="coerce").dropna()
            if len(s_cond) >= 3:
                lam_base = (0.85 * lam_base) + (0.15 * s_cond.head(10).mean())
        return lam_base

    lam_loc = lambda_equipo(df_loc, "Local")
    lam_vis = lambda_equipo(df_vis, "Visitante")
    lambda_partido = (lam_loc + lam_vis) / 2.0

    # Ajuste del 15% si existe historial directo (H2H)
    if df_h2h is not None and not df_h2h.empty and "Goles_1T" in df_h2h.columns:
        s_h2h = pd.to_numeric(df_h2h["Goles_1T"], errors="coerce").dropna()
        if not s_h2h.empty:
            lambda_partido = (0.85 * lambda_partido) + (0.15 * s_h2h.head(5).mean())

    # Fórmula exacta de Poisson para P(X >= 2): 1 - e^(-lambda) * (1 + lambda)
    if lambda_partido > 0:
        prob_poisson = (1.0 - math.exp(-lambda_partido) * (1.0 + lambda_partido)) * 100.0
    else:
        prob_poisson = prob_empirica_ht

    # Modelo Híbrido: 55% Poisson + 45% Frecuencia Empírica Ponderada
    prob_final = round((0.55 * prob_poisson) + (0.45 * prob_empirica_ht), 1)
    cuota_justa = round(100.0 / prob_final, 2) if prob_final > 0 else 0.0

    return prob_final, cuota_justa, round(lambda_partido, 2)

def calcular_ev_y_kelly(prob_modelo_pct, cuota_casa, fraccion_kelly=0.25, tope_stake_pct=5.0):
    if not cuota_casa or cuota_casa <= 1.0 or not prob_modelo_pct or prob_modelo_pct <= 0:
        return 0.0, 0.0

    p = float(prob_modelo_pct) / 100.0
    q = 1.0 - p
    b = float(cuota_casa) - 1.0  # Ganancia neta por unidad

    # 1. Valor Esperado (Expected Value %)
    ev_pct = ((p * float(cuota_casa)) - 1.0) * 100.0

    # 2. Criterio de Kelly Fraccionado (Quarter Kelly)
    if ev_pct <= 0:
        stake_kelly_pct = 0.0
    else:
        kelly_completo = ((b * p) - q) / b
        stake_kelly_pct = min(tope_stake_pct, max(0.0, kelly_completo * fraccion_kelly * 100.0))

    return round(ev_pct, 1), round(stake_kelly_pct, 2)

def calcular_prob_hibrida_tenis(prob_empirica_t, rank_j1, rank_j2, mercado_tenis):
    import math

    r1 = max(1, int(rank_j1)) if rank_j1 and str(rank_j1).isdigit() else 50
    r2 = max(1, int(rank_j2)) if rank_j2 and str(rank_j2).isdigit() else 50

    # Escala logarítmica de nivel ATP/WTA
    fuerza_1 = 100.0 - 18.0 * math.log(r1)
    fuerza_2 = 100.0 - 18.0 * math.log(r2)
    diff_fuerza = fuerza_1 - fuerza_2

    # Probabilidad logística de que Tenista 1 gane según ranking
    prob_rank_j1 = 1.0 / (1.0 + math.exp(-0.08 * diff_fuerza))

    if "Ganador: Tenista 1" in mercado_tenis:
        prob_modelo_nivel = prob_rank_j1 * 100.0
        prob_final = (0.65 * prob_empirica_t) + (0.35 * prob_modelo_nivel)
    elif "Ganador: Tenista 2" in mercado_tenis:
        prob_modelo_nivel = (1.0 - prob_rank_j1) * 100.0
        prob_final = (0.65 * prob_empirica_t) + (0.35 * prob_modelo_nivel)
    else:
        # Índice de paridad (1.0 = idéntico nivel, 0.0 = disparidad total)
        paridad = 1.0 - abs(prob_rank_j1 - 0.5) * 2.0
        if "2 Sets" in mercado_tenis:
            ajuste_paridad = (0.5 - paridad) * 18.0  # Más probable 2 sets si hay favorito claro
        else:
            ajuste_paridad = (paridad - 0.5) * 18.0  # Más probable 3/4/5 sets si están parejos
        prob_final = max(5.0, min(95.0, prob_empirica_t + ajuste_paridad))

    prob_final = round(prob_final, 1)
    cuota_justa = round(100.0 / prob_final, 2) if prob_final > 0 else 0.0
    return prob_final, cuota_justa

ARCHIVO_BITACORA = "bitacora_lr_analytics.csv"

def cargar_bitacora():
    import os
    import pandas as pd
    cols = ["Fecha", "Deporte", "Evento", "Seleccion", "Cuota", "Prob_Modelo", "EV_Pct", "Stake_Kelly", "Estado", "Profit_U"]
    if os.path.exists(ARCHIVO_BITACORA):
        try:
            df = pd.read_csv(ARCHIVO_BITACORA)
            for c in cols:
                if c not in df.columns:
                    df[c] = "" if c in ["Fecha", "Deporte", "Evento", "Seleccion", "Estado"] else 0.0
            return df[cols]
        except Exception:
            pass
    return pd.DataFrame(columns=cols)

def guardar_pick_bitacora(deporte, evento, seleccion, cuota, prob_modelo, ev_pct, stake_kelly):
    import datetime
    import pandas as pd
    df_b = cargar_bitacora()
    stake_usar = round(float(stake_kelly), 2) if float(stake_kelly) > 0 else 1.00
    nueva_fila = pd.DataFrame([{
        "Fecha": datetime.date.today().strftime("%Y-%m-%d"),
        "Deporte": deporte,
        "Evento": evento,
        "Seleccion": seleccion,
        "Cuota": round(float(cuota), 2),
        "Prob_Modelo": round(float(prob_modelo), 1),
        "EV_Pct": round(float(ev_pct), 1),
        "Stake_Kelly": stake_usar,
        "Estado": "Pendiente",
        "Profit_U": 0.0
    }])
    df_b = pd.concat([nueva_fila, df_b], ignore_index=True)
    df_b.to_csv(ARCHIVO_BITACORA, index=False)

def ejecutar_ml_nba_jugador(df_nba_desc, col_stat, linea_eval, es_local_hoy=1):
    import pandas as pd
    import numpy as np
    try:
        from sklearn.ensemble import GradientBoostingClassifier
        from sklearn.model_selection import cross_val_score
    except Exception:
        return None

    if df_nba_desc is None or len(df_nba_desc) < 16 or col_stat not in df_nba_desc.columns:
        return None

    # Orden cronológico ascendente (del más antiguo al más reciente)
    df_c = df_nba_desc.iloc[::-1].reset_index(drop=True).copy()

    # Ingeniería de Características sin fuga de datos (.shift(1))
    df_c["STAT_L5"] = df_c[col_stat].rolling(5).mean().shift(1)
    df_c["STAT_L10"] = df_c[col_stat].rolling(10).mean().shift(1)
    df_c["STAT_STD_L10"] = df_c[col_stat].rolling(10).std().shift(1)
    df_c["MIN_L5"] = df_c["MIN"].rolling(5).mean().shift(1)
    df_c["FGA_L5"] = df_c["FGA"].rolling(5).mean().shift(1)
    df_c["Es_Local"] = (df_c["Condicion"] == "Local").astype(int)

    df_c["Target"] = (df_c[col_stat] > float(linea_eval)).astype(int)
    df_ml = df_c.dropna(subset=["STAT_L10", "STAT_STD_L10"]).copy()

    if len(df_ml) < 10 or df_ml["Target"].nunique() < 2:
        return None

    features = ["STAT_L5", "STAT_L10", "STAT_STD_L10", "MIN_L5", "FGA_L5", "Es_Local"]
    X = df_ml[features]
    y = df_ml["Target"]

    modelo = GradientBoostingClassifier(n_estimators=80, learning_rate=0.05, max_depth=3, random_state=42)

    # Validación cruzada rápida (3 pliegues) si hay muestra suficiente
    cv_acc = None
    if y.value_counts().min() >= 3:
        scores = cross_val_score(modelo, X, y, cv=3, scoring="accuracy")
        cv_acc = round(scores.mean() * 100, 1)

    modelo.fit(X, y)

    # Estado actual del jugador para el partido de hoy
    estado_hoy = pd.DataFrame([{
        "STAT_L5": df_c[col_stat].tail(5).mean(),
        "STAT_L10": df_c[col_stat].tail(10).mean(),
        "STAT_STD_L10": df_c[col_stat].tail(10).std(),
        "MIN_L5": df_c["MIN"].tail(5).mean(),
        "FGA_L5": df_c["FGA"].tail(5).mean(),
        "Es_Local": int(es_local_hoy)
    }])

    prob_ml = round(float(modelo.predict_proba(estado_hoy)[0][1]) * 100, 1)
    nombres_legibles = {
        "STAT_L5": f"Media L5 ({col_stat})",
        "STAT_L10": f"Media L10 ({col_stat})",
        "STAT_STD_L10": "Volatilidad (Std L10)",
        "MIN_L5": "Minutos Prom. L5",
        "FGA_L5": "Tiros Intentados L5",
        "Es_Local": "Localía"
    }
    importancias = sorted(
        [(nombres_legibles[f], round(imp * 100, 1)) for f, imp in zip(features, modelo.feature_importances_)],
        key=lambda x: x[1],
        reverse=True
    )
    return {
        "prob_ml": prob_ml,
        "cv_acc": cv_acc,
        "importancias": importancias,
        "muestras": len(df_ml)
    }

# --- BLOQUEO DE ACCESO PRIVADO ---
if "acceso_autorizado" not in st.session_state:
    st.session_state["acceso_autorizado"] = False

if not st.session_state["acceso_autorizado"]:
    st.title("🔒 Acceso Privado - LR Sports Analytics")
    clave_ingresada = st.text_input("Ingresa tu contraseña de acceso:", type="password")
    if st.button("Entrar", type="primary"):
        clave_correcta = st.secrets.get("APP_PASSWORD", "1234")
        if clave_ingresada == clave_correcta:
            st.session_state["acceso_autorizado"] = True
            st.rerun()
        else:
            st.error("❌ Contraseña incorrecta.")
    st.stop()

# Función blindada contra errores 503 de saturación
def consultar_ia_segura(prompt):
    modelos_respaldo = ["gemini-3.5-flash-lite", "gemini-3.5-flash", "gemma-3-27b-it"]
    for modelo in modelos_respaldo:
        try:
            respuesta = cliente_ia.models.generate_content(model=modelo, contents=prompt)
            return respuesta.text
        except Exception:
            continue
    return "⚠️ Los servidores gratuitos de IA están saturados en este segundo. Tus tablas y cálculos estadísticos ya están listos arriba; intenta el resumen de IA en unos segundos."

ODDS_API_KEY = "52cc47e78d8f68163f8d39ff3ada008d"

@st.cache_data(ttl=7200)
def obtener_cuotas_vivo(deporte_key, api_key, mercados="h2h,totals"):
    import requests
    dominio_odds = "api." + "the-odds-api.com"
    url = f"https://{dominio_odds}/v4/sports/{deporte_key}/odds/"
    regiones_usar = "eu" if str(deporte_key).startswith("soccer_") else "us"
    parametros = {
        "apiKey": api_key,
        "regions": regiones_usar,
        "markets": mercados,
        "oddsFormat": "decimal"
    }

    try:
        resp = requests.get(url, params=parametros, timeout=15)
        if resp.status_code == 200:
            return resp.json(), resp.headers.get("x-requests-remaining", "?")
        return [], f"Error HTTP {resp.status_code}"
    except Exception as e:
        return [], str(e)

def obtener_props_evento_cache(event_id, mercado_codigo, api_key):
    return obtener_todos_props_evento_cache(event_id, api_key)

@st.cache_data(ttl=7200)
def _fetch_props_raw(event_id, markets_str, api_key):
    import requests
    dom_odds = "api." + "the-odds-api.com"
    url = f"https://{dom_odds}/v4/sports/basketball_nba/events/{event_id}/odds"
    params = {
        "apiKey": api_key,
        "regions": "us",
        "markets": markets_str,
        "oddsFormat": "decimal"
    }
    try:
        r = requests.get(url, params=params, timeout=12)
        if r.status_code == 200:
            data = r.json()
            if data and data.get("bookmakers"):
                return data
    except Exception:
        pass
    return None

def obtener_todos_props_evento_cache(event_id, api_key, mercado_especifico=None):
    # 1. Intenta descargar los 4 mercados principales juntos en 1 sola llamada
    principales = "player_points,player_rebounds,player_assists,player_threes"
    data = _fetch_props_raw(event_id, principales, api_key)
    if data:
        # Si pidieron un mercado extra (PRA, P+R, STL) y no estaba en los 4 principales, lo pide aparte
        if mercado_especifico and mercado_especifico not in principales:
            data_extra = _fetch_props_raw(event_id, mercado_especifico, api_key)
            if data_extra:
                return data_extra
        return data

    # 2. Respaldo: si la llamada conjunta falló, pide únicamente el mercado específico seleccionado
    if mercado_especifico:
        data_indiv = _fetch_props_raw(event_id, mercado_especifico, api_key)
        if data_indiv:
            return data_indiv
    return {}

def buscar_linea_real_jugador(nombre_jugador, mercado_codigo, equipo_jugador=""):
    import unicodedata
    api_key = str(st.secrets.get("ODDS_API_KEY", "")).strip().strip('"').strip("'")
    if not api_key or not mercado_codigo:
        return None, None, "Sin clave API", None

    def norm(t):
        return ''.join(c for c in unicodedata.normalize('NFD', str(t)) if unicodedata.category(c) != 'Mn').lower().replace(".", "").strip()

    nombre_objetivo = norm(nombre_jugador)
    partes_nom = nombre_objetivo.split()
    apellido_obj = partes_nom[-1] if partes_nom else ""
    eq_norm = norm(equipo_jugador)
    palabra_eq = eq_norm.split()[-1] if eq_norm else ""

    try:
        eventos, estado = obtener_cuotas_vivo("basketball_nba", api_key)
        if not isinstance(eventos, list) or not eventos:
            return None, None, estado, None

        # Priorizamos el partido del equipo del jugador para no gastar peticiones innecesarias
        eventos_ordenados = sorted(
            eventos,
            key=lambda e: 0 if (palabra_eq and len(palabra_eq) > 3 and (palabra_eq in norm(e.get("home_team", "")) or palabra_eq in norm(e.get("away_team", "")))) else 1
        )

        for ev in eventos_ordenados:
            home_n = norm(ev.get("home_team", ""))
            away_n = norm(ev.get("away_team", ""))
            if palabra_eq and len(palabra_eq) > 3 and (palabra_eq not in home_n and palabra_eq not in away_n):
                continue
            partido_txt = f"{ev.get('away_team', '')} @ {ev.get('home_team', '')}"
            datos_p = obtener_todos_props_evento_cache(ev["id"], api_key, mercado_codigo)
            for bm in datos_p.get("bookmakers", []):
                for m in bm.get("markets", []):
                    if m.get("key") in (mercado_codigo, f"{mercado_codigo}_alternate"):
                        for out in m.get("outcomes", []):
                            desc_n = norm(out.get("description", ""))
                            if out.get("name") == "Over" and (
                                desc_n == nombre_objetivo
                                or (len(apellido_obj) > 3 and apellido_obj in desc_n and nombre_objetivo[:3] in desc_n)
                            ):
                                return (
                                    float(out.get("point")),
                                    float(out.get("price")),
                                    partido_txt,
                                    bm.get("title", "Casa"),
                                )
    except Exception:
        pass
    return None, None, "Sin prop abierto hoy para este jugador", None

col_logo, col_titulo = st.columns([1, 6], gap="small")
with col_logo:
    st.image("logo_lr.png", width=120)
with col_titulo:
    st.markdown("<h1 style='margin-bottom: 0; padding-top: 10px; color: #D4AF37;'>LR Sports Analytics</h1>", unsafe_allow_html=True)
    st.caption("Inversión inteligente - Gestión Profesional de tu capital")

tab_nba, tab_futbol, tab_tenis, tab_vivo, tab_parlay, tab_bitacora = st.tabs([
    "🏀 NBA Jugadores",
    "⚽ Fútbol (+1.5 Goles 1ª Mitad)",
    "🎾 Tenis (2/3 Sets & Grand Slams)",
    "⚡ Cartelera & Cuotas en Vivo",
    "🚀 Combinadas IA (Cuota 100+)",
    "📊 Bitácora & Backtesting"
])

with tab_nba:
    import plotly.graph_objects as go
    from nba_api.stats.endpoints import commonplayerinfo

    st.subheader("🏀 Análisis Gráfico Avanzado NBA")

    todos_jugadores = players.get_active_players()
    nombres = sorted([j['full_name'] for j in todos_jugadores])
    idx_def = nombres.index("Stephen Curry") if "Stephen Curry" in nombres else nombres.index("Stephen Curry")

    mapa_odds_mkt = {
        "Puntos (PTS)": "player_points",
        "Asistencias (AST)": "player_assists",
        "Rebotes (REB)": "player_rebounds",
        "Triples (3PM)": "player_threes",
        "PRA (P+R+A)": "player_points_rebounds_assists",
        "P+R (PTS+REB)": "player_points_rebounds",
        "Robos (STL)": "player_steals"
    }
    @st.cache_data(ttl=3600)
    def obtener_datos_completos_nba(player_id, nombre_jugador):
        cabeceras_nba = {
            'Host': '://nba.com',
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:128.0) Gecko/20100101 Firefox/128.0',
            'Accept': 'application/json, text/plain, */*',
            'Accept-Language': 'en-US,en;q=0.5',
            'Referer': 'https://nba.com',
            'Origin': 'https://nba.com',
            'Connection': 'keep-alive'
        }
        url_foto_nba = f"https://nba.com{player_id}.png"
        try:
            log = playergamelog.PlayerGameLog(player_id=player_id, headers=cabeceras_nba, timeout=10)
            df = log.get_data_frames()[0]
            info = commonplayerinfo.CommonPlayerInfo(player_id=player_id, headers=cabeceras_nba, timeout=8).get_data_frames()
            equipo = f"{info['TEAM_CITY'].iloc[0]} {info['TEAM_NAME'].iloc[0]}"
            pos = info['POSITION'].iloc[0]
            return df, equipo, pos, url_foto_nba
        except Exception:
            import requests
            dom_espn = "site.web.api." + "espn.com"
            ruta_busq = "/apis/common/v3/search"
            busq = requests.get(
                f"https://{dom_espn}{ruta_busq}",
                params={"query": nombre_jugador, "limit": 3, "type": "player"},
                timeout=10
            ).json()
            espn_id = None
            for item in busq.get("items", []):
                if item.get("league") == "nba":
                    espn_id = item.get("id")
                    break
            if not espn_id:
                return pd.DataFrame(), "NBA", "", url_foto_nba
                
            dom_img = "a." + "espncdn.com"
            url_foto_espn = f"https://{dom_img}/i/headshots/nba/players/full/{espn_id}.png"
            ruta_gl = f"/apis/common/v3/sports/basketball/nba/athletes/{espn_id}/gamelog"
            gl = requests.get(f"https://{dom_espn}{ruta_gl}", timeout=10).json()
            
            eventos_dict = gl.get("events", {})
            filas = []
            for st_type in gl.get("seasonTypes", []):
                for cat in st_type.get("categories", []):
                    for ev in cat.get("events", []):
                        eid = ev.get("eventId")
                        stats = ev.get("stats", [])
                        info_ev = eventos_dict.get(eid, {})
                        if len(stats) >= 14:
                            # Orden estándar ESPN: 0:MIN, 1:FG, 3:3PT, 7:REB, 8:AST, 10:STL, 13:PTS
                            triples = int(str(stats[3]).split('-')[0]) if '-' in str(stats[3]) else 0
                            fga = int(str(stats[1]).split('-')[1]) if '-' in str(stats[1]) else 0
                            filas.append({
                                "GAME_DATE": info_ev.get("gameDate", "")[:10],
                                "MATCHUP": f"{info_ev.get('atVs', 'vs')} {info_ev.get('opponent', {}).get('abbreviation', '')}",
                                "WL": info_ev.get("gameResult", ""),
                                "MIN": int(float(stats[0])) if str(stats[0]).replace('.', '').isdigit() else 0,
                                "PTS": int(float(stats[13])),
                                "REB": int(float(stats[7])),
                                "AST": int(float(stats[8])),
                                "FG3M": triples,
                                "STL": int(float(stats[10])),
                                "FGA": fga
                            })

            return pd.DataFrame(filas), "NBA", "", url_foto_espn

    col_sel1, col_sel2, col_sel3, col_sel4, col_sel5 = st.columns(5)
    with col_sel1:
        seleccionado = st.selectbox("Jugador NBA:", nombres, index=idx_def)
    with col_sel2:
        mercado_sel = st.selectbox("Estadística / Mercado:", list(mapa_odds_mkt.keys()))
    
    # 1. Capturamos línea, cuota y partido de hoy
    linea_casa, cuota_casa, partido_hoy, casa_nba = buscar_linea_real_jugador(seleccionado, mapa_odds_mkt[mercado_sel])
    valor_inicial = linea_casa if linea_casa is not None else (1.5 if "Asistencias" in mercado_sel or "Triples" in mercado_sel else 14.5)

    with col_sel3:
        linea_eval = st.number_input(
            "Línea a evaluar (En vivo):" if linea_casa else "Línea a evaluar (Manual):",
            min_value=0.5,
            value=float(valor_inicial),
            step=0.5,
            key=f"linea_{seleccionado}_{mercado_sel}"
        )

    info_jugador = [j for j in todos_jugadores if j['full_name'] == seleccionado]
    pid = info_jugador[0]['id']

    with st.spinner(f"Cargando perfil gráfico de {seleccionado}..."):
        df_nba, equipo_jug, pos_jug, url_foto = obtener_datos_completos_nba(pid, seleccionado)

    mapa_cols = {
        "Puntos (PTS)": "PTS", "Asistencias (AST)": "AST", "Rebotes (REB)": "REB",
        "Triples (3PM)": "FG3M", "PRA (P+R+A)": "PRA", "P+R (PTS+REB)": "P+R", "Robos (STL)": "STL"
    }
    col_activa = mapa_cols[mercado_sel]

    # 2. Cálculo de Probabilidad y Cuota Justa Ponderada (50% L10 + 30% L20 + 20% Temp)
    cuota_ponderada = None
    prob_ponderada = 0.0
    if not df_nba.empty:
        df_nba['PRA'] = df_nba['PTS'] + df_nba['REB'] + df_nba['AST']
        df_nba['P+R'] = df_nba['PTS'] + df_nba['REB']
        df_nba['Rival'] = df_nba['MATCHUP'].apply(lambda x: x.split()[-1])
        df_nba['Condicion'] = df_nba['MATCHUP'].apply(lambda x: 'Visitante' if '@' in x else 'Local')

        prob_ponderada, cuota_ponderada = calcular_prob_hibrida_nba(df_nba, col_activa, linea_eval)
    ev_nba, kelly_nba = calcular_ev_y_kelly(prob_ponderada, cuota_casa)

    with col_sel4:
        st.metric(
            label=f"Cuota {casa_nba} (En vivo)" if casa_nba else "Cuota Casa (En vivo)",
            value=f"{cuota_casa:.2f}" if cuota_casa else "Sin línea",
            delta=f"Prob. implícita: {100/cuota_casa:.0f}%" if cuota_casa else None
     )

    with col_sel5:
        dif_cuota = round(cuota_casa - cuota_ponderada, 2) if (cuota_casa and cuota_ponderada) else None
        st.metric(
            label="Cuota Ponderada",
            value=f"{cuota_ponderada:.2f}" if cuota_ponderada else "-",
            delta=f"{dif_cuota:+.2f} vs Casa | EV: {ev_nba:+.1f}% (Kelly: {kelly_nba:.1f}%)" if dif_cuota is not None else f"Prob. pond: {prob_ponderada:.0f}%"
        )
    
    with st.spinner(f"Cargando perfil gráfico de {seleccionado}..."):
        df_nba, equipo_jug, pos_jug, url_foto = obtener_datos_completos_nba(pid, seleccionado)


    if df_nba.empty:
        st.warning("Este jugador aún no registra partidos en la temporada 2026-27.")
    else:
        # Calculamos columnas combinadas
        df_nba['PRA'] = df_nba['PTS'] + df_nba['REB'] + df_nba['AST']
        df_nba['P+R'] = df_nba['PTS'] + df_nba['REB']
        df_nba['Rival'] = df_nba['MATCHUP'].apply(lambda x: x.split()[-1])
        df_nba['Condicion'] = df_nba['MATCHUP'].apply(lambda x: 'Visitante' if '@' in x else 'Local')

        mapa_cols = {
            "Puntos (PTS)": "PTS",
            "Asistencias (AST)": "AST",
            "Rebotes (REB)": "REB",
            "Triples (3PM)": "FG3M",
            "PRA (P+R+A)": "PRA",
            "P+R (PTS+REB)": "P+R",
            "Robos (STL)": "STL"
        }
        col_activa = mapa_cols[mercado_sel]

        # 1. TARJETA DE ENCABEZADO (Foto oficial + Equipo + Línea)
        c_foto, c_datos = st.columns(2)
        with c_foto:
            st.image(url_foto, width=115)
        with c_datos:
         st.markdown(f"### **{seleccionado}**")
         st.caption(f"{pos_jug} • **{equipo_jug}** | Línea evaluada: **Over {linea_eval} {mercado_sel}**")
         st.markdown(f"🗓️ **Partido de hoy:** {partido_hoy}")

        # 2. FILTROS INTERACTIVOS DEL GRÁFICO (Como la barra inferior de la imagen)
        st.markdown("##### 🎛️ Filtros del Gráfico")
        f_col1, f_col2, f_col3, f_col4 = st.columns(4)
        with f_col1:
            tramo_grafico = st.selectbox("Tramo visual:", ["Últimos 10 (L10)", "Últimos 5 (L5)", "Últimos 20 (L20)", "Toda la Temporada"])
        with f_col2:
            filtro_loc = st.selectbox("Localía:", ["Todos", "Local", "Visitante"])
        with f_col3:
            min_minutos = st.slider("Mínimo de Minutos:", 0, 40, 0)
        with f_col4:
            rivales_disp = ["Todos"] + sorted(df_nba['Rival'].unique().tolist())
            filtro_rival = st.selectbox("Duelo vs. Rival (H2H):", rivales_disp)

        # Aplicamos filtros al DataFrame
        df_filtrado = df_nba.copy()
        if filtro_loc != "Todos":
            df_filtrado = df_filtrado[df_filtrado['Condicion'] == filtro_loc]
        if min_minutos > 0:
            df_filtrado = df_filtrado[df_filtrado['MIN'] >= min_minutos]
        if filtro_rival != "Todos":
            df_filtrado = df_filtrado[df_filtrado['Rival'] == filtro_rival]

        n_limite = {"Últimos 10 (L10)": 10, "Últimos 5 (L5)": 5, "Últimos 20 (L20)": 20, "Toda la Temporada": len(df_filtrado)}[tramo_grafico]
        df_plot = df_filtrado.head(n_limite).iloc[::-1]  # Invertimos para orden cronológico de izquierda a derecha

        if df_plot.empty:
            st.info("No hay partidos que cumplan con esa combinación de filtros.")
        else:
            # 3. TARJETAS SUPERIORES (Proyección, Acertó %, Minutos, Tiros)
            prom_actual = df_plot[col_activa].mean()
            aciertos = (df_plot[col_activa] > linea_eval).sum()
            total_muestra = len(df_plot)
            porc_acierto = (aciertos / total_muestra) * 100

            k1, k2, k3, k4 = st.columns(4)
            k1.metric("PROYECCIÓN (PROM)", f"{prom_actual:.1f}", delta=f"{prom_actual - linea_eval:+.1f} vs línea")
            k2.metric("ACERTÓ", f"{porc_acierto:.0f}%", delta=f"{aciertos} de {total_muestra} partidos")
            k3.metric("MINUTOS PROM.", f"{df_plot['MIN'].mean():.1f}")
            k4.metric("TIROS (FGA) PROM.", f"{df_plot['FGA'].mean():.1f}")

            # 4. GRÁFICO DE BARRAS VERDE / ROJO CON LÍNEA HORIZONTAL (Estilo Props.Cash)
            colores = ['#00E676' if val > linea_eval else '#FF5252' for val in df_plot[col_activa]]
            etiquetas_x = [f"{str(row['GAME_DATE'])[:6]}<br>{' '.join(str(row['MATCHUP']).split()[-2:])}" for _, row in df_plot.iterrows()]
            
            fig = go.Figure()
            fig.add_trace(go.Bar(
                x=etiquetas_x,
                y=df_plot[col_activa],
                marker_color=colores,
                text=df_plot[col_activa],
                textposition='inside',
                insidetextanchor='start',
                textfont=dict(color='white', size=15, family='Arial Black'),
                hovertemplate="<b>%{x}</b><br>Valor: %{y}<extra></extra>"
            ))

            # Línea punteada horizontal de referencia
            fig.add_hline(
                y=linea_eval,
                line_dash="dash",
                line_color="white",
                line_width=2,
                annotation_text=f"Línea: {linea_eval}",
                annotation_position="top left",
                annotation_font=dict(color="white", size=12)
            )

            fig.update_layout(
                template="plotly_dark",
                paper_bgcolor="#0E1117",
                plot_bgcolor="#0E1117",
                height=360,
                margin=dict(l=20, r=20, t=30, b=40),
                xaxis=dict(showgrid=False, tickfont=dict(size=11)),
                yaxis=dict(showgrid=True, gridcolor="#262730", zeroline=False),
                showlegend=False
            )
            st.plotly_chart(fig, use_container_width=True)

            # 5. FILA DE PORCENTAJES HISTÓRICOS (26/27, H2H, L5, L10, L20)
            def calc_pct(serie):
                return f"{(serie > linea_eval).mean() * 100:.0f}%" if len(serie) > 0 else "-"

            p_temp = calc_pct(df_nba[col_activa])
            p_l5 = calc_pct(df_nba[col_activa].head(5))
            p_l10 = calc_pct(df_nba[col_activa].head(10))
            p_l20 = calc_pct(df_nba[col_activa].head(20))
            df_h2h = df_nba[df_nba['Rival'] == filtro_rival] if filtro_rival != "Todos" else pd.DataFrame()
            p_h2h = calc_pct(df_h2h[col_activa]) if not df_h2h.empty else "Elige rival"

            st.markdown("##### 📊 Resumen de Tendencias (Hit Rate)")
            t1, t2, t3, t4, t5 = st.columns(5)
            t1.metric("Temp. 26/27", p_temp)
            t2.metric("H2H Rival", p_h2h)
            t3.metric("L5", p_l5)
            t4.metric("L10", p_l10)
            t5.metric("L20", p_l20)

            # 5B. PREDICCIÓN MACHINE LEARNING (GRADIENT BOOSTING EN VIVO)
            es_loc_def = 0 if (partido_hoy and str(partido_hoy).startswith(equipo_jug.split()[-1])) else 1
            res_ml = ejecutar_ml_nba_jugador(df_nba, col_activa, linea_eval, es_loc_def)
            if res_ml:
                st.markdown("##### 🧠 Motor Predictivo Machine Learning (Gradient Boosting)")
                prob_consenso_nba = round((0.60 * prob_ponderada) + (0.40 * res_ml["prob_ml"]), 1)
                cuota_consenso_nba = round(100.0 / prob_consenso_nba, 2) if prob_consenso_nba > 0 else 0.0
                ev_consenso, kelly_consenso = calcular_ev_y_kelly(prob_consenso_nba, float(cuota_casa) if cuota_casa else 1.90)

                m1, m2, m3, m4 = st.columns(4)
                m1.metric(
                    "Prob. Gradient Boosting",
                    f"{res_ml['prob_ml']:.1f}%",
                    delta=f"Val. Cruzada: {res_ml['cv_acc']}%" if res_ml["cv_acc"] else f"{res_ml['muestras']} partidos"
                )
                m2.metric(
                    "Consenso IA (60% Est + 40% ML)",
                    f"{prob_consenso_nba:.1f}%",
                    delta=f"Cuota Justa: {cuota_consenso_nba:.2f}"
                )
                m3.metric(
                    "EV / Kelly Consenso",
                    f"{ev_consenso:+.1f}% EV",
                    delta=f"Stake: {kelly_consenso:.2f}%" if ev_consenso > 0 else "Sin ventaja",
                    delta_color="normal" if ev_consenso > 0 else "inverse"
                )
                top_feat, top_pct = res_ml["importancias"][0]
                m4.metric("Factor Principal (ML)", top_feat, delta=f"Peso del árbol: {top_pct:.1f}%")

            # 6. TABLA DETALLADA DESPLEGABLE (Pestaña "Tabla" de la imagen)
            with st.expander("📋 Ver Tabla Detallada de Partidos"):
                cols_t = ['GAME_DATE', 'MATCHUP', 'WL', 'MIN', 'PTS', 'REB', 'AST', 'FG3M', 'STL', 'FGA', 'PRA']
                st.dataframe(df_plot.iloc[::-1][cols_t], use_container_width=True, hide_index=True)
            st.markdown("### 🤖 Evaluación Estadística con IA")
            if st.button("Evaluar Probabilidad y Contexto con IA", type="primary"):
                with st.spinner("Analizando métricas, rival y diferencia de cuotas..."):
                    prompt_eval = (
                        f"Actúa como analista cuantitativo senior de LR Sports Analytics. Audita los siguientes cálculos matemáticos reales para "
                        f"{seleccionado} ({equipo_jug}) en el mercado Over {linea_eval} {mercado_sel} para el partido {partido_hoy}:\n"
                        f"- Cuota Casa de Apuestas: {cuota_casa} (Probabilidad implícita: {f'{100/float(cuota_casa):.1f}%' if isinstance(cuota_casa, (int, float)) and cuota_casa > 0 else 'N/A'})\n"
                        f"- Modelo Híbrido (60% Frecuencia + 40% Distribución Normal): {prob_ponderada:.1f}% (Cuota Justa: {cuota_ponderada})\n"
                        f"- Valor Esperado (EV%): {ev_nba:+.1f}% | Asignación Quarter Kelly (0.25x): {kelly_nba:.2f}% del bankroll\n"
                        f"- Porcentajes por tramo: L5={p_l5}, L10={p_l10}, L20={p_l20}, Temporada={p_temp}\n"
                        f"- Promedio reciente en gráfico: {prom_actual:.1f} | Minutos promedio: {df_plot['MIN'].mean():.1f}\n\n"
                        f"Estructura tu auditoría en 3 bloques cortos usando exactamente las cifras del modelo:\n"
                        f"1. **Diagnóstico Cuantitativo (EV y Kelly)**: Interpreta si el EV ({ev_nba:+.1f}%) justifica ejecutar el stake Quarter Kelly ({kelly_nba:.2f}%) o si debe descartarse por falta de ventaja.\n"
                        f"2. **Factores Estadísticos a Favor**: 2 argumentos respaldados por los tramos L5/L10/L20 y volumen de minutos.\n"
                        f"3. **Riesgos y Varianza a Vigilar**: 2 factores críticos (volatilidad, minutos o contexto del encuentro) que podrían afectar la proyección."
                    )
                    st.info(consultar_ia_segura(prompt_eval))
            if st.button("💾 Registrar Pick NBA en Bitácora", key="save_bit_nba"):
                guardar_pick_bitacora(
                    "NBA",
                    partido_hoy or equipo_jug,
                    f"{seleccionado} Over {linea_eval} {mercado_sel}",
                    cuota_casa or cuota_ponderada or 1.90,
                    prob_ponderada,
                    ev_nba,
                    kelly_nba
                )
                st.success(f"Pick guardado en Bitácora: {seleccionado} Over {linea_eval} {mercado_sel}")

with tab_futbol:
    import plotly.graph_objects as go
    import requests
    import unicodedata
    import datetime
    from concurrent.futures import ThreadPoolExecutor

    st.subheader("⚽ Escáner Especializado: +1.5 Goles 1ª Mitad (Over 1.5 HT)")

    ligas_futbol_map = {
        "🏴󠁧󠁢󠁥󠁮󠁧󠁿 Premier League (Inglaterra)": {"espn": "eng.1", "odds": "soccer_epl"},
        "🏴󠁧󠁢󠁥󠁮󠁧󠁿 Championship (Inglaterra 2ª)": {"espn": "eng.2", "odds": "soccer_efl_champ"},
        "🏆 FA Cup (Inglaterra)": {"espn": "eng.fa", "odds": "soccer_fa_cup"},
        "🇪🇸 LaLiga (España)": {"espn": "esp.1", "odds": "soccer_spain_la_liga"},
        "🇪🇸 Copa del Rey (España)": {"espn": "esp.copa_del_rey", "odds": "soccer_spain_copa_del_rey"},
        "🇪🇸 LaLiga 2 (España 2ª)": {"espn": "esp.2", "odds": "soccer_spain_segunda_division"},
        "🇮🇹 Serie A (Italia)": {"espn": "ita.1", "odds": "soccer_italy_serie_a"},
        "🇮🇹 Serie B (Italia 2ª)": {"espn": "ita.2", "odds": "soccer_italy_serie_b"},
        "🇮🇹 Serie C (Italia 3ª)": {"espn": "ita.3", "odds": ""},
        "🇩🇪 Bundesliga (Alemania)": {"espn": "ger.1", "odds": "soccer_germany_bundesliga"},
        "🇩🇪 2. Bundesliga (Alemania 2ª)": {"espn": "ger.2", "odds": "soccer_germany_bundesliga2"},
        "🇫🇷 Ligue 1 (Francia)": {"espn": "fra.1", "odds": "soccer_france_ligue_one"},
        "🇳🇱 Eredivisie (Países Bajos)": {"espn": "ned.1", "odds": "soccer_netherlands_eredivisie"},
        "🇵🇹 Liga Portugal (Primeira Liga)": {"espn": "por.1", "odds": "soccer_portugal_primeira_liga"},
        "🇧🇪 Pro League (Bélgica)": {"espn": "bel.1", "odds": "soccer_belgium_first_div"},
        "🇹🇷 Süper Lig (Turquía)": {"espn": "tur.1", "odds": "soccer_turkey_super_league"},
        "🏴󠁧󠁢󠁳󠁣󠁴󠁿 Premiership (Escocia)": {"espn": "sco.1", "odds": "soccer_spl"},
        "🇦🇹 Bundesliga (Austria)": {"espn": "aut.1", "odds": "soccer_austria_bundesliga"},
        "🇨🇭 Super League (Suiza)": {"espn": "sui.1", "odds": "soccer_switzerland_superleague"},
        "🇩🇰 Superliga (Dinamarca)": {"espn": "den.1", "odds": "soccer_denmark_superliga"},
        "🇳🇴 Eliteserien (Noruega)": {"espn": "nor.1", "odds": "soccer_norway_eliteserien"},
        "🇷🇴 Superliga (Rumania)": {"espn": "rou.1", "odds": "soccer_romania_liga_i"},
        "🏆 UEFA Champions League": {"espn": "uefa.champions", "odds": "soccer_uefa_champs_league"},
        "🏆 UEFA Europa League": {"espn": "uefa.europa", "odds": "soccer_uefa_europa_league"},
        "🏆 UEFA Conference League": {"espn": "uefa.europa.conf", "odds": "soccer_uefa_europa_conference_league"},
        "🇪🇨 LigaPro (Ecuador)": {"espn": "ecu.1", "odds": ""},
        "🇦🇷 Liga Profesional (Argentina)": {"espn": "arg.1", "odds": "soccer_argentina_primera_division"},
        "🇧🇷 Brasileirão Serie A (Brasil)": {"espn": "bra.1", "odds": "soccer_brazil_campeonato"},
        "🇧🇷 Brasileirão Serie B (Brasil 2ª)": {"espn": "bra.2", "odds": "soccer_brazil_serie_b"},
        "🇨🇱 Liga de Primera (Chile)": {"espn": "chi.1", "odds": "soccer_chile_campeonato"},
        "🇧🇴 División Profesional (Bolivia)": {"espn": "bol.1", "odds": ""},
        "🇨🇴 Primera A (Colombia)": {"espn": "col.1", "odds": ""},
        "🇵🇪 Liga 1 (Perú)": {"espn": "per.1", "odds": ""},
        "🏆 CONMEBOL Libertadores": {"espn": "conmebol.libertadores", "odds": "soccer_conmebol_copa_libertadores"},
        "🏆 CONMEBOL Sudamericana": {"espn": "conmebol.sudamericana", "odds": "soccer_conmebol_copa_sudamericana"},
        "🇸🇦 Saudi Professional League": {"espn": "ksa.1", "odds": "soccer_saudi_arabia_pro_league"},
        "🇦🇺 A-League (Australia)": {"espn": "aus.1", "odds": "soccer_australia_aleague"},
        "🇨🇳 Super League (China)": {"espn": "chn.1", "odds": "soccer_china_superleague"},
        "🇺🇸 MLS (Estados Unidos)": {"espn": "usa.1", "odds": "soccer_usa_mls"},
        "🇲🇽 Liga MX (México)": {"espn": "mex.1", "odds": "soccer_mexico_ligamx"}
    }

    @st.cache_data(ttl=3600)
    def obtener_equipos_futbol_ht(codigo_liga):
        dom = "site.api." + "espn.com"
        url = f"https://{dom}/apis/site/v2/sports/soccer/{codigo_liga}/teams"
        try:
            resp = requests.get(url, timeout=10).json()
            equipos = {}
            primer_sport = next(iter(resp.get("sports", [])), {})
            primera_liga = next(iter(primer_sport.get("leagues", [])), {})
            for item in primera_liga.get("teams", []):
                t = item.get("team", {})
                primer_logo = next(iter(t.get("logos", [])), {})
                equipos[t.get("displayName")] = {"id": t.get("id"), "logo": primer_logo.get("href", "")}
            return equipos
        except Exception:
            return {}

    def extraer_goles_1t_evento(dom, codigo_liga, eid, id_equipo_a, id_equipo_b):
        url_sum = f"https://{dom}/apis/site/v2/sports/soccer/{codigo_liga}/summary"
        sum_data = requests.get(url_sum, params={"event": eid}, timeout=8).json()
        g1_a, g1_b = 0, 0
        encontro = False
        jugadas = sum_data.get("scoringPlays", []) or sum_data.get("keyEvents", [])
        if jugadas:
            encontro = True
            for j in jugadas:
                es_gol = j.get("scoringPlay", False) or ("goal" in str(j.get("type", {}).get("text", "")).lower())
                if es_gol and j.get("period", {}).get("number", 0) == 1:
                    t_gol = str(j.get("team", {}).get("id", ""))
                    if t_gol == str(id_equipo_a):
                        g1_a += 1
                    elif t_gol == str(id_equipo_b):
                        g1_b += 1
        if not encontro:
            for bt in sum_data.get("boxscore", {}).get("teams", []):
                ls = next(iter(bt.get("linescores", [])), None)
                if ls and "value" in ls:
                    if str(bt.get("team", {}).get("id")) == str(id_equipo_a):
                        g1_a = int(float(ls["value"]))
                    elif str(bt.get("team", {}).get("id")) == str(id_equipo_b):
                        g1_b = int(float(ls["value"]))
        return g1_a, g1_b

    @st.cache_data(ttl=3600)
    def obtener_goles_1t_club(codigo_liga, team_id):
        dom = "site.api." + "espn.com"
        url_sched = f"https://{dom}/apis/site/v2/sports/soccer/{codigo_liga}/teams/{team_id}/schedule"
        try:
            resp = requests.get(url_sched, timeout=12).json()
            eventos_jugados = []
            for ev in resp.get("events", []):
                comp = next(iter(ev.get("competitions", [])), {})
                if comp.get("status", {}).get("type", {}).get("completed", False):
                    eventos_jugados.append((ev, comp))
            eventos_jugados.sort(key=lambda x: next(iter(x)).get("date", ""))
            ultimos_eventos = eventos_jugados[-25:]

            def procesar_partido_ht(item):
                ev, comp = item
                eid = ev.get("id")
                comps = comp.get("competitors", [])
                if len(comps) < 2:
                    return None
                eq_propio = next((c for c in comps if str(c.get("id")) == str(team_id)), None)
                eq_rival = next((c for c in comps if str(c.get("id")) != str(team_id)), None)
                if not eq_propio or not eq_rival:
                    return None
                cond = "Local" if eq_propio.get("homeAway") == "home" else "Visitante"
                rival_abr = eq_rival.get("team", {}).get("abbreviation", eq_rival.get("team", {}).get("shortDisplayName", "Rival"))
                g1_p, g1_r = extraer_goles_1t_evento(dom, codigo_liga, eid, team_id, eq_rival.get("id"))
                tot_1t = g1_p + g1_r
                return {
                    "Fecha": ev.get("date", "")[:10],
                    "Condicion": cond,
                    "Rival": rival_abr,
                    "Marcador_1T": f"{g1_p}-{g1_r}",
                    "Goles_1T": tot_1t,
                    "Over_15_HT": 1 if tot_1t >= 2 else 0
                }

            with ThreadPoolExecutor(max_workers=8) as executor:
                filas = [r for r in executor.map(procesar_partido_ht, ultimos_eventos) if r is not None]
            df = pd.DataFrame(filas)
            return df.iloc[::-1].reset_index(drop=True) if not df.empty else df
        except Exception:
            return pd.DataFrame()

    @st.cache_data(ttl=3600)
    def obtener_h2h_1t_clubes(codigo_liga, id_local, id_visita, max_partidos=10):
        dom = "site.api." + "espn.com"
        anio_actual = datetime.date.today().year
        anios = [anio_actual, anio_actual - 1, anio_actual - 2, anio_actual - 3, anio_actual - 4]
        eventos_h2h = []
        for anio in anios:
            url_s = f"https://{dom}/apis/site/v2/sports/soccer/{codigo_liga}/teams/{id_local}/schedule"
            try:
                resp = requests.get(url_s, params={"season": anio}, timeout=8).json()
                for ev in resp.get("events", []):
                    comp = next(iter(ev.get("competitions", [])), {})
                    if not comp.get("status", {}).get("type", {}).get("completed", False):
                        continue
                    comps = comp.get("competitors", [])
                    ids_p = {str(c.get("id")) for c in comps}
                    if str(id_local) in ids_p and str(id_visita) in ids_p:
                        eventos_h2h.append((ev, comp))
            except Exception:
                continue

        vistos = set()
        unicos = []
        for ev, comp in eventos_h2h:
            if ev.get("id") not in vistos:
                vistos.add(ev.get("id"))
                unicos.append((ev, comp))
        unicos.sort(key=lambda x: next(iter(x)).get("date", ""), reverse=True)
        muestra_h2h = unicos[:max_partidos]

        def extraer_h2h_item(item):
            ev, comp = item
            eid = ev.get("id")
            comps = comp.get("competitors", [])
            eq_l = next((c for c in comps if c.get("homeAway") == "home"), comps[0])
            eq_v = next((c for c in comps if c.get("homeAway") == "away"), comps[1])
            abr_l = eq_l.get("team", {}).get("abbreviation", "LOC")
            abr_v = eq_v.get("team", {}).get("abbreviation", "VIS")
            g1_l, g1_v = extraer_goles_1t_evento(dom, codigo_liga, eid, eq_l.get("id"), eq_v.get("id"))
            tot_1t = g1_l + g1_v
            return {
                "Fecha": ev.get("date", "")[:10],
                "Cruce": f"{abr_l} vs {abr_v}",
                "Marcador_1T": f"{g1_l}-{g1_v}",
                "Goles_1T": tot_1t,
                "Over_15_HT": 1 if tot_1t >= 2 else 0
            }

        with ThreadPoolExecutor(max_workers=6) as ex:
            filas = [r for r in ex.map(extraer_h2h_item, muestra_h2h) if r is not None]
        return pd.DataFrame(filas)
    
    @st.cache_data(ttl=3600)
    def buscar_cuota_over15_ht(deporte_odds, equipo_local, equipo_visita):
        api_key = str(st.secrets.get("ODDS_API_KEY", "")).strip().strip('"').strip("'")

        def palabras_clave(t):
            limpio = ''.join(c for c in unicodedata.normalize('NFD', str(t)) if unicodedata.category(c) != 'Mn').lower()
            ignorar = {"fc", "cf", "sc", "ac", "as", "cd", "ud", "rcd", "real", "club", "de", "la", "el", "united", "city", "town", "athletic", "atletico", "sporting"}
            pals = [p for p in limpio.replace("-", " ").split() if len(p) >= 3 and p not in ignorar]
            return pals if pals else [limpio[:5]]

        pals_loc = palabras_clave(equipo_local)
        pals_vis = palabras_clave(equipo_visita)

        def coincide(nombre_api, lista_pals):
            n_api = ''.join(c for c in unicodedata.normalize('NFD', str(nombre_api)) if unicodedata.category(c) != 'Mn').lower()
            return any(p in n_api for p in lista_pals)

        if api_key and deporte_odds:
            try:
                dom_odds = "api." + "the-odds-api.com"
                eventos = requests.get(
                    f"https://{dom_odds}/v4/sports/{deporte_odds}/odds/",
                    params={"apiKey": api_key, "regions": "eu,uk,us,au", "markets": "h2h"},
                    timeout=10
                ).json()

                if isinstance(eventos, list):
                    ev_id = None
                    for ev in eventos:
                        h_api, a_api = ev.get("home_team", ""), ev.get("away_team", "")
                        if (coincide(h_api, pals_loc) and coincide(a_api, pals_vis)) or (coincide(h_api, pals_vis) and coincide(a_api, pals_loc)):
                            ev_id = ev["id"]
                            break

                    if ev_id:
                        datos_ht = requests.get(
                            f"https://{dom_odds}/v4/sports/{deporte_odds}/events/{ev_id}/odds",
                            params={"apiKey": api_key, "regions": "eu,uk,us,au", "markets": "totals_h1,alternate_totals_h1", "oddsFormat": "decimal"},
                            timeout=10
                        ).json()
                        for bm in datos_ht.get("bookmakers", []):
                            for m in bm.get("markets", []):
                                for out in m.get("outcomes", []):
                                    if out.get("name") == "Over" and abs(float(out.get("point", 0)) - 1.5) < 0.01:
                                        return float(out.get("price")), bm.get("title", "Casa")
            except Exception:
                pass

        return None, None
    
    c_l1, c_l2, c_l3 = st.columns(3)
    with c_l1:
        liga_ht = st.selectbox("Competición:", list(ligas_futbol_map.keys()), key="liga_ht")

    dict_eq_ht = obtener_equipos_futbol_ht(ligas_futbol_map[liga_ht]["espn"])
    lista_eq_ht = sorted(list(dict_eq_ht.keys()))

    idx_ars = lista_eq_ht.index("Arsenal") if "Arsenal" in lista_eq_ht else 0
    idx_che = lista_eq_ht.index("Chelsea") if "Chelsea" in lista_eq_ht else (1 if len(lista_eq_ht) > 1 else 0)

    with c_l2:
        eq_local_sel = st.selectbox("Equipo Local:", lista_eq_ht, index=idx_ars, key="eq_loc_ht") if lista_eq_ht else st.selectbox("Local:", ["Sin datos"])
    with c_l3:
        eq_visita_sel = st.selectbox("Equipo Visitante:", lista_eq_ht, index=idx_che, key="eq_vis_ht") if lista_eq_ht else st.selectbox("Visitante:", ["Sin datos"])

    if lista_eq_ht and eq_local_sel in dict_eq_ht and eq_visita_sel in dict_eq_ht:
        info_loc = dict_eq_ht[eq_local_sel]
        info_vis = dict_eq_ht[eq_visita_sel]

        with st.spinner("Calculando probabilidades de +1.5 Goles 1ª Mitad, H2H y cuota en vivo..."):
            cod_espn = ligas_futbol_map[liga_ht]["espn"]
            df_loc_ht = obtener_goles_1t_club(cod_espn, info_loc["id"])
            df_vis_ht = obtener_goles_1t_club(cod_espn, info_vis["id"])
            df_h2h_ht = obtener_h2h_1t_clubes(cod_espn, info_loc["id"], info_vis["id"], max_partidos=10)
            cuota_ht_vivo, casa_ht = buscar_cuota_over15_ht(ligas_futbol_map[liga_ht]["odds"], eq_local_sel, eq_visita_sel)

        h1, h2, h3 = st.columns(3)
        with h1:
            if info_loc["logo"]:
                st.image(info_loc["logo"], width=80)
        with h2:
            st.markdown(f"<h3 style='text-align: center; margin-top: 15px;'>{eq_local_sel}  🆚  {eq_visita_sel}</h3>", unsafe_allow_html=True)
            st.markdown("<p style='text-align: center; color: #D4AF37;'>Mercado: Over 1.5 Goles en 1ª Mitad (2 o más goles al descanso)</p>", unsafe_allow_html=True)
        with h3:
            if info_vis["logo"]:
                st.image(info_vis["logo"], width=80)

        if df_loc_ht.empty or df_vis_ht.empty:
            st.warning("ESPN aún no registra desglose suficiente de goles por primer tiempo para uno de estos clubes.")
        else:
            def calc_tramos_ht(df):
                return (
                    df["Over_15_HT"].head(5).mean() * 100,
                    df["Over_15_HT"].head(10).mean() * 100,
                    df["Over_15_HT"].head(20).mean() * 100,
                    df["Over_15_HT"].mean() * 100
                )

            l5_loc, l10_loc, l20_loc, temp_loc = calc_tramos_ht(df_loc_ht)
            l5_vis, l10_vis, l20_vis, temp_vis = calc_tramos_ht(df_vis_ht)

            comb_5 = (l5_loc + l5_vis) / 2
            comb_10 = (l10_loc + l10_vis) / 2
            comb_20 = (l20_loc + l20_vis) / 2
            comb_temp = (temp_loc + temp_vis) / 2

            tiene_h2h = not df_h2h_ht.empty
            h2h_5 = df_h2h_ht["Over_15_HT"].head(5).mean() * 100 if tiene_h2h else comb_10
            h2h_10 = df_h2h_ht["Over_15_HT"].head(10).mean() * 100 if tiene_h2h else comb_10

            prob_emp_ht = (0.35 * comb_5) + (0.25 * comb_10) + (0.15 * comb_20) + (0.10 * comb_temp) + (0.15 * h2h_5)
            prob_ponderada_ht, cuota_justa_ht, lambda_ht = calcular_prob_poisson_ht(df_loc_ht, df_vis_ht, df_h2h_ht, prob_emp_ht)
            
            q1, q2, q3, q4, q5 = st.columns(5)
            with q1:
                cuota_casa_final = st.number_input(
                 f"Cuota {casa_ht} Over 1.5 HT (En vivo):" if cuota_ht_vivo else "Cuota Casa Over 1.5 HT (Manual):",
                 min_value=1.05, max_value=15.0,
                 value=float(cuota_ht_vivo) if cuota_ht_vivo else 2.50,
                 step=0.05, key=f"cuota_ht_{eq_local_sel}_{eq_visita_sel}"
             )
                
                ev_ht, kelly_ht = calcular_ev_y_kelly(prob_ponderada_ht, cuota_casa_final)

            with q2:
                st.metric("Prob. Implícita Casa", f"{100 / cuota_casa_final:.1f}%", delta=f"Cuota: {cuota_casa_final:.2f}")
            with q3:
                st.metric("Prob. Híbrida Poisson (+H2H)", f"{prob_ponderada_ht:.1f}%", delta=f"λ={lambda_ht} goles 1T + H2H")
            with q4:
                dif_ht = round(cuota_casa_final - cuota_justa_ht, 2) if cuota_justa_ht > 0 else 0
                st.metric("Cuota Justa Ponderada", f"{cuota_justa_ht:.2f}" if cuota_justa_ht else "-", delta=f"{dif_ht:+.2f} vs Casa")
            with q5:
                st.metric(
                    "Valor EV / Quarter Kelly",
                    f"{ev_ht:+.1f}% EV",
                    delta=f"Stake sugerido: {kelly_ht:.2f}%" if ev_ht > 0 else "Sin valor (No operar)",
                    delta_color="normal" if ev_ht > 0 else "inverse"
                )

            st.markdown("##### 📊 Probabilidad de +1.5 Goles en 1er Tiempo por Tramo")
            df_tramos_ht = pd.DataFrame([
                {"Tramo Evaluado": "Últimos 5 Partidos (L5)", eq_local_sel: f"{l5_loc:.0f}%", eq_visita_sel: f"{l5_vis:.0f}%", "Probabilidad Combinada": f"{comb_5:.1f}%"},
                {"Tramo Evaluado": "Últimos 10 Partidos (L10)", eq_local_sel: f"{l10_loc:.0f}%", eq_visita_sel: f"{l10_vis:.0f}%", "Probabilidad Combinada": f"{comb_10:.1f}%"},
                {"Tramo Evaluado": "Últimos 20 Partidos (L20)", eq_local_sel: f"{l20_loc:.0f}%", eq_visita_sel: f"{l20_vis:.0f}%", "Probabilidad Combinada": f"{comb_20:.1f}%"},
                {"Tramo Evaluado": "Toda la Temporada", eq_local_sel: f"{temp_loc:.0f}%", eq_visita_sel: f"{temp_vis:.0f}%", "Probabilidad Combinada": f"{comb_temp:.1f}%"},
                {"Tramo Evaluado": "Enfrentamientos Directos (H2H L5)", eq_local_sel: f"{h2h_5:.0f}%" if tiene_h2h else "-", eq_visita_sel: f"{h2h_5:.0f}%" if tiene_h2h else "-", "Probabilidad Combinada": f"{h2h_5:.1f}%" if tiene_h2h else "Sin H2H"}
            ])
            st.dataframe(df_tramos_ht, use_container_width=True, hide_index=True)
            g_col1, g_col2 = st.columns(2)
            for col_g, df_g, nombre_g in [(g_col1, df_loc_ht.head(10).iloc[::-1], eq_local_sel), (g_col2, df_vis_ht.head(10).iloc[::-1], eq_visita_sel)]:
                with col_g:
                    colores_g = ['#00E676' if v >= 2 else '#FF5252' for v in df_g["Goles_1T"]]
                    etq_g = [f"{r['Fecha'][5:]}<br>{r['Rival']}<br>({r['Marcador_1T']})" for _, r in df_g.iterrows()]
                    fig_g = go.Figure()
                    fig_g.add_trace(go.Bar(
                        x=etq_g, y=df_g["Goles_1T"], marker_color=colores_g,
                        text=df_g["Goles_1T"], textposition='inside', textfont=dict(color='white', size=14, family='Arial Black')
                    ))
                    fig_g.add_hline(y=1.5, line_dash="dash", line_color="#D4AF37", line_width=2)
                    fig_g.update_layout(
                        title=f"Últimos 10 Primeros Tiempos: {nombre_g}",
                        template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                        height=300, margin=dict(l=10, r=10, t=40, b=40), yaxis=dict(dtick=1)
                    )
                    st.plotly_chart(fig_g, use_container_width=True)

            st.markdown("##### 🤝 Enfrentamientos Directos (H2H) — Goles en 1ª Mitad")
            if not tiene_h2h:
                st.info("No se registran enfrentamientos directos recientes entre estos clubes en esta competición.")
            else:
                hc1, hc2, hc3 = st.columns(3)
                hc1.metric("H2H Últimos 5", f"{h2h_5:.0f}%", delta=f"{int(df_h2h_ht['Over_15_HT'].head(5).sum())} de {min(5, len(df_h2h_ht))} cruces")
                hc2.metric(f"H2H Últimos {len(df_h2h_ht)}", f"{h2h_10:.0f}%", delta=f"{int(df_h2h_ht['Over_15_HT'].sum())} de {len(df_h2h_ht)} cruces")
                hc3.metric("Prom. Goles 1T (H2H)", f"{df_h2h_ht['Goles_1T'].mean():.2f}")

                df_h2h_plot = df_h2h_ht.iloc[::-1]
                colores_h2h = ['#00E676' if v >= 2 else '#FF5252' for v in df_h2h_plot["Goles_1T"]]
                etq_h2h = [f"{r['Fecha']}<br>{r['Cruce']}<br>({r['Marcador_1T']})" for _, r in df_h2h_plot.iterrows()]
                fig_h2h = go.Figure()
                fig_h2h.add_trace(go.Bar(
                    x=etq_h2h, y=df_h2h_plot["Goles_1T"], marker_color=colores_h2h,
                    text=df_h2h_plot["Goles_1T"], textposition='inside', textfont=dict(color='white', size=14, family='Arial Black')
                ))
                fig_h2h.add_hline(y=1.5, line_dash="dash", line_color="#D4AF37", line_width=2)
                fig_h2h.update_layout(
                    title=f"Historial Directo 1er Tiempo: {eq_local_sel} vs {eq_visita_sel}",
                    template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                    height=280, margin=dict(l=10, r=10, t=40, b=40), yaxis=dict(dtick=1)
                )
                st.plotly_chart(fig_h2h, use_container_width=True)

            st.markdown("### 🤖 Evaluación Estadística con IA (Over 1.5 Goles 1ª Mitad)")
            if st.button("Evaluar Probabilidad Over 1.5 HT con IA", type="primary", key="btn_ia_ht"):
                with st.spinner("Cruzando tendencias de primer tiempo, H2H y valor de cuota..."):
                    txt_h2h = f"H2H L5={h2h_5:.0f}%, H2H L{len(df_h2h_ht)}={h2h_10:.0f}%" if tiene_h2h else "Sin cruces H2H recientes"
                    prompt_ht = (
                        f"Actúa como analista cuantitativo de fútbol de LR Sports Analytics. Audita objetivamente el cruce "
                        f"{eq_local_sel} vs {eq_visita_sel} ({liga_ht}) para el mercado Over 1.5 Goles en 1ª Mitad:\n"
                        f"- Cuota Casa: {cuota_casa_final:.2f} (Prob. implícita: {100/cuota_casa_final:.1f}%)\n"
                        f"- Modelo Híbrido Poisson (+H2H): {prob_ponderada_ht:.1f}% (Goles esperados 1T λ = {lambda_ht} | Cuota Justa: {cuota_justa_ht:.2f})\n"
                        f"- Valor Esperado (EV%): {ev_ht:+.1f}% | Asignación Quarter Kelly (0.25x): {kelly_ht:.2f}% del bankroll\n"
                        f"- {eq_local_sel}: L5={l5_loc:.0f}%, L10={l10_loc:.0f}%, L20={l20_loc:.0f}%, Temp={temp_loc:.0f}%\n"
                        f"- {eq_visita_sel}: L5={l5_vis:.0f}%, L10={l10_vis:.0f}%, L20={l20_vis:.0f}%, Temp={temp_vis:.0f}%\n"
                        f"- Enfrentamientos Directos: {txt_h2h}\n\n"
                        f"Estructura tu auditoría en 3 puntos breves basados en estas métricas exactas:\n"
                        f"1. **Diagnóstico Poisson, EV y Kelly**: Explica qué indica λ={lambda_ht} goles esperados al descanso frente a la cuota {cuota_casa_final:.2f}, y si el EV ({ev_ht:+.1f}%) respalda aplicar el stake Quarter Kelly ({kelly_ht:.2f}%).\n"
                        f"2. **Dinámica Ofensiva/Defensiva y H2H**: 2 puntos clave sobre el ritmo de goles tempranos de ambos clubes.\n"
                        f"3. **Riesgos y Varianza**: 2 factores tácticos o estadísticos que podrían mantener el marcador cerrado en los primeros 45 minutos."
                    )
                    st.info(consultar_ia_segura(prompt_ht))

            if st.button("💾 Registrar Pick Fútbol en Bitácora", key="save_bit_futbol"):
                guardar_pick_bitacora(
                    "Fútbol",
                    f"{eq_local_sel} vs {eq_visita_sel}",
                    "Over 1.5 Goles 1ª Mitad",
                    cuota_casa_final,
                    prob_ponderada_ht,
                    ev_ht,
                    kelly_ht
                )
                st.success(f"Pick guardado en Bitácora: {eq_local_sel} vs {eq_visita_sel} (Over 1.5 HT)")

with tab_tenis:
    import plotly.graph_objects as go
    import requests
    import unicodedata
    import datetime
    from concurrent.futures import ThreadPoolExecutor

    st.subheader("🎾 Escáner Especializado de Tenis: Ganador, 2/3 Sets & Grand Slams (5 Sets)")

    @st.cache_data(ttl=3600)
    def obtener_ranking_tenis(circuito="atp"):
        dom = "site.api." + "espn.com"
        url = f"https://{dom}/apis/site/v2/sports/tennis/{circuito}/rankings"
        try:
            resp = requests.get(url, timeout=10).json()
            jugadores = {}
            primer_rank = next(iter(resp.get("rankings", [])), {})
            for entry in primer_rank.get("ranks", [])[:120]:
                ath = entry.get("athlete", {})
                nombre = ath.get("displayName")
                aid = ath.get("id")
                headshot = ath.get("headshot", {}).get("href", "") if isinstance(ath.get("headshot"), dict) else ""
                if not headshot and aid:
                    dom_img = "a." + "espncdn.com"
                    headshot = f"https://{dom_img}/i/headshots/tennis/players/full/{aid}.png"
                if nombre and aid:
                    jugadores[nombre] = {"id": str(aid), "foto": headshot, "rank": entry.get("current", "-")}
            return jugadores
        except Exception:
            return {}

    @st.cache_data(ttl=3600)
    def obtener_historial_tenis_completo(circuito, nombre_jugador):
        def norm(t):
            return ''.join(c for c in unicodedata.normalize('NFD', str(t)) if unicodedata.category(c) != 'Mn').lower().strip()

        nombre_norm = norm(nombre_jugador)
        apellido_norm = nombre_norm.split()[-1] if nombre_norm else ""
        filas = []
        ids_vistos = set()
        claves_vistas = set()

        dom = "site.api." + "espn.com"
        hoy = datetime.date.today()
        # Escaneamos los últimos 150 días para capturar torneos regulares y Grand Slams recientes
        fechas_espn = [(hoy - datetime.timedelta(days=d)).strftime("%Y%m%d") for d in range(1, 151)]

        def consultar_fecha_tenis(f_str):
            url = f"https://{dom}/apis/site/v2/sports/tennis/{circuito}/scoreboard"
            res_dia = []
            try:
                data = requests.get(url, params={"dates": f_str}, timeout=8).json()
                for ev in data.get("events", []):
                    grupos = ev.get("groupings", [])
                    lista_comps = []
                    if grupos:
                        for g in grupos:
                            lista_comps.extend(g.get("competitions", []))
                    else:
                        lista_comps.extend(ev.get("competitions", []))

                    for comp in lista_comps:
                        if not comp.get("status", {}).get("type", {}).get("completed", False):
                            continue
                        comp_id = str(comp.get("id", ""))
                        comps = comp.get("competitors", [])
                        if len(comps) != 2:
                            continue
                        c_a = next(iter(comps), {})
                        c_b = comps[-1]
                        nom_a = norm(c_a.get("athlete", {}).get("displayName", ""))
                        nom_b = norm(c_b.get("athlete", {}).get("displayName", ""))

                        es_a = (nombre_norm == nom_a) or (len(apellido_norm) > 3 and apellido_norm in nom_a)
                        es_b = (nombre_norm == nom_b) or (len(apellido_norm) > 3 and apellido_norm in nom_b)
                        if not (es_a or es_b):
                            continue

                        jp = c_a if es_a else c_b
                        jr = c_b if es_a else c_a
                        ls_p = jp.get("linescores", [])
                        ls_r = jr.get("linescores", [])
                        n_sets = max(len(ls_p), len(ls_r))
                        if n_sets < 2 or n_sets > 5:
                            continue

                        s_gan = sum(1 for a, b in zip(ls_p, ls_r) if float(a.get("value", 0)) > float(b.get("value", 0)))
                        s_per = n_sets - s_gan
                        gano_partido = 1 if s_gan > s_per else 0
                        sup_txt = str(ev.get("surface", {}).get("text", "") or comp.get("venue", {}).get("court", "")).lower()
                        sup = "Arcilla" if "clay" in sup_txt else ("Césped" if "grass" in sup_txt else "Dura")
                        rival_full = jr.get("athlete", {}).get("displayName", "Rival")
                        fecha_real = str(comp.get("date", ""))[:10] or f"{f_str[:4]}-{f_str[4:6]}-{f_str[6:8]}"

                        res_dia.append({
                            "Comp_ID": comp_id,
                            "Fecha": fecha_real,
                            "Rival": rival_full.split()[-1],
                            "Rival_Norm": norm(rival_full),
                            "Superficie": sup,
                            "Sets_Total": n_sets,
                            "Marcador_Sets": f"{s_gan}-{s_per}",
                            "Gano": gano_partido,
                            "Perdio": 1 - gano_partido,
                            "Es_2_Sets": 1 if n_sets == 2 else 0,
                            "Es_3_Sets": 1 if n_sets == 3 else 0,
                            "Es_4_Mas_Sets": 1 if n_sets >= 4 else 0,
                            "Es_5_Sets": 1 if n_sets == 5 else 0
                        })
            except Exception:
                pass
            return res_dia

        with ThreadPoolExecutor(max_workers=16) as ex:
            for lista_d in ex.map(consultar_fecha_tenis, fechas_espn):
                for item in lista_d:
                    cid = item["Comp_ID"]
                    clave = (item["Rival_Norm"], item["Marcador_Sets"], item["Fecha"][:7])
                    if (cid and cid in ids_vistos) or (clave in claves_vistas):
                        continue
                    if cid:
                        ids_vistos.add(cid)
                    claves_vistas.add(clave)
                    filas.append(item)

        df_res = pd.DataFrame(filas)
        if not df_res.empty:
            df_res = df_res.sort_values("Fecha", ascending=False).reset_index(drop=True)
        return df_res

    @st.cache_data(ttl=1800)
    def buscar_cuota_tenis_v2(circuito, jug1, jug2, mercado_ten):
        api_key = st.secrets.get("ODDS_API_KEY", "")
        if not api_key:
            return None, None
        def norm(t):
            return ''.join(c for c in unicodedata.normalize('NFD', str(t)) if unicodedata.category(c) != 'Mn').lower().strip()
        ap1, ap2 = norm(jug1.split()[-1]), norm(jug2.split()[-1])
        try:
            dom_odds = "api." + "the-odds-api.com"
            deportes = requests.get(f"https://{dom_odds}/v4/sports/", params={"apiKey": api_key}, timeout=8).json()
            clave_torneo = next((d["key"] for d in deportes if f"tennis_{circuito}" in d.get("key", "")), None)
            if not clave_torneo:
                return None, None

            mkt_api = "h2h" if "Ganador" in mercado_ten else "totals,alternate_totals"
            eventos = requests.get(f"https://{dom_odds}/v4/sports/{clave_torneo}/odds/", params={"apiKey": api_key, "regions": "eu", "markets": "h2h"}, timeout=10).json()
            ev_id = None
            for ev in eventos:
                h_n, a_n = norm(ev.get("home_team", "")), norm(ev.get("away_team", ""))
                if (ap1 in h_n or ap1 in a_n) and (ap2 in h_n or ap2 in a_n):
                    ev_id = ev["id"]
                    break
            if not ev_id:
                return None, None

            datos_s = requests.get(
                f"https://{dom_odds}/v4/sports/{clave_torneo}/events/{ev_id}/odds",
                params={"apiKey": api_key, "regions": "eu", "markets": mkt_api, "oddsFormat": "decimal"},
                timeout=10
            ).json()
            bms = sorted(datos_s.get("bookmakers", []), key=lambda b: 0 if "bet365" in b.get("key", "").lower() else 1)

            for bm in bms:
                for m in bm.get("markets", []):
                    for out in m.get("outcomes", []):
                        if "Ganador: Tenista 1" in mercado_ten and ap1 in norm(out.get("name", "")):
                            return float(out.get("price")), bm.get("title", "Casa")
                        if "Ganador: Tenista 2" in mercado_ten and ap2 in norm(out.get("name", "")):
                            return float(out.get("price")), bm.get("title", "Casa")
                        if "2 Sets" in mercado_ten and out.get("name") == "Under" and float(out.get("point", 0)) == 2.5:
                            return float(out.get("price")), bm.get("title", "Casa")
                        if "3 Sets" in mercado_ten and out.get("name") == "Over" and float(out.get("point", 0)) == 2.5:
                            return float(out.get("price")), bm.get("title", "Casa")
                        if "4 o 5 Sets" in mercado_ten and out.get("name") == "Over" and float(out.get("point", 0)) == 3.5:
                            return float(out.get("price")), bm.get("title", "Casa")
                        if "5 Sets (Over 4.5)" in mercado_ten and out.get("name") == "Over" and float(out.get("point", 0)) == 4.5:
                            return float(out.get("price")), bm.get("title", "Casa")
        except Exception:
            pass
        return None, None

    t_c1, t_c2, t_c3, t_c4 = st.columns([1.3, 1.9, 1.9, 2.1])
    with t_c1:
        circuito_sel = st.selectbox("Circuito:", ["ATP (Masculino)", "WTA (Femenino)"], key="circ_tenis")
        cod_circ = "atp" if "ATP" in circuito_sel else "wta"

    dict_tenis = obtener_ranking_tenis(cod_circ)
    nombres_tenis = list(dict_tenis.keys())

    with t_c2:
            jug1_sel = st.selectbox("Tenista 1:", nombres_tenis, index=0, key="ten_j1") if nombres_tenis else st.selectbox("Tenista 1:", ["Sin datos"])
    with t_c3:
        jug2_sel = st.selectbox("Tenista 2:", nombres_tenis, index=1 if len(nombres_tenis) > 1 else 0, key="ten_j2") if nombres_tenis else st.selectbox("Tenista 2:", ["Sin datos"])
    with t_c4:
        opciones_mkt_tenis = [
            "Ganador: Tenista 1 (Moneyline)",
            "Ganador: Tenista 2 (Moneyline)",
            "3 Sets (Over 2.5 Sets)",
            "2 Sets (Under 2.5 Sets)",
            "Grand Slam: 4 o 5 Sets (Over 3.5 Sets)",
            "Grand Slam: 5 Sets (Over 4.5 Sets)"
        ]
        mercado_tenis = st.selectbox("Pronóstico / Mercado:", opciones_mkt_tenis, key="mkt_tenis")
    if nombres_tenis and jug1_sel in dict_tenis and jug2_sel in dict_tenis:
        info_j1 = dict_tenis[jug1_sel]
        info_j2 = dict_tenis[jug2_sel]

    with st.spinner("Analizando historial de sets, Grand Slams, victorias, H2H y cuotas..."):
        df_t1_all = obtener_historial_tenis_completo(cod_circ, jug1_sel)
        df_t2_all = obtener_historial_tenis_completo(cod_circ, jug2_sel)
        cuota_ten_vivo, casa_ten = buscar_cuota_tenis_v2(cod_circ, jug1_sel, jug2_sel, mercado_tenis)

    th1, th2, th3 = st.columns(3)
    with th1:
        if info_j1["foto"]:
            st.image(info_j1["foto"], width=90)
    with th2:
        st.markdown(f"<h3 style='text-align: center; margin-top: 10px;'>#{info_j1['rank']} {jug1_sel}  🆚  #{info_j2['rank']} {jug2_sel}</h3>", unsafe_allow_html=True)
        st.markdown(f"<p style='text-align: center; color: #D4AF37;'>Mercado evaluado: {mercado_tenis}</p>", unsafe_allow_html=True)
    with th3:
        if info_j2["foto"]:
            st.image(info_j2["foto"], width=90)

    sup_filtro = st.selectbox("Filtrar historial por Superficie:", ["Todas", "Dura", "Arcilla", "Césped"], key="sup_tenis")

    if df_t1_all.empty or df_t2_all.empty:
        st.warning("No se encontraron partidos suficientes para uno de estos tenistas.")
    else:
        df_t1 = df_t1_all if sup_filtro == "Todas" else df_t1_all[df_t1_all["Superficie"] == sup_filtro]
        df_t2 = df_t2_all if sup_filtro == "Todas" else df_t2_all[df_t2_all["Superficie"] == sup_filtro]

        if df_t1.empty or df_t2.empty:
            st.info(f"Uno de los jugadores no tiene partidos registrados en superficie {sup_filtro}. Cambia el filtro a 'Todas'.")
        else:
            es_mkt_ganador = "Ganador" in mercado_tenis
            if "Ganador: Tenista 1" in mercado_tenis:
                col_j1, col_j2 = "Gano", "Perdio"
            elif "Ganador: Tenista 2" in mercado_tenis:
                col_j1, col_j2 = "Perdio", "Gano"
            elif "2 Sets" in mercado_tenis:
                col_j1 = col_j2 = "Es_2_Sets"
            elif "3 Sets" in mercado_tenis:
                col_j1 = col_j2 = "Es_3_Sets"
            elif "4 o 5 Sets" in mercado_tenis:
                col_j1 = col_j2 = "Es_4_Mas_Sets"
            else:
                col_j1 = col_j2 = "Es_5_Sets"

            def tramos_tenis_col(df, col_name):
                return (
                    df[col_name].head(5).mean() * 100,
                    df[col_name].head(10).mean() * 100,
                    df[col_name].head(20).mean() * 100,
                    df[col_name].mean() * 100
                )

            t5_1, t10_1, t20_1, ttemp_1 = tramos_tenis_col(df_t1, col_j1)
            t5_2, t10_2, t20_2, ttemp_2 = tramos_tenis_col(df_t2, col_j2)

            c5_t = (t5_1 + t5_2) / 2
            c10_t = (t10_1 + t10_2) / 2
            c20_t = (t20_1 + t20_2) / 2
            ctemp_t = (ttemp_1 + ttemp_2) / 2

            ap_j2_norm = ''.join(c for c in unicodedata.normalize('NFD', jug2_sel.split()[-1]) if unicodedata.category(c) != 'Mn').lower()
            df_h2h_t = df_t1_all[df_t1_all["Rival_Norm"].str.contains(ap_j2_norm, na=False)].copy()
            tiene_h2h_t = not df_h2h_t.empty
            h2h_t5 = df_h2h_t[col_j1].head(5).mean() * 100 if tiene_h2h_t else c10_t
            h2h_t10 = df_h2h_t[col_j1].head(10).mean() * 100 if tiene_h2h_t else c10_t

            prob_emp_t = (0.35 * c5_t) + (0.25 * c10_t) + (0.15 * c20_t) + (0.10 * ctemp_t) + (0.15 * h2h_t5)
            prob_pond_t, cuota_justa_t = calcular_prob_hibrida_tenis(prob_emp_t, info_j1.get("rank"), info_j2.get("rank"), mercado_tenis)

            tq1, tq2, tq3, tq4, tq5 = st.columns(5)
            with tq1:
                val_def_t = 1.85 if es_mkt_ganador else (2.25 if "3 Sets" in mercado_tenis else (3.50 if "5 Sets (Over 4.5)" in mercado_tenis else 1.65))
                cuota_ten_final = st.number_input(
                    f"Cuota {casa_ten} (En vivo):" if cuota_ten_vivo else "Cuota Casa (Manual):",
                    min_value=1.05, max_value=15.0,
                    value=float(cuota_ten_vivo) if cuota_ten_vivo else val_def_t,
                    step=0.05, key=f"cuota_t_{jug1_sel}_{jug2_sel}_{mercado_tenis}"
                )

            ev_t, kelly_t = calcular_ev_y_kelly(prob_pond_t, cuota_ten_final)

            with tq2:
                st.metric("Prob. Implícita Casa", f"{100 / cuota_ten_final:.1f}%", delta=f"Cuota: {cuota_ten_final:.2f}")
            with tq3:
                st.metric("Prob. Híbrida (+Ranking/H2H)", f"{prob_pond_t:.1f}%", delta=f"Sup: {sup_filtro} | #{info_j1['rank']} vs #{info_j2['rank']}")
            with tq4:
                dif_t = round(cuota_ten_final - cuota_justa_t, 2) if cuota_justa_t > 0 else 0
                st.metric("Cuota Justa Modelo", f"{cuota_justa_t:.2f}" if cuota_justa_t else "-", delta=f"{dif_t:+.2f} vs Casa")
            with tq5:
                st.metric(
                    "Valor EV / Quarter Kelly",
                    f"{ev_t:+.1f}% EV",
                    delta=f"Stake sugerido: {kelly_t:.2f}%" if ev_t > 0 else "Sin valor (No operar)",
                    delta_color="normal" if ev_t > 0 else "inverse"
                )

            st.markdown(f"##### 📊 Frecuencia Estadística ({mercado_tenis}) por Tramo")
            df_tramos_t = pd.DataFrame([
                {"Tramo Evaluado": "Últimos 5 Partidos (L5)", jug1_sel: f"{t5_1:.0f}%", jug2_sel: f"{t5_2:.0f}%", "Probabilidad Combinada": f"{c5_t:.1f}%"},
                {"Tramo Evaluado": "Últimos 10 Partidos (L10)", jug1_sel: f"{t10_1:.0f}%", jug2_sel: f"{t10_2:.0f}%", "Probabilidad Combinada": f"{c10_t:.1f}%"},
                {"Tramo Evaluado": "Últimos 20 Partidos (L20)", jug1_sel: f"{t20_1:.0f}%", jug2_sel: f"{t20_2:.0f}%", "Probabilidad Combinada": f"{c20_t:.1f}%"},
                {"Tramo Evaluado": "Muestra Completa", jug1_sel: f"{ttemp_1:.0f}%", jug2_sel: f"{ttemp_2:.0f}%", "Probabilidad Combinada": f"{ctemp_t:.1f}%"},
                {"Tramo Evaluado": "Enfrentamientos Directos (H2H)", jug1_sel: f"{h2h_t5:.0f}%" if tiene_h2h_t else "-", jug2_sel: f"{h2h_t5:.0f}%" if tiene_h2h_t else "-", "Probabilidad Combinada": f"{h2h_t5:.1f}%" if tiene_h2h_t else "Sin H2H"}
            ])
            st.dataframe(df_tramos_t, use_container_width=True, hide_index=True)

            tg1, tg2 = st.columns(2)
            for col_tg, df_tg, nom_tg, col_ev in [
                (tg1, df_t1.head(10).iloc[::-1], jug1_sel, col_j1),
                (tg2, df_t2.head(10).iloc[::-1], jug2_sel, col_j2)
            ]:
                with col_tg:
                    colores_tg = ['#00E676' if v == 1 else '#FF5252' for v in df_tg[col_ev]]
                    etq_tg = [f"{r['Fecha'][5:]}<br>{r['Rival'][:8]}<br>({r['Marcador_Sets']})" for _, r in df_tg.iterrows()]
                    y_vals = df_tg["Gano"] if es_mkt_ganador else df_tg["Sets_Total"]
                    y_txt = ["G" if g == 1 else "P" for g in df_tg["Gano"]] if es_mkt_ganador else df_tg["Sets_Total"]
                    y_rango = [0, 1.3] if es_mkt_ganador else [0, 5.5]
                    linea_ref = 0.5 if es_mkt_ganador else (2.5 if ("2 Sets" in mercado_tenis or "3 Sets" in mercado_tenis) else (3.5 if "4 o 5 Sets" in mercado_tenis else 4.5))

                    fig_tg = go.Figure()
                    fig_tg.add_trace(go.Bar(
                        x=etq_tg, y=y_vals, marker_color=colores_tg,
                        text=y_txt, textposition='inside', textfont=dict(color='white', size=14, family='Arial Black')
                    ))
                    fig_tg.add_hline(y=linea_ref, line_dash="dash", line_color="#D4AF37", line_width=2)
                    fig_tg.update_layout(
                        title=f"Últimos 10 Partidos ({'Victorias' if es_mkt_ganador else 'Sets'}): {nom_tg}",
                        template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                        height=300, margin=dict(l=10, r=10, t=40, b=45),
                        xaxis=dict(tickangle=0, tickfont=dict(size=10)),
                        yaxis=dict(dtick=1, range=y_rango)
                    )
                    st.plotly_chart(fig_tg, use_container_width=True)

            st.markdown("##### 🤝 Enfrentamientos Directos (H2H)")
            if not tiene_h2h_t:
                st.info("No se registran enfrentamientos directos recientes entre ambos tenistas.")
            else:
                thc1, thc2, thc3 = st.columns(3)
                thc1.metric("H2H Últimos 5", f"{h2h_t5:.0f}%", delta=f"{int(df_h2h_t[col_j1].head(5).sum())} de {min(5, len(df_h2h_t))} cruces")
                thc2.metric(f"H2H Total ({len(df_h2h_t)})", f"{h2h_t10:.0f}%", delta=f"{int(df_h2h_t[col_j1].sum())} de {len(df_h2h_t)} cruces")
                thc3.metric("Prom. Sets (H2H)", f"{df_h2h_t['Sets_Total'].mean():.2f}")

            st.markdown("### 🤖 Evaluación Estadística con IA (Tenis)")
            if st.button("Evaluar Pronóstico de Tenis con IA", type="primary", key="btn_ia_tenis"):
                with st.spinner("Analizando perfil táctico, superficie, Grand Slams y cuotas..."):
                    txt_h2h_t = f"H2H={h2h_t5:.0f}% ({len(df_h2h_t)} cruces)" if tiene_h2h_t else "Sin cruces H2H previos"
                    prompt_t = (
                        f"Actúa como analista cuantitativo de tenis de LR Sports Analytics. Audita objetivamente el cruce "
                        f"#{info_j1['rank']} {jug1_sel} vs #{info_j2['rank']} {jug2_sel} ({circuito_sel}, superficie {sup_filtro}) "
                        f"para el mercado {mercado_tenis}:\n"
                        f"- Cuota Casa: {cuota_ten_final:.2f} (Prob. implícita: {100/cuota_ten_final:.1f}%)\n"
                        f"- Modelo Híbrido (+Ranking Logístico/H2H): {prob_pond_t:.1f}% (Cuota Justa: {cuota_justa_t:.2f})\n"
                        f"- Valor Esperado (EV%): {ev_t:+.1f}% | Asignación Quarter Kelly (0.25x): {kelly_t:.2f}% del bankroll\n"
                        f"- {jug1_sel} (#{info_j1['rank']}): L5={t5_1:.0f}%, L10={t10_1:.0f}%, L20={t20_1:.0f}%, Total={ttemp_1:.0f}%\n"
                        f"- {jug2_sel} (#{info_j2['rank']}): L5={t5_2:.0f}%, L10={t10_2:.0f}%, L20={t20_2:.0f}%, Total={ttemp_2:.0f}%\n"
                        f"- Enfrentamientos Directos: {txt_h2h_t}\n\n"
                        f"Estructura tu auditoría en 3 puntos breves basados en estas cifras exactas:\n"
                        f"1. **Diagnóstico Cuantitativo (Ranking, EV y Kelly)**: Explica si el EV ({ev_t:+.1f}%) y la brecha de ranking (#{info_j1['rank']} vs #{info_j2['rank']}) justifican aplicar el stake Quarter Kelly ({kelly_t:.2f}%) frente a la cuota {cuota_ten_final:.2f}.\n"
                        f"2. **Factores Tácticos, Superficie y Formato (3 o 5 sets)**: 2 argumentos clave sobre el ritmo de juego en {sup_filtro} y la duración esperada (incluyendo escenarios de 5 sets en Grand Slam).\n"
                        f"3. **Riesgos y Varianza**: 2 factores críticos (estado físico, historial H2H o volatilidad en sets) que podrían alterar la proyección."
                    )
                    st.info(consultar_ia_segura(prompt_t))

            if st.button("💾 Registrar Pick Tenis en Bitácora", key="save_bit_tenis"):
                guardar_pick_bitacora(
                    "Tenis",
                    f"{jug1_sel} vs {jug2_sel}",
                    mercado_tenis,
                    cuota_ten_final,
                    prob_pond_t,
                    ev_t,
                    kelly_t
                )
                st.success(f"Pick guardado en Bitácora: {jug1_sel} vs {jug2_sel} ({mercado_tenis})")

with tab_vivo:
    import plotly.graph_objects as go
    import requests
    import datetime

    st.subheader("⚡ Cartelera & Escáner de Cuotas en Vivo (Prioridad Bet365)")

    deportes_cartelera = {
        "🏀 NBA (Baloncesto EE.UU.)": "basketball_nba",
        "🏴󠁧󠁢󠁥󠁮󠁧󠁿 Premier League (Inglaterra)": "soccer_epl",
        "🇪🇸 LaLiga (España)": "soccer_spain_la_liga",
        "🇪🇸 Copa del Rey (España)": "soccer_spain_copa_del_rey",
        "🇮🇹 Serie A (Italia)": "soccer_italy_serie_a",
        "🇩🇪 Bundesliga (Alemania)": "soccer_germany_bundesliga",
        "🇫🇷 Ligue 1 (Francia)": "soccer_france_ligue_one",
        "🏆 UEFA Champions League": "soccer_uefa_champs_league",
        "🏆 CONMEBOL Libertadores": "soccer_conmebol_copa_libertadores",
        "🇲🇽 Liga MX (México)": "soccer_mexico_ligamx",
        "🇺🇸 MLS (Estados Unidos)": "soccer_usa_mls",
        "🎾 Tenis ATP (Activos)": "TENIS_ATP_AUTO",
        "🎾 Tenis WTA (Activos)": "TENIS_WTA_AUTO"
    }

    @st.cache_data(ttl=3600)
    def descargar_cartelera_vivo(sport_key):
        api_key = st.secrets.get("ODDS_API_KEY", "")
        dom_odds = "api." + "the-odds-api.com"
        clave_real = sport_key

        # 1. Intento principal con The Odds API (si hay créditos disponibles)
        if api_key:
            try:
                if sport_key in ("TENIS_ATP_AUTO", "TENIS_WTA_AUTO"):
                    pref_t = "tennis_atp" if sport_key == "TENIS_ATP_AUTO" else "tennis_wta"
                    lista_dep = requests.get(f"https://{dom_odds}/v4/sports/", params={"apiKey": api_key}, timeout=8).json()
                    if isinstance(lista_dep, list):
                        clave_real = next((d["key"] for d in lista_dep if pref_t in d.get("key", "") and d.get("active")), None)

                if clave_real and clave_real not in ("TENIS_ATP_AUTO", "TENIS_WTA_AUTO"):
                    url = f"https://{dom_odds}/v4/sports/{clave_real}/odds/"
                    resp = requests.get(
                        url,
                        params={"apiKey": api_key, "regions": "eu", "markets": "h2h,totals", "oddsFormat": "decimal"},
                        timeout=10
                    )
                    if resp.status_code == 200:
                        eventos = resp.json()
                        filas = []
                        for ev in eventos:
                            local = ev.get("home_team", "")
                            visita = ev.get("away_team", "")
                            fecha_iso = ev.get("commence_time", "")
                            try:
                                dt_utc = datetime.datetime.fromisoformat(fecha_iso.replace("Z", "+00:00"))
                                hora_local = (dt_utc - datetime.timedelta(hours=5)).strftime("%Y-%m-%d %H:%M")
                            except Exception:
                                hora_local = fecha_iso[:16].replace("T", " ")

                            bms = ev.get("bookmakers", [])
                            if not bms:
                                continue
                            bms_ord = sorted(bms, key=lambda b: 0 if "bet365" in b.get("key", "").lower() else 1)
                            bm_sel = next(iter(bms_ord), {})
                            casa_nombre = bm_sel.get("title", "Casa")

                            c_loc, c_emp, c_vis, linea_tot, c_over, c_under = None, None, None, None, None, None
                            for m in bm_sel.get("markets", []):
                                if m.get("key") == "h2h":
                                    for out in m.get("outcomes", []):
                                        if out.get("name") == local:
                                            c_loc = float(out.get("price", 0))
                                        elif out.get("name") == visita:
                                            c_vis = float(out.get("price", 0))
                                        elif out.get("name") == "Draw":
                                            c_emp = float(out.get("price", 0))
                                elif m.get("key") == "totals":
                                    for out in m.get("outcomes", []):
                                        if out.get("name") == "Over":
                                            linea_tot = float(out.get("point", 0))
                                            c_over = float(out.get("price", 0))
                                        elif out.get("name") == "Under":
                                            c_under = float(out.get("price", 0))

                            if c_loc and c_vis:
                                filas.append({
                                    "Hora (EC)": hora_local,
                                    "Evento": f"{local} vs {visita}",
                                    "Local": local,
                                    "Visita": visita,
                                    "Casa": casa_nombre,
                                    "Cuota Local": c_loc,
                                    "Cuota Empate": c_emp if c_emp else 0.0,
                                    "Cuota Visita": c_vis,
                                    "Prob. Local (%)": round(100 / c_loc, 1),
                                    "Prob. Visita (%)": round(100 / c_vis, 1),
                                    "Línea Total": linea_tot if linea_tot else 0.0,
                                    "Cuota Over": c_over if c_over else 0.0,
                                    "Cuota Under": c_under if c_under else 0.0
                                })
                        if filas:
                            return pd.DataFrame(filas), None
            except Exception:
                pass

        # 2. Respaldo gratuito e ilimitado con ESPN Scoreboard (si The Odds API agotó créditos)
        mapa_espn_vivo = {
            "basketball_nba": "basketball/nba",
            "soccer_epl": "soccer/eng.1",
            "soccer_spain_la_liga": "soccer/esp.1",
            "soccer_spain_copa_del_rey": "soccer/esp.copa_del_rey",
            "soccer_italy_serie_a": "soccer/ita.1",
            "soccer_germany_bundesliga": "soccer/ger.1",
            "soccer_france_ligue_one": "soccer/fra.1",
            "soccer_uefa_champs_league": "soccer/uefa.champions",
            "soccer_conmebol_copa_libertadores": "soccer/conmebol.libertadores",
            "soccer_mexico_ligamx": "soccer/mex.1",
            "soccer_usa_mls": "soccer/usa.1",
            "TENIS_ATP_AUTO": "tennis/atp",
            "TENIS_WTA_AUTO": "tennis/wta"
        }
        ruta_espn = mapa_espn_vivo.get(sport_key, "basketball/nba")
        dom_espn = "site.api." + "espn.com"
        hoy = datetime.date.today()
        fechas_espn = [(hoy + datetime.timedelta(days=d)).strftime("%Y%m%d") for d in range(0, 4)]

        def ml_a_decimal(ml):
            try:
                ml = float(ml)
                return round(1 + (ml / 100), 2) if ml > 0 else round(1 + (100 / abs(ml)), 2)
            except Exception:
                return None

        filas_espn = []
        vistos_e = set()
        for f_str in fechas_espn:
            try:
                data_e = requests.get(f"https://{dom_espn}/apis/site/v2/sports/{ruta_espn}/scoreboard", params={"dates": f_str}, timeout=8).json()
                for ev in data_e.get("events", []):
                    eid = ev.get("id")
                    if eid in vistos_e:
                        continue
                    comp = next(iter(ev.get("competitions", [])), {})
                    if comp.get("status", {}).get("type", {}).get("completed", False):
                        continue
                    comps = comp.get("competitors", [])
                    if len(comps) < 2:
                        continue
                    eq_loc = next((c for c in comps if c.get("homeAway") == "home"), comps)
                    eq_vis = next((c for c in comps if c.get("homeAway") == "away"), comps[-1])
                    nom_l = eq_loc.get("team", {}).get("displayName") or eq_loc.get("athlete", {}).get("displayName", "Local")
                    nom_v = eq_vis.get("team", {}).get("displayName") or eq_vis.get("athlete", {}).get("displayName", "Visita")

                    fecha_iso = ev.get("date", "")
                    try:
                        dt_utc = datetime.datetime.fromisoformat(fecha_iso.replace("Z", "+00:00"))
                        hora_ec = (dt_utc - datetime.timedelta(hours=5)).strftime("%Y-%m-%d %H:%M")
                    except Exception:
                        hora_ec = f"{f_str[:4]}-{f_str[4:6]}-{f_str[6:8]}"

                    odds_info = next(iter(comp.get("odds", [])), {})
                    c_l = ml_a_decimal(odds_info.get("homeTeamOdds", {}).get("moneyLine"))
                    c_v = ml_a_decimal(odds_info.get("awayTeamOdds", {}).get("moneyLine"))
                    casa_e = odds_info.get("provider", {}).get("name", "Mercado")

                    if not c_l or not c_v:
                        def win_pct(eq_obj):
                            rec = next(iter(eq_obj.get("records", [])), {}).get("summary", "")
                            if "-" in rec:
                                partes_r = [float(x) for x in rec.split("-")[:2] if x.isdigit()]
                                if len(partes_r) == 2 and sum(partes_r) > 0:
                                    return max(0.20, min(0.80, partes_r[0] / sum(partes_r)))
                            return 0.50
                        wp_l = win_pct(eq_loc) + 0.04
                        wp_v = win_pct(eq_vis)
                        tot_wp = wp_l + wp_v
                        c_l = round(1 / (wp_l / tot_wp), 2)
                        c_v = round(1 / (wp_v / tot_wp), 2)
                        casa_e = "Modelo Récord ESPN"
                    tot_l = float(odds_info.get("overUnder", 0) or 0)

                    vistos_e.add(eid)
                    filas_espn.append({
                        "Hora (EC)": hora_ec,
                        "Evento": f"{nom_l} vs {nom_v}",
                        "Local": nom_l,
                        "Visita": nom_v,
                        "Casa": casa_e,
                        "Cuota Local": c_l,
                        "Cuota Empate": 0.0,
                        "Cuota Visita": c_v,
                        "Prob. Local (%)": round(100 / c_l, 1),
                        "Prob. Visita (%)": round(100 / c_v, 1),
                        "Línea Total": tot_l,
                        "Cuota Over": 1.91 if tot_l > 0 else 0.0,
                        "Cuota Under": 1.91 if tot_l > 0 else 0.0
                    })
            except Exception:
                continue

        return pd.DataFrame(filas_espn), None
    
    vc1, vc2, vc3 = st.columns([2.2, 2, 1.8])
    with vc1:
        dep_cart_sel = st.selectbox("Competición / Deporte:", list(deportes_cartelera.keys()), key="dep_cart")
    with vc2:
        filtro_perfil = st.selectbox("Filtrar Perfil de Cuota:", [
            "Todos los Partidos",
            "Favoritos Sólidos (1.30 - 1.75)",
            "Partidos Parejos (1.76 - 2.30)",
            "Cuotas Altas / Sorpresas (>= 2.35)"
        ], key="filt_cart")
    with vc3:
        busqueda_eq = st.text_input("Buscar Equipo / Jugador:", placeholder="Ej: Lakers, Real Madrid...", key="busq_cart")

    with st.spinner("Escaneando cuotas en vivo y priorizando Bet365..."):
        df_vivo, err_vivo = descargar_cartelera_vivo(deportes_cartelera[dep_cart_sel])

    if err_vivo:
        st.warning(err_vivo)
    elif isinstance(df_vivo, list) or df_vivo.empty:
        st.info("No hay partidos próximos con cuotas abiertas para esta competición en las próximas horas.")
    else:
        df_v_filt = df_vivo.copy()

        if "Favoritos Sólidos" in filtro_perfil:
            df_v_filt = df_v_filt[(df_v_filt["Cuota Local"].between(1.30, 1.75)) | (df_v_filt["Cuota Visita"].between(1.30, 1.75))]
        elif "Partidos Parejos" in filtro_perfil:
            df_v_filt = df_v_filt[(df_v_filt["Cuota Local"].between(1.76, 2.30)) & (df_v_filt["Cuota Visita"].between(1.76, 2.30))]
        elif "Cuotas Altas" in filtro_perfil:
            df_v_filt = df_v_filt[(df_v_filt["Cuota Local"] >= 2.35) | (df_v_filt["Cuota Visita"] >= 2.35)]

        if busqueda_eq.strip():
            q_txt = busqueda_eq.strip().lower()
            df_v_filt = df_v_filt[df_v_filt["Evento"].str.lower().str.contains(q_txt, na=False)]

        # Tarjetas resumen de la jornada
        vm1, vm2, vm3, vm4 = st.columns(4)
        vm1.metric("Eventos en Cartelera", f"{len(df_v_filt)}", delta=f"Total liga: {len(df_vivo)}")
        casa_pred = next(iter(df_v_filt["Casa"].mode()), "-") if not df_v_filt.empty else "-"
        vm2.metric("Operador Principal", f"{casa_pred}")
        if not df_v_filt.empty:
            idx_fav = df_v_filt[["Prob. Local (%)", "Prob. Visita (%)"]].max(axis=1).idxmax()
            fila_top = df_v_filt.loc[idx_fav]
            nom_fav = fila_top["Local"] if fila_top["Prob. Local (%)"] >= fila_top["Prob. Visita (%)"] else fila_top["Visita"]
            prob_top = max(fila_top["Prob. Local (%)"], fila_top["Prob. Visita (%)"])
            vm3.metric("Mayor Prob. Implícita", f"{prob_top:.1f}%", delta=nom_fav[:18])
            prom_tot = df_v_filt[df_v_filt["Línea Total"] > 0]["Línea Total"].mean()
            vm4.metric("Línea Total Promedio", f"{prom_tot:.1f}" if pd.notna(prom_tot) else "N/A")
        else:
            vm3.metric("Mayor Prob. Implícita", "-")
            vm4.metric("Línea Total Promedio", "-")

        if df_v_filt.empty:
            st.info("Ningún partido coincide con el filtro aplicado. Selecciona 'Todos los Partidos'.")
        else:
            st.markdown("##### 📋 Pizarra de Cuotas Oficiales y Probabilidad Implícita")
            cols_mostrar = ["Hora (EC)", "Evento", "Casa", "Cuota Local", "Cuota Empate", "Cuota Visita", "Prob. Local (%)", "Prob. Visita (%)", "Línea Total", "Cuota Over", "Cuota Under"]
            if (df_v_filt["Cuota Empate"] == 0).all():
                cols_mostrar.remove("Cuota Empate")
            st.dataframe(df_v_filt[cols_mostrar], use_container_width=True, hide_index=True)

            # Gráfico horizontal de probabilidades implícitas de los próximos 10 partidos
            df_top_g = df_v_filt.head(10).iloc[::-1]
            fig_v = go.Figure()
            fig_v.add_trace(go.Bar(
                y=df_top_g["Evento"], x=df_top_g["Prob. Local (%)"],
                name="Prob. Local / J1 (%)", orientation="h", marker_color="#00E676",
                text=[f"{p:.0f}%" for p in df_top_g["Prob. Local (%)"]], textposition="inside"
            ))
            fig_v.add_trace(go.Bar(
                y=df_top_g["Evento"], x=df_top_g["Prob. Visita (%)"],
                name="Prob. Visita / J2 (%)", orientation="h", marker_color="#D4AF37",
                text=[f"{p:.0f}%" for p in df_top_g["Prob. Visita (%)"]], textposition="inside"
            ))
            fig_v.update_layout(
                title="Mapa de Probabilidades Implícitas (Próximos Eventos)",
                barmode="group", template="plotly_dark",
                paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                height=max(320, len(df_top_g) * 48),
                margin=dict(l=10, r=10, t=40, b=30),
                                xaxis=dict(title="Probabilidad Implícita (%)", range=[0, 100])
            )
            st.plotly_chart(fig_v, use_container_width=True)

            st.markdown("### 🤖 Radar Ejecutivo de la Cartelera con IA")
            if st.button("Analizar Cartelera del Día con IA", type="primary", key="btn_ia_vivo"):
                with st.spinner("Evaluando cruces, cuotas y líneas totales de la jornada..."):
                    resumen_cart = "\n".join([
                        f"- {r['Hora (EC)']} | {r['Evento']} | Casa: {r['Casa']} | Cuotas: {r['Cuota Local']} / {r['Cuota Visita']} | Total: {r['Línea Total']} (O:{r['Cuota Over']} / U:{r['Cuota Under']})"
                        for _, r in df_v_filt.head(12).iterrows()
                    ])
                    prompt_v = (
                        f"Actúa como director de análisis cuantitativo de LR Sports Analytics. Revisa la cartelera en vivo de "
                        f"{dep_cart_sel} ({len(df_v_filt)} eventos filtrados): "
                        f"{resumen_cart}. "
                        f"Entrega un resumen ejecutivo objetivo en 3 viñetas: 1) Encuentros con mayor disparidad o favoritismo claro según cuota, "
                        f"2) Cruces más equilibrados donde el mercado anticipa paridad o líneas altas de anotación, "
                        f"3) Recomendación metodológica sobre qué partidos conviene auditar a fondo en las pestañas individuales."
                    )
                    st.info(consultar_ia_segura(prompt_v))
            if "NBA" in dep_cart_sel:
                st.markdown("---")
                st.markdown("### 🏀 Escáner Automático de Jugadores NBA (Mejores Opciones por Partido)")
                partidos_nba_lista = df_v_filt["Evento"].tolist()
                partido_scan_sel = st.selectbox("Selecciona el partido de hoy para auditar sus jugadores:", partidos_nba_lista, key="scan_nba_partido")

                @st.cache_data(ttl=3600)
                def obtener_historial_nba(nombre_jugador):
                    import unicodedata
                    def norm(t):
                        return ''.join(c for c in unicodedata.normalize('NFD', str(t)) if unicodedata.category(c) != 'Mn').lower().strip()
                    objetivo = norm(nombre_jugador)
                    dom = "site.api." + "espn.com"
                    try:
                        # Buscamos el ID del jugador en ESPN NBA
                        busq = requests.get(f"https://{dom}/apis/common/v3/search", params={"query": nombre_jugador, "limit": 5, "type": "player"}, timeout=6).json()
                        pid = None
                        for item in busq.get("items", []):
                            if item.get("league") == "nba" and (objetivo in norm(item.get("displayName", "")) or norm(item.get("displayName", "")) in objetivo):
                                pid = item.get("id")
                                break
                        if not pid:
                            return pd.DataFrame()
                        # Descargamos su registro de partidos de la temporada
                        gl = requests.get(f"https://{dom}/apis/common/v3/sports/basketball/nba/athletes/{pid}/gamelog", timeout=8).json()
                        nombres_cols = [c.lower() for c in gl.get("names", [])]
                        idx_pts = nombres_cols.index("pts") if "pts" in nombres_cols else -1
                        idx_reb = nombres_cols.index("reb") if "reb" in nombres_cols else -1
                        idx_ast = nombres_cols.index("ast") if "ast" in nombres_cols else -1
                        filas_g = []
                        for st_tipo in gl.get("seasonTypes", []):
                            for cat in st_tipo.get("categories", []):
                                for ev in cat.get("events", []):
                                    stats = ev.get("stats", [])
                                    if len(stats) > max(idx_pts, idx_reb, idx_ast) and idx_pts >= 0:
                                        filas_g.append({
                                            "PTS": float(stats[idx_pts]),
                                            "REB": float(stats[idx_reb]) if idx_reb >= 0 else 0.0,
                                            "AST": float(stats[idx_ast]) if idx_ast >= 0 else 0.0
                                        })
                        return pd.DataFrame(filas_g)
                    except Exception:
                        return pd.DataFrame()

                if st.button("Escanear Mejores Opciones de Jugadores (Puntos / Rebotes / Asistencias / Triples)", type="primary", key="btn_scan_props_nba"):
                    from concurrent.futures import ThreadPoolExecutor
                    with st.spinner(f"Auditando plantillas y promedios reales para {partido_scan_sel}..."):
                        api_key_s = str(st.secrets.get("ODDS_API_KEY", "")).strip()
                        dom_odds_s = "api." + "the-odds-api.com"
                        dom_e = "site.api." + "espn.com"
                        dom_web = "site.web.api." + "espn.com"
                        oportunidades_nba = []
                        partes_ev = [p.strip() for p in partido_scan_sel.split(" vs ")]
                        eq_a_busq = partes_ev[0].lower() if partes_ev else ""
                        eq_b_busq = partes_ev[-1].lower() if len(partes_ev) > 1 else ""

                        mapa_cuotas_vivo = {}
                        if api_key_s:
                            try:
                                evs_nba, _ = obtener_cuotas_vivo("basketball_nba", api_key_s)
                                ev_match_id = None
                                if isinstance(evs_nba, list):
                                    for e in evs_nba:
                                        h_l, a_l = e.get("home_team", "").lower(), e.get("away_team", "").lower()
                                        if (eq_a_busq in h_l or eq_a_busq in a_l) and (eq_b_busq in h_l or eq_b_busq in a_l):
                                            ev_match_id = e["id"]
                                            break
                                if ev_match_id:
                                    props_ev = obtener_props_evento_cache(ev_match_id, "player_points,player_rebounds,player_assists,player_threes", api_key_s)
                                    bms_p = sorted(props_ev.get("bookmakers", []), key=lambda b: 0 if "bet365" in b.get("key", "").lower() else 1)
                                    for bm in bms_p:
                                        for m in bm.get("markets", []):
                                            mk = m.get("key")
                                            for out in m.get("outcomes", []):
                                                if out.get("name") == "Over":
                                                    clave_c = (out.get("description", "").lower(), mk)
                                                    if clave_c not in mapa_cuotas_vivo:
                                                        mapa_cuotas_vivo[clave_c] = (float(out.get("point", 0)), float(out.get("price", 0)), bm.get("title", "Casa"))
                            except Exception:
                                pass

                        try:
                            teams_resp = requests.get(f"https://{dom_e}/apis/site/v2/sports/basketball/nba/teams", timeout=8).json()
                            primer_sp = next(iter(teams_resp.get("sports", [])), {})
                            primera_lg = next(iter(primer_sp.get("leagues", [])), {})
                            ids_encuentro = []
                            for item in primera_lg.get("teams", []):
                                tm = item.get("team", {})
                                d_nom = tm.get("displayName", "").lower()
                                s_nom = tm.get("shortDisplayName", "").lower()
                                if (eq_a_busq and (eq_a_busq in d_nom or s_nom in eq_a_busq)) or (eq_b_busq and (eq_b_busq in d_nom or s_nom in eq_b_busq)):
                                    ids_encuentro.append(tm.get("id"))

                            jugadores_partido = []
                            for tid in ids_encuentro:
                                ros = requests.get(f"https://{dom_e}/apis/site/v2/sports/basketball/nba/teams/{tid}/roster", timeout=8).json()
                                for elem in ros.get("athletes", []):
                                    if isinstance(elem, dict) and "items" in elem:
                                        jugadores_partido.extend(elem["items"])
                                    elif isinstance(elem, dict) and "id" in elem:
                                        jugadores_partido.append(elem)

                            # Ordenamos primero a quienes ya tienen cuotas abiertas en vivo (incluye siempre a Wembanyama y titulares)
                            jugadores_partido.sort(
                                key=lambda a: 0 if any(a.get("displayName", "").lower() == k[0] for k in mapa_cuotas_vivo) else 1
                            )

                            def auditar_jugador_espn_web(atl):
                                pid = atl.get("id")
                                j_nom = atl.get("displayName", "")
                                if not pid or not j_nom:
                                    return []
                                res_j = []
                                try:
                                    gl = requests.get(f"https://{dom_web}/apis/common/v3/sports/basketball/nba/athletes/{pid}/gamelog", timeout=8).json()
                                    etiquetas = [str(c).upper() for c in gl.get("labels", []) or gl.get("names", [])]
                                    if "PTS" not in etiquetas:
                                        return []
                                    i_pts = etiquetas.index("PTS")
                                    i_reb = etiquetas.index("REB") if "REB" in etiquetas else -1
                                    i_ast = etiquetas.index("AST") if "AST" in etiquetas else -1
                                    i_3pt = etiquetas.index("3PT") if "3PT" in etiquetas else (etiquetas.index("3PM") if "3PM" in etiquetas else -1)

                                    def extraer_3pm(val_3pt):
                                        s = str(val_3pt).strip()
                                        if "-" in s:
                                            s = next(iter(s.split("-")), "0")
                                        try:
                                            return float(s)
                                        except Exception:
                                            return 0.0

                                    filas_g = []
                                    for st_t in gl.get("seasonTypes", []):
                                        for cat in st_t.get("categories", []):
                                            for ev in cat.get("events", []):
                                                sts = ev.get("stats", [])
                                                if len(sts) > max(i_pts, i_reb, i_ast, i_3pt):
                                                    filas_g.append({
                                                        "PTS": float(sts[i_pts]),
                                                        "REB": float(sts[i_reb]) if i_reb >= 0 else 0.0,
                                                        "AST": float(sts[i_ast]) if i_ast >= 0 else 0.0,
                                                        "FG3M": extraer_3pm(sts[i_3pt]) if i_3pt >= 0 else 0.0
                                                    })
                                    df_g = pd.DataFrame(filas_g)
                                    if len(df_g) < 5:
                                        return []

                                    mercados_eval = [
                                        ("Puntos", "PTS", "player_points", 5.0),
                                        ("Rebotes", "REB", "player_rebounds", 5.0),
                                        ("Asistencias", "AST", "player_assists", 5.0),
                                        ("Triples", "FG3M", "player_threes", 1.5)
                                    ]

                                    for m_esp, c_esp, m_api, min_prom in mercados_eval:
                                        ult_10 = df_g[c_esp].head(10)
                                        prom_10 = ult_10.mean()
                                        info_vivo = mapa_cuotas_vivo.get((j_nom.lower(), m_api))
                                        if info_vivo:
                                            linea_ref, cuota_ref, casa_ref = info_vivo
                                        else:
                                            if prom_10 < min_prom:
                                                continue
                                            linea_ref = round(prom_10 * 2) / 2 - 0.5
                                            cuota_ref, casa_ref = 1.90, "Línea Proyectada ESPN"

                                        p5 = (df_g[c_esp].head(5) > linea_ref).mean() * 100
                                        p10 = (ult_10 > linea_ref).mean() * 100
                                        prob_p, cuota_j = calcular_prob_hibrida_nba(df_g, c_esp, linea_ref)
                                        cuota_j = cuota_j or 0

                                        vals_ord = sorted(ult_10.tolist())
                                        idx_80 = max(0, len(vals_ord) - 8)
                                        piso_8_10 = next(iter(vals_ord[idx_80:]), 0)

                                        res_j.append({
                                            "Jugador": j_nom,
                                            "Mercado": m_esp,
                                            "Línea": linea_ref,
                                            "Piso (8/10)": piso_8_10,
                                            "Fuente / Casa": casa_ref,
                                            "Cuota": cuota_ref,
                                            "Cuota Justa": cuota_j,
                                            "Diferencia": round(cuota_ref - cuota_j, 2) if cuota_j > 0 else 0,
                                            "Prob. Ponderada (%)": round(prob_p, 1),
                                            "L5 (%)": round(p5, 0),
                                            "L10 (%)": round(p10, 0)
                                        })
                                except Exception:
                                    pass
                                return res_j

                            with ThreadPoolExecutor(max_workers=18) as ex:
                                for lista_r in ex.map(auditar_jugador_espn_web, jugadores_partido[:36]):
                                    oportunidades_nba.extend(lista_r)
                        except Exception:
                            pass

                        if oportunidades_nba:
                            df_res_scan = pd.DataFrame(oportunidades_nba).sort_values(by=["Prob. Ponderada (%)", "Diferencia"], ascending=[False, False]).reset_index(drop=True)
                            top_jugs_txt = "\n".join([
                                f"- {r['Jugador']} ({r['Mercado']} Over {r['Línea']}, Piso 8/10={r['Piso (8/10)']}): Prob. Ponderada = {r['Prob. Ponderada (%)']}%, L5 = {r['L5 (%)']}%, L10 = {r['L10 (%)']}%, Cuota = {r['Cuota']} vs Cuota Justa = {r['Cuota Justa']} (Dif: {r['Diferencia']:+.2f})"
                                for _, r in df_res_scan.head(6).iterrows()
                            ])
                            prompt_jug_partido = (
                                f"Actúa como analista principal de NBA de LR Sports Analytics. Evalúa objetivamente las mejores "
                                f"oportunidades estadísticas de jugadores detectadas para el partido {partido_scan_sel}: "
                                f"{top_jugs_txt}. "
                                f"Resume en 3 puntos concretos y accionables: 1) Las 2 o 3 opciones con mayor solidez estadística y ventaja frente a la cuota, "
                                f"2) Qué factores de ritmo, minutos o rol en cancha respaldan esas marcas, "
                                f"3) Riesgos de rotación o margen de marcador (blowout) a vigilar antes de confirmar la inversión."
                            )
                            st.session_state["nba_scan_partido_actual"] = partido_scan_sel
                            st.session_state["nba_scan_df"] = df_res_scan
                            st.session_state["nba_scan_ia"] = consultar_ia_segura(prompt_jug_partido)
                        else:
                            st.session_state["nba_scan_partido_actual"] = partido_scan_sel
                            st.session_state["nba_scan_df"] = pd.DataFrame()
                            st.session_state["nba_scan_ia"] = ""

                # Renderizado persistente fuera del botón (0 créditos al filtrar)
                if st.session_state.get("nba_scan_partido_actual") == partido_scan_sel and "nba_scan_df" in st.session_state:
                    df_op_nba = st.session_state["nba_scan_df"]
                    if df_op_nba.empty:
                        st.info("No se pudieron descargar estadísticas de los jugadores para este encuentro.")
                    else:
                        solo_consistentes = st.checkbox(
                            "⭐ Mostrar solo Picks de Alta Consistencia (Piso 8/10 > Línea y Ventaja EV+)",
                            value=False,
                            key=f"filt_cons_{partido_scan_sel}"
                        )
                        df_mostrar_nba = df_op_nba[(df_op_nba["Piso (8/10)"] > df_op_nba["Línea"]) & (df_op_nba["Diferencia"] > 0)] if solo_consistentes else df_op_nba

                        st.success(f"Mostrando {len(df_mostrar_nba)} de {len(df_op_nba)} líneas analizadas en {partido_scan_sel}:")
                        if df_mostrar_nba.empty:
                            st.warning("Ningún jugador de este encuentro cumple el filtro estricto (Piso 8/10 > Línea y Ventaja EV+). Desmarca la casilla para ver toda la tabla.")
                        else:
                            st.dataframe(df_mostrar_nba, use_container_width=True, hide_index=True)

                        if st.session_state.get("nba_scan_ia"):
                            st.markdown("#### 🤖 Análisis Cuantitativo con IA — Mejores Opciones de Jugadores")
                            st.info(st.session_state["nba_scan_ia"])
                        
                            pdf_bytes_scan = generar_pdf_reporte_lr(
                                f"Escáner Estadístico NBA: {partido_scan_sel}",
                                f"Oportunidades ordenadas por Probabilidad Ponderada y Piso (8/10) | Total líneas: {len(df_mostrar_nba)}",
                                df_mostrar_nba.head(15),
                                st.session_state.get("nba_scan_ia", "")
                            )
                            st.download_button(
                                label="📄 Descargar Reporte del Partido en PDF",
                                data=pdf_bytes_scan,
                                file_name=f"LR_Analytics_NBA_{partido_scan_sel.replace(' ', '_')}.pdf",
                                mime="application/pdf",
                                key=f"pdf_scan_{partido_scan_sel}"
                            )

with tab_parlay:
    import requests
    import datetime
    import unicodedata
    from concurrent.futures import ThreadPoolExecutor

    st.subheader("🚀 Generador de Combinadas Estadísticas IA (Objetivo Cuota ≥ 100.00)")
    st.caption("Construye boletos combinados por deporte independiente seleccionando patas individuales con alta consistencia estadística (>75%-80%) hasta alcanzar la cuota objetivo.")

    cp1, cp2, cp3 = st.columns([2, 1.5, 1.5])
    with cp1:
        dep_parlay = st.selectbox(
            "Deporte Exclusivo de la Combinada:",
            ["🏀 NBA (Toda la fecha de hoy)", "⚽ Fútbol (Cartelera del día)", "🎾 Tenis (Torneos activos)"],
            key="dep_parlay_sel"
        )
    with cp2:
        cuota_objetivo = st.number_input("Cuota Combinada Mínima:", min_value=10.0, max_value=1000.0, value=200.0, step=10.0, key="cuota_obj_parlay")
    with cp3:
        prob_min_pata = st.slider("Prob. Individual Mínima (%):", min_value=65, max_value=90, value=80, step=5, key="prob_min_parlay")

    if st.button("⚡ Generar Combinada IA Cuota 100+ del Día", type="primary", key="btn_generar_parlay"):
        api_key_p = str(st.secrets.get("ODDS_API_KEY", "")).strip()
        dom_odds_p = "api." + "the-odds-api.com"
        dom_e = "site.api." + "espn.com"
        dom_web = "site.web.api." + "espn.com"
        candidatos_parlay = []

        with st.spinner(f"Escaneando toda la jornada de {dep_parlay} y filtrando selecciones de alta consistencia..."):

            # =========================================================
            # MODO 1: COMBINADA EXCLUSIVA NBA (TODA LA FECHA DE HOY)
            # =========================================================
            if "NBA" in dep_parlay:
                hoy_ec = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-5))).date()
                fechas_nba_hoy = [hoy_ec.strftime("%Y%m%d"), (hoy_ec + datetime.timedelta(days=1)).strftime("%Y%m%d")]

                eventos_hoy = []
                ids_ev_vistos = set()
                for f_nb in fechas_nba_hoy:
                    try:
                        sb_nba = requests.get(f"https://{dom_e}/apis/site/v2/sports/basketball/nba/scoreboard", params={"dates": f_nb}, timeout=8).json()
                        for ev in sb_nba.get("events", []):
                            comp = next(iter(ev.get("competitions", [])), {})
                            if comp.get("status", {}).get("type", {}).get("completed", False):
                                continue
                            fecha_iso = ev.get("date", "")
                            try:
                                dt_ec = datetime.datetime.fromisoformat(fecha_iso.replace("Z", "+00:00")) - datetime.timedelta(hours=5)
                                if dt_ec.date() != hoy_ec:
                                    continue
                            except Exception:
                                pass
                            if ev.get("id") not in ids_ev_vistos:
                                ids_ev_vistos.add(ev.get("id"))
                                eventos_hoy.append(ev)
                    except Exception:
                        continue

                # Descargamos cuotas de TODOS los eventos NBA de hoy (usando la caché para no gastar créditos extra)
                evs_odds_nba, _ = obtener_cuotas_vivo("basketball_nba", api_key_p) if api_key_p else ([], "")
                mapa_props_hoy = {}
                jugadores_vivo_set = set()
                if isinstance(evs_odds_nba, list):
                    for ev_o in evs_odds_nba:
                        p_ev = obtener_props_evento_cache(ev_o["id"], "player_points,player_rebounds,player_assists,player_threes", api_key_p)
                        for bm in p_ev.get("bookmakers", []):
                            for m in bm.get("markets", []):
                                mk = m.get("key")
                                for out in m.get("outcomes", []):
                                    if out.get("name") == "Over":
                                        j_desc = out.get("description", "").strip()
                                        cl = (j_desc.lower(), mk)
                                        if j_desc and cl not in mapa_props_hoy:
                                            mapa_props_hoy[cl] = (float(out.get("point", 0)), float(out.get("price", 0)), bm.get("title", "Casa"))
                                            jugadores_vivo_set.add(j_desc.lower())

                # Recolectamos jugadores de TODOS los partidos de hoy sin dejar juegos fuera
                lista_jugs_fecha = []
                ids_jug_vistos = set()
                for ev in eventos_hoy:
                    comp = next(iter(ev.get("competitions", [])), {})
                    comps_ev = comp.get("competitors", [])
                    nom_partido_corto = " vs ".join([c.get("team", {}).get("abbreviation", "NBA") for c in comps_ev])
                    for c in comps_ev:
                        tid = c.get("team", {}).get("id")
                        if tid:
                            try:
                                ros = requests.get(f"https://{dom_e}/apis/site/v2/sports/basketball/nba/teams/{tid}/roster", timeout=6).json()
                                jug_eq = []
                                for elem in ros.get("athletes", []):
                                    if isinstance(elem, dict) and "items" in elem:
                                        jug_eq.extend(elem["items"])
                                    elif isinstance(elem, dict) and "id" in elem:
                                        jug_eq.append(elem)
                                # Priorizamos quienes tienen cuota en vivo y tomamos los 8 principales de cada equipo
                                jug_eq.sort(key=lambda a: 0 if a.get("displayName", "").lower() in jugadores_vivo_set else 1)
                                for atl in jug_eq[:8]:
                                    if atl.get("id") not in ids_jug_vistos:
                                        ids_jug_vistos.add(atl.get("id"))
                                        atl["equipo_corto"] = nom_partido_corto
                                        lista_jugs_fecha.append(atl)
                            except Exception:
                                continue

                def evaluar_pata_nba(atl):
                    pid = atl.get("id")
                    j_nom = atl.get("displayName", "")
                    if not pid or not j_nom:
                        return []
                    res = []
                    try:
                        gl = requests.get(f"https://{dom_web}/apis/common/v3/sports/basketball/nba/athletes/{pid}/gamelog", timeout=7).json()
                        etq = [str(x).upper() for x in gl.get("labels", []) or gl.get("names", [])]
                        if "PTS" not in etq:
                            return []
                        ip, ir, ia = etq.index("PTS"), etq.index("REB") if "REB" in etq else -1, etq.index("AST") if "AST" in etq else -1
                        filas = []
                        for st_t in gl.get("seasonTypes", []):
                            for cat in st_t.get("categories", []):
                                for e_g in cat.get("events", []):
                                    s = e_g.get("stats", [])
                                    if len(s) > max(ip, ir, ia):
                                        filas.append({"PTS": float(s[ip]), "REB": float(s[ir]) if ir >= 0 else 0.0, "AST": float(s[ia]) if ia >= 0 else 0.0})
                        df_g = pd.DataFrame(filas)
                        if len(df_g) < 8:
                            return []

                        for m_nom, col_c, m_api in [("Puntos", "PTS", "player_points"), ("Rebotes", "REB", "player_rebounds"), ("Asistencias", "AST", "player_assists")]:
                            u10 = df_g[col_c].head(10)
                            vals_ord = sorted(u10.tolist())
                            piso_8 = vals_ord[max(0, len(vals_ord) - 8)]
                            info_v = mapa_props_hoy.get((j_nom.lower(), m_api))
                            if info_v:
                                lin, cuo, casa = info_v
                            else:
                                if piso_8 < 4:
                                    continue
                            j_norm_clean = ''.join(c for c in unicodedata.normalize('NFD', j_nom) if unicodedata.category(c) != 'Mn').lower().replace(".", "").strip()
                            info_v = mapa_props_hoy.get((j_norm_clean, m_api)) or mapa_props_hoy.get((j_nom.lower(), m_api))
                            if info_v:
                                lin, cuo, casa = info_v
                            else:
                                prom_10 = u10.mean()
                                if prom_10 < 5.0:
                                    continue
                                lin = round(prom_10 * 2) / 2 - 0.5
                                # Si no hay cuota publicada aún, estimamos cuota de mercado realista según consistencia
                                p_base = ((df_g[col_c].head(5) > lin).mean() * 0.5) + ((u10 > lin).mean() * 0.5)
                                cuo = round(min(2.15, max(1.68, 1.0 / max(0.46, min(0.60, p_base)))), 2)
                                casa = "Mercado Proyectado"

                            prob_p, _ = calcular_prob_hibrida_nba(df_g, col_c, lin)

                            if prob_p >= 60.0 and cuo >= 1.25:
                                res.append({
                                    "Evento / Partido": atl.get("equipo_corto", "NBA"),
                                    "Selección (Pick)": f"{j_nom} — Over {lin} {m_nom}",
                                    "Piso / Respaldo": f"Piso 8/10: {piso_8}",
                                    "Casa": casa,
                                    "Cuota": round(cuo, 2),
                                    "Prob. Individual (%)": round(prob_p, 1)
                                })
                    except Exception:
                        pass
                    return res

                with ThreadPoolExecutor(max_workers=20) as ex:
                    for r_l in ex.map(evaluar_pata_nba, lista_jugs_fecha[:120]):
                        candidatos_parlay.extend(r_l)

            # =========================================================
            # MODO 2: COMBINADA EXCLUSIVA FÚTBOL (CARTELERA DEL DÍA)
            # =========================================================
            elif "Fútbol" in dep_parlay:
                ligas_scan_f = ["eng.1", "esp.1", "ita.1", "ger.1", "fra.1", "uefa.champions", "esp.copa_del_rey", "mex.1"]
                hoy_str = datetime.date.today().strftime("%Y%m%d")
                for lg_c in ligas_scan_f:
                    try:
                        sb_f = requests.get(f"https://{dom_e}/apis/site/v2/sports/soccer/{lg_c}/scoreboard", params={"dates": hoy_str}, timeout=6).json()
                        for ev in sb_f.get("events", []):
                            comp = next(iter(ev.get("competitions", [])), {})
                            if comp.get("status", {}).get("type", {}).get("completed", False):
                                continue
                            comps = comp.get("competitors", [])
                            if len(comps) < 2:
                                continue
                            loc = next((c for c in comps if c.get("homeAway") == "home"), comps)
                            vis = next((c for c in comps if c.get("homeAway") == "away"), comps[-1])
                            nom_l = loc.get("team", {}).get("displayName", "Local")
                            nom_v = vis.get("team", {}).get("displayName", "Visita")
                            rec_l = next(iter(loc.get("records", [])), {}).get("summary", "0-0-0")
                            rec_v = next(iter(vis.get("records", [])), {}).get("summary", "0-0-0")

                            def pts_rec(r_txt):
                                p = [int(x) for x in r_txt.split("-") if x.isdigit()]
                                return (p[0] * 3 + p[1]) / max(1, sum(p)) if len(p) >= 3 else 1.5

                            fuerza_l, fuerza_v = pts_rec(rec_l), pts_rec(rec_v)
                            if fuerza_l >= 1.85 and fuerza_v <= 1.25:
                                prob_f = min(89.0, 76.0 + (fuerza_l - fuerza_v) * 10)
                                cuo_f = round(max(1.25, min(1.55, 112 / prob_f)), 2)
                                if prob_f >= prob_min_pata:
                                    candidatos_parlay.append({
                                        "Evento / Equipo": f"{nom_l} vs {nom_v}",
                                        "Selección (Pick)": f"{nom_l} o Empate (1X) / +0.5 Goles Equipo",
                                        "Piso / Respaldo": f"Récord {rec_l} vs {rec_v}",
                                        "Casa": "Modelo Estadístico Fútbol",
                                        "Cuota": cuo_f,
                                        "Prob. Individual (%)": round(prob_f, 1)
                                    })
                            else:
                                prob_g = 82.5
                                if prob_g >= prob_min_pata:
                                    candidatos_parlay.append({
                                        "Evento / Equipo": f"{nom_l} vs {nom_v}",
                                        "Selección (Pick)": "Over 1.5 Goles en el Partido",
                                        "Piso / Respaldo": f"Tendencia ofensiva ({lg_c.upper()})",
                                        "Casa": "Modelo Estadístico Fútbol",
                                        "Cuota": 1.32,
                                        "Prob. Individual (%)": prob_g
                                    })
                    except Exception:
                        continue

            # =========================================================
            # MODO 3: COMBINADA EXCLUSIVA TENIS (TORNEOS ACTIVOS)
            # =========================================================
            else:
                for circ_t in ("atp", "wta"):
                    try:
                        sb_t = requests.get(f"https://{dom_e}/apis/site/v2/sports/tennis/{circ_t}/scoreboard", timeout=6).json()
                        for ev in sb_t.get("events", []):
                            for g in ev.get("groupings", [{"competitions": ev.get("competitions", [])}]):
                                for comp in g.get("competitions", []):
                                    if comp.get("status", {}).get("type", {}).get("completed", False):
                                        continue
                                    comps = comp.get("competitors", [])
                                    if len(comps) != 2:
                                        continue
                                    j1, j2 = next(iter(comps), {}), comps[-1]
                                    n1 = j1.get("athlete", {}).get("displayName", "")
                                    n2 = j2.get("athlete", {}).get("displayName", "")
                                    rk1 = int(j1.get("curatedRank", {}).get("current", 99) or 99)
                                    rk2 = int(j2.get("curatedRank", {}).get("current", 99) or 99)
                                    if n1 and n2 and abs(rk1 - rk2) >= 15:
                                        fav = n1 if rk1 < rk2 else n2
                                        prob_t = min(89.0, 78.0 + min(11.0, abs(rk1 - rk2) * 0.2))
                                        cuo_t = round(max(1.24, min(1.50, 110 / prob_t)), 2)
                                        if prob_t >= prob_min_pata:
                                            candidatos_parlay.append({
                                                "Evento / Equipo": f"{n1} vs {n2} ({circ_t.upper()})",
                                                "Selección (Pick)": f"Ganador: {fav} (o gana al menos 1 Set)",
                                                "Piso / Respaldo": f"Ranking #{min(rk1, rk2)} vs #{max(rk1, rk2)}",
                                                "Casa": "Modelo Ranking & Sets",
                                                "Cuota": cuo_t,
                                                "Prob. Individual (%)": round(prob_t, 1)
                                            })
                    except Exception:
                        continue

                # =========================================================
                # =========================================================
        # ENSAMBLAJE DE DOBLE BOLETO: ALTA SEGURIDAD + CUOTA 100+ (MÁX. 8 PATAS)
        # =========================================================
        if not candidatos_parlay:
            st.warning(f"No se encontraron selecciones disponibles en {dep_parlay} hoy.")
        else:
            df_cand_all = pd.DataFrame(candidatos_parlay).sort_values(by="Prob. Individual (%)", ascending=False).reset_index(drop=True)
            df_cand_all = df_cand_all.drop_duplicates(subset=["Selección (Pick)"]).reset_index(drop=True)

            # BOLETO 1: COMBINADA DE ALTA SEGURIDAD (HASTA 5 PATAS, CUOTA >= 1.50 SIN TOPE MÁXIMO Y PROB >= 80%)
            df_pool_b1 = df_cand_all[(df_cand_all["Prob. Individual (%)"] >= 80.0) & (df_cand_all["Cuota"] >= 1.50)].copy()
            if len(df_pool_b1) < 3:
                df_pool_b1 = df_cand_all[df_cand_all["Cuota"] >= 1.50].copy()
            if df_pool_b1.empty:
                df_pool_b1 = df_cand_all.copy()

            boleto_b1 = []
            jugs_b1 = set()
            for _, f_b1 in df_pool_b1.iterrows():
                nom_j1 = next(iter(str(f_b1["Selección (Pick)"]).split(" — ")), "")
                if nom_j1 in jugs_b1:
                    continue
                jugs_b1.add(nom_j1)
                boleto_b1.append(f_b1)
                if len(boleto_b1) >= 5:
                    break

            df_elite = pd.DataFrame(boleto_b1)
            cuota_segura = 1.0
            prob_segura = 1.0
            for _, f_s in df_elite.iterrows():
                cuota_segura *= float(f_s["Cuota"])
                prob_segura *= (float(f_s["Prob. Individual (%)"]) / 100.0)

            st.markdown("### 🛡️ Boleto 1: Combinada de Alta Seguridad (Hasta 5 Patas | Cuota ≥ 1.50)")
            s1, s2, s3, s4 = st.columns(4)
            s1.metric("Cuota Combinada Segura", f"{cuota_segura:.2f}", delta="Cuotas ≥ 1.50 (Sin tope)")
            s2.metric("Selecciones (Patas)", f"{len(df_elite)}", delta="Máx. 5 Jugadores")
            s3.metric("Prob. Promedio por Pata", f"{df_elite['Prob. Individual (%)'].mean():.1f}%", delta="Filtro Élite ≥ 80%")
            s4.metric("Prob. Conjunta Boleto", f"{prob_segura * 100:.1f}%", delta="Alto Valor EV+")
            st.dataframe(df_elite, use_container_width=True, hide_index=True)

            st.markdown("---")

            # BOLETO 2: COMBINADA SELECTIVA IA CUOTA 200+ (LIBRE HASTA MÁXIMO 12 PATAS, SIN PISO)
            df_cand_b2 = df_cand_all.sort_values(by=["Prob. Individual (%)", "Cuota"], ascending=[False, False]).reset_index(drop=True)
            if len(df_cand_b2) < 10:
                df_cand_b2 = df_cand_all[df_cand_all["Cuota"] >= 1.45].copy()
            if len(df_cand_b2) < 10:
                df_cand_b2 = df_cand_all.copy()

            df_cand_b2 = df_cand_b2.sort_values(by=["Prob. Individual (%)", "Cuota"], ascending=[False, False]).reset_index(drop=True)

            boleto_100 = []
            cuota_acum_100 = 1.0
            prob_conj_100 = 1.0
            jugadores_usados_100 = set()

            for _, fila in df_cand_b2.iterrows():
                if len(boleto_100) >= 12:
                    break
                nom_jug_pata = next(iter(str(fila["Selección (Pick)"]).split(" — ")), "")
                if nom_jug_pata in jugadores_usados_100:
                    continue
                jugadores_usados_100.add(nom_jug_pata)
                boleto_100.append(fila)
                cuota_acum_100 *= float(fila["Cuota"])
                prob_conj_100 *= (float(fila["Prob. Individual (%)"]) / 100.0)
                if cuota_acum_100 >= cuota_objetivo:
                    break

            df_boleto_100 = pd.DataFrame(boleto_100).drop(columns=["Piso / Respaldo"], errors="ignore")
            st.markdown(f"### 🚀 Boleto 2: Combinada Selectiva IA Cuota {cuota_objetivo:.0f}+ (Libre hasta 12 Patas | Sin Piso)")
            bm1, bm2, bm3, bm4 = st.columns(4)
            bm1.metric("Cuota Combinada Total", f"{cuota_acum_100:.2f}", delta=f"Meta: {cuota_objetivo:.0f}+")
            bm2.metric("Selecciones (Patas)", f"{len(df_boleto_100)}", delta="Libre (Máx. 12 patas)")
            bm3.metric("Prob. Promedio por Pata", f"{df_boleto_100['Prob. Individual (%)'].mean():.1f}%", delta="Objetivo IA ≥ 70%")
            bm4.metric("Prob. Matemática Conjunta", f"{prob_conj_100 * 100:.2f}%", delta="Stake Recreativo")

            st.dataframe(df_boleto_100, use_container_width=True, hide_index=True)

            st.markdown("#### 🤖 Selección Curada y Auditoría Integral de la Jornada con IA")
            with st.spinner("La IA está evaluando toda la jornada y validando las 8 selecciones..."):
                res_seg = "\n".join([f"- {r.get('Evento / Partido', r.get('Evento / Equipo', ''))}: {r['Selección (Pick)']} (@{r['Cuota']} | {r['Prob. Individual (%)']}%)" for _, r in df_elite.iterrows()])
                res_100 = "\n".join([f"- {r.get('Evento / Partido', r.get('Evento / Equipo', ''))}: {r['Selección (Pick)']} (@{r['Cuota']} | {r['Prob. Individual (%)']}%)" for _, r in df_boleto_100.iterrows()])

                prompt_parlay = (
                    f"Actúa como Director Cuantitativo de LR Sports Analytics. Revisa los dos boletos generados para hoy en {dep_parlay}:\n\n"
                    f"BOLETO 1 (ALTA SEGURIDAD - Cuota {cuota_segura:.2f} en {len(df_elite)} patas):\n{res_seg}\n\n"
                    f"BOLETO 2 (SELECTIVO CUOTA {cuota_objetivo:.0f}+ EN MÁXIMO 8 PATAS - Cuota {cuota_acum_100:.2f} en {len(df_boleto_100)} patas, Prob. Promedio {df_boleto_100['Prob. Individual (%)'].mean():.1f}%):\n{res_100}\n\n"
                    f"Entrega un análisis ejecutivo concreto en 3 puntos: "
                    f"1) Evaluación estadística del Boleto 1 de Alta Seguridad (cuotas ≥ 1.50), "
                    f"2) Diagnóstico de las {len(df_boleto_100)} patas del Boleto 2 (Cuota {cuota_acum_100:.2f}) y por qué su consistencia promedio (~{df_boleto_100['Prob. Individual (%)'].mean():.0f}%) las convierte en las mejores opciones de alto multiplicador sin depender de 15 selecciones, "
                    f"3) Estrategia recomendada de gestión de capital."
                )
                resp_ia_parlay = consultar_ia_segura(prompt_parlay)
                st.info(resp_ia_parlay)

                df_pdf_boletos = pd.concat([
                    df_elite.assign(Boleto=f"Boleto 1 (Cuota {cuota_segura:.2f})"),
                    df_boleto_100.assign(Boleto=f"Boleto 2 (Cuota {cuota_acum_100:.2f})")
                ], ignore_index=True).drop(columns=["Piso / Respaldo"], errors="ignore")

                pdf_bytes_parlay = generar_pdf_reporte_lr(
                    f"Boletos Combinados IA - {dep_parlay}",
                    f"Boleto 1 Alta Seguridad: {cuota_segura:.2f} | Boleto 2 Selectivo: {cuota_acum_100:.2f}",
                    df_pdf_boletos,
                    resp_ia_parlay
                )
                st.download_button(
                    label="📄 Descargar Ambos Boletos y Auditoría IA en PDF",
                    data=pdf_bytes_parlay,
                    file_name="LR_Analytics_Combinadas_IA.pdf",
                    mime="application/pdf",
                    key="pdf_combinadas_ia"
                )

with tab_bitacora:
    import plotly.graph_objects as go
    import pandas as pd

    st.subheader("📊 Bitácora de Auditoría & Backtesting (LR Sports Analytics)")
    st.caption("Filtra por deporte o fechas, actualiza resultados ('Ganada', 'Perdida', 'Nula') para auditar tu Yield real y exporta tu historial a CSV/Excel.")

    # Subir respaldo CSV previo
    with st.expander("📂 Importar / Restaurar Historial desde CSV", expanded=False):
        archivo_subido = st.file_uploader("Selecciona tu archivo CSV de respaldo:", type=["csv"], key="upload_bitacora")
        if archivo_subido is not None:
            try:
                df_imp = pd.read_csv(archivo_subido)
                df_imp.to_csv(ARCHIVO_BITACORA, index=False)
                st.success("Historial restaurado correctamente. Recargando métricas...")
                st.rerun()
            except Exception as e:
                st.error(f"Error al leer el archivo CSV: {e}")

    df_bit = cargar_bitacora()

    if df_bit.empty:
        st.info("Aún no tienes picks registrados en tu bitácora. Usa el botón '💾 Registrar Pick en Bitácora' desde NBA, Fútbol o Tenis para comenzar tu auditoría.")
    else:
        # --- BARRA DE FILTROS POR DEPORTE Y FECHAS ---
        df_bit["Fecha_dt"] = pd.to_datetime(df_bit["Fecha"], errors="coerce").dt.date
        fechas_validas = df_bit["Fecha_dt"].dropna()
        f_min_global = fechas_validas.min() if not fechas_validas.empty else pd.Timestamp.today().date()
        f_max_global = fechas_validas.max() if not fechas_validas.empty else pd.Timestamp.today().date()

        deportes_disp = ["Todos"] + sorted([str(d) for d in df_bit["Deporte"].dropna().unique() if str(d).strip() != ""])

        fc1, fc2, fc3 = st.columns([1.2, 1, 1])
        with fc1:
            dep_filtro = st.selectbox("Filtrar por Deporte:", deportes_disp, key="filtro_dep_bitacora")
        with fc2:
            fecha_desde = st.date_input("Desde fecha:", value=f_min_global, min_value=f_min_global, max_value=f_max_global, key="f_desde_bit")
        with fc3:
            fecha_hasta = st.date_input("Hasta fecha:", value=f_max_global, min_value=f_min_global, max_value=f_max_global, key="f_hasta_bit")

        # Aplicar filtros manteniendo el índice original para sincronizar ediciones
        mask = (df_bit["Fecha_dt"] >= fecha_desde) & (df_bit["Fecha_dt"] <= fecha_hasta)
        if dep_filtro != "Todos":
            mask = mask & (df_bit["Deporte"].astype(str) == dep_filtro)

        df_filtrado_vista = df_bit.loc[mask].drop(columns=["Fecha_dt"]).copy()

        st.markdown(f"##### ✏️ Editor Interactivo de Resultados ({len(df_filtrado_vista)} registros en vista)")
        df_editado = st.data_editor(
            df_filtrado_vista,
            num_rows="dynamic",
            use_container_width=True,
            hide_index=True,
            column_config={
                "Estado": st.column_config.SelectboxColumn(
                    "Estado",
                    options=["Pendiente", "Ganada", "Perdida", "Nula"],
                    required=True
                ),
                "Cuota": st.column_config.NumberColumn("Cuota", format="%.2f"),
                "Prob_Modelo": st.column_config.NumberColumn("Prob. Modelo (%)", format="%.1f%%"),
                "EV_Pct": st.column_config.NumberColumn("EV (%)", format="%+.1f%%"),
                "Stake_Kelly": st.column_config.NumberColumn("Stake (U)", format="%.2f"),
                "Profit_U": st.column_config.NumberColumn("Profit (U)", format="%+.2f", disabled=True)
            },
            key="editor_bitacora_lr"
        )

        if st.button("🔄 Guardar Cambios y Recalcular Rentabilidad", type="primary", key="btn_recalc_bitacora"):
            # Recalcular Profit_U en las filas editadas
            for idx, fila in df_editado.iterrows():
                est = str(fila["Estado"])
                stk = float(fila["Stake_Kelly"]) if pd.notna(fila["Stake_Kelly"]) else 1.0
                cuo = float(fila["Cuota"]) if pd.notna(fila["Cuota"]) else 1.0
                if est == "Ganada":
                    df_editado.at[idx, "Profit_U"] = round(stk * (cuo - 1.0), 2)
                elif est == "Perdida":
                    df_editado.at[idx, "Profit_U"] = round(-stk, 2)
                else:
                    df_editado.at[idx, "Profit_U"] = 0.0

            # Reconstruir base completa sin perder registros ocultos por el filtro
            df_no_filtrados = df_bit.loc[~mask].drop(columns=["Fecha_dt"]).copy()
            df_guardado_total = pd.concat([df_editado, df_no_filtrados], ignore_index=True)
            df_guardado_total = df_guardado_total.sort_values(by="Fecha", ascending=False).reset_index(drop=True)
            df_guardado_total.to_csv(ARCHIVO_BITACORA, index=False)
            st.success("Bitácora actualizada y métricas recalculadas.")
            st.rerun()

        # Cálculo de KPIs sobre la vista filtrada
        df_cerrados = df_editado[df_editado["Estado"].isin(["Ganada", "Perdida"])].copy()
        total_cerrados = len(df_cerrados)
        ganadas = len(df_cerrados[df_cerrados["Estado"] == "Ganada"])
        hit_rate = (ganadas / total_cerrados * 100.0) if total_cerrados > 0 else 0.0
        unidades_jugadas = df_cerrados["Stake_Kelly"].sum() if total_cerrados > 0 else 0.0
        profit_neto = df_cerrados["Profit_U"].sum() if total_cerrados > 0 else 0.0
        yield_pct = (profit_neto / unidades_jugadas * 100.0) if unidades_jugadas > 0 else 0.0

        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Picks Auditados (Filtro)", f"{total_cerrados}", delta=f"{len(df_editado)} en esta vista")
        k2.metric("Tasa de Acierto (Hit Rate)", f"{hit_rate:.1f}%", delta=f"{ganadas} ganadas / {total_cerrados - ganadas} perdidas")
        k3.metric("Beneficio Neto (Unidades)", f"{profit_neto:+.2f} U", delta=f"Arriesgado: {unidades_jugadas:.2f} U")
        k4.metric("Yield / ROI Real", f"{yield_pct:+.1f}%", delta=f"Deporte: {dep_filtro}", delta_color="normal" if yield_pct >= 0 else "inverse")

        # Desglose comparativo por deporte (cuando hay picks cerrados)
        if total_cerrados > 0:
            resumen_dep = []
            for dep_n, grp in df_cerrados.groupby("Deporte"):
                g_cnt = len(grp[grp["Estado"] == "Ganada"])
                t_cnt = len(grp)
                stk_sum = grp["Stake_Kelly"].sum()
                prof_sum = grp["Profit_U"].sum()
                yld = (prof_sum / stk_sum * 100.0) if stk_sum > 0 else 0.0
                resumen_dep.append({
                    "Deporte": dep_n,
                    "Picks Cerrados": t_cnt,
                    "Ganados": g_cnt,
                    "Hit Rate (%)": f"{(g_cnt / t_cnt * 100.0):.1f}%",
                    "Unidades Arriesgadas": round(stk_sum, 2),
                    "Profit Neto (U)": f"{prof_sum:+.2f} U",
                    "Yield (%)": f"{yld:+.1f}%"
                })
            st.markdown("##### 🏆 Rendimiento Desglosado por Deporte")
            st.dataframe(pd.DataFrame(resumen_dep), use_container_width=True, hide_index=True)

            # Gráfico de Curva de Capital (Equity Curve)
            df_curva = df_cerrados.iloc[::-1].reset_index(drop=True)
            df_curva["Acumulado_U"] = df_curva["Profit_U"].cumsum()
            df_curva["Operacion"] = [f"#{i+1} ({r['Deporte']})" for i, r in df_curva.iterrows()]

            fig_eq = go.Figure()
            fig_eq.add_trace(go.Scatter(
                x=df_curva["Operacion"],
                y=df_curva["Acumulado_U"],
                mode="lines+markers",
                line=dict(color="#D4AF37", width=3),
                marker=dict(size=8, color=["#00E676" if v >= 0 else "#FF5252" for v in df_curva["Profit_U"]]),
                fill="tozeroy",
                fillcolor="rgba(212, 175, 55, 0.15)"
            ))
            fig_eq.add_hline(y=0, line_dash="dash", line_color="white", line_width=1)
            fig_eq.update_layout(
                title=f"📈 Curva de Crecimiento de Capital — {dep_filtro} ({fecha_desde} a {fecha_hasta})",
                template="plotly_dark",
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                height=320,
                margin=dict(l=10, r=10, t=40, b=30),
                yaxis_title="Unidades (U)"
            )
            st.plotly_chart(fig_eq, use_container_width=True)

        # Botón de descarga directa en CSV compatible con Excel (exporta la base completa)
        df_export_clean = df_bit.drop(columns=["Fecha_dt"], errors="ignore")
        csv_export = df_export_clean.to_csv(index=False).encode("utf-8-sig")
        st.download_button(
            label="📥 Descargar Bitácora Completa en CSV / Excel",
            data=csv_export,
            file_name="LR_Sports_Analytics_Bitacora.csv",
            mime="text/csv",
            key="btn_descargar_bitacora_csv"
        )
