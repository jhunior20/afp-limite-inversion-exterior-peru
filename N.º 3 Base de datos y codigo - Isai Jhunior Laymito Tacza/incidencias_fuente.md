# Registro de incidencias de fuente

Bloqueos técnicos o respuestas inesperadas detectadas por los scripts de extracción (numeral 2.4.3 de la consigna).

## 2026-11-05 20:49:55 — BCRP — circulares (www.bcrp.gob.pe)

- Script: 02_scraping_web
- URL: https://www.bcrp.gob.pe/docs/Transparencia/Normas-Legales/Circulares/2009/circular-025-2009-bcrp.pdf
- Código HTTP: 200
- Detalle: Content-Type: text/html; charset=UTF-8. El portal devolvió una página HTML de protección anti-bots en lugar del PDF. Texto visible: «Pardon Our Interruption Pardon Our Interruption As you were browsing something about your browser made us think you were a bot. There are a few reasons this might happen: You've disabled JavaScript in your web browser. You're a power user moving through this website with super-human speed. You've disabled cookies in your web browser. A third-party browser plugin, such as Ghostery or NoScript, is preventing JavaScript from running. To regain access, please make sure that cookies and JavaScript are enabled before reloading the page. Please stand by We're getting everything ready for you. The pag»
- Acción tomada: Se dejó de solicitar el resto de circulares a este dominio. No se intentó evadir la protección. Resuelto: el docente autorizó la sustitución de fuente (numeral 2.4.3); ver «Resolución de la incidencia de X1» al final de este archivo.

## 2026-11-05 20:56:12 — BCRP — circulares (www.bcrp.gob.pe)

- Script: 02_scraping_web
- URL: https://www.bcrp.gob.pe/docs/Transparencia/Normas-Legales/Circulares/2009/circular-025-2009-bcrp.pdf
- Código HTTP: 200
- Detalle: Content-Type: text/html; charset=UTF-8. El portal devolvió una página HTML de protección anti-bots en lugar del PDF. Texto visible: «Pardon Our Interruption Pardon Our Interruption As you were browsing something about your browser made us think you were a bot. There are a few reasons this might happen: You've disabled JavaScript in your web browser. You're a power user moving through this website with super-human speed. You've disabled cookies in your web browser. A third-party browser plugin, such as Ghostery or NoScript, is preventing JavaScript from running. To regain access, please make sure that cookies and JavaScript are enabled before reloading the page. Please stand by We're getting everything ready for you. The pag»
- Acción tomada: Se dejó de solicitar el resto de circulares a este dominio. No se intentó evadir la protección. Resuelto: el docente autorizó la sustitución de fuente (numeral 2.4.3); ver «Resolución de la incidencia de X1» al final de este archivo.

## 2026-11-09 22:18:37 — BCRP — circulares (www.bcrp.gob.pe)

- Script: 02_scraping_web
- URL: https://www.bcrp.gob.pe/docs/Transparencia/Normas-Legales/Circulares/2009/circular-025-2009-bcrp.pdf
- Código HTTP: 200
- Detalle: Content-Type: text/html; charset=UTF-8. El portal devolvió una página HTML de protección anti-bots en lugar del PDF. Texto visible: «Pardon Our Interruption Pardon Our Interruption As you were browsing something about your browser made us think you were a bot. There are a few reasons this might happen: You've disabled JavaScript in your web browser. You're a power user moving through this website with super-human speed. You've disabled cookies in your web browser. A third-party browser plugin, such as Ghostery or NoScript, is preventing JavaScript from running. To regain access, please make sure that cookies and JavaScript are enabled before reloading the page. Please stand by We're getting everything ready for you. The pag»
- Acción tomada: Se dejó de solicitar el resto de circulares a este dominio. No se intentó evadir la protección. Resuelto: el docente autorizó la sustitución de fuente (numeral 2.4.3); ver «Resolución de la incidencia de X1» al final de este archivo.

## Resolución de la incidencia de X1 — sustitución de fuente autorizada (numeral 2.4.3)

- **Incidencia:** www.bcrp.gob.pe (circulares del BCRP en PDF, variable X1) responde HTTP 200 con una
  página HTML de protección anti-bots (Incapsula, «Pardon Our Interruption») en lugar del PDF.
  Verificado el 2026-11-05, 2026-11-09 y 2026-11-11, con la URL en minúsculas y en mayúsculas, y también
  con la portada y las páginas de circulares. Su robots.txt NO prohíbe la ruta: el bloqueo es del anti-bots.
- **Qué NO se hizo:** no se intentó evadir la protección (sin Selenium, sin cabeceras de navegador, sin cookies).
- **Solicitud al docente:** el autor comunicó la incidencia al docente de forma verbal.
- **Autorización del docente:** otorgada de forma verbal, antes de la descarga de las circulares
  (2026-11-19, ver log_ejecucion.txt). Fuente autorizada: copias de los mismos PDF oficiales
  archivadas en Internet Archive (web.archive.org), descargadas por script (02_scraping_web.py, PARTE 2C).
- **Trazabilidad:** cada PDF se guarda intacto en datos_crudos/bcrp_circulares/; el log registra la URL de
  la copia, su fecha de archivo y su SHA-256; el CSV datos_crudos_bcrp_circulares_2024200505K.csv conserva
  la URL oficial del BCRP, la URL de la copia y su fecha. El SHA-256 de la circular 025-2009 es idéntico
  entre la copia de 2009 y la de 2026.
- **Efecto en la rúbrica:** con la autorización registrada, el Criterio 4 se califica sobre la vía autorizada,
  sin penalización.
