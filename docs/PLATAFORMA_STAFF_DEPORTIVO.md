# De dashboard de portafolio a plataforma de decisión para el staff técnico

Visión a largo plazo del proyecto: convertir Soccer Analytics Lab en una **plataforma donde el
staff deportivo de un club** (director deportivo, cuerpo técnico, preparador físico, fisio,
ojeador) entra con su usuario y toma decisiones —alineación, fichajes, carga de entrenamiento,
rival del próximo partido— apoyado en datos tácticos, físicos/biométricos y médicos del propio
club, cruzados con el motor analítico que ya construimos sobre datos abiertos.

Esto es un salto de escala real: pasamos de *"proyecto de portafolio sobre datos públicos"* a
*"software que maneja datos sensibles de personas reales dentro de una institución"*. Se aborda
por fases, con un club piloto real, no como un monolito de una vez.

## 1. Qué existe en el mercado (para no reinventar, y para ver el hueco)

El mercado está **fragmentado en dos capas que casi nunca conviven en el mismo producto**:

### Capa física / biométrica (carga, lesiones)
| Producto | Qué hace | Nota |
|---|---|---|
| **Catapult** | Chalecos GPS + acelerómetro; distancia, sprints, carga externa en tiempo real. Lo usan Dortmund, Chelsea, Ajax, Bayern. | Hardware propio, contratos enterprise |
| **STATSports** | Competidor directo de Catapult, mismo tipo de dato | Tiene gama "Apex Athlete" más accesible |
| **Zone7** | IA que predice riesgo de lesión cruzando carga + histórico médico + partidos; ~72% de precisión reportada, usado por 50+ clubes (Getafe redujo lesiones >60%) | El más cercano en espíritu a lo que queremos para el módulo médico |
| **Kitman Labs** | "Performance Intelligence": hub único para datos biométricos + rendimiento en cancha, usado en NFL/MLB/NHL/Premier League | El más parecido en *alcance* a nuestra visión, pero solo para clubes grandes |

### Capa táctica / scouting
| Producto | Qué hace |
|---|---|
| **Wyscout (Hudl)** | Base de datos + video de 600+ competiciones; estándar de facto para scouting |
| **InStat** | Video + estadísticas de partido, fuerte en análisis táctico |
| **SkillCorner** | Tracking por visión de computador desde la señal de TV/broadcast |
| **Comparisonator / TransferRoom** | Comparación y valoración de jugadores entre ligas para fichajes; TransferRoom conecta directamente clubes-agentes-scouts |
| **Scout7** | Scouting en video, curva de adopción histórica en Europa |

### La pieza que casi nadie tiene: decisión unificada
Hay integraciones ad-hoc para clubes top (p. ej. *prodot* construye sobre Microsoft Fabric para
unificar todas las fuentes de un club grande en un solo lago de datos), pero es **ingeniería a
medida, de presupuesto enterprise**. Para el 99% de los clubes —el "club de ciudad pequeña" de
[DATOS_CLUB_PEQUENO.md](DATOS_CLUB_PEQUENO.md)— la realidad es: Excel para carga física, WhatsApp
para el parte médico, la cabeza del entrenador para la alineación. El software de gestión que sí
es accesible (Waresport, Clupik, TeamSnap) resuelve **logística** (pagos, calendarios, asistencia),
no **decisión deportiva**.

**El hueco es claro: nadie ofrece, a precio de club amateur/semiprofesional, una plataforma que
una dato táctico + dato físico + dato médico en un solo lugar con recomendaciones accionables.**
Ese es nuestro espacio — y coincide exactamente con la tesis de "escalera de bajo costo" que ya
documentamos.

## 2. Qué tenemos ya construido (la ventaja de arrancar)

No partimos de cero. El motor analítico de este repo ya cubre la mitad difícil del problema:

- **Ingesta de event data** (StatsBomb + generador sintético con el mismo esquema que produciría
  un club de Nivel 0-1 de la escalera)
- **Modelos propios entrenados y evaluados**: xG (regresión logística + gradient boosting,
  benchmarkeado contra StatsBomb) y xT (cadena de Markov, alimenta el match momentum)
- **Análisis de grafos** de redes de pases (centralidad de grado/intermediación/autovector)
- **Visualización táctica reutilizable** (`src/soccer/viz.py`): shot maps, redes de pases, mapas
  de calor, todo parametrizado por equipo/jugador
- **Dashboard multi-torneo navegable** con arquitectura ya pensada para escalar (torneo → temporada → análisis)

Lo que falta es todo lo que convierte esto en *plataforma para una institución*: usuarios, datos
privados del club, el eje físico/médico, y motores de recomendación (no solo de descripción).

