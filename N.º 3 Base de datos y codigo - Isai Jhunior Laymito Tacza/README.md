# Cartera de las AFP y el límite de inversión en el exterior

| Dato | Detalle |
|---|---|
| Autor | Isai Jhunior Laymito Tacza |
| Código de matrícula | 2024200505K |
| Asignatura | Finanzas I (055D), Escuela Profesional de Economía, UNCP, periodo 2026-II, Unidad II |
| Tema del temario | N.º 75: Cartera de las AFP y el límite de inversión en el exterior |
| Repositorio | https://github.com/jhunior20/afp-limite-inversion-exterior-peru |
| Ventana de extracción | `FECHA_INICIO = 2009-12-01` · `FECHA_CORTE = 2025-12-31` (dic-2009 es solo el mes base) |
| Muestra final | Panel mensual AFP × fondo × mes, 2010-01 a 2025-12, N = 2 303 |

## Fuentes y endpoints

| Variable | Dato | Fuente y endpoint | Vía | Script |
|---|---|---|---|---|
| Y | Valor cuota diario por AFP y fondo | SBS: `https://intranet2.sbs.gob.pe/estadistica/financiera/{AÑO}/{Mes}/FP-1359-{mm}{AÑO}.XLS` (2015-2025) y `https://intranet2.sbs.gob.pe/estadistica/spp/{AÑO}/{Mes}/FP-1231-{mm}{AÑO}.ZIP` (2009-2014) | Descarga programática | 02 |
| X1 | Límite operativo de inversión en el exterior (literal d) | Circulares del BCRP 025-2009 a 027-2018, `https://www.bcrp.gob.pe/docs/Transparencia/Normas-Legales/Circulares/{AÑO}/...pdf`, obtenidas de sus copias en Internet Archive (`https://web.archive.org/cdx/search/cdx` y `https://web.archive.org/web/{marca}id_/{url}`) | Descarga programática | 02 |
| X2 | Cartera por instrumento: inversiones en el exterior y total | SBS: FP-1356 (2015-2025) y FP-1231 (2009-2014), mismas rutas que Y | Descarga programática | 02 |
| X3 | Tipo de cambio fin de periodo, interbancario promedio | BCRPData: `https://estadisticas.bcrp.gob.pe/estadisticas/series/api/PN01216PM/json/2009-12/2025-12` | API | 01 |
| C1 | Cierre ajustado del ETF ACWI | Yahoo Finance vía `yfinance`: `yf.download("ACWI", start="2009-12-01", end="2026-01-01", interval="1d", auto_adjust=True)` | API | 01 |
| C2 | Índice General Bursátil BVL | BCRPData: `https://estadisticas.bcrp.gob.pe/estadisticas/series/api/PD38026MD/json/2009-12-01/2025-12-31` | API | 01 |

**Sustitución de fuente de X1 (numeral 2.4.3).** El portal www.bcrp.gob.pe devuelve una página anti-bots (Incapsula) en lugar del PDF. No se intentó evadir esa protección. Con autorización del docente, otorgada de forma verbal (ver `incidencias_fuente.md`), las circulares se descargan de sus copias en Internet Archive. El CSV `datos_crudos_bcrp_circulares_2024200505K.csv` conserva para cada circular la URL oficial del BCRP, la URL de la copia, la fecha de la copia y el SHA-256 del PDF. El detalle está en `incidencias_fuente.md`.

## Orden de ejecución

Desde esta carpeta (N.º 3), con Python 3.11.9. Después de clonar el repositorio:

```
cd "N.º 3 Base de datos y codigo - Isai Jhunior Laymito Tacza"
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python codigo/01_extraccion_api.py
python codigo/02_scraping_web.py
python codigo/03_limpieza_datos.py
python codigo/04_analisis.py
```

El orden es obligatorio: 01 → 02 → 03 → 04. Cada script lee lo que deja el anterior.

