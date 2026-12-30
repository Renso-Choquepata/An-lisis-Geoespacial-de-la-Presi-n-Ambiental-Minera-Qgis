# -*- coding: utf-8 -*-
"""
Script 03: Generación de Recursos Institucionales UNA PUNO (Logo, Cinta Geométrica, Guía Interfaz QGIS)
y Renderizado de 8 Vistas Directas del Lienzo de Trabajo de QGIS ("Solo en QGIS", sin marco de composición)
"""

import os
import shutil
from pathlib import Path

os.environ["MPLCONFIGDIR"] = r"C:\Users\choqu\.gemini\antigravity\brain\5c3b1bbc-e96d-4a51-97d0-6ed9342b889c\scratch\mpl_cache"

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import matplotlib.image as mpimg

from qgis.core import (
    Qgis,
    QgsApplication,
    QgsMapRendererParallelJob,
    QgsMapSettings,
    QgsProject,
    QgsRectangle,
)
from qgis.PyQt.QtCore import QSize
from qgis.PyQt.QtGui import QColor

BASE_DIR = Path(r"D:\UNAP\2026\2026-II\Ciencia de datos\PROYECTO FINAL")
REC_DIR = BASE_DIR / "recursos_informe"
LIENZO_DIR = BASE_DIR / "vistas_directas_lienzo_qgis"
REC_DIR.mkdir(parents=True, exist_ok=True)
LIENZO_DIR.mkdir(parents=True, exist_ok=True)

# 1. Copy uploaded UNAP crest logo
LOGO_SRC = Path(r"C:\Users\choqu\.gemini\antigravity\brain\5c3b1bbc-e96d-4a51-97d0-6ed9342b889c\.user_uploaded\media_1798595537245_2d286f6f.png")
LOGO_DST = REC_DIR / "logo_unap.png"
shutil.copy2(LOGO_SRC, LOGO_DST)
print(f"[OK] Logo UNA PUNO copiado: {LOGO_DST}", flush=True)

# 2. Generate the exact UNA PUNO Crimson + Dark-Slate angled geometric footer ribbon from the template PDF
fig, ax = plt.subplots(figsize=(8.27, 0.52), dpi=300)
ax.set_xlim(0, 100)
ax.set_ylim(0, 12)
ax.axis("off")

# Base dark navy bar at bottom
ax.add_patch(patches.Polygon([(0, 0), (100, 0), (100, 5.2), (0, 5.2)], closed=True, facecolor="#18222B", edgecolor="none"))
# Bottom-left crimson accent trapezoid
ax.add_patch(patches.Polygon([(0, 0), (36, 0), (39.5, 3.3), (0, 3.3)], closed=True, facecolor="#D81B43", edgecolor="none"))
# Right angled crimson diagonal slash rising above the dark bar
ax.add_patch(patches.Polygon([(68, 0), (74.5, 0), (83.5, 11.5), (77.0, 11.5)], closed=True, facecolor="#D81B43", edgecolor="none"))
# Right dark navy block behind the crimson slash
ax.add_patch(patches.Polygon([(74.5, 0), (100, 0), (100, 11.5), (83.5, 11.5)], closed=True, facecolor="#18222B", edgecolor="none"))

plt.subplots_adjust(left=0, right=1, top=1, bottom=0)
ribbon_path = REC_DIR / "cinta_inferior_unap.png"
fig.savefig(ribbon_path, dpi=300, transparent=True)
plt.close(fig)
print(f"[OK] Cinta geométrica inferior generada: {ribbon_path}", flush=True)

# 3. Generate Annotated Real QGIS 4.4.0 Interface Navigation Guide (using user's real QGIS screenshot!)
QGIS_SHOT = Path(r"C:\Users\choqu\.gemini\antigravity\brain\5c3b1bbc-e96d-4a51-97d0-6ed9342b889c\.user_uploaded\media_1798594818924_1042001a.jpg")
if QGIS_SHOT.exists():
    img = mpimg.imread(str(QGIS_SHOT))
    h, w = img.shape[:2]
    fig, ax = plt.subplots(figsize=(11.5, 6.5), dpi=240)
    ax.imshow(img)
    ax.axis("off")

    # Highlight Box 1: Proyecto -> Composiciones menu
    rect1 = patches.FancyBboxPatch((8, h * 0.43), w * 0.315, h * 0.115, boxstyle="round,pad=3", linewidth=2.5, edgecolor="#D81B43", facecolor="none")
    ax.add_patch(rect1)
    ax.annotate(
        "1. MENÚ PROYECTO → COMPOSICIONES\nAquí ingresas a las 14 Láminas Cartográficas\ncon Leyenda, Título, Norte, Escala y Gráficos",
        xy=(w * 0.32, h * 0.50),
        xytext=(w * 0.37, h * 0.38),
        arrowprops=dict(facecolor="#D81B43", edgecolor="white", shrink=0.04, width=3, headwidth=10),
        fontsize=9.2, fontweight="bold", color="white",
        bbox=dict(boxstyle="round,pad=0.5", facecolor="#D81B43", edgecolor="white", linewidth=1.5),
    )

    # Highlight Box 2: Panel Capas (left)
    rect2 = patches.FancyBboxPatch((6, h * 0.59), w * 0.31, h * 0.36, boxstyle="round,pad=3", linewidth=2.5, edgecolor="#0284C7", facecolor="none")
    ax.add_patch(rect2)
    ax.annotate(
        "2. PANEL DE CAPAS Y TEMAS (ICONO OJITO)\nActiva/desactiva las 36 capas en 7 grupos\no cambia entre los 11 Temas con 1 clic",
        xy=(w * 0.31, h * 0.78),
        xytext=(w * 0.37, h * 0.80),
        arrowprops=dict(facecolor="#0284C7", edgecolor="white", shrink=0.04, width=3, headwidth=10),
        fontsize=9.2, fontweight="bold", color="white",
        bbox=dict(boxstyle="round,pad=0.5", facecolor="#0284C7", edgecolor="white", linewidth=1.5),
    )

    # Highlight Badge 3: Lienzo Geoespacial EPSG:32719
    ax.text(
        w * 0.73, h * 0.10,
        "3. LIENZO DIRECTO DE QGIS (EPSG:32719 - UTM 19S)\nVisualización vectorial interactiva recortada a Puno",
        ha="center", va="center", fontsize=9.2, fontweight="bold", color="white",
        bbox=dict(boxstyle="round,pad=0.5", facecolor="#18222B", edgecolor="#FACC15", linewidth=1.5),
    )

    plt.subplots_adjust(left=0.01, right=0.99, top=0.99, bottom=0.01)
    guia_path = REC_DIR / "guia_interfaz_qgis_navegacion.png"
    fig.savefig(guia_path, dpi=240, bbox_inches="tight")
    plt.close(fig)
    print(f"[OK] Guía visual anotada de QGIS generada: {guia_path}", flush=True)