## 3. Lo que cambia de raíz (y por qué hay que decirlo claro)

| | Hoy (Soccer Analytics Lab) | Plataforma de staff |
|---|---|---|
| **Usuarios** | Público, sin login | Multi-tenant: cada club ve solo sus datos, roles distintos (DT, físico, fisio, ojeador, director) |
| **Datos** | 100% abiertos (StatsBomb, Fjelstul, football-data.org) | Datos privados del club: jugadores reales, cargas de entrenamiento, historial médico, informes de scouting |
| **Sensibilidad** | Ninguna — todo es de dominio público | **Alta**: datos de salud y biométricos de personas identificables (y en fútbol base, de menores de edad) |
| **Almacenamiento** | Parquet estático en el repo | Base de datos con escritura, aislamiento por club, backups, control de acceso |
| **Salida** | Gráficos descriptivos ("qué pasó") | Recomendaciones ("qué hacer": ¿quién juega?, ¿a quién fichar?, ¿quién está en riesgo?) |
| **Cumplimiento normativo** | No aplica | GDPR/leyes de datos de salud aplican; en clubes de fútbol base, protección de menores |

Ese último punto es el riesgo real del proyecto y hay que tratarlo como tal desde el día uno, no
como un detalle a resolver después (ver §6).

## 4. Arquitectura objetivo

```
┌─────────────────────────────────────────────────────────────┐
│  Capa de presentación (por rol)                              │
│  Director deportivo · Cuerpo técnico · Fisio/médico · Scout   │
└───────────────────────────┬───────────────────────────────────┘
                             │
┌───────────────────────────▼───────────────────────────────────┐
│  Motores de decisión                                           │
│  · Optimizador de alineación/formación (usa xT + fatiga)       │
│  · Riesgo de lesión (carga acumulada + historial + partido)    │
│  · Radar de fichajes (similitud de jugadores + presupuesto)    │
│  · Informe de rival (red de pases + tendencias del próximo)    │
└───────────────────────────┬───────────────────────────────────┘
                             │
┌───────────────────────────▼───────────────────────────────────┐
│  Capa de datos del club (privada, aislada por tenant)          │
│  Jugadores · Partidos propios · Cargas GPS · Partes médicos ·  │
│  Informes de scouting · Contratos/presupuesto                  │
└───────────────────────────┬───────────────────────────────────┘
                             │
┌───────────────────────────▼───────────────────────────────────┐
│  Biblioteca de referencia pública (lo que ya existe hoy)        │
│  20+ torneos StatsBomb · resultados 1930-2026 · xG/xT/grafos    │
│  → contexto para comparar: "¿cómo rinde mi 9 vs los del Mundial?"│
└─────────────────────────────────────────────────────────────┘
```

La biblioteca pública actual **no se descarta**: se convierte en el motor de *benchmarking* —
la razón de ser de comparar a un jugador propio contra el nivel de élite. Es, además, la demo
pública y el imán de ventas de la plataforma privada.

### Decisiones técnicas clave
- **Backend de datos**: Postgres (roles, filas por club con row-level security) en vez de Parquet
  plano — necesitamos escritura, aislamiento y transacciones.
- **Ingesta física/biométrica**: la mayoría de GPS (Catapult, STATSports, Playertek) exportan CSV
  con esquema similar (jugador, sesión, distancia, velocidad máx., sprints, carga) — un adaptador
  por proveedor, como ya hicimos con StatsBomb.
- **Ingesta táctica propia**: reutiliza la escalera de [DATOS_CLUB_PEQUENO.md](DATOS_CLUB_PEQUENO.md)
  sin cambios — planilla, LongoMatch, o tracking casero, todos ya compatibles con nuestro esquema.
- **Autenticación**: OAuth estándar + roles a nivel de fila, no una solución casera.
- **Despliegue**: el dato sensible **no puede vivir en un plan gratuito compartido** como el
  Streamlit Community Cloud actual — requiere hosting con control de residencia de datos y backups
  (Fase E, cuando haya datos médicos reales en juego).

## 5. Roadmap por fases (cada una es un producto usable, no solo un componente)

Continúa la numeración de [ROADMAP.md](ROADMAP.md) (Fases 0-6 = el motor analítico actual).

### Fase 7 — Fundación multi-club (sin datos sensibles todavía)
- Autenticación, modelo de datos multi-tenant, roles (DT/físico/fisio/scout/director)
- Migrar de Parquet a Postgres; el club piloto carga **sus partidos propios** (tácticos) con la
  escalera ya documentada