- Ninguna fuente exige clave de API. El archivo `.env` es opcional: si se copia `.env.example` como `.env` y se completa `USER_AGENT_CONTACTO`, ese contacto se agrega al User-Agent.
- `02_scraping_web.py` tiene `REUSAR_DESCARGAS = True`: si un archivo original ya está en `datos_crudos/`, no se vuelve a pedir. En una carpeta limpia descarga los 325 archivos de la SBS y las 16 circulares (unos 11 minutos, con 1,5 s de pausa entre solicitudes).
- Versiones exactas de las librerías: `requirements.txt`.

## Cómo reproducir los resultados

Hay dos formas de ejecutar el proyecto, según lo que se quiera comprobar:

1. **Reproducción exacta, con los crudos del repositorio.** Con Python 3.11.9 y las versiones de `requirements.txt`, ejecutar solo `03_limpieza_datos.py` y `04_analisis.py`. Así se usan los datos crudos tal como se descargaron en las fechas de la tabla siguiente. La base procesada debe tener el SHA-256 indicado en «Base procesada», y las tablas y cifras de `salidas/` deben coincidir con las del repositorio. Las figuras pueden variar unos píxeles de tamaño si cambian las fuentes tipográficas instaladas, sin que cambien los datos dibujados.
2. **Nueva extracción, de 01 a 04.** Descarga los datos tal como están en la web el día de la ejecución. Las fuentes pueden revisar datos ya publicados; por ejemplo, Yahoo Finance recalcula los precios ajustados históricos, por lo que la base y su SHA-256 cambian. En una prueba con datos descargados el 2026-11-26, solo dos cifras reportadas variaron, en el cuarto decimal: el coeficiente de C1 en la regresión del Fondo 2 (de 0.3159 a 0.3160) y el p-valor de ΔX2(t−1) (de .581 a .580). Ninguna conclusión cambió.

La nueva extracción reescribe los archivos de `datos_crudos/` y agrega líneas a `log_ejecucion.txt`. Para no alterar los crudos publicados, conviene hacerla en una copia de la carpeta. Si se hizo en la carpeta original, `git restore datos_crudos/ log_ejecucion.txt` devuelve esos archivos a la versión del repositorio.

## Fechas de extracción

| Datos | Fecha | Evidencia |
|---|---|---|
| X3, C1, C2 (script 01) | 2026-11-05 | `log_ejecucion.txt` |
| Y, X2: 325 archivos de la SBS (script 02) | 2026-11-05 | `log_ejecucion.txt` (325 líneas con HTTP 200); las corridas posteriores reutilizaron esos archivos |
| X1: 16 circulares (script 02) | 2026-11-19 | `log_ejecucion.txt` (URL de la copia, fecha de archivo y SHA-256 de cada PDF) |

## Base procesada

- Archivo: `datos_procesados/datos_procesados_2024200505K.csv` (2 303 filas × 12 columnas)
- **SHA-256:** `f896a5e13d6d5eb00c7b8db72c39ec962f88a5262192250ad28600b4d68e9a23`

  El SHA-256 verifica la integridad del archivo publicado. El 03 guarda las variables numéricas redondeadas a 10 decimales y con saltos de línea LF. Así, el hash es el mismo en Windows, Linux y GitHub: las diferencias de cálculo entre sistemas (del orden de 1e-15) desaparecen con el redondeo, que no cambia ningún resultado del 04. Se comprobó ejecutando el 03 con los crudos del repositorio en Windows y en Linux, con las versiones de `requirements.txt`.
