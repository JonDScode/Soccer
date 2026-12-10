# ESTADO — Soccer

> Actualizado el 2026-12-11, al preparar el traslado al ordenador nuevo.

## Qué es
Soccer Analytics Lab: ciencia de datos aplicada al fútbol con datos de eventos de StatsBomb, modelos (xT…) y dashboard en Streamlit.

## Cómo arrancarlo
```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
python scripts/download_statsbomb.py
streamlit run app/streamlit_app.py   # http://localhost:8501
```

## Dónde quedó
30-nov: datos de la Copa América 2024 y la Euro 2020; xT reentrenado con 398 partidos. 29-nov: dashboard con tema y fila de KPIs.

Rama actual: `main` · Remoto: `https://github.com/JonDScode/Soccer.git`

Últimos commits:
- 2026-11-30 Datos: Copa America 2024 y Euro 2020; xT reentrenado con 398 partidos
- 2026-11-29 Dashboard: tema, fila de KPIs del torneo y documento de fuentes de datos
- 2026-09-21 Docs: CLAUDE.md con contexto del proyecto e ignorar graphify-out
- 2026-08-25 Plan: de dashboard a plataforma de decision para staff deportivo
- 2026-07-21 Banderas faltantes: Indias Orientales Neerlandesas y otras 4

## Pendiente
Plan del 25-ago: pasar de dashboard a plataforma de decisión para el staff deportivo (ver docs/).

## Al moverlo a otro ordenador
- Dependencias no copiadas (node_modules, .venv…): reinstalarlas con el comando de arriba.
- Variables de entorno: .env presente en local.
