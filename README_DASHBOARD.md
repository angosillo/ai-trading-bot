# 🚀 AI Trading Bot Dashboard

Dashboard profesional en tiempo real para monitoreo y control del bot de trading algorítmico.

![Dashboard Preview](https://img.shields.io/badge/Status-Ready-brightgreen)
![Python](https://img.shields.io/badge/Python-3.8%2B-blue)
![Streamlit](https://img.shields.io/badge/Streamlit-1.29.0-red)

---

## 🎨 Características del Dashboard

### ✅ Interfaz Completa

- **Dark Mode Profesional**: Tema oscuro optimizado para trading (#0f111a)
- **Actualización en Tiempo Real**: Auto-refresh cada 2 segundos
- **Diseño Responsivo**: Layout optimizado para pantallas grandes
- **Tipografía Monospace**: Fuentes técnicas para datos numéricos

### 🧩 Componentes Principales

#### 1. **Panel de Control (Header)**
- Input de capital inicial
- Botón de inicio/parada del bot
- Balance en tiempo real con ganancias/pérdidas
- Indicador visual de profit (verde) o loss (rojo)

#### 2. **Sidebar - Pares Monitoreados**
- Lista de 20 pares de criptomonedas
- Indicadores visuales de pares activos (🟢) vs inactivos (⚪)
- Configuración de timeframe, riesgo y posiciones máximas

#### 3. **Gráfico de Velas Japonesas**
- Candlestick chart interactivo con Plotly
- Velas verdes (bullish) y rojas (bearish)
- Marcadores de entrada/salida de posiciones
- Zoom y herramientas de análisis

#### 4. **Terminal de IA - "El Cerebro"**
- Log en tiempo real del razonamiento de la IA
- Mensajes codificados por color:
  - 🟢 Verde: Señales bullish
  - 🔴 Rojo: Señales bearish
  - 🟡 Amarillo: Advertencias
- Frases técnicas como:
  - "Absorción bullish detectada"
  - "Fatiga del momentum"
  - "Detectando ballena... movimiento gordo"
  - "Llegando al 90% de probabilidad de reversión"

#### 5. **Tabla de Posiciones Activas**
- Posiciones abiertas en tiempo real
- Columnas: Par, Tipo (LONG/SHORT), Precio de Entrada, Precio Actual, Cantidad, PNL, Estado
- PNL actualizado dinámicamente con colores (🟢/$+100 o 🔴/$-50)

#### 6. **Métricas Rápidas**
- Total de trades ejecutados
- Win Rate (%)
- Posiciones activas
- PNL total abierto
- Max Drawdown

---

## 🚀 Instalación y Uso

### 1. Instalar Dependencias

```bash
pip install -r requirements.txt
```

### 2. Ejecutar el Dashboard

```bash
streamlit run dashboard.py
```

### 3. Abrir en el Navegador

El dashboard se abrirá automáticamente en:
```
http://localhost:8501
```

---

## 🎮 Cómo Usar el Dashboard

### Paso 1: Configurar Capital Inicial
1. En el panel superior, ingresa la cantidad de capital (ej: 2000 USD)
2. Este valor solo puede cambiarse cuando el bot está detenido

### Paso 2: Iniciar el Bot
1. Haz clic en el botón **"🚀 INICIAR TRADING"**
2. El bot comenzará a monitorear los 20 pares configurados
3. El balance cambiará a tiempo real

### Paso 3: Monitorear Operaciones

#### En el Terminal de IA:
Verás mensajes como:
```
[14:32:45] [BTC/USDT] Absorción bullish detectada
[14:32:47] [ARB/USDT] Fuerza strong en momentum
[14:33:02] [FLOKI/USDT] Detectando ballena... movimiento gordo
[14:33:15] [BTC/USDT] Abriendo LONG en BTC/USDT @ $94,532.00
```

#### En la Tabla de Posiciones:
| Par | Tipo | Entrada | Actual | Cantidad | PNL | Estado | Tiempo |
|-----|------|---------|--------|----------|-----|--------|--------|
| BTC/USDT | LONG | $94,532 | $94,780 | 0.0211 | 🟢 $+5.23 | OPEN | 14:33:15 |
| ARB/USDT | SHORT | $1.234 | $1.220 | 40.5 | 🟢 $+0.57 | OPEN | 14:35:22 |

### Paso 4: Detener el Bot
1. Haz clic en **"⏸️ DETENER"**
2. El bot dejará de operar (las posiciones abiertas permanecen)

---

## 🔧 Configuración Avanzada

### Modificar Pares Monitoreados

Edita la lista en `dashboard.py` (línea ~126):

```python
st.session_state.monitored_pairs = [
    'BTC/USDT', 'ETH/USDT', 'ARB/USDT', 'FLOKI/USDT',
    'SOL/USDT', 'MATIC/USDT', 'DOGE/USDT', 'SHIB/USDT',
    # ... añade más pares aquí
]
```

### Cambiar Frecuencia de Actualización

Modifica el intervalo al final del archivo (línea ~670):

```python
if st.session_state.bot_active:
    time.sleep(2)  # Cambiar a 5 para actualizar cada 5 segundos
    st.rerun()
```

### Conectar con el Bot Real

Para integrar con `bot.py` y usar el modelo entrenado:

1. Importa el modelo y las funciones del bot:
```python
from bot import CNN_GRU_Model, add_indicators, feature_cols
import torch
```

2. Carga el modelo entrenado:
```python
model = CNN_GRU_Model(input_size=33, num_classes=3)
model.load_state_dict(torch.load('models/model_gru_cnn_100.pth'))
model.eval()
```

3. Usa las predicciones reales en lugar de la simulación

---

## 🎨 Personalización de Estilos

### Cambiar Colores

Edita los estilos CSS en el bloque `st.markdown()` (líneas 23-145):

```css
/* Color principal de acentos */
border-left: 4px solid #00ff88;  /* Verde neón */

/* Color de ganancias */
.balance-positive { color: #00ff88; }

/* Color de pérdidas */
.balance-negative { color: #ff4444; }

/* Fondo del terminal */
.ai-terminal { background-color: #000000; }
```

### Cambiar Fuentes

```css
/* Fuente monospace para logs */
font-family: 'JetBrains Mono', 'Consolas', 'Courier New', monospace;

/* Fuente sans-serif para labels */
font-family: 'Inter', 'Roboto', 'Arial', sans-serif;
```

---

## 📊 Datos y Archivos Generados

El dashboard lee y genera los siguientes archivos:

| Archivo | Descripción |
|---------|-------------|
| `orders_log.csv` | Historial de órdenes ejecutadas |
| `results_summary.csv` | Resumen de performance de modelos |
| `strategy_results_precise.csv` | Resultados detallados del backtest |

---

## 🐛 Troubleshooting

### El dashboard no muestra datos en vivo

**Problema**: No hay conexión a Binance API

**Solución**: El dashboard tiene modo de demostración incorporado. Si la API falla, mostrará datos simulados. Para datos reales, verifica tu conexión a internet.

### Error: "ModuleNotFoundError: No module named 'streamlit'"

**Solución**:
```bash
pip install streamlit plotly
```

### El bot no actualiza las posiciones

**Problema**: La función `update_positions()` puede estar fallando

**Solución**: Revisa que los símbolos en `st.session_state.positions` coincidan con los disponibles en Binance (ej: 'BTCUSDT' sin '/')

### Latencia alta en el auto-refresh

**Problema**: El dashboard se actualiza muy rápido

**Solución**: Incrementa el `time.sleep(2)` a 5 o 10 segundos al final del archivo

---

## 🔐 Seguridad

### Modo de Demostración vs Modo Real

**Por defecto, el dashboard está en modo DEMO**:
- Simula posiciones aleatorias
- Usa precios de Binance públicos (sin API key)
- No ejecuta órdenes reales

**Para trading real**:
1. Configura tus API keys de Binance en `bot.py`
2. Cambia `client.API_URL` de testnet a producción
3. Integra las funciones de `place_order()` en el dashboard

⚠️ **ADVERTENCIA**: Nunca compartas tu `API_KEY` y `API_SECRET` en el código. Usa variables de entorno:

```python
import os
from dotenv import load_dotenv

load_dotenv()
API_KEY = os.getenv('BINANCE_API_KEY')
API_SECRET = os.getenv('BINANCE_API_SECRET')
```

---

## 📈 Roadmap de Mejoras

### Próximas Características

- [ ] Integración completa con `bot.py` para trading real
- [ ] Gráficos de equity curve y drawdown
- [ ] Notificaciones de alertas importantes
- [ ] Histórico de trades con filtros
- [ ] Export de reportes en PDF
- [ ] Dashboard multi-pantalla
- [ ] WebSocket para updates más eficientes
- [ ] Backtesting interactivo desde la UI
- [ ] Configuración de estrategias desde el dashboard

---

## 🤝 Contribuir

Si quieres mejorar el dashboard:

1. Fork el proyecto
2. Crea una rama para tu feature (`git checkout -b feature/AmazingFeature`)
3. Commit tus cambios (`git commit -m 'Add some AmazingFeature'`)
4. Push a la rama (`git push origin feature/AmazingFeature`)
5. Abre un Pull Request

---

## 📝 Licencia

Este proyecto está bajo la licencia MIT. Ver `LICENSE` para más detalles.

---

## 🆘 Soporte

Si tienes problemas o preguntas:

1. Revisa la sección de Troubleshooting
2. Abre un Issue en GitHub
3. Consulta la documentación de Streamlit: https://docs.streamlit.io

---

**¡Feliz Trading! 🚀📈**