- Columnas: `periodo, afp, fondo, Y_rentab, X1_limite, X2_pct_ext, X2_pct_ext_lag1, X2_pct_ext_lag2, X2_pct_ext_lag3, X3_var_tc, C1_rent_acwi, C2_rent_igbvl`
- **`X2_pct_ext_lag2` y `X2_pct_ext_lag3`** son el % en el exterior de los meses t−2 y t−3. Se usan solo en la robustez, no en el modelo principal. El 03 los construye con todos los meses disponibles **antes** de aplicar las exclusiones, incluidos dic-2009 y los meses que luego se excluyen, y los une por mes calendario. Así no se pierden datos: hay 2 288 valores de lag2 y 2 273 de lag3. Cuando el mes t−k no existe, la celda queda vacía.
- Orden de las filas: AFP (Integra, Prima, Profuturo, Horizonte, Habitat), luego fondo y luego mes. Primero van las AFP que operan todo el periodo; el orden no cambia ningún valor.
- Copia en Excel: `datos_procesados/datos_procesados_2024200505K.xlsx`. La genera `guardar_excel` en la misma corrida que el CSV, así que los dos siempre se actualizan juntos. Tiene una sola hoja con los mismos datos, redondeados a 10 decimales como el CSV. La base oficial y la que lleva SHA-256 es el CSV.
- Diccionario de variables en tres formatos: `diccionario_variables.csv`, `.xlsx` y `.md`. Columnas: variable, rol, definición, fórmula, unidad de medida, frecuencia, fuente exacta, vía y URL o endpoint de origen (`url_endpoint`), como pide el numeral 2.4.1.
- Observaciones por AFP: Habitat 446, Horizonte 129, Integra 576, Prima 576, Profuturo 576. Se usan los fondos 1, 2 y 3; el Fondo 0 se excluye.

**Regla de frecuencia.** Todas las series se llevan a frecuencia mensual con el **último dato disponible de cada mes** (cierre):

- valor cuota: último valor mayor que 0 de cada AFP y fondo;
- ACWI: cierre del último día hábil;
- IGBVL: último dato válido, saltando los «n.d.» de los feriados;
- X1: límite vigente al cierre del mes, según la fecha de vigencia.

Las variaciones mensuales son `100·ln(valor_t / valor_t-1)` entre meses consecutivos. X2 se recalcula como `100·exterior / total` con los montos, y entra al modelo rezagado un mes calendario.

### Registro de exclusiones (10 filas, `datos_procesados/registro_exclusiones.csv`)

La columna `paso` indica en qué etapa de la limpieza sale cada fila:

- **Paso 10a (cálculo de Y), 3 filas.** Es el primer mes de Habitat: no hay valor cuota del mes anterior, así que la rentabilidad no se puede calcular.
- **Paso 10b (reglas de exclusión), 7 filas.** Son los fondos sin cartera y el mes incompleto de Horizonte.

| Periodo | AFP | Fondo | Paso | Motivo |
|---|---|---|---|---|
| 2013-06 | Habitat | 1, 2, 3 | 10a | Primer mes de operación: sin valor cuota del mes anterior (rentabilidad no calculable) |
| 2013-07 | Habitat | 1 | 10b | Fondo sin cartera en el mes anterior (total = 0): X2 rezagado no definido |
| 2013-07 | Habitat | 3 | 10b | Fondo sin cartera en el mes (total = 0): rentabilidad no definida |
| 2013-08 | Habitat | 3 | 10b | Fondo sin cartera en el mes (total = 0): rentabilidad no definida |
| 2013-09 | Habitat | 3 | 10b | Fondo sin cartera en el mes anterior (total = 0): X2 rezagado no definido |
| 2013-08 | Horizonte | 1, 2, 3 | 10b | Mes incompleto: último valor cuota válido antes del cierre del sistema |

## Análisis (`04_analisis.py` → `salidas/`)

