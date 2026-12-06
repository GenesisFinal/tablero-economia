# Tablero de Indicadores Económicos • La Segunda Seguros

Tablero interactivo y auto-actualizable de indicadores macroeconómicos y financieros de Argentina.

## Despliegue en Vivo
🚀 **URL Pública:** [https://GenesisFinal.github.io/tablero-economia/](https://GenesisFinal.github.io/tablero-economia/)

---

## Características Principales
- **12 Categorías Macroeconómicas y 155 Indicadores:**
  - Precios y Costo de Vida (IPC, Canastas CBA/CBT, UVA)
  - Agregados Monetarios (Base Monetaria, B1, B2, B3, Billetes en circulación)
  - Sector Fiscal (Recaudación IVA, Seg. Social, Resultado Primario y Financiero)
  - Comercio Internacional (Exportaciones FOB, MOI, Importaciones CIF, Balanza)
  - Reservas y Deuda (Reservas BCRA, Deuda Pública Total, Externa, FMI, Riesgo País)
  - Empleo y Salarios (Empleo Privado, Total, RIPTE, SMVM, Salarios)
  - Datos Demográficos (Actividad, Desocupación, Pobreza, Indigencia, Población)
  - Jubilaciones y Social (Mínima, Máxima, Promedio en ARS, USD MEP y Moneda Constante)
  - Actividad y Consumo (EMAE, PBI corriente, constante y en USD MEP, Supermercados)
  - Industria y Energía (Gas, Petróleo, IPI)
  - Campo y Bioeconomía (EMAE Agro, Exportaciones MOA y Primarios)
  - Construcción e Inmobiliario (Cemento, ISAC, Costo Construcción ICC, Asfalto)

- **Métricas y Análisis en Cada Tarjeta:**
  - Valor actualizado con formato de moneda/unidad
  - Variación mensual ($m/m$) o trimestral ($t/t$)
  - Variación interanual ($i.a.$ / YoY)
  - Mini-gráfico Sparkline integrado
  - Modal interactivo con **Recta de Regresión / Tendencia Lineal** ($y = mx + b$)
  - Selectores de período: 1A, 2A, 3A, 5A e Histórico Completo

---

## Actualización Automática (Diaria y Semanal)
El repositorio cuenta con dos flujos de trabajo de **GitHub Actions**:
- **Diario** (`.github/workflows/daily_update.yml`): se ejecuta 4 veces al día (06:00, 10:00, 14:00 y 18:00 ART) para mantener al día las series diarias y publicaciones oficiales.
- **Semanal** (`.github/workflows/weekly_audit_update.yml`): se ejecuta todos los lunes a las 09:00 ART (12:00 UTC) para realizar un barrido completo y generar una auditoría integral de los 155 indicadores en GitHub Actions (`auditar_tablero.py`).

Cada ejecución:
1. Extrae datos de fuentes oficiales (ArgentinaDatos, BCRA, INDEC, datos.gob.ar).
2. Valida la integridad y frescura de las 155 series temporales (`auditar_tablero.py`) y recalcula variaciones y regresiones.
3. Compila y publica la nueva versión del tablero automáticamente en GitHub Pages.

---

## Identidad de Marca y Brandbook
- **Tipografía:** *Sora* y *JetBrains Mono* (Google Fonts)
- **Paleta Institucional:** Rojo La Segunda (`#E20039`), Dark Navy (`#0B1120`, `#0F172A`, `#1E293B`) y Light Theme.
