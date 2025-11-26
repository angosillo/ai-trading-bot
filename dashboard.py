import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from datetime import datetime, timedelta
import time
import os
from collections import deque
import torch
from binance.client import Client

# Configuración de página
st.set_page_config(
    page_title="AI Trading Bot Dashboard",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ==================== ESTILOS CSS DARK MODE ====================
st.markdown("""
<style>
    /* Dark Theme Global */
    .stApp {
        background-color: #0f111a;
        color: #e0e0e0;
    }

    /* Header personalizado */
    .trading-header {
        background: linear-gradient(90deg, #1a1d2e 0%, #16213e 100%);
        padding: 20px;
        border-radius: 10px;
        margin-bottom: 20px;
        border-left: 4px solid #00ff88;
    }

    .balance-positive {
        color: #00ff88;
        font-size: 32px;
        font-weight: bold;
        font-family: 'JetBrains Mono', monospace;
    }

    .balance-negative {
        color: #ff4444;
        font-size: 32px;
        font-weight: bold;
        font-family: 'JetBrains Mono', monospace;
    }

    /* Terminal de Logs */
    .ai-terminal {
        background-color: #000000;
        border: 1px solid #00ff88;
        border-radius: 8px;
        padding: 15px;
        font-family: 'JetBrains Mono', 'Consolas', monospace;
        font-size: 13px;
        height: 500px;
        overflow-y: auto;
        color: #00ff88;
    }

    .log-entry {
        margin: 5px 0;
        line-height: 1.6;
    }

    .log-timestamp {
        color: #888888;
    }

    .log-pair {
        color: #00d4ff;
        font-weight: bold;
    }

    .log-bullish {
        color: #00ff88;
    }

    .log-bearish {
        color: #ff4444;
    }

    .log-warning {
        color: #ffaa00;
    }

    /* Tabla de Posiciones */
    .positions-table {
        background-color: #1a1d2e;
        border-radius: 8px;
        padding: 10px;
    }

    /* Métricas */
    div[data-testid="metric-container"] {
        background-color: #1a1d2e;
        border: 1px solid #2d3250;
        padding: 15px;
        border-radius: 8px;
    }

    div[data-testid="metric-container"] > div {
        color: #e0e0e0;
    }

    /* Botones */
    .stButton>button {
        background: linear-gradient(90deg, #00ff88 0%, #00d4ff 100%);
        color: #000000;
        font-weight: bold;
        font-size: 18px;
        padding: 15px 40px;
        border-radius: 8px;
        border: none;
        transition: all 0.3s;
    }

    .stButton>button:hover {
        transform: scale(1.05);
        box-shadow: 0 0 20px #00ff88;
    }

    /* Sidebar de pares */
    .crypto-pair {
        background-color: #1a1d2e;
        padding: 10px;
        margin: 5px 0;
        border-radius: 6px;
        border-left: 3px solid #00ff88;
    }

    .crypto-pair-inactive {
        background-color: #1a1d2e;
        padding: 10px;
        margin: 5px 0;
        border-radius: 6px;
        border-left: 3px solid #555555;
        opacity: 0.6;
    }

    /* Scrollbar personalizado */
    ::-webkit-scrollbar {
        width: 8px;
        height: 8px;
    }

    ::-webkit-scrollbar-track {
        background: #1a1d2e;
    }

    ::-webkit-scrollbar-thumb {
        background: #00ff88;
        border-radius: 4px;
    }

    ::-webkit-scrollbar-thumb:hover {
        background: #00d4ff;
    }
</style>
""", unsafe_allow_html=True)

# ==================== INICIALIZACIÓN DE SESSION STATE ====================
if 'bot_active' not in st.session_state:
    st.session_state.bot_active = False
if 'initial_capital' not in st.session_state:
    st.session_state.initial_capital = 2000.0
if 'current_balance' not in st.session_state:
    st.session_state.current_balance = 2000.0
if 'positions' not in st.session_state:
    st.session_state.positions = []
if 'ai_logs' not in st.session_state:
    st.session_state.ai_logs = deque(maxlen=100)
if 'trade_history' not in st.session_state:
    st.session_state.trade_history = []
if 'monitored_pairs' not in st.session_state:
    st.session_state.monitored_pairs = [
        'BTC/USDT', 'ETH/USDT', 'ARB/USDT', 'FLOKI/USDT',
        'SOL/USDT', 'MATIC/USDT', 'DOGE/USDT', 'SHIB/USDT',
        'AVAX/USDT', 'LINK/USDT', 'UNI/USDT', 'ATOM/USDT',
        'DOT/USDT', 'ADA/USDT', 'XRP/USDT', 'BNB/USDT',
        'ALGO/USDT', 'FTM/USDT', 'NEAR/USDT', 'APT/USDT'
    ]

# ==================== FUNCIONES AUXILIARES ====================

def add_ai_log(message, pair="SYSTEM", log_type="info"):
    """Añade un mensaje al log de IA"""
    timestamp = datetime.now().strftime("%H:%M:%S")
    log_class = {
        "bullish": "log-bullish",
        "bearish": "log-bearish",
        "warning": "log-warning",
        "info": ""
    }.get(log_type, "")

    log_entry = {
        'timestamp': timestamp,
        'pair': pair,
        'message': message,
        'type': log_class
    }
    st.session_state.ai_logs.append(log_entry)

def get_live_price(symbol='BTCUSDT'):
    """Obtiene precio en vivo de Binance"""
    try:
        client = Client()
        ticker = client.get_symbol_ticker(symbol=symbol)
        return float(ticker['price'])
    except:
        return np.random.uniform(90000, 95000)  # Fallback para demo

def get_historical_klines(symbol='BTCUSDT', interval='1h', limit=100):
    """Obtiene datos históricos para el gráfico"""
    try:
        client = Client()
        klines = client.get_klines(symbol=symbol, interval=interval, limit=limit)

        df = pd.DataFrame(klines, columns=[
            'timestamp', 'open', 'high', 'low', 'close', 'volume',
            'close_time', 'quote_volume', 'trades', 'taker_buy_base',
            'taker_buy_quote', 'ignore'
        ])

        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
        df[['open', 'high', 'low', 'close', 'volume']] = df[['open', 'high', 'low', 'close', 'volume']].astype(float)

        return df
    except:
        # Datos de demostración si falla la conexión
        dates = pd.date_range(end=datetime.now(), periods=limit, freq='1h')
        base_price = 94000
        df = pd.DataFrame({
            'timestamp': dates,
            'open': base_price + np.random.randn(limit) * 500,
            'high': base_price + np.random.randn(limit) * 500 + 200,
            'low': base_price + np.random.randn(limit) * 500 - 200,
            'close': base_price + np.random.randn(limit) * 500,
            'volume': np.random.uniform(100, 1000, limit)
        })
        return df

def create_candlestick_chart(df, positions_markers=None):
    """Crea gráfico de velas japonesas con marcadores de posiciones"""
    fig = go.Figure(data=[go.Candlestick(
        x=df['timestamp'],
        open=df['open'],
        high=df['high'],
        low=df['low'],
        close=df['close'],
        increasing_line_color='#00ff88',
        decreasing_line_color='#ff4444',
        name='Price'
    )])

    # Agregar marcadores de entrada/salida
    if positions_markers:
        for marker in positions_markers:
            color = '#00ff88' if marker['type'] == 'LONG' else '#ff4444'
            symbol = 'triangle-up' if marker['action'] == 'OPEN' else 'triangle-down'

            fig.add_trace(go.Scatter(
                x=[marker['timestamp']],
                y=[marker['price']],
                mode='markers',
                marker=dict(size=15, color=color, symbol=symbol),
                name=f"{marker['action']} {marker['type']}",
                showlegend=True
            ))

    fig.update_layout(
        plot_bgcolor='#0f111a',
        paper_bgcolor='#0f111a',
        font=dict(color='#e0e0e0'),
        xaxis=dict(
            gridcolor='#2d3250',
            showgrid=True,
            rangeslider=dict(visible=False)
        ),
        yaxis=dict(
            gridcolor='#2d3250',
            showgrid=True
        ),
        height=500,
        margin=dict(l=10, r=10, t=30, b=10),
        hovermode='x unified'
    )

    return fig

def simulate_ai_reasoning():
    """Simula el razonamiento de la IA (para demo)"""
    reasoning_templates = [
        ("Absorción bullish detectada", "bullish"),
        ("Fuerza strong en momentum", "bullish"),
        ("Detectando ballena... movimiento gordo", "warning"),
        ("Llegando al 90% de probabilidad de reversión", "warning"),
        ("Fatiga del momentum detectada", "bearish"),
        ("Riesgo alto, cerrando posición para Take Profit", "warning"),
        ("Funding rate analysis: Positivo para longs", "bullish"),
        ("Volumen institucional detectado", "bullish"),
        ("Divergencia RSI negativa - precaución", "bearish"),
        ("Patrón de absorción en zona de soporte", "bullish"),
        ("Resistencia fuerte en $95,000", "warning"),
        ("Liquidez acumulada bajo precio actual", "bullish"),
    ]

    pairs = ['BTC/USDT', 'ETH/USDT', 'ARB/USDT', 'FLOKI/USDT', 'SOL/USDT']

    if st.session_state.bot_active and np.random.random() > 0.7:
        message, log_type = np.random.choice(reasoning_templates)
        pair = np.random.choice(pairs)
        add_ai_log(message, pair, log_type)

def update_positions():
    """Actualiza PNL de posiciones abiertas"""
    for position in st.session_state.positions:
        if position['status'] == 'OPEN':
            current_price = get_live_price(position['symbol'])

            if position['type'] == 'LONG':
                pnl = (current_price - position['entry_price']) * position['quantity']
            else:  # SHORT
                pnl = (position['entry_price'] - current_price) * position['quantity']

            position['pnl'] = pnl
            position['current_price'] = current_price

# ==================== HEADER PANEL ====================
st.markdown('<div class="trading-header">', unsafe_allow_html=True)
col_logo, col_balance, col_controls = st.columns([1, 2, 2])

with col_logo:
    st.markdown("## 🤖 AI Trading Bot")
    st.markdown("**Deep Learning Scalper**")

with col_balance:
    profit = st.session_state.current_balance - st.session_state.initial_capital
    profit_pct = (profit / st.session_state.initial_capital) * 100

    balance_class = "balance-positive" if profit >= 0 else "balance-negative"
    st.markdown(f'<div class="{balance_class}">${st.session_state.current_balance:,.2f}</div>', unsafe_allow_html=True)

    profit_symbol = "+" if profit >= 0 else ""
    profit_color = "#00ff88" if profit >= 0 else "#ff4444"
    st.markdown(f'<span style="color: {profit_color}; font-size: 18px;">{profit_symbol}${profit:,.2f} ({profit_symbol}{profit_pct:.2f}%)</span>', unsafe_allow_html=True)

with col_controls:
    st.markdown("### 💰 Control Panel")
    col_input, col_button = st.columns([2, 1])

    with col_input:
        capital = st.number_input(
            "Capital Inicial (USD)",
            min_value=100.0,
            max_value=1000000.0,
            value=st.session_state.initial_capital,
            step=100.0,
            disabled=st.session_state.bot_active
        )

    with col_button:
        if not st.session_state.bot_active:
            if st.button("🚀 INICIAR TRADING", use_container_width=True):
                st.session_state.bot_active = True
                st.session_state.initial_capital = capital
                st.session_state.current_balance = capital
                add_ai_log(f"Bot iniciado con ${capital:,.2f}", "SYSTEM", "bullish")
                st.rerun()
        else:
            if st.button("⏸️ DETENER", use_container_width=True):
                st.session_state.bot_active = False
                add_ai_log("Bot detenido por el usuario", "SYSTEM", "warning")
                st.rerun()

st.markdown('</div>', unsafe_allow_html=True)

# ==================== LAYOUT PRINCIPAL ====================
# Sidebar - Pares Monitoreados
with st.sidebar:
    st.markdown("## 📊 Pares Monitoreados")
    st.markdown(f"**Total: {len(st.session_state.monitored_pairs)} pares**")

    st.markdown("---")

    for pair in st.session_state.monitored_pairs:
        # Verificar si hay posición abierta en este par
        has_position = any(p['pair'] == pair and p['status'] == 'OPEN' for p in st.session_state.positions)

        css_class = "crypto-pair" if has_position else "crypto-pair-inactive"
        status_icon = "🟢" if has_position else "⚪"

        st.markdown(f"""
        <div class="{css_class}">
            {status_icon} <strong>{pair}</strong>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("### ⚙️ Configuración")
    st.selectbox("Timeframe", ["1m", "5m", "15m", "1h", "4h"], index=3)
    st.slider("Risk per Trade (%)", 1, 10, 2)
    st.slider("Max Positions", 1, 10, 3)

# Main Content
col_chart, col_terminal = st.columns([2, 1])

# ==================== GRÁFICO DE VELAS ====================
with col_chart:
    st.markdown("### 📈 BTC/USDT - Candlestick Chart")

    # Obtener datos históricos
    df_klines = get_historical_klines('BTCUSDT', '1h', 100)

    # Crear marcadores de posiciones para el gráfico
    position_markers = []
    for pos in st.session_state.positions[-10:]:  # Últimas 10 posiciones
        if 'BTC' in pos['pair']:
            position_markers.append({
                'timestamp': pos['open_time'],
                'price': pos['entry_price'],
                'type': pos['type'],
                'action': 'OPEN'
            })
            if pos['status'] == 'CLOSED':
                position_markers.append({
                    'timestamp': pos.get('close_time', datetime.now()),
                    'price': pos.get('exit_price', pos['entry_price']),
                    'type': pos['type'],
                    'action': 'CLOSE'
                })

    # Renderizar gráfico
    fig = create_candlestick_chart(df_klines, position_markers)
    st.plotly_chart(fig, use_container_width=True)

# ==================== TERMINAL DE IA ====================
with col_terminal:
    st.markdown("### 🧠 El Cerebro - AI Reasoning")

    # Simular razonamiento de la IA
    if st.session_state.bot_active:
        simulate_ai_reasoning()

    # Renderizar logs
    terminal_html = '<div class="ai-terminal">'

    for log in reversed(list(st.session_state.ai_logs)):
        terminal_html += f'''
        <div class="log-entry {log['type']}">
            <span class="log-timestamp">[{log['timestamp']}]</span>
            <span class="log-pair">[{log['pair']}]</span>
            {log['message']}
        </div>
        '''

    terminal_html += '</div>'
    st.markdown(terminal_html, unsafe_allow_html=True)

# ==================== MÉTRICAS RÁPIDAS ====================
st.markdown("---")
metric_col1, metric_col2, metric_col3, metric_col4, metric_col5 = st.columns(5)

with metric_col1:
    total_trades = len(st.session_state.trade_history)
    st.metric("Total Trades", total_trades)

with metric_col2:
    win_trades = len([t for t in st.session_state.trade_history if t.get('pnl', 0) > 0])
    win_rate = (win_trades / total_trades * 100) if total_trades > 0 else 0
    st.metric("Win Rate", f"{win_rate:.1f}%")

with metric_col3:
    active_positions = len([p for p in st.session_state.positions if p['status'] == 'OPEN'])
    st.metric("Posiciones Activas", active_positions)

with metric_col4:
    total_pnl = sum([p.get('pnl', 0) for p in st.session_state.positions if p['status'] == 'OPEN'])
    st.metric("PNL Total Abierto", f"${total_pnl:.2f}", delta=f"{total_pnl:.2f}")

with metric_col5:
    max_drawdown = -250.00  # Placeholder
    st.metric("Max Drawdown", f"${max_drawdown:.2f}")

# ==================== TABLA DE POSICIONES ====================
st.markdown("---")
st.markdown("### 📋 Posiciones Activas")

if st.session_state.bot_active:
    update_positions()

if st.session_state.positions:
    # Filtrar solo posiciones abiertas
    open_positions = [p for p in st.session_state.positions if p['status'] == 'OPEN']

    if open_positions:
        positions_data = []
        for pos in open_positions:
            pnl_value = pos.get('pnl', 0)
            pnl_color = "🟢" if pnl_value >= 0 else "🔴"

            positions_data.append({
                'Par': pos['pair'],
                'Tipo': pos['type'],
                'Entrada': f"${pos['entry_price']:.2f}",
                'Actual': f"${pos.get('current_price', pos['entry_price']):.2f}",
                'Cantidad': f"{pos['quantity']:.4f}",
                'PNL': f"{pnl_color} ${pnl_value:.2f}",
                'Estado': pos['status'],
                'Tiempo': pos['open_time'].strftime("%H:%M:%S")
            })

        df_positions = pd.DataFrame(positions_data)

        # Aplicar estilos a la tabla
        st.dataframe(
            df_positions,
            use_container_width=True,
            hide_index=True,
            height=300
        )
    else:
        st.info("No hay posiciones abiertas actualmente")
else:
    st.info("Inicia el bot para comenzar a operar")

# ==================== DEMO: Crear posiciones de ejemplo ====================
if st.session_state.bot_active and len(st.session_state.positions) < 3 and np.random.random() > 0.95:
    # Crear posición de ejemplo
    pairs = ['BTC/USDT', 'ETH/USDT', 'ARB/USDT', 'FLOKI/USDT']
    selected_pair = np.random.choice(pairs)
    position_type = np.random.choice(['LONG', 'SHORT'])

    current_price = get_live_price(selected_pair.replace('/', ''))
    quantity = st.session_state.current_balance * 0.02 / current_price  # 2% del balance

    new_position = {
        'pair': selected_pair,
        'symbol': selected_pair.replace('/', ''),
        'type': position_type,
        'entry_price': current_price,
        'current_price': current_price,
        'quantity': quantity,
        'pnl': 0.0,
        'status': 'OPEN',
        'open_time': datetime.now()
    }

    st.session_state.positions.append(new_position)
    add_ai_log(f"Abriendo {position_type} en {selected_pair} @ ${current_price:.2f}", selected_pair, "bullish" if position_type == "LONG" else "bearish")

# ==================== AUTO-REFRESH ====================
if st.session_state.bot_active:
    time.sleep(2)  # Actualizar cada 2 segundos
    st.rerun()