El script lee la base, el diccionario y el registro de exclusiones de `datos_procesados/`. Solo para X1 (cronología de la tabla A1 y sensibilidad de fechas) lee también el crudo de X1 en `datos_crudos/` (`datos_crudos_web_X1_limite_operativo_2024200505K.csv`) y, para el enlace oficial de cada circular en la cronología, el crudo de circulares (`datos_crudos_bcrp_circulares_2024200505K.csv`). No modifica ninguno. Genera 42 archivos en `salidas/`: 17 tablas en `.csv` y `.tex` (con booktabs), 7 figuras y `resumen_resultados.txt`. Las figuras no llevan títulos generales ni notas: el número, el título y la nota van en el artículo (APA 7). Las salidas usan formato APA: `p < .001`, sin cero inicial en p, r y R², y asteriscos calculados con los p-valores sin redondear (* p < .10, ** p < .05, *** p < .01). Tarda alrededor de un minuto, sobre todo por las simulaciones del CIPS. Con la misma base y las mismas versiones de `requirements.txt`, dos ejecuciones dan archivos idénticos (mismo SHA-256).

| Archivo | Contenido |
|---|---|
| `tabla1_descriptivos` | N, media, DE, mín., P25, mediana, P75 y máx. de las 6 variables del modelo |
| `tabla1b_descriptivos_por_fondo` | Rentabilidad y % en el exterior por tipo de fondo |
| `tabla2_correlaciones` | Matriz de correlaciones de Pearson, solo descriptiva (sin asteriscos ni p-valores) |
| `tabla2b_correlaciones_por_fondo` | Correlación de Y con cada explicativa, por tipo de fondo (solo descriptiva) |
| `tabla3_diagnosticos` | VIF, CD de Pesaran, Wooldridge, CIPS de Pesaran (2007) con rezagos por AIC, ADF, F convencional (solo referencia) y Wald robusto de efectos fijos |
| `tabla3a_diagnosticos_resumen` | Selección de diagnósticos para el cuerpo del artículo (sale de los resultados ya calculados) |
| `tabla3b_cips_sensibilidad_rezagos` | CIPS de Y y de X2(t−1) con 0, 1, 2, 3 y 4 rezagos y por AIC; valores críticos al 5 % sin factor y con factor común |
| `tabla4_modelo_principal` | (1) MCO agrupado con EE de Driscoll-Kraay, (2) EF con EE clásicos, (3) **EF con EE de Driscoll-Kraay (modelo principal)** |
| `tabla5_robustez` | 17 especificaciones, con columna de ancho de banda DK (4, 6 u 8): sin 2020-2021, por fondo, sin Horizonte, 3 AFP con panel balanceado, 4 AFP vigentes desde oct-2013 (balanceado), sin abr-2022 ni dic-2022, X1 con vigencia aproximada al mes siguiente, subperiodos, rezagos de X2, ΔX2 y anchos de banda 6 y 8 |
| `tabla5a_robustez_seleccion` | Selección de 10 especificaciones para el cuerpo del artículo |
| `tabla6_robustez_x1_por_tramos` | X1 por tramos de régimen regulatorio (base: 24-30 %) |
| `tablaA1_cronologia_limite` | 32 registros de vigencia de las 16 circulares, con el mes en que rige cada uno, el estado de la fecha de vigencia, el inicio del SHA-256 del PDF y el enlace oficial del BCRP (columna `Enlace oficial (BCRP)` en el `.csv`; en el `.tex`, hipervínculo `\href` sobre el número de circular); comprueba que reproduce el X1 de la base |
| `tablaA2_operacionalizacion` | Operacionalización de las variables, generada desde el diccionario |
| `tablaA3_cobertura_panel` | Cobertura por AFP-fondo: primer y último mes, observaciones y filas no incluidas; total 2 303 y subtotal del panel balanceado 1 728 |
| `tabla_metodos_variables` | Variables del modelo para Métodos (variable, rol y definición), generada desde el diccionario |
| `anexo_datos_codigo` | Datos, código y verificación: repositorio, endpoints, ventana, fechas de extracción y SHA-256 de la base (calculado en cada corrida) |
| `anexo_correspondencia_archivos` | Relación entre cada tabla y figura del artículo y su archivo en `salidas/` |
| `figura1_limite_vs_exterior.png` | Un solo gráfico: límite operativo (escalón) y % en el exterior por tipo de fondo, promedio entre AFP |
| `figura2_rentabilidad_acumulada.png` | Índice sintético de rentabilidad acumulada por tipo de fondo, base dic-2009 = 100 |
| `figura3_distribucion_rentabilidad.png` | Distribución de la rentabilidad mensual por fondo (cajas) |
| `figura4_mapa_correlaciones.png` | Mapa de calor de correlaciones |
| `figura5_dispersion_Y_vs_explicativas.png` | Y frente a cada explicativa, con recta MCO simple (descriptiva, sin IC) |
| `figura6_correlacion_por_fondo.png` | Correlación de Y con cada explicativa, por fondo |
| `figura7_coeficientes_robustez.png` | Coeficientes e IC 95 % de X1, X2 y X3 en todas las especificaciones |
| `resumen_resultados.txt` | Coeficientes del modelo principal y p-valores de los diagnósticos |