# 4. Render 8 Direct QGIS Map Canvas Views ("Solo en QGIS" - pure canvas renders from the .qgz project!)
os.chdir(BASE_DIR)
qgs = QgsApplication([], False)
qgs.initQgis()

proj = QgsProject.instance()
ok = proj.read(str(BASE_DIR / "PROYECTO_FINAL_PUNO_QGIS.qgz"))
print(f"[OK] Proyecto .qgz cargado para capturas directas de lienzo: {ok} (capas={len(proj.mapLayers())})", flush=True)

mtc = proj.mapThemeCollection()
dep_lyrs = proj.mapLayersByName("Contorno Oficial del Departamento de Puno (INEI)")
puno_ext = dep_lyrs[0].extent()
puno_ext.scale(1.06)

ext_norte = QgsRectangle(275000, 8255000, 480000, 8475000)
ext_sur = QgsRectangle(315000, 8115000, 505000, 8275000)

canvas_jobs = [
    ("Lienzo_QGIS_01_Vista_Principal_Limpia.png", "01. Vista Principal Limpia: Vulnerabilidad, Bofedales, Agua y Pasivos", puno_ext, QSize(1500, 1750)),
    ("Lienzo_QGIS_02_Red_Vial_Oficial_MTC.png", "02. Mapa Oficial de Carreteras MTC (Nacional, Departamental y Vecinal)", puno_ext, QSize(1500, 1750)),
    ("Lienzo_QGIS_03_Accesibilidad_Vial_Pasivos.png", "03. Logística y Accesibilidad Vial para Remediación de Pasivos Mineros", puno_ext, QSize(1500, 1750)),
    ("Lienzo_QGIS_04_Heatmap_y_Malla_Hexagonal.png", "05. Ciencia de Datos: Heatmap Kernel + Malla Hexagonal 15 km", puno_ext, QSize(1500, 1750)),
    ("Lienzo_QGIS_05_Diagramas_Pastel_en_Lienzo.png", "06. Diagramas de Pastel: Tipología Minera Provincial (Sunset)", puno_ext, QSize(1500, 1750)),
    ("Lienzo_QGIS_06_Clusters_y_Catastro_Minero.png", "09. Clusters Numéricos de Minas + Burbujas + Catastro (Plasma)", puno_ext, QSize(1500, 1750)),
    ("Lienzo_QGIS_07_Zoom_Lienzo_Buffers_Vectores_Norte.png", "11. Análisis Completo Multicapa (Buffers 1.5-5 km + Vectores + Pastel)", ext_norte, QSize(1750, 1450)),
    ("Lienzo_QGIS_08_Zoom_Lienzo_Bofedales_Titicaca_Sur.png", "11. Análisis Completo Multicapa (Buffers 1.5-5 km + Vectores + Pastel)", ext_sur, QSize(1750, 1450)),
]

for out_name, theme_name, rect, qsz in canvas_jobs:
    vis_layers = mtc.mapThemeVisibleLayers(theme_name)
    ms = QgsMapSettings()
    ms.setDestinationCrs(proj.crs())
    ms.setBackgroundColor(QColor("#F8FAFC"))
    ms.setOutputSize(qsz)
    ms.setOutputDpi(180)
    ms.setLayers(vis_layers)
    ms.setExtent(rect)

    job = QgsMapRendererParallelJob(ms)
    job.start()
    job.waitForFinished()
    img_out = job.renderedImage()
    out_file = LIENZO_DIR / out_name
    img_out.save(str(out_file), "PNG")
    print(f"  [LIENZO DIRECTO QGIS] {out_name}: {len(vis_layers)} capas ({out_file.stat().st_size / 1024:.0f} KB)", flush=True)

qgs.exitQgis()
print("=== VISTAS DIRECTAS DEL LIENZO Y RECURSOS COMPLETADOS ===", flush=True)
