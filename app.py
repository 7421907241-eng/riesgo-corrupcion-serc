import streamlit as st
import pandas as pd
import numpy as np
import time
import os
from typing import Optional

# Intentar importar ngrok (opcional)
try:
    from pyngrok import ngrok
except Exception:
    ngrok = None


# =========================================================
# 🔐 NGROK OPCIONAL (SEGURO PARA STREAMLIT)
# =========================================================
if "ngrok_started" not in st.session_state:
    st.session_state.ngrok_started = True

    token = os.getenv("NGROK_AUTHTOKEN")
    if token and ngrok is not None:
        try:
            ngrok.set_auth_token(token)
            tunnel = ngrok.connect(8501)
            st.success("🌍 Aplicación expuesta públicamente con ngrok")
            st.code(tunnel.public_url)
        except Exception as e:
            st.warning(f"No se pudo iniciar ngrok: {e}")


# =========================================================
# 1. CONFIGURACIÓN DEL MODELO Y PESOS
# =========================================================

PESOS = {
    # Bloque Financiero (40%)
    'RIESGO_PATRIMONIAL_CALCULADO': 0.25,
    'COMPRAS_PRIVADAS_SCORE': 0.15,

    # Bloque Legal y Ético (35%)
    'DENUNCIAS_SCORE': 0.15,
    'N_PROCESOS_JUDICIAL': 0.10,
    'RIESGO_ETICO_SCORE': 0.10,

    # Bloque Político y Reputacional (25%)
    'TRANSFUGUISMO': 0.10,
    'PRENSA_NEGATIVA_SCORE': 0.08,
    'PERIODOS_EN_PODER': 0.05,
    'PROCESOS_ELECTORAL_SCORE': 0.02
}

REQUIRED_SCORE_COLS = [
    'DENUNCIAS_SCORE',
    'N_PROCESOS_JUDICIAL',
    'COMPRAS_PRIVADAS_SCORE',
    'PRENSA_NEGATIVA_SCORE',
    'RIESGO_ETICO_SCORE',
    'TRANSFUGUISMO',
    'PERIODOS_EN_PODER',
    'PROCESOS_ELECTORAL_SCORE'
]

REQUIRED_FINANCIAL_COLS = ['INGRESOS_TOTAL', 'PATRIMONIO_TOTAL']


# =========================================================
# 2. FUNCIÓN PRINCIPAL DE CÁLCULO
# =========================================================

def calcular_riesgo_corrupcion(df: pd.DataFrame) -> float:
    if df.empty:
        return 0.0

    # --- Riesgo Patrimonial ---
    if all(col in df.columns for col in REQUIRED_FINANCIAL_COLS):
        df['RATIO_PATRIMONIO_INGRESO'] = np.where(
            df['INGRESOS_TOTAL'] > 0,
            df['PATRIMONIO_TOTAL'] / df['INGRESOS_TOTAL'],
            df['PATRIMONIO_TOTAL']
        )

        df['RIESGO_PATRIMONIAL_CALCULADO'] = df['RATIO_PATRIMONIO_INGRESO'].apply(
            lambda x: 90 if x >= 5 else (50 if x >= 2 else 10)
        )
    else:
        df['RIESGO_PATRIMONIAL_CALCULADO'] = 0

    # --- Score Final ---
    df['SCORE_FINAL'] = 0.0
    for variable, peso in PESOS.items():
        if variable in df.columns:
            df['SCORE_FINAL'] += df[variable] * peso

    return round(df['SCORE_FINAL'].mean(), 2)


# =========================================================
# 3. INTERFAZ STREAMLIT
# =========================================================

st.title("🕵️ Análisis Integral de Riesgo de Corrupción (Modelo SERC)")

st.markdown("""
Esta herramienta calcula el **Índice de Riesgo de Corrupción (SERC)** 
a partir de múltiples variables financieras, legales y políticas.

⚠️ **Advertencia:** Este modelo es analítico y **no constituye un veredicto legal**.
""")

st.warning("Asegúrese de que todas las columnas *_SCORE estén normalizadas en una escala 0–100.")
st.divider()


# =========================================================
# 4. CARGA DE DATOS
# =========================================================

st.header("1. Cargar Dataset")
uploaded_file = st.file_uploader(
    "Sube tu archivo (Excel .xlsx o CSV)",
    type=["xlsx", "csv"]
)

if uploaded_file is not None:
    progress_text = "Procesando datos y calculando riesgos..."
    bar = st.progress(0, text=progress_text)

    try:
        time.sleep(0.3)

        if uploaded_file.name.endswith(".csv"):
            data = pd.read_csv(uploaded_file)
        else:
            data = pd.read_excel(uploaded_file)

        for i in range(100):
            time.sleep(0.01)
            bar.progress(i + 1, text=progress_text)

        bar.empty()

        missing_score = [c for c in REQUIRED_SCORE_COLS if c not in data.columns]
        missing_fin = [c for c in REQUIRED_FINANCIAL_COLS if c not in data.columns]

        if missing_score or missing_fin:
            st.error(
                "❌ Faltan columnas obligatorias:\n\n"
                + ", ".join(missing_score + missing_fin)
            )
        else:
            riesgo = calcular_riesgo_corrupcion(data)

            st.success("✅ Datos procesados correctamente")
            st.header("2. Resultado del Índice SERC")

            col1, col2 = st.columns([1, 2])

            if riesgo < 35:
                nivel, emoji = "BAJO", "🟢"
            elif riesgo < 65:
                nivel, emoji = "MODERADO", "🟡"
            else:
                nivel, emoji = "ALTO / CRÍTICO", "🔴"

            with col1:
                st.metric(
                    "Índice de Riesgo de Corrupción",
                    f"{riesgo}%",
                    f"Nivel: {nivel}"
                )

            with col2:
                nombre = data['NOMBRE_COMPLETO'].iloc[0] if 'NOMBRE_COMPLETO' in data.columns else "la persona evaluada"
                st.info(
                    f"El análisis para **{nombre}** indica un riesgo **{nivel}** {emoji}."
                )

            with st.expander("📊 Detalle de Variables y Pesos"):
                scores = data[
                    [c for c in PESOS.keys() if c in data.columns]
                ].mean().to_frame("Puntaje Promedio (0–100)")
                st.table(scores)

                pesos_df = pd.DataFrame(
                    PESOS.items(),
                    columns=["Variable", "Peso"]
                )
                st.table(pesos_df)

    except Exception as e:
        st.error(f"Ocurrió un error al procesar el archivo: {e}")