**Uso de los `.tex` en LaTeX:** las tablas requieren `\usepackage{booktabs}`. La tabla de cronología (`tablaA1_cronologia_limite.tex`) usa `\href`, por lo que el documento también debe cargar `\usepackage{hyperref}`.

**Modelo principal (EF + Driscoll-Kraay, ancho de banda 4):** N = 2 303; 15 unidades AFP-fondo; R² within = 0,656.

| Variable | Coeficiente | p-valor |
|---|---|---|
| X1 | −0,0183 | 0,125 |
| X2 (t−1) | 0,0015 | 0,818 |
| X3 | 0,3142 | < 0,001 |
| C1 | 0,3028 | < 0,001 |
| C2 | 0,1984 | < 0,001 |

Los resultados se interpretan como asociaciones, no como efectos causales.

### Decisiones metodológicas

- **Correlaciones solo descriptivas.** X1, X3, C1 y C2 tienen el mismo valor para todos los fondos en un mes dado, así que las 2 303 filas no son observaciones independientes. Por eso las tablas 2 y 2b y las figuras 4, 5 y 6 muestran solo el coeficiente r, sin asteriscos ni p-valores.
- **Raíz unitaria con CIPS de Pesaran (2007).** La prueba CD detecta dependencia entre fondos (|ρ| medio = 0,57), y Fisher-ADF supone independencia. Se usa CIPS, que admite esa dependencia mediante la media transversal.
  - **Muestra:** el subpanel balanceado de las 3 AFP completas (9 unidades × 192 meses).
  - **Rezagos:** cada unidad elige su número de rezagos, de 0 a 4, por AIC. Las opciones se comparan sobre la misma muestra y luego se reestima con el rezago elegido.
  - **Valores críticos y p-valor:** se obtienen por Monte Carlo (2 000 réplicas, semilla 505). La simulación repite el mismo procedimiento de selección de rezagos.
  - **Resultados:** Y = −10,37 (p < 0,001), así que Y es estacionaria. X2(t−1) = −2,39 (p = 0,043).
  - **Tabla 3b:** repite la prueba con 0, 1, 2, 3 y 4 rezagos fijos. También simula los valores críticos con un factor común entre fondos. Con rezagos por AIC, el valor crítico al 5 % es −2,36 con choques independientes y −2,41 con factor común; el CIPS de X2(t−1) (−2,39) rechaza la raíz unitaria con el primero, pero no con el segundo.
  - **Para X2 el resultado es no concluyente.** CIPS rechaza la raíz unitaria al 5 % con 0 y 1 rezagos, pero no con 2, 3 y 4. Por eso se reporta la robustez con ΔX2(t−1) en la tabla 5 (b = 0,0118; p = 0,58), donde la conclusión sobre X2 no cambia.
- **Efectos fijos por diseño.** En ambas pruebas, H0 es que los efectos fijos de todas las unidades son iguales (α_1 = … = α_N).
  - **F convencional (0,42; p = 0,97):** supone errores independientes, así que no se usa para elegir el modelo.
  - **Wald robusto con Driscoll-Kraay:** rechaza H0 (χ²(14) = 82,69; p < 0,001).
  - Los efectos fijos se mantienen porque controlan los rasgos constantes de cada AFP-fondo.
