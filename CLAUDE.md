# Soccer Analytics Lab — contexto para Claude

Proyecto de portafolio de ciencia de datos aplicada al fútbol, con visión a largo plazo de plataforma
de decisión para el staff de un club (ver `docs/PLATAFORMA_STAFF_DEPORTIVO.md`).

- **Repo**: github.com/JonDScode/Soccer (rama `main`) · **App desplegada**: https://soccer-analytics-lab.streamlit.app
- **Entorno**: Windows 10, PowerShell 5.1, Python 3.14 local (3.12 en Streamlit Cloud)
- **Idioma**: español para commits, docs y textos de UI; la app es bilingüe ES/EN (dict `STR` en `app/streamlit_app.py`)
- **Commits**: mensaje descriptivo en español, sin firma de Claude (ya desactivada globalmente)

## Estructura

| Ruta | Qué es |
|---|---|
| `app/streamlit_app.py` | Dashboard bilingüe. Selector torneo → temporada, pestañas Torneo / Partido a fondo / Metodología |
| `src/soccer/` | `statsbomb.py` (carga + ingesta incremental), `viz.py` (canchas mplsoccer), `metrics.py`, `xt.py`, `flags.py` |
| `scripts/` | Pipeline de datos (ver abajo), `generate_synthetic.py`, `make_screenshots.py` |
| `notebooks/` | `.py` con jupytext → `.ipynb`: 01 viz, 02 modelo xG, 03 grafos (03 es solo local, ver Datos sensibles) |
| `models/xt_grid.json` | Superficie xT entrenada (16x12), versionada |
| `data/processed/*.parquet` | matches, shots, players, results_matches. **Versionados** (~300 KB) para que el deploy arranque |
| `data/raw/` | JSON crudos y CSV. **No versionados**; los eventos se descargan al vuelo si faltan |
| `docs/` | `DATA_SOURCES`, `DATOS_CLUB_PEQUENO`, `ROADMAP` (fases 0-6), `PLATAFORMA_STAFF_DEPORTIVO` (fases 7-12) |

## Comandos

```powershell
streamlit run app/streamlit_app.py                       # dashboard en localhost:8501 (preview: launch.json "dashboard")
python scripts/download_statsbomb.py --list              # catálogo StatsBomb Open Data
python scripts/download_statsbomb.py --competition 43 --season 106
python scripts/preprocess_statsbomb.py                   # regenera los parquet desde data/raw
python scripts/download_results.py                       # Fjelstul: resultados de todos los Mundiales 1930-2022
python scripts/ingest_wc2026_results.py                  # resultados del Mundial 2026 (necesita FOOTBALL_DATA_TOKEN)
python scripts/fit_xt.py                                 # reentrena xT sobre todos los eventos
```

Token de football-data.org: `FOOTBALL_DATA_TOKEN` en `.env` (gitignoreado) o en `st.secrets` en la nube.

## Fuentes de datos

- **StatsBomb Open Data**: event data (Mundiales 2018/2022 y clásicos 1958-1990, Euros 2020 y 2024, Copa América 2024, femeninos 2019/2023...). Coordenadas 120x80. Comprobado el 30-nov-2026: igual a lo publicado; sin eventos del Mundial 2026 todavía.
- **Fjelstul World Cup DB**: resultados completos 1930-2022 (masc.) y 1991-2019 (fem.), con tandas de penales.
- **football-data.org (API v4, free tier)**: resultados del Mundial 2026 ya ingestados al parquet. El event data del 2026 **no es público** aún.

## Trampas ya pagadas (no repetir)

1. **Reboot manual en Streamlit Cloud** tras cambiar cualquier módulo de `src/`: el proceso cachea los módulos importados y un push solo recarga el script principal (dio `AttributeError` con funciones nuevas).
2. **Memoria**: toda figura matplotlib va por `draw()` (hace `plt.close`), y `events()` tiene `max_entries=6`. Sin eso la app moría por OOM (segfault tras horas).
3. **API football-data suma los penales al `fullTime`**. El marcador real de 120' es `regularTime + extraTime`; los penales van aparte (`pen_home/pen_away`).
4. **Tandas de penales** en StatsBomb = `period 5`: se excluyen de tiros y xG, pero se cuentan para decidir el ganador.
5. **Banderas**: imágenes de flagcdn.com, no emojis (Windows no renderiza emojis de bandera). `flag()` recorta sufijos femeninos y mapea países desaparecidos a su sucesor (Dutch East Indies → Indonesia).
6. **Cuadros**: torneos >40 partidos usan el cuadro espejado (`results_bracket_split`, reconstruye el árbol desde la final). Si no cierra, cae al layout plano. La 2ª fase de grupos (1974-82) se conserva; en 1938 el 3er puesto y la final comparten fecha (rango canónico de desempate).
7. **PowerShell 5.1**: en mensajes de commit con here-string no uses comillas dobles. El guardia de `Remove-Item` da falsos positivos con rutas relativas; borra desde Python.

## Datos sensibles: uso local únicamente

`nlbair/wc2026-events` (event data del Mundial 2026) es un scrape de WhoScored, propiedad de Opta y sin licencia.
Vive solo en `data/raw/wc2026/`. El notebook ejecutado `03_mundial2026_grafos.ipynb` y las figuras `*_LOCAL*`
están gitignoreados. **Nunca lo expongas en la app pública ni lo subas al repo.** Cuando StatsBomb libere el 2026,
se agrega con el botón "Agregar más torneos" de la app o con `download_statsbomb.py`.

## Próximos pasos

`docs/ROADMAP.md` (Fase 3 forecasting, 4 scouting por similitud, 5 tiempo real) y, a largo plazo,
`docs/PLATAFORMA_STAFF_DEPORTIVO.md` (fases 7-12). El primer paso acordado para la plataforma es un piloto de un
solo caso de uso con el club de su amigo (carga física o informe de rival), sobre datos sintéticos primero.

El servicio comercial (análisis de vídeo para clubes) vive aparte, en el repo privado
`JonDScode/soccer-analytics-platform` (carpeta hermana `../soccer-analytics-platform`). Este repo es solo
portafolio con Streamlit: no se mezcla código ni datos entre ambos.

## graphify

This project has a knowledge graph at graphify-out/ with god nodes, community structure, and cross-file relationships.

Rules:
- For codebase questions, first run `graphify query "<question>"` when graphify-out/graph.json exists. Use `graphify path "<A>" "<B>"` for relationships and `graphify explain "<concept>"` for focused concepts. These return a scoped subgraph, usually much smaller than GRAPH_REPORT.md or raw grep output.
- If graphify-out/wiki/index.md exists, use it for broad navigation instead of raw source browsing.
- Read graphify-out/GRAPH_REPORT.md only for broad architecture review or when query/path/explain do not surface enough context.
- After modifying code, run `graphify update .` to keep the graph current (AST-only, no API cost).