- **Entregable**: el dashboard actual, pero por club y con login — cero riesgo nuevo, ya que solo
  maneja event data táctico (no biométrico ni médico)

### Fase 8 — Carga física y monitoreo de entrenamiento
- Adaptador de importación de GPS/wearables (CSV de Catapult/STATSports/Playertek)
- Dashboard de carga: distancia, sprints, ACWR (acute:chronic workload ratio — el estándar de la
  literatura deportiva para detectar sobrecarga)
- **Entregable**: vista del preparador físico con semáforo de carga por jugador

### Fase 9 — Riesgo de lesión (empieza simple, madura con datos)
- V1 heurística (reglas: ACWR fuera de rango + historial de lesiones = alerta), no ML todavía —
  con pocos datos del club, un modelo entrenado sería puro overfitting
- V2, cuando haya volumen: modelo predictivo propio (el mismo patrón que seguimos con xG: primero
  entender el problema con reglas simples, después entrenar)
- **Entregable**: alertas para el cuerpo médico + justificación explicable (nunca una caja negra
  en decisiones de salud)

### Fase 10 — Scouting y fichajes
- Extiende la Fase 4 del roadmap analítico (similitud de jugadores) con datos propios: comparar
  candidatos externos (FBref/Wyscout si el club tiene acceso) contra el estilo de juego del equipo
- Radar de "encaja en nuestro sistema" usando las mismas métricas de xT/redes de pases que ya
  calculamos, aplicadas al candidato
- **Entregable**: shortlist de fichajes con justificación táctica, no solo estadística cruda

### Fase 11 — Decisión táctica: alineación y rival
- Simulador de alineación: dado el 11 propuesto, estimar xT esperado usando el modelo ya entrenado
- Informe automático de rival: red de pases, jugadores clave (centralidad de intermediación —
  el mismo análisis del notebook de grafos), tendencias de balón parado
- **Entregable**: informe pre-partido generado en minutos, no en horas de video manual

### Fase 12 — Cumplimiento y hardening (transversal, no opcional)
- Auditoría de accesos, cifrado de datos médicos en reposo, políticas de retención, consentimiento
  informado (especialmente en fútbol base con menores)
- Esta fase **debe estar resuelta antes de que cualquier dato médico real de una persona entre al
  sistema** — no es un "nice to have" al final, es una condición de entrada para las Fases 8-9

## 6. El riesgo que hay que gestionar desde ya

Meter datos de salud y biométricos de personas reales (y potencialmente menores de edad, en
fútbol base) cambia la naturaleza legal del proyecto. Antes de escribir una sola línea de la
Fase 8:

- **Empezar con datos sintéticos o anonimizados** para construir y demostrar cada módulo — el
  mismo patrón que usamos con `generate_synthetic.py` para el motor táctico
- **Un club piloto real, con acuerdo explícito** sobre qué datos se guardan, quién los ve y por
  cuánto tiempo, antes de tocar datos médicos reales
- **Nunca ML de caja negra en decisiones de salud** — todo modelo de riesgo debe ser explicable
  (por eso la Fase 9 empieza con reglas, no con un modelo entrenado)

## 7. Primer paso concreto

No se construye la Fase 7 completa de una sentada. El primer paso realista y de bajo riesgo:

1. Hablar con tu amigo del club (el que motivó [DATOS_CLUB_PEQUENO.md](DATOS_CLUB_PEQUENO.md)) y
   definir **un caso de uso, uno solo**, como piloto — lo más probable: carga de entrenamiento
   (Fase 8) o informe de rival (Fase 11), porque ninguno de los dos requiere tocar datos médicos.
2. Prototipar ese único caso de uso sobre el dashboard actual, con datos sintéticos primero.
3. Solo si el piloto engancha, invertir en la Fase 7 (multi-tenant real) — construir la fundación
   *después* de validar que hay un caso de uso que el staff realmente va a usar cada semana.

Sources: [Catapult](https://www.eyesup.football/articles/catapult-sports-gps-review-2026-complete-analysis-for-footba) ·
[Zone7](https://medium.com/@sobermanalex/smarter-faster-safer-how-ai-is-reinventing-athlete-performance-and-injury-prevention-in-2025-1f9dbb679060) ·
[Kitman Labs](https://www.kitmanlabs.com/blog/sports-tracking-software/) ·
[Wyscout](https://en.wikipedia.org/wiki/Wyscout) ·
[TransferRoom](https://www.transferroom.com/transferroom-scout) ·
[prodot / Microsoft Fabric](https://www.prodot.de/en/blog/ki-im-fussball) ·
[Waresport / Clupik / gestión de clubes](https://www.waresport.com/blog/best-soccer-club-management-software)
