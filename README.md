# essalud-internado-desempate

Código del artículo «Igual examen, diferente nota: el desempate con calificaciones universitarias en la selección del internado médico en el Perú». Usa los resultados publicados por EsSalud de los procesos de Internado Médico 2026 y 2027. Todo el código está en Python.

## 1. Instalación (una sola vez)

```bat
cd C:\essalud
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
pip freeze > requirements_congelado.txt
```

`requirements_congelado.txt` guarda las versiones exactas usadas en la corrida del artículo.

## 2. Datos de entrada

Van en la carpeta `base\`:

| Archivo | Contenido |
|---|---|
| `base_internado_2026_2027.csv` | Base anónima de postulantes 2026 y 2027 (unión de las bases por año) |
| `base_2026.csv`, `base_2027.csv` | Bases por año |
| `codigos_universidades.csv` | Códigos U01–U40 y nombre de cada universidad |
| `universidades_atributos.csv` | Tipo de gestión, departamento y fecha de licenciamiento (lista de universidades licenciadas de SUNEDU, consultada el 19/11/2026) |

Las bases se construyeron a partir de los PDF publicados por EsSalud con `src\01_build_base.py` y Poppler (`pdftotext -layout`). Los DNI se usan solo en memoria para unir documentos y nunca se escriben. `00_check_env.py` compara las huellas SHA-256 de estos archivos con las de `config.yaml`.

## 3. Ejecutar

```bat
correr_todo.bat            :: análisis completo
correr_todo.bat --quick    :: prueba rápida en resultados_prueba\ (unos 3 minutos)
```

En una computadora personal, la corrida completa tarda alrededor de hora y media: unos 10 minutos `04_multinivel` y unos 75 minutos `09_validacion_nota_ajustada`, por sus 1000 réplicas bootstrap. Los demás scripts tardan segundos.

| Script | Qué hace | Salida en el artículo |
|---|---|---|
| 00_check_env | Versiones, archivos de entrada y huellas SHA-256 | — |
| 02_descriptivos | Flujo de registros, descriptivos y empates | Figura 1, Tablas 1 y 2 |
| 03_correlaciones | Correlación nota–puntaje total, dentro y entre universidades | Figura 2, Tabla 3, Tabla S4 |
| 04_multinivel | CCI (H1), efecto de calificación por universidad y estabilidad (H2), diferencias por gestión, diagnóstico | Figuras 3–5 (datos), Tablas 4–7, Tabla S3, Figura S1 |
| 05_desempate | Contrafactual del desempate y corte de la etapa complementaria 2026 | Figura 6 (datos), Tablas 8 y 9 |
| 06_robustez | Sensibilidad en cuatro escenarios | Tabla S2 |
| 07_figuras | Figuras 3 a 6 | Figuras 3–6 |
| 09_validacion_nota_ajustada | Validación de la nota ajustada con el examen como criterio común (2027 con los efectos de 2026) | Tabla 10 |
| 08_cifras_clave | Cifras citadas en el texto y huellas de las salidas | `cifras_clave.csv` |

`09_validacion_nota_ajustada` usa los efectos de universidad que guarda `04_multinivel`, por lo que debe correrse después de este. `08_cifras_clave` se corre al final, para que sus huellas incluyan todas las salidas.

Cada script deja su log en `resultados\logs\`, sus tablas en `resultados\tablas\`, sus figuras (PNG 600 ppp, PDF y TIFF) en `resultados\figuras\` y los datos intermedios en `resultados\datos\`.

**Idioma de las figuras:** se generan en inglés (`idioma: en` en `config.yaml`), como en el artículo publicado. Para obtenerlas en español, cambie a `idioma: es` y vuelva a correr `02`, `03`, `04` y `07`.

### Correspondencia entre archivos y tablas del artículo

| Archivo en `resultados\tablas\` | Tabla del artículo |
|---|---|
| `tabla1_descriptivos.csv` | Tabla 1 |
| `tabla_empates.csv` | Tabla 2 |
| `tabla2_correlaciones.csv` | Tabla 3 |
| `tabla3_h1_cci.csv` | Tabla 4 |
| `tabla4_h2_modelo.csv` | Tabla 5 |
| `tabla5_h2_estabilidad.csv` | Tabla 6 |
| `tabla6_gestion_modelos.csv`, `tabla6b_gestion_seleccion.csv` | Tabla 7 |
| `tabla7_desempate.csv`, `tabla7b_desempate_gestion.csv` | Tabla 8 |
| `tabla8_complementaria_2026.csv` | Tabla 9 |
| `tabla9_validacion_nota_ajustada.csv` | Tabla 10 |
| `tablaS2_sensibilidad.csv`, `tablaS3_efectos_universidad.csv`, `tablaS4_correlacion_umbrales.csv` | Tablas S2, S3 y S4 |

## 4. Decisiones de análisis

- **Muestra:** todos los postulantes publicados. Se excluyen los ausentes, los exámenes anulados y los desaprobados con puntaje cero (60 en 2026).
- **Puntaje:** se estandariza dentro de cada año y sede (`pz`), porque la dificultad del examen cambió entre años.
- **Modelos:** lineales mixtos con intercepto aleatorio por universidad, ajustados por año con dos optimizadores; se conserva el de mayor verosimilitud.
- **Intervalos de confianza:** bootstrap por universidad (1000 réplicas) para los CCI, las correlaciones y la validación de la nota ajustada; bootstrap por grupo de empate para el cambio medio de posición.
- **Contrafactual:** dentro de cada grupo de empate, el orden real (nota universitaria) se compara con el orden que daría la nota menos el efecto de calificación de su universidad. Si dos postulantes empatan también en la nota, reciben el rango promedio.
- **Validación de la nota ajustada:** los efectos de universidad estimados en 2026 se aplican a la nota de 2027, para que la validación no use los datos del ajuste. Se comparan la nota universitaria y la ajustada según su correlación con el puntaje (total, dentro y entre universidades), el CCI a igual puntaje y la coincidencia con el 20 % superior del examen dentro de cada sede. Como referencia se informa también el ajuste del mismo año, que es circular por construcción.
- **Notas enteras:** las universidades que remiten más de la mitad de sus notas sin decimales (dos en 2026 y una en 2027) se excluyen en un análisis de sensibilidad.
- **Orden real:** se usa la nota redondeada a tres decimales (`nota_orden`), igual que EsSalud.
- La Tabla S1 (lista STROBE) se elabora a mano; no la genera el código.

## 5. Reproducibilidad

- Semilla fija: `20261119` (en `config.yaml`).
- `resultados\logs\huellas_entrada.txt` y `huellas_salida.txt` guardan las huellas SHA-256 de las entradas y de las tablas, datos y figuras PNG. Si dos corridas dan las mismas huellas, los resultados son idénticos.

## 6. Datos personales

Las bases no contienen nombres, DNI, teléfonos ni correos. Las universidades se presentan con códigos. Los PDF originales de EsSalud no se suben a GitHub (ver `.gitignore`).