- **Figura 5 descriptiva.** La recta es un ajuste MCO simple solo para describir la nube de puntos; no lleva intervalo de confianza.
- **Driscoll-Kraay que respeta el calendario.** En la robustez sin 2020-2021, el estimador propio deja los meses ausentes con aporte cero, así que dic-2019 y ene-2022 no se tratan como consecutivos. El script comprueba en cada ejecución que, en la muestra completa, este estimador reproduce los errores estándar y p-valores de `linearmodels`; la diferencia es del orden de 1e-16.
- **Rezagos de X2 en la robustez.** Las especificaciones con rezagos de 2 y 3 meses y con ΔX2(t−1) usan `X2_pct_ext_lag2` y `X2_pct_ext_lag3` de la base procesada (N = 2 288, 2 273 y 2 288).
- **Robustez sin Horizonte.** Excluye a Horizonte, que sale del mercado en 2013. El N lo calcula y comprueba el código (2 174 observaciones, 12 unidades).
- **Robustez sin abr-2022 ni dic-2022.** Su X2(t−1) proviene de mar-2022 y nov-2022, los dos meses con discrepancia mayor a 0,5 pp frente a PN01198MM (ver `docs/verificacion/`). Solo se excluyen filas (N = 2 279): la base y sus rezagos no se recalculan, y el Driscoll-Kraay respeta los huecos del calendario.
- **Sensibilidad a las fechas de vigencia aproximadas.** Solo las vigencias aproximadas (circulares de porcentaje único, 025-2009 a 015-2013) pasan al primer día del mes siguiente; las vigencias explícitas no cambian. X1 se reconstruye desde el crudo sin modificar los archivos. Resultado en la tabla 5.
- **Robustez con las 4 AFP vigentes**, panel balanceado de octubre de 2013 a diciembre de 2025. Se filtra la base completa, cuyos rezagos ya vienen calculados, y el código verifica 12 unidades con 147 meses cada una. El modelo principal sigue siendo el panel de cinco AFP históricas, 2 303 observaciones. Resultado en la tabla 5.

## Verificación de fuentes (`docs/verificacion/`)

`python docs/verificacion/verificar_fuentes.py` es un script auxiliar: solo lee `datos_crudos/` y no forma parte de la secuencia 01-04.

- **`verificacion_hash_circulares_wayback.csv`, integridad de X1.** Para cada circular, compara la huella SHA-1 del PDF guardado con la huella que el índice CDX de Internet Archive registra para **todas** las capturas de la URL oficial del BCRP. También recalcula el SHA-256 registrado por el 02. Resultado: **16/16 OK**. En todas las circulares, todas las capturas del PDF (de 1 a 8 por circular, entre 2009 y 2026) son idénticas byte a byte al archivo usado.
- **`verificacion_hash_portal_oficial_BCRP_20261109.csv`, X1 contra el portal oficial (hecha desde el navegador).** El 2026-11-09 el autor descargó las 16 circulares desde www.bcrp.gob.pe **con un navegador web**, porque el portal bloquea las solicitudes de Python (ver `incidencias_fuente.md`). Luego comparó su SHA-256 con el de las copias de Internet Archive: las 16 son idénticas (columna `identico` = SI). Esta verificación es manual y no la reproduce ningún script. Sí se comprobó con código que los tamaños y los SHA-256 de ese archivo coinciden con los de los 16 PDF de `datos_crudos/bcrp_circulares/`. Así, el PDF que lee `02_scraping_web.py` es el mismo que publica el BCRP. El archivo se guarda tal como lo generó el autor (separador `;`).
- **`verificacion_X2_sistema_vs_BCRP_PN01198MM.csv`, contraste de X2 con otra fuente.** Compara el % de la cartera del SPP invertido en el exterior, calculado con los montos crudos de la SBS (suma de las AFP, fondos 0 a 3), con la serie del BCRP PN01198MM. La respuesta original de la API se guarda en `bcrp_api_PN01198MM_2009-12_2025-12.json`. Resultado: **164 de 193 meses coinciden** (|dif| ≤ 0,01 pp; en esos meses la diferencia máxima es 0,004 pp) y 29 difieren:
  - 13 meses de 2010-2011: 12 con una diferencia exacta de ±0,100 pp y 2011-02 con −0,155 pp;
  - 16 meses sueltos entre 2014 y 2025: 15 con diferencias de 0,01 a 0,63 pp y 2022-03 con −2,32 pp.

  No se corrige ningún dato: el panel usa los montos de la SBS. No se verificó la causa de las diferencias. Puede deberse a revisiones posteriores de los boletines de la SBS o a la versión que tomó el BCRP.
