<div align="center">

<img src="./recursos_informe/logo_unap.png" alt="Escudo UNA PUNO" width="115"/>

# UNIVERSIDAD NACIONAL DEL ALTIPLANO – PUNO
### Facultad de Ingeniería Mecánica Eléctrica, Electrónica y Sistemas (FIMEES)
### Escuela Profesional de Ingeniería de Sistemas

---

## Análisis Geoespacial de la Presión Ambiental Minera, Conectividad Vial (MTC) y Vulnerabilidad de Bofedales Altoandinos y Recursos Hídricos en la Región Puno

[![QGIS](https://img.shields.io/badge/QGIS-4.4.0--Auckland-589632?style=for-the-badge&logo=qgis&logoColor=white)](https://qgis.org/)
[![Python](https://img.shields.io/badge/Python-3.12%20%7C%20PyQGIS-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![CRS](https://img.shields.io/badge/CRS-EPSG%3A32719%20(UTM%2019S)-C81E45?style=for-the-badge)](#arquitectura-geoespacial)
[![GeoPackage](https://img.shields.io/badge/OGC-GeoPackage%20(25%20Tablas)-0284C7?style=for-the-badge)](#estructura-del-repositorio)

**Asignatura:** Ciencia de Datos (Semestre 2026–II)  
**Docente:** Ing. TAPIA CATACORA PABLO CESAR  
**Autor:** Choquepata Puma, Renso Erik  
**Fecha:** 29 de diciembre de 2026  

</div>

---

## 1. Resumen Ejecutivo y Enfoque Único del Proyecto

En el departamento de **Puno**, la seguridad hídrica del **Lago Titicaca** y la sostenibilidad de la principal zona alpaquera del Perú dependen directamente de **7,180 bofedales altoandinos** (`24,173.0 ha`), **245 glaciares tropicales** (`3,078.1 Hm³` de agua en Carabaya, Apolobamba y La Raya) y **822 lagunas altoandinas**. Sin embargo, sobre estas cabeceras de cuenca coexisten **651 Pasivos Ambientales Mineros (PAM)** abandonados o inactivos (bocaminas con drenaje ácido, relaves y desmontes) e interactúan **13,268.8 km de carreteras oficiales del MTC**.

Este proyecto de **Ciencia de Datos Geoespacial** integra y cruza datasets oficiales de **6 instituciones del Estado peruano** (**INEI, ANA, MTC, INAIGEM, MINEM/OSINERGMIN y SERNANP**), recortados estrictamente al departamento de Puno (`13 provincias` y `108 distritos`) en proyección métrica **WGS 84 / UTM Zona 19S (`EPSG:32719`)** para garantizar máximo rendimiento computacional y precisión métrica en **QGIS 4.4.0**.

![Mapa Maestro de Vulnerabilidad en Puno](./mapas_qgis_exportados/Mapa_01_Maestro_Vulnerabilidad_Mineria_Bofedales.png)

---

## 2. Principales Hallazgos Cuantitativos en Puno

| Indicador Geoespacial Procesado | Valor Exacto en Puno | Fuente Oficial Integrada |
| :--- | :---: | :--- |
| **Pasivos Ambientales Mineros (PAM) dentro de Puno** | **651 pasivos** *(34.7 % bocaminas, 31.5 % desmontes, 4.0 % relaves)* | MINEM / OSINERGMIN |
| **Concentración de Pareto (80/20)** | **Solo 9 de 108 distritos** concentran **> 80 %** de los pasivos | Cruce INEI × MINEM |
| **Bofedales Altoandinos inventariados** | **7,180 polígonos** (`24,173.0 ha`; 99.4 % en vertiente Titicaca) | INAIGEM (2023) |
| **Bofedales bajo amenaza minera directa** | **331.7 ha** a `< 3.0 km` (**572 bofedales** a `< 5.0 km`) | Modelo Nearest-Neighbor |
| **Distritos más críticos en bofedales expuestos** | **Huacullani** (`132.6 ha`), **Pichacani** (`80.0 ha`), **Kelluyo** (`44.8 ha`), **Ácora** (`33.0 ha`) | Agregación Espacial |
| **Reservas Glaciares Altoandinas (2025)** | **245 glaciares** (`102.73 km²` \| **`3,078.1 Hm³`** de agua dulce) | INAIGEM / ANA (2025) |
| **Red Vial Oficial del MTC en Puno** | **`13,268.8 km`** *(Nacional: 2,023.2 \| Dep.: 1,961.3 \| Vecinal: 9,284.3 km)* | MTC / OEFA |
| **Viabilidad logística de remediación minera** | **`82.3 %` (536 PAM)** están a **`< 2.0 km`** de una carretera existente | Cruce MTC × MINEM |
| **Fragmentación vial de ecosistemas** | **96 tramos de carretera** atraviesan bofedales a `< 150 m` | Cruce MTC × INAIGEM |

---

## 3. Guía Rápida: Cómo Abrir y Explorar el Proyecto en QGIS (Sin Perderse)

Todo el proyecto está configurado con **100 % rutas relativas**, por lo que funciona inmediatamente al clonar o descargar este repositorio en cualquier computadora con **QGIS 3.34+ / QGIS 4.4.0**.

### Paso 1: Abrir el archivo maestro de QGIS
1. Clona o descarga este repositorio en tu equipo:
   ```bash
   git clone https://github.com/Renso-Choquepata/An-lisis-Geoespacial-de-la-Presi-n-Ambiental-Minera-Qgis.git
   ```
2. Haz **doble clic** directamente sobre el archivo de la raíz:
   - **`PROYECTO_FINAL_PUNO_QGIS.qgz`**
3. Se abrirá automáticamente la **Vista Principal Limpia** de Puno con las **36 capas vectoriales** organizadas en **7 grupos temáticos** en el panel izquierdo `Capas`.

### Paso 2: Explorar las 36 Capas, Leyendas y los 11 Temas de Mapa (1 Clic)
* **Ver la simbología/leyenda en el panel Capas:** Si no ves el panel izquierdo, actívalo en `Ver` → `Paneles` → `Capas` (`Ctrl + 1`). Haz clic en la flecha `▶` junto a cualquier capa para desplegar sus colores, formas geométricas y rangos.
* **Cambiar entre los 11 mapas preconfigurados con 1 clic:** En la barra superior del panel `Capas`, haz clic en el **icono del Ojito celeste (`Gestionar temas de mapa`)** y selecciona cualquiera de los **11 Temas**:
  1. `01. Vista Principal Limpia: Vulnerabilidad, Bofedales, Agua y Pasivos`
  2. `02. Mapa Oficial de Carreteras MTC (Nacional, Departamental y Vecinal)`
  3. `03. Logística y Accesibilidad Vial para Remediación de Pasivos Mineros`
  4. `04. Impacto Vial: Carreteras que Fragmentan Bofedales y ANP`
  5. `05. Ciencia de Datos: Heatmap Kernel + Malla Hexagonal 15 km`
  6. `06. Diagramas de Pastel: Tipología Minera Provincial (Sunset)`
  7. `07. Diagramas de Barras: Bofedales vs. Concesiones por Provincia`
  8. `08. Diagramas de Barras Viales: Infraestructura MTC por Provincia`
  9. `09. Clusters Numéricos de Minas + Burbujas + Catastro (Plasma)`
  10. `10. Hidrología, Cuencas ANA (Spectral), Glaciares 2025, Lagunas y Presas`
  11. `11. Análisis Completo Multicapa (Buffers 1.5-5 km + Vectores + Pastel)`

### Paso 3: Cómo Ingresar a las 14 Composiciones Cartográficas Terminadas
Para ver las láminas con **cuadro de Leyenda Cartográfica, Título, Norte, Escala en km y Gráficos Estadísticos incrustados**:
* En el menú superior de QGIS ve a: **`Proyecto` → `Composiciones ▶`** *(o `Proyecto` → `Administrador de composiciones...`; en algunas traducciones aparece como `Diseños`)*.
* Haz clic en cualquiera de las **14 composiciones (`01_...` a `14_...`)** para abrirla o exportarla a PDF/PNG.

![Guía Visual de Navegación en QGIS 4.4.0](./recursos_informe/guia_interfaz_qgis_navegacion.png)

---

## 4. Estructura Ordenada del Repositorio

```text
PROYECTO FINAL/
│
├── PROYECTO_FINAL_PUNO_QGIS.qgz                                     # Proyecto Maestro QGIS 4.4.0 (36 capas, 11 temas, 14 composiciones)
├── INFORME_PROYECTO_FINAL_CIENCIA_DATOS_RENSO_CHOQUEPATA_UNAP.docx  # Informe Académico Completo en Word (Times New Roman 1.5, 35 figuras)
├── README.md                                                        # Documentación técnica y guía de ejecución
├── .gitignore                                                       # Exclusión de datos crudos nacionales (>100 MB) y temporales
│
├── capas_geoespaciales/
│   ├── PUNO_MINERIA_BOFEDALES_AGUA.gpkg                             # Geodatabase OGC SQLite indexada (25 tablas vectoriales en EPSG:32719)
│   └── estilos_qml/                                                 # 36 archivos de estilo simbólico (.qml) respaldados
│
├── vistas_directas_lienzo_qgis/                                     # 8 Capturas renderizadas directamente del lienzo vectorial de QGIS
│   ├── Lienzo_QGIS_01_Vista_Principal_Limpia.png
│   └── ... (Lienzo_QGIS_02 a Lienzo_QGIS_08)
│
├── mapas_qgis_exportados/                                           # 14 Láminas Cartográficas exportadas desde Composiciones de QGIS
│   ├── Mapa_01_Maestro_Vulnerabilidad_Mineria_Bofedales.png
│   ├── Mapa_02_Red_Vial_Oficial_MTC_3_Jerarquias_Puno.png
│   └── ... (Mapa_03 a Mapa_14)
│
├── graficos_estadisticos/                                           # 12 Gráficos Estadísticos de Ciencia de Datos (300 DPI)
│   ├── Grafico_01_Top_Distritos_Bofedales_Riesgo.png
│   └── ... (Grafico_02 a Grafico_12)
│
├── resultados_estadisticos/                                         # Tablas CSV resultantes del modelo espacial
│   ├── resumen_108_distritos_puno.csv
│   ├── resumen_13_provincias_puno.csv
│   ├── resumen_23_cuencas_ana_puno.csv
│   └── resumen_red_vial_mtc_puno.csv
│
├── scripts/                                                         # Pipeline reproducible en Python / PyQGIS 4.4.0
│   ├── 01_preprocesamiento_espacial.py                              # Limpieza topológica, proyección UTM 19S, GeoPackage y 12 gráficos
│   ├── 02_construir_proyecto_qgis.py                                # Construcción automatizada del proyecto .qgz y 14 composiciones
│   ├── 03_generar_vistas_lienzo_y_recursos.py                       # Exportación de vistas directas del lienzo QGIS y recursos visuales
│   └── 04_generar_informe_word_unap.py                              # Generación automatizada del Informe Final en Word (.docx)
│
└── recursos_informe/                                                # Recursos institucionales UNA PUNO (escudo, cinta y guía QGIS)
```

---

## 5. Galería Destacada del Proyecto

### A. Infraestructura Vial MTC y Logística de Remediación Minera
| Red Vial Oficial MTC (3 Jerarquías) | Accesibilidad Vial para Remediación de Pasivos |
| :---: | :---: |
| ![Mapa 02 Red Vial MTC](./mapas_qgis_exportados/Mapa_02_Red_Vial_Oficial_MTC_3_Jerarquias_Puno.png) | ![Mapa 03 Accesibilidad](./mapas_qgis_exportados/Mapa_03_Accesibilidad_Vial_Remediacion_Pasivos.png) |

### B. Ciencia de Datos Espacial y Acercamientos Subregionales (Norte y Sur de Puno)
| Heatmap Kernel + Malla Hexagonal Bivariada (15 km) | Atlas Comparativo Multicolor (4 Dimensiones) |
| :---: | :---: |
| ![Mapa 05 Hexágonos](./mapas_qgis_exportados/Mapa_05_Heatmap_Kernel_y_Malla_Hexagonal_15km.png) | ![Mapa 14 Atlas](./mapas_qgis_exportados/Mapa_14_Atlas_Comparativo_4_Dimensiones_Puno.png) |

| Zoom Regional Norte (Carabaya, Putina, Melgar, Lampa) | Zoom Regional Sur (Puno, Pichacani, Chucuito, Titicaca) |
| :---: | :---: |
| ![Mapa 12 Zoom Norte](./mapas_qgis_exportados/Mapa_12_Zoom_Norte_Carabaya_Putina_Melgar_Lampa.png) | ![Mapa 13 Zoom Sur](./mapas_qgis_exportados/Mapa_13_Zoom_Sur_Puno_Chucuito_ElCollao_Titicaca.png) |

### C. Muestra de Gráficos Estadísticos Multivariados (300 DPI)
| Perfil Multidimensional Radar (Top 6 Provincias) | Diagrama de Pareto (80/20) Distrital |
| :---: | :---: |
| ![Gráfico 09 Radar](./graficos_estadisticos/Grafico_09_Radar_Multidimensional_Provincias_Criticas.png) | ![Gráfico 10 Pareto](./graficos_estadisticos/Grafico_10_Diagrama_Pareto_Concentracion_Pasivos.png) |

---

## 6. Reproducibilidad del Pipeline en Python (Opcional)

El proyecto `.qgz`, el `.gpkg`, el informe `.docx` y todas las imágenes **ya están generados y listos para usar**. Si deseas volver a ejecutar los scripts desde cero usando el intérprete Python integrado en **QGIS 4.4.0** en Windows PowerShell:

```powershell
# 1. Regenerar GeoPackage (25 capas en EPSG:32719), tablas CSV y 12 gráficos estadísticos (300 DPI)
& "C:\Program Files\QGIS 4.4.0\bin\python-qgis.bat" ".\scripts\01_preprocesamiento_espacial.py"

# 2. Reconstruir PROYECTO_FINAL_PUNO_QGIS.qgz y exportar las 14 composiciones cartográficas
& "C:\Program Files\QGIS 4.4.0\bin\python-qgis.bat" ".\scripts\02_construir_proyecto_qgis.py"

# 3. Exportar las 8 vistas directas del lienzo de QGIS
& "C:\Program Files\QGIS 4.4.0\bin\python-qgis.bat" ".\scripts\03_generar_vistas_lienzo_y_recursos.py"

# 4. Regenerar el Informe Académico completo en Microsoft Word (.docx)
& "C:\Program Files\QGIS 4.4.0\bin\python-qgis.bat" ".\scripts\04_generar_informe_word_unap.py"
```

---

<div align="center">
<b>Universidad Nacional del Altiplano – Puno (UNA PUNO)</b><br>
Escuela Profesional de Ingeniería de Sistemas · Ciencia de Datos 2026–II<br>
<i>Elaborado por: Renso Erik Choquepata Puma</i>
</div>
