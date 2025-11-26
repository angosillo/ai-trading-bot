"""
Dashboard Integrado con el Bot de Trading Real

Este archivo muestra cómo integrar el dashboard con el modelo CNN+GRU entrenado
y ejecutar predicciones reales en tiempo real.

Para usar este dashboard en modo PRODUCCIÓN:
1. Asegúrate de tener un modelo entrenado en models/model_gru_cnn_N.pth
2. Configura tus API keys de Binance (usa .env para mayor seguridad)
3. Ejecuta: streamlit run dashboard_integrated.py
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from datetime import datetime, timedelta
import time
import os
from collections import deque
import torch
import torch.nn as nn
from binance.client import Client
from sklearn.preprocessing import StandardScaler
import ta

# ==================== IMPORTAR MODELO Y FUNCIONES ====================
# Definición del modelo (mismo que en bot.py y model.py)
class CNN_GRU_Model(nn.Module):
    def __init__(self, input_size, hidden_size=128, num_classes=3):
        super(CNN_GRU_Model, self).__init__()
        self.conv1 = nn.Conv1d(input_size, 32, kernel_size=3, padding=1)
        self.bn1 = nn.BatchNorm1d(32)
        self.pool1 = nn.MaxPool1d(kernel_size=2)
        self.dropout1 = nn.Dropout(0.2)

        self.conv2 = nn.Conv1d(32, 32, kernel_size=3, padding=1)
        self.bn2 = nn.BatchNorm1d(32)
        self.pool2 = nn.MaxPool1d(kernel_size=2)
        self.dropout2 = nn.Dropout(0.2)

        self.relu = nn.ReLU()
        self.gru = nn.GRU(32, hidden_size, batch_first=True, num_layers=2, bidirectional=True)

        self.dropout_fc = nn.Dropout(0.5)
        self.fc1 = nn.Linear(hidden_size * 2, 32)
        self.fc2 = nn.Linear(32, num_classes)

    def forward(self, x):
        x = x.permute(0, 2, 1)  # (B, C, T)
        x = self.relu(self.bn1(self.conv1(x)))
        x = self.pool1(x)
        x = self.dropout1(x)

        x = self.relu(self.bn2(self.conv2(x)))
        x = self.pool2(x)
        x = self.dropout2(x)

        x = x.permute(0, 2, 1)  # (B, T, C) for GRU
        _, h = self.gru(x)
        h_forward = h[-2, :, :]
        h_backward = h[-1, :, :]
        h_combined = torch.cat((h_forward, h_backward), dim=1)

        x = self.dropout_fc(h_combined)
        x = self.relu(self.fc1(x))
        x = self.fc2(x)
        return x

# Features usadas por el modelo
feature_cols = [
    'Open', 'High', 'Low', 'Close', 'Volume',
    'Taker buy base asset volume', 'Taker buy quote asset volume',
    'ema_9', 'ema_21', 'ema_trend', 'rsi_14', 'stoch_k', 'stoch_d',
    'macd', 'macd_signal', 'macd_diff', 'macd_momentum',
    'bb_bbm', 'bb_bbh', 'bb_bbl', 'atr',
    'volume_price_ratio',
    'price_change_1h', 'price_change_3h', 'price_change_6h',
    'hour', 'hour_sin', 'hour_cos', 'dayofweek', 'dow_sin', 'dow_cos'
]

def add_indicators(df):
    """Calcula indicadores técnicos (mismo que bot.py)"""
    # Trend
    df['ema_9'] = ta.trend.EMAIndicator(close=df['Close'], window=9).ema_indicator()
    df['ema_21'] = ta.trend.EMAIndicator(close=df['Close'], window=21).ema_indicator()
    df['ema_trend'] = df['ema_9'] - df['ema_21']

    # Momentum
    df['rsi_14'] = ta.momentum.RSIIndicator(close=df['Close'], window=14).rsi()
    df['stoch_k'] = ta.momentum.StochasticOscillator(high=df['High'], low=df['Low'], close=df['Close']).stoch()
    df['stoch_d'] = ta.momentum.StochasticOscillator(high=df['High'], low=df['Low'], close=df['Close']).stoch_signal()

    macd = ta.trend.MACD(close=df['Close'])
    df['macd'] = macd.macd()
    df['macd_signal'] = macd.macd_signal()
    df['macd_diff'] = macd.macd_diff()
    df['macd_momentum'] = df['macd'] - df['macd'].shift(1)

    # Volatility
    boll = ta.volatility.BollingerBands(close=df['Close'], window=20, window_dev=2)
    df['bb_bbm'] = boll.bollinger_mavg()
    df['bb_bbh'] = boll.bollinger_hband()
    df['bb_bbl'] = boll.bollinger_lband()
    df['atr'] = ta.volatility.AverageTrueRange(high=df['High'], low=df['Low'], close=df['Close']).average_true_range()

    # Volume/Price
    df['volume_price_ratio'] = df['Volume'] / df['Close']

    # Price momentum
    df['price_change_1h'] = df['Close'].pct_change(1)
    df['price_change_3h'] = df['Close'].pct_change(3)
    df['price_change_6h'] = df['Close'].pct_change(6)

    # Time (cyclical)
    df['Timestamp'] = pd.to_datetime(df['Timestamp'], unit='ms')
    df['hour'] = df['Timestamp'].dt.hour
    df['hour_sin'] = np.sin(2 * np.pi * df['hour'] / 24)
    df['hour_cos'] = np.cos(2 * np.pi * df['hour'] / 24)
    df['dayofweek'] = df['Timestamp'].dt.dayofweek
    df['dow_sin'] = np.sin(2 * np.pi * df['dayofweek'] / 7)
    df['dow_cos'] = np.cos(2 * np.pi * df['dayofweek'] / 7)

    return df

def load_model():
    """Carga el modelo entrenado más reciente"""
    models_dir = 'models'
    if not os.path.exists(models_dir):
        return None

    model_files = [f for f in os.listdir(models_dir) if f.startswith('model_gru_cnn_') and f.endswith('.pth')]
    if not model_files:
        return None

    # Encontrar el modelo más reciente
    nums = []
    for f in model_files:
        try:
            num = int(f.replace('model_gru_cnn_', '').replace('.pth', ''))
            nums.append(num)
        except ValueError:
            pass

    if not nums:
        return None

    latest_num = max(nums)
    model_path = os.path.join(models_dir, f'model_gru_cnn_{latest_num}.pth')

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = CNN_GRU_Model(input_size=len(feature_cols), num_classes=3)
    model.load_state_dict(torch.load(model_path, map_location=device))
    model.to(device)
    model.eval()

    return model, device, model_path

def get_prediction(model, device, scaler, ohlcv_data):
    """
    Obtiene predicción del modelo para los últimos datos

    Args:
        model: Modelo CNN+GRU cargado
        device: torch.device (cpu o cuda)
        scaler: StandardScaler ajustado
        ohlcv_data: DataFrame con últimas 24 velas y indicadores calculados

    Returns:
        prediction: str ("BUY", "SELL", "HOLD")
        confidence: float (0-1)
        probabilities: dict con probabilidades de cada clase
    """
    with torch.no_grad():
        # Preparar datos
        input_seq = ohlcv_data[feature_cols].values.astype(np.float32)
        input_seq = scaler.transform(input_seq)
        input_tensor = torch.tensor(input_seq).unsqueeze(0).to(device)  # (1, 24, features)

        # Predicción
        logits = model(input_tensor)
        probs = torch.softmax(logits, dim=1).cpu().numpy()[0]
        pred_class = torch.argmax(logits, dim=1).item()

        label_map = {0: "SELL", 1: "HOLD", 2: "BUY"}
        prediction = label_map[pred_class]
        confidence = float(probs[pred_class])

        probabilities = {
            "SELL": float(probs[0]),
            "HOLD": float(probs[1]),
            "BUY": float(probs[2])
        }

        return prediction, confidence, probabilities

def fetch_and_prepare_data(symbol='BTCUSDT', limit=64):
    """
    Obtiene datos de Binance y los prepara para el modelo

    Returns:
        df: DataFrame con indicadores calculados
        scaler: StandardScaler ajustado
    """
    try:
        client = Client()
        klines = client.get_historical_klines(symbol, '1h', f"{limit} hours ago UTC")

        df = pd.DataFrame(klines, columns=[
            'Timestamp', 'Open', 'High', 'Low', 'Close', 'Volume',
            'Close time', 'Quote asset volume', 'Number of trades',
            'Taker buy base asset volume', 'Taker buy quote asset volume', 'Ignore'
        ])

        df = df[['Timestamp', 'Open', 'High', 'Low', 'Close', 'Volume',
                'Taker buy base asset volume', 'Taker buy quote asset volume']]

        for col in ['Open', 'High', 'Low', 'Close', 'Volume',
                    'Taker buy base asset volume', 'Taker buy quote asset volume']:
            df[col] = pd.to_numeric(df[col], errors='coerce')

        # Calcular indicadores
        df = add_indicators(df)
        df.dropna(inplace=True)

        # Normalizar
        scaler = StandardScaler()
        scaler.fit(df[feature_cols].values)

        # Retornar últimas 24 velas
        return df.tail(24), scaler

    except Exception as e:
        st.error(f"Error al obtener datos: {e}")
        return None, None

# ==================== CONFIGURACIÓN DE STREAMLIT ====================
st.set_page_config(
    page_title="AI Trading Bot - Integrated",
    page_icon="🤖",
    layout="wide"
)

# Estilos (reutilizar del dashboard.py - versión resumida aquí)
st.markdown("""
<style>
    .stApp { background-color: #0f111a; color: #e0e0e0; }
    .prediction-box {
        padding: 20px;
        border-radius: 10px;
        text-align: center;
        font-size: 32px;
        font-weight: bold;
        margin: 20px 0;
    }
    .pred-buy { background-color: #00ff8820; border: 3px solid #00ff88; color: #00ff88; }
    .pred-sell { background-color: #ff444420; border: 3px solid #ff4444; color: #ff4444; }
    .pred-hold { background-color: #ffaa0020; border: 3px solid #ffaa00; color: #ffaa00; }
</style>
""", unsafe_allow_html=True)

# ==================== INTERFAZ PRINCIPAL ====================
st.title("🤖 AI Trading Bot - Integrated Dashboard")
st.markdown("**Predicciones en Tiempo Real con CNN+GRU**")

# Cargar modelo
model_info = load_model()
if model_info is None:
    st.error("❌ No se encontró ningún modelo entrenado. Ejecuta `python combined.py` primero.")
    st.stop()

model, device, model_path = model_info
st.success(f"✅ Modelo cargado: `{os.path.basename(model_path)}`")
st.info(f"🖥️ Usando dispositivo: **{device}**")

# Sidebar - Configuración
with st.sidebar:
    st.markdown("## ⚙️ Configuración")
    selected_pair = st.selectbox(
        "Par de Trading",
        ['BTCUSDT', 'ETHUSDT', 'ARBUSDT', 'SOLUSDT', 'MATICUSDT'],
        index=0
    )

    auto_refresh = st.checkbox("Auto-Refresh", value=True)
    refresh_interval = st.slider("Intervalo (segundos)", 5, 60, 10)

    st.markdown("---")
    st.markdown("### 📊 Info del Modelo")
    st.markdown(f"**Features**: {len(feature_cols)}")
    st.markdown(f"**Clases**: SELL, HOLD, BUY")
    st.markdown(f"**Arquitectura**: CNN + GRU Bidireccional")

# Botón manual de actualización
if st.button("🔄 Actualizar Ahora", use_container_width=True):
    st.rerun()

# ==================== OBTENER DATOS Y PREDICCIÓN ====================
with st.spinner("📡 Obteniendo datos de Binance..."):
    df_data, scaler = fetch_and_prepare_data(selected_pair, limit=64)

if df_data is None:
    st.error("No se pudieron obtener los datos")
    st.stop()

# Realizar predicción
prediction, confidence, probabilities = get_prediction(model, device, scaler, df_data)

# ==================== MOSTRAR PREDICCIÓN ====================
st.markdown("---")
st.markdown("## 🎯 Predicción Actual")

pred_class_map = {
    "BUY": "pred-buy",
    "SELL": "pred-sell",
    "HOLD": "pred-hold"
}

st.markdown(f"""
<div class="prediction-box {pred_class_map[prediction]}">
    {prediction}
</div>
""", unsafe_allow_html=True)

# Métricas de confianza
col1, col2, col3, col4 = st.columns(4)
with col1:
    st.metric("Confianza", f"{confidence*100:.1f}%")
with col2:
    st.metric("Prob. BUY", f"{probabilities['BUY']*100:.1f}%")
with col3:
    st.metric("Prob. HOLD", f"{probabilities['HOLD']*100:.1f}%")
with col4:
    st.metric("Prob. SELL", f"{probabilities['SELL']*100:.1f}%")

# ==================== ANÁLISIS TÉCNICO ====================
st.markdown("---")
st.markdown("## 📈 Análisis Técnico Actual")

latest = df_data.iloc[-1]
col_a, col_b, col_c = st.columns(3)

with col_a:
    st.markdown("### 💹 Precio")
    st.metric("Close", f"${latest['Close']:.2f}")
    st.metric("RSI", f"{latest['rsi_14']:.2f}")
    st.metric("MACD", f"{latest['macd']:.2f}")

with col_b:
    st.markdown("### 📊 Momentum")
    st.metric("EMA Trend", f"{latest['ema_trend']:.2f}")
    st.metric("Stoch K", f"{latest['stoch_k']:.2f}")
    st.metric("MACD Momentum", f"{latest['macd_momentum']:.4f}")

with col_c:
    st.markdown("### 🔥 Volatilidad")
    st.metric("ATR", f"{latest['atr']:.2f}")
    st.metric("BB Upper", f"${latest['bb_bbh']:.2f}")
    st.metric("BB Lower", f"${latest['bb_bbl']:.2f}")

# ==================== TABLA DE DATOS ====================
st.markdown("---")
st.markdown("## 📋 Últimas 10 Velas")

display_cols = ['Timestamp', 'Open', 'High', 'Low', 'Close', 'Volume', 'rsi_14', 'macd', 'ema_trend']
st.dataframe(
    df_data[display_cols].tail(10).style.format({
        'Open': '${:.2f}',
        'High': '${:.2f}',
        'Low': '${:.2f}',
        'Close': '${:.2f}',
        'Volume': '{:.2f}',
        'rsi_14': '{:.2f}',
        'macd': '{:.4f}',
        'ema_trend': '{:.4f}'
    }),
    use_container_width=True
)

# ==================== GRÁFICO DE PROBABILIDADES ====================
st.markdown("---")
st.markdown("## 📊 Distribución de Probabilidades")

fig_probs = go.Figure(data=[
    go.Bar(
        x=['SELL', 'HOLD', 'BUY'],
        y=[probabilities['SELL'], probabilities['HOLD'], probabilities['BUY']],
        marker_color=['#ff4444', '#ffaa00', '#00ff88']
    )
])

fig_probs.update_layout(
    plot_bgcolor='#0f111a',
    paper_bgcolor='#0f111a',
    font=dict(color='#e0e0e0'),
    yaxis=dict(title='Probabilidad', range=[0, 1]),
    height=300
)

st.plotly_chart(fig_probs, use_container_width=True)

# ==================== HISTORIAL DE PREDICCIONES ====================
if 'prediction_history' not in st.session_state:
    st.session_state.prediction_history = []

# Guardar predicción actual
st.session_state.prediction_history.append({
    'timestamp': datetime.now(),
    'prediction': prediction,
    'confidence': confidence,
    'price': latest['Close']
})

# Mantener solo últimas 50 predicciones
if len(st.session_state.prediction_history) > 50:
    st.session_state.prediction_history = st.session_state.prediction_history[-50:]

st.markdown("---")
st.markdown("## 📜 Historial de Predicciones")

if st.session_state.prediction_history:
    history_df = pd.DataFrame(st.session_state.prediction_history)
    st.dataframe(
        history_df.tail(10).style.format({
            'confidence': '{:.2%}',
            'price': '${:.2f}'
        }),
        use_container_width=True
    )

# ==================== AUTO-REFRESH ====================
if auto_refresh:
    time.sleep(refresh_interval)
    st.rerun()

# Footer
st.markdown("---")
st.markdown("**🤖 AI Trading Bot** | Powered by PyTorch CNN+GRU | Data: Binance API")