- **Autorización del docente** para usar Internet Archive (numeral 2.4.3): ver `incidencias_fuente.md`.

## Notas sobre los datos crudos

Los archivos de `datos_crudos/` no se editan. Las particularidades de la fuente se resuelven en `03_limpieza_datos.py`:

- **X2, feb-2017.** Las filas TOTAL del exterior (fondos 1 a 3) traen el % como fracción (0,1858 en vez de 18,58). Viene así de la SBS. No afecta al panel porque el % se recalcula con los montos y las filas TOTAL no se usan.
- **X1, vigencia aproximada.** Ocho circulares (025-2009 a 015-2013) entran en vigencia «a partir del día de su publicación en el diario oficial El Peruano», fecha que no figura en el PDF. Se aproxima con la fecha de la circular. Todas se firmaron con al menos 5 días de margen antes de fin de mes, de modo que el mes asignado no cambia salvo que la publicación hubiera demorado más de esos días (el caso más justo es la 004-2010, del 26 de enero).
- **X2 en Excel.** `datos_crudos_web_X2_cartera_exterior_2024200505K.xlsx` tiene dos hojas: `X2_solo_exterior` (3 489 filas) y `X2_cartera_completa` (207 084 filas, igual que el CSV).
- **Consolidado.** `datos_crudos/datos_crudos_2024200505K.csv` reúne las 6 variables una al lado de otra **sin alinear fechas**: es solo una recopilación de los crudos. La unión por mes, AFP y fondo se hace en `03_limpieza_datos.py`.
- **ACWI.** `auto_adjust=True` usa precios ajustados por dividendos. Una reejecución posterior puede dar cifras ligeramente distintas si el ETF paga nuevos dividendos (numeral 2.4.5); el log acredita la fecha de la extracción original.

## Estructura

El repositorio sigue la estructura de entrega del numeral 2.5: la carpeta general contiene «N.º 1 Productos», «N.º 2 Desarrollo» y esta carpeta, «N.º 3 Base de datos y codigo», con lo siguiente:

```
codigo/            01_extraccion_api.py · 02_scraping_web.py · 03_limpieza_datos.py · 04_analisis.py
datos_crudos/      archivos tal como salen de cada fuente (bcrp_api/, yahoo/, sbs/, bcrp_circulares/) y sus CSV
datos_procesados/  datos_procesados_2024200505K.csv (+ .xlsx) · diccionario_variables.csv/.xlsx/.md · registro_exclusiones.csv
salidas/           17 tablas (.csv y .tex) · 7 figuras (.png, 300 dpi) · resumen_resultados.txt
docs/verificacion/ verificar_fuentes.py · verificacion_hash_circulares_wayback.csv · verificacion_hash_portal_oficial_BCRP_20261109.csv · verificacion_X2_sistema_vs_BCRP_PN01198MM.csv · JSON de PN01198MM
log_ejecucion.txt · incidencias_fuente.md · requirements.txt · .env.example
```
