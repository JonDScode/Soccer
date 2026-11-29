# Soccer-data-sources — dónde conseguir datos de fútbol y cómo usarlos

Guía práctica para un proyecto de análisis de fútbol. Cada fuente trae su **enlace**, **cómo descargarla**, **código que se puede copiar** y las **trampas** que ya nos hemos encontrado.

Verificado el **28 de octubre de 2026**. Leyenda:

- ✅ **Probado**: ejecuté la URL o el código contra la fuente real ese día.
- ⚠️ **Sin verificar**: no pude probarlo (necesita cuenta o token, el sitio bloquea scripts o estaba caído). Se indica el motivo.

---

## 1. ¿Qué fuente me sirve?

| Quiero… | Fuente | ¿Clave? | Formato | Estado |
|---|---|---|---|---|
| Tiros, pases y xG de un partido (event data) | [StatsBomb Open Data](#3-statsbomb-open-data) | No | JSON | ✅ |
| Resultados de todos los Mundiales 1930–2022 | [Fjelstul World Cup DB](#4-fjelstul-world-cup-database) | No | CSV | ✅ |
| Resultados + cuotas de ligas europeas (para modelos de predicción) | [football-data.co.uk](#5-football-datacouk) | No | CSV | ✅ |
| Ligas de Argentina, Brasil, México, EE. UU., Japón y China | [football-data.co.uk `/new`](#5-football-datacouk) | No | CSV | ✅ |
| Resultados recientes, tablas y goleadores por API | [football-data.org](#6-football-dataorg-api) | Sí (gratis) | JSON | ⚠️ |
| Posiciones de los 22 jugadores (tracking) | [Metrica Sports](#7-tracking-metrica-y-skillcorner) | No | CSV / kloppy | ✅ |
| Datos de equipos y escudos | [TheSportsDB](#8-otras-fuentes) | Clave pública `123` | JSON | ✅ |
| Rating Elo de clubes | [Club Elo](#8-otras-fuentes) | No | CSV | ⚠️ |

**Regla general:** empieza con StatsBomb (event data profesional, gratis, sin registro) y con football-data.co.uk (resultados masivos). Genera datos sintéticos solo cuando lo público no alcance.

---

## 2. Preparar el entorno

```bash
python -m venv .venv
# Windows:    .venv\Scripts\activate
# Mac/Linux:  source .venv/bin/activate

pip install pandas requests pyarrow
pip install statsbombpy kloppy mplsoccer    # opcionales, se usan más abajo
```

---

## 3. StatsBomb Open Data

**Empieza aquí.** Event data profesional (cada acción del partido con coordenadas), sin registro y sin clave.

> ⚠️ **Gratis para usar, no para redistribuir.** Su acuerdo de usuario prohíbe facilitar los datos a terceros (ver [sección 11](#11-licencias-y-cómo-citar)). Puedes publicar tus **análisis y gráficos**; no puedes publicar **los datos**.

**Enlaces**

- Repositorio: <https://github.com/statsbomb/open-data>
- Especificación de los eventos (PDF): <https://github.com/statsbomb/open-data/blob/master/doc/Open%20Data%20Events%20v4.0.0.pdf>
- Cliente oficial Python: <https://github.com/statsbomb/statsbombpy>
- Paquete oficial para R: <https://github.com/statsbomb/StatsBombR> ⚠️
- Logo para atribución: <https://statsbomb.com/media-pack/>

**Los datos son archivos JSON servidos desde GitHub** ✅:

```
https://raw.githubusercontent.com/statsbomb/open-data/master/data/
```

> Es un **prefijo**, no una página: pegada sola en el navegador da 404. Añádele una de las rutas de la tabla (por ejemplo `competitions.json`) y funciona.

| Qué | Ruta | Tamaño medido |
|---|---|---|
| Catálogo de torneos | `competitions.json` | 35 KB |
| Partidos de un torneo | `matches/{competition_id}/{season_id}.json` | 119 KB (Mundial 2022) |
| Eventos de un partido | `events/{match_id}.json` | 3,7 MB (la final del Mundial 2022) |
| Alineaciones | `lineups/{match_id}.json` | — |
| Datos 360 (posición de todos los jugadores en cada evento) | `three-sixty/{match_id}.json` | 9 MB (la final) — solo existe para algunas competiciones |

**IDs para empezar:** Mundial 2022 = `competition_id 43`, `season_id 106`. La final Argentina–Francia = `match_id 3869685`. Para encontrar otros, mira `competitions.json`.

### 3.1 Python con `requests` + `pandas` ✅

Con un helper que **guarda en disco** lo descargado: un partido pesa megabytes y no quieres bajarlo en cada ejecución.

```python
import json
from pathlib import Path

import pandas as pd
import requests

BASE = "https://raw.githubusercontent.com/statsbomb/open-data/master/data"
CACHE = Path("data/raw/statsbomb")


def get(path: str):
    """Descarga un JSON una sola vez; las siguientes veces lo lee del disco."""
    f = CACHE / path
    if f.exists():
        return json.loads(f.read_text(encoding="utf-8"))
    r = requests.get(f"{BASE}/{path}", timeout=60)
    r.raise_for_status()
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(r.text, encoding="utf-8")
    return r.json()


# 1) Catálogo: ¿qué torneos hay?
comps = pd.DataFrame(get("competitions.json"))
print(comps[["competition_id", "season_id", "competition_name", "season_name"]].head())

# 2) Partidos del Mundial 2022 (los campos anidados se aplanan con sep="_")
matches = pd.json_normalize(get("matches/43/106.json"), sep="_")
print(matches[["match_id", "match_date", "home_team_home_team_name",
               "away_team_away_team_name", "home_score", "away_score"]].head())

# 3) Eventos de un partido, aplanados
events = pd.json_normalize(get("events/3869685.json"), sep="_")

# 4) Solo los tiros — y SIN la tanda de penales (ver "Trampas")
shots = events[(events.type_name == "Shot") & (events.period < 5)]
print(shots[["team_name", "player_name", "minute",
             "shot_statsbomb_xg", "shot_outcome_name"]].head())
```

Para armar los tiros de varios partidos:

```python
def shots_of(match_id: int) -> pd.DataFrame:
    ev = pd.json_normalize(get(f"events/{match_id}.json"), sep="_")
    s = ev[(ev.type_name == "Shot") & (ev.period < 5)]
    return s.assign(match_id=match_id)[["match_id", "team_name", "player_name", "minute",
                                         "shot_statsbomb_xg", "shot_outcome_name"]]


# la primera vez descarga; la segunda lee de disco (en mis pruebas: 4,1 s → 0,6 s)
shots = pd.concat([shots_of(m) for m in matches.match_id.head(2)], ignore_index=True)
```

> Un Mundial completo son 64 partidos de varios MB cada uno: cientos de MB. Descárgalos una vez, guarda el resultado en Parquet (`shots.to_parquet("shots.parquet")`) y trabaja desde ahí.

### 3.2 Python con `statsbombpy` ✅

Más corto, pero **los nombres de columna cambian** respecto al JSON crudo (ver "Trampas").

```python
from statsbombpy import sb

sb.competitions()                                          # catálogo
sb.matches(competition_id=43, season_id=106)               # partidos del Mundial 2022
ev = sb.events(match_id=3869685)                           # eventos
shots = ev[(ev.type == "Shot") & (ev.period < 5)]          # ojo: 'type', no 'type_name'
sb.lineups(match_id=3869685)                               # devuelve un dict
frames = sb.frames(match_id=3869685, fmt="dataframe")      # datos 360
```

Verás un aviso `NoAuthWarning: credentials were not supplied. open data access only`. Es normal: significa que usas el acceso abierto gratuito.

### 3.3 Python con `kloppy` ✅

`kloppy` convierte eventos y tracking de **distintos proveedores** a un mismo modelo. Útil si vas a mezclar StatsBomb con otras fuentes.

```python
from kloppy import statsbomb

dataset = statsbomb.load_open_data(match_id=3869685)   # EventDataset
df = dataset.to_df()                                   # a DataFrame
```

Documentación: <https://kloppy.pysport.org>

---

## 4. Fjelstul World Cup Database

Resultados de **todos los Mundiales**: 1.248 partidos ✅ (964 masculinos de 1930 a 2022 y 284 femeninos de 1991 a 2019), con fase, fecha y tandas de penales. Complementa a StatsBomb: Fjelstul da los **cuadros completos**; StatsBomb da el **detalle de eventos** de solo algunos torneos.

- Repositorio: <https://github.com/jfjelstul/worldcup>
- CSV de partidos: <https://raw.githubusercontent.com/jfjelstul/worldcup/master/data-csv/matches.csv>

```python
import pandas as pd

URL = "https://raw.githubusercontent.com/jfjelstul/worldcup/master/data-csv/matches.csv"
fj = pd.read_csv(URL)                                                    # ✅ 1.248 filas

final_2022 = fj[(fj.tournament_name == "2022 FIFA Men's World Cup") & (fj.stage_name == "final")]
print(final_2022[["match_date", "home_team_name", "away_team_name",
                  "home_team_score", "away_team_score"]])
```

**Licencia: CC-BY-SA 4.0** — hay que dar atribución y las obras derivadas deben llevar la misma licencia. Detalles en la sección [Licencias](#11-licencias-y-cómo-citar).

---

## 5. football-data.co.uk

Resultados históricos de ligas europeas en CSV, **con cuotas de apuestas** (clave para modelos de predicción y para comparar tu modelo contra el mercado).

- Índice de datos: <https://www.football-data.co.uk/data.php>
- Significado de cada columna: <https://www.football-data.co.uk/notes.txt>

**Patrón de URL** ✅: `https://www.football-data.co.uk/mmz4281/{temporada}/{liga}.csv`

- `temporada`: `2324` = 2023/24, `2526` = 2025/26, `2627` = la actual (verificado que existe).
- `liga` (todos verificados):

| Código | Liga | Código | Liga |
|---|---|---|---|
| `E0` | Premier League | `F1` | Ligue 1 |
| `E1` | Championship | `N1` | Eredivisie |
| `SP1` | La Liga | `P1` | Primeira Liga |
| `D1` | Bundesliga | `SC0` | Premiership escocesa |
| `I1` | Serie A | | |

```python
import pandas as pd

url = "https://www.football-data.co.uk/mmz4281/2324/E0.csv"
df = pd.read_csv(url, parse_dates=["Date"], dayfirst=True)     # ✅ 380 partidos

cols = ["Date", "HomeTeam", "AwayTeam", "FTHG", "FTAG", "FTR", "B365H", "B365D", "B365A"]
print(df[cols].head())
# FTHG/FTAG = goles local/visitante · FTR = resultado (H/D/A) · B365* = cuotas de Bet365
```

> **`dayfirst=True` es obligatorio.** Las fechas vienen `dd/mm/yyyy`. Sin `parse_dates`, pandas las deja como texto; sin `dayfirst`, confunde día y mes.

### Ligas de América y Asia (`/new`) ✅

Un solo CSV por país con **todas las temporadas**. Esquema distinto al anterior (`Home`/`Away`/`HG`/`AG`, solo cuotas de cierre).

Verificados: **ARG** (Argentina), **BRA** (Brasil), **MEX** (México), **USA** (MLS), **JPN** (Japón), **CHN** (China).

```python
arg = pd.read_csv("https://www.football-data.co.uk/new/ARG.csv",
                  parse_dates=["Date"], dayfirst=True)         # ✅
print(arg[["Country", "League", "Season", "Date", "Home", "Away", "HG", "AG", "Res"]].tail())
```

> ⚠️ **No te fíes del nombre del archivo; comprueba la columna `Country`.** Al verificar, `new/COL.csv` devolvía datos de **Polonia** y `new/CHL.csv` de **China**: ninguno es Colombia ni Chile. **No hay liga colombiana en football-data.co.uk.** La lista real de países está en <https://www.football-data.co.uk/all_new_data.php>.

---

## 6. football-data.org (API)

API REST con resultados, tablas y goleadores. **Es distinta de football-data.co.uk** (mismo nombre, otro sitio).

- Documentación: <https://www.football-data.org/documentation/quickstart>
- Registro gratuito (te dan un token por correo): <https://www.football-data.org/client/register>
- Competiciones cubiertas por plan: <https://www.football-data.org/coverage>

**Qué incluye el plan gratuito** ✅ (consultado a la propia API, `plan = TIER_ONE`): **12 competiciones** — Premier League (`PL`), Championship (`ELC`), La Liga (`PD`), Serie A (`SA`), Bundesliga (`BL1`), Ligue 1 (`FL1`), Eredivisie (`DED`), Primeira Liga (`PPL`), Brasileirão Série A (`BSA`), Champions League (`CL`), Eurocopa (`EC`) y Mundial (`WC`).

- **Colombia (`Primera A`, código `CLP`) está en el plan de pago** (`TIER_FOUR`), no en el gratuito.
- Límite del plan gratuito: **10 peticiones por minuto** ✅ (confirmado en su [página de precios](https://www.football-data.org/pricing)). Si te pasas, responde `429`: espera y reintenta.
- Solo da **resultados, tablas y goleadores**. No hay event data.
- `GET /v4/competitions` funciona sin token ✅; `GET /v4/competitions/WC/matches` devuelve `403` sin token ✅.

⚠️ *El código siguiente es el que usa el proyecto Soccer Analytics Lab en producción, pero no lo ejecuté en esta verificación porque necesita un token.*

```python
import os
import pandas as pd
import requests

TOKEN = os.environ["FOOTBALL_DATA_TOKEN"]       # guárdalo en una variable de entorno o en .env, nunca en el código

r = requests.get("https://api.football-data.org/v4/competitions/WC/matches",
                 headers={"X-Auth-Token": TOKEN}, timeout=60)
r.raise_for_status()

rows = []
for m in r.json()["matches"]:
    if m["status"] != "FINISHED":
        continue
    score = m["score"]
    pens = score.get("penalties") or {}
    if pens.get("home") is not None:
        # OJO: en partidos con tanda, fullTime SUMA los penales.
        # El marcador real de los 120' es regularTime + extraTime.
        rt, et = score.get("regularTime") or {}, score.get("extraTime") or {}
        home = (rt.get("home") or 0) + (et.get("home") or 0)
        away = (rt.get("away") or 0) + (et.get("away") or 0)
    else:
        home, away = score["fullTime"]["home"], score["fullTime"]["away"]
    rows.append({"date": m["utcDate"][:10], "stage": m["stage"],
                 "home": m["homeTeam"]["name"], "away": m["awayTeam"]["name"],
                 "home_score": home, "away_score": away,
                 "pen_home": pens.get("home"), "pen_away": pens.get("away")})

df = pd.DataFrame(rows)
```

---

## 7. Tracking: Metrica y SkillCorner

Posiciones de los jugadores y del balón fotograma a fotograma. Es la única forma de hacer *pitch control* o análisis físico-tácticos.

- Metrica Sports (partidos de muestra, eventos + tracking): <https://github.com/metrica-sports/sample-data>
- SkillCorner Open Data: <https://github.com/SkillCorner/opendata> ⚠️ *(descarga no probada; el README sí lo leí)* — 10 partidos de la A-League australiana 2024/25, con tracking extraído del vídeo de la transmisión (no de cámaras en estadio) y los "eventos dinámicos" derivados.

```python
from kloppy import metrica

tracking = metrica.load_open_data()          # ✅ TrackingDataset, 145.006 fotogramas
print(len(tracking.records))
```

---

## 8. Otras fuentes

| Fuente | Enlace | Cómo accedes | Estado y notas |
|---|---|---|---|
| **TheSportsDB** | <https://www.thesportsdb.com/free_sports_api> | API JSON, clave pública **`123`** | ✅ Funciona. **La clave antigua `3` está deshabilitada** (te lo dice la propia API); muchos tutoriales viejos aún la usan. |
| **Club Elo** | <http://clubelo.com> · API: `http://api.clubelo.com/Barcelona` | CSV por HTTP | ⚠️ La API devolvía **502** de forma sostenida al verificar; puede ser una caída temporal. |
| **Understat** | <https://understat.com> | Librería [`soccerdata`](https://github.com/probberechts/soccerdata) ([docs](https://soccerdata.readthedocs.io)) o `understatapi` | ⚠️ No probado. xG tiro a tiro de las grandes ligas. |
| **FBref** | <https://fbref.com> | Librería `soccerdata` | ⚠️ El sitio **bloquea scripts** (403). Además, **el 20-ene-2026 retiró las estadísticas avanzadas** (xG, presiones, progresión) al perder el acceso a Opta; las básicas continúan. Cuidado con tutoriales anteriores a esa fecha. Fuentes: [Awful Announcing](https://awfulannouncing.com/soccer/sports-reference-pulls-advanced-data-agreement-violation-dispute.html), [The IX](https://www.theixsports.com/the-ix-soccer/fbrefs-loss-advanced-stats-womens-soccer-data-accessibility/). |
| **API-Football** | <https://www.api-football.com> | API con clave; el plan gratuito da acceso a todos los endpoints, tras registrarte | ⚠️ La web bloquea scripts. Un resumen de terceros habla de ~100 peticiones/día y de cobertura de temporadas recientes. **No encontré confirmación de que cubra la liga colombiana en el plan gratuito: compruébalo en su lista de ligas antes de planificar el proyecto sobre eso.** |
| **Kaggle — European Soccer Database** | <https://www.kaggle.com/datasets/hugomathien/soccer> | Descarga con cuenta de Kaggle (o la CLI `kaggle datasets download -d hugomathien/soccer`) | ⚠️ Requiere login. SQLite con partidos y atributos de jugadores, 2008–2016. |
| **Wyscout / Pappalardo** | <https://figshare.com/collections/Soccer_match_event_dataset/4415000> · artículo: <https://www.nature.com/articles/s41597-019-0247-7> | Descarga manual desde Figshare | ⚠️ Event data de las 5 grandes ligas 2017-18, Mundial 2018 y Euro 2016. |
| **Transfermarkt (datasets ya extraídos)** | <https://github.com/dcaribou/transfermarkt-datasets> | Ver el README del repositorio | ⚠️ Valores de mercado, traspasos, plantillas. |
| **FiveThirtyEight SPI** | <https://github.com/fivethirtyeight/data/tree/master/soccer-spi> | CSV en GitHub | ⚠️ Proyecto discontinuado: comprueba la fecha del último dato antes de usarlo. |
| **openfootball** | <https://github.com/openfootball> (p. ej. [/england](https://github.com/openfootball/england), [/worldcup](https://github.com/openfootball/worldcup)) | Texto plano en GitHub | ⚠️ Fixtures y resultados en formato propio. |

```python
import requests

r = requests.get("https://www.thesportsdb.com/api/v1/json/123/searchteams.php",
                 params={"t": "Arsenal"}, timeout=30)         # ✅
print(r.json()["teams"][0]["strTeam"])                        # Arsenal
```

**Librerías útiles:** [`mplsoccer`](https://github.com/andrewRowlinson/mplsoccer) ([docs](https://mplsoccer.readthedocs.io)) para dibujar canchas, mapas de tiros y redes de pases · [`socceraction`](https://github.com/ML-KULeuven/socceraction) para VAEP y xT · [`kloppy`](https://kloppy.pysport.org) para unificar proveedores.

---

## 9. Otros entornos (no solo Python)

Todas las fuentes de las secciones 3, 4 y 5 son **URLs públicas de archivos**: cualquier herramienta que sepa pedir una URL sirve.

**curl** ✅

```bash
curl -L -o competitions.json https://raw.githubusercontent.com/statsbomb/open-data/master/data/competitions.json
curl -L -o E0_2324.csv https://www.football-data.co.uk/mmz4281/2324/E0.csv
```

**JavaScript — Node o navegador** ✅ (`raw.githubusercontent.com` envía `Access-Control-Allow-Origin: *`, así que funciona también desde una página web)

```js
const BASE = "https://raw.githubusercontent.com/statsbomb/open-data/master/data";
const comps = await (await fetch(`${BASE}/competitions.json`)).json();
console.log(comps.length, comps[0].competition_name);   // 80 "1. Bundesliga"
```

**R** ⚠️ *(no ejecutado: no hay R en la máquina de verificación)*

```r
comps <- jsonlite::fromJSON("https://raw.githubusercontent.com/statsbomb/open-data/master/data/competitions.json")
epl   <- read.csv("https://www.football-data.co.uk/mmz4281/2324/E0.csv")
```

**Excel / Power BI** ⚠️ *(no ejecutado)*: Datos → Obtener datos → *Desde la web* → pega la URL del CSV (football-data.co.uk, Fjelstul). Para los JSON de StatsBomb, Power Query los lee y hay que expandir las columnas anidadas.

**Google Sheets** ⚠️ *(no ejecutado)*: `=IMPORTDATA("https://www.football-data.co.uk/mmz4281/2324/E0.csv")`

---

## 10. Trampas (ya las hemos pagado)

1. **La tanda de penales es `period == 5` en StatsBomb.** Si no la filtras, cada penal entra como un "tiro" con xG ≈ 0,78 y te distorsiona cualquier modelo. Ejemplo ✅: la final del Mundial 2022 tiene **30 tiros reales y 8 de la tanda**. Pero esos penales **sí cuentan para saber quién ganó**.
2. **football-data.org suma los penales al `fullTime`.** El marcador real de los 120' es `regularTime + extraTime` (ver código en la sección 6).
3. **Los nombres de columna cambian según cómo cargues los datos** ✅: `json_normalize` del JSON crudo da `type_name`; `statsbombpy` da `type`.
4. **Fechas `dd/mm/yyyy` en football-data.co.uk** ✅: usa `parse_dates=[...]` y `dayfirst=True`.
5. **Los nombres no coinciden entre fuentes** ✅. Para el mismo Mundial 2022, Fjelstul lo llama `2022 FIFA Men's World Cup` y StatsBomb `FIFA World Cup`. Los equipos también varían (`Man City` en football-data.co.uk, `Manchester City` en otras). Si vas a cruzar fuentes, planea una tabla de equivalencias.
6. **El nombre de un archivo no garantiza su contenido** ✅ (`new/COL.csv` es Polonia). Comprueba siempre la columna `Country`.
7. **No descargues de nuevo en cada ejecución.** Cachea lo crudo en disco (helper de la sección 3.1) y guarda lo procesado en Parquet.
8. **Si haces scraping, hazlo con educación**: respeta límites de peticiones y `robots.txt`. Aprender con scraping está bien; para un proyecto que dure, prefiere las fuentes con descarga directa.

---

## 11. Licencias y cómo citar

Antes de publicar tu proyecto (GitHub, LinkedIn, un artículo), revisa esto:

- **StatsBomb — la más restrictiva.** Rige su [Acuerdo de usuario de datos públicos](https://github.com/statsbomb/open-data/blob/master/LICENSE.pdf) (versión del 8-sep-2023, que leí completo), más estricto que la frase amable del README. Resumen:
  - **No puedes** editar, distribuir, reproducir, vender ni facilitar los datos a ningún tercero (cláusula 1.2.1), ni explotar comercialmente los datos o los análisis derivados (1.2.2).
  - **Sí puedes** compartir públicamente tus **análisis y conclusiones**, acreditando a StatsBomb y usando su logo ([Media Pack](https://statsbomb.com/media-pack/)).
  - **Consecuencia práctica:** publica gráficos, métricas y conclusiones; **no publiques los datos**: ni los JSON, ni CSV/Parquet derivados de tiros o eventos, ni en un repositorio público ni como botón de descarga. Cada persona debe bajarlos ella misma desde el repositorio de StatsBomb.
  - La cláusula 7 admite excepciones solo con **consentimiento previo por escrito de StatsBomb**. El acuerdo también pide registrar tu interés en su [resource-centre](https://statsbomb.com/resource-centre).
  - *Es mi lectura del texto, no asesoría legal. La frontera exacta entre "dato" y "análisis" (¿una tabla de xG por equipo?) no la define el acuerdo: ante la duda, pregúntales.*
- **Fjelstul World Cup Database**: licencia **[CC-BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/legalcode)**. Exige (1) atribución con el nombre del autor, el aviso de copyright, el enlace a la licencia y el enlace al repositorio, indicando tus modificaciones, y (2) que **las obras derivadas que publiques lleven también CC-BY-SA 4.0**. El texto exacto de atribución y la forma de citarla están en el [README del repositorio](https://github.com/jfjelstul/worldcup). *(La versión de [worldcups.ai](https://www.worldcups.ai) tiene otra licencia, no comercial; aquí hablamos del repositorio de GitHub.)*
- **football-data.co.uk, football-data.org, TheSportsDB, API-Football**: cada una tiene sus propios términos de uso. Léelos antes de redistribuir sus datos.
- **Datos "scrapeados" de WhoScored u Opta que circulan en GitHub** no tienen licencia. Úsalos, como mucho, en local para aprender; **no los publiques ni los subas a tu repositorio**.

---

## 12. Estructura de proyecto recomendada

```
data/raw/        JSON y CSV tal como se descargan. NO se versionan (pesan).
     ↓           script de preprocesado
data/processed/  Parquet pequeños, que lee la app.
     ↓
app/             lee solo Parquet
```

> ⚠️ **No versiones en un repositorio público los Parquet derivados de StatsBomb** (tiros, partidos, jugadores): sería facilitar los datos a terceros (sección 11). Añade `data/processed/` al `.gitignore` y que el script de arranque los reconstruya descargando desde la fuente. Los derivados de Fjelstul (CC-BY-SA) sí pueden publicarse, con atribución y misma licencia.

Un proyecto real que sigue este patrón (StatsBomb + Fjelstul + football-data.org, dashboard en Streamlit): <https://github.com/JonDScode/Soccer>

---

## Qué se verificó y qué no

**✅ Ejecutado el 28-oct-2026:** todas las URLs de StatsBomb, Fjelstul, football-data.co.uk (incluidas las 9 ligas y los CSV de `/new`) y TheSportsDB; los fragmentos de Python de `requests`/`pandas`, `statsbombpy` y `kloppy` (StatsBomb, Metrica, Fjelstul, football-data.co.uk, TheSportsDB); `curl`; `fetch` en Node; la cabecera CORS; y la lista de competiciones gratuitas de football-data.org.

**📄 Leído completo:** el acuerdo de usuario de StatsBomb (`LICENSE.pdf`), el README de Fjelstul con su licencia, el README de SkillCorner y la página de precios de football-data.org.

**⚠️ No verificado:** el código de football-data.org con token · R · Excel/Power BI · Google Sheets · Club Elo (caído) · API-Football, FBref y Understat (bloquean scripts o requieren cuenta) · Kaggle, Figshare, Transfermarkt, FiveThirtyEight, openfootball, SkillCorner (enlaces verificados, descarga no).
