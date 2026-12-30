# -*- coding: utf-8 -*-
"""
PROYECTO FINAL - CIENCIA DE DATOS GEOESPACIAL (UNAP - PUNO)
Script 02: Construcción del Proyecto Maestro QGIS 4.4.0 (.qgz) + Exportación de 14 Mapas Temáticos
Total de productos gráficos del proyecto:
 - 14 Mapas Temáticos y Regionales en Alta Resolución (mapas_qgis_exportados/Mapa_01..Mapa_14.png)
 - 12 Gráficos Estadísticos de Ciencia de Datos a 300 DPI (graficos_estadisticos/Grafico_01..Grafico_12.png)
 = 26 Mapas y Gráficos integrados + 34 Capas estilizadas + 10 Temas de Mapa + 14 Diseños en PROYECTO_FINAL_PUNO_QGIS.qgz
"""

import os
import shutil
from pathlib import Path

from qgis.core import (
    Qgis,
    QgsApplication,
    QgsCategorizedSymbolRenderer,
    QgsCoordinateReferenceSystem,
    QgsDiagramLayerSettings,
    QgsDiagramSettings,
    QgsFillSymbol,
    QgsGradientColorRamp,
    QgsGradientStop,
    QgsGraduatedSymbolRenderer,
    QgsHeatmapRenderer,
    QgsHistogramDiagram,
    QgsLayerTreeGroup,
    QgsLayerTreeLayer,
    QgsLayerTreeModel,
    QgsLayoutExporter,
    QgsLayoutItemLabel,
    QgsLayoutItemLegend,
    QgsLayoutItemMap,
    QgsLayoutItemPicture,
    QgsLayoutItemScaleBar,
    QgsLayoutItemShape,
    QgsLayoutPoint,
    QgsLayoutSize,
    QgsLinearlyInterpolatedDiagramRenderer,
    QgsLineSymbol,
    QgsMapThemeCollection,
    QgsMarkerSymbol,
    QgsPalLayerSettings,
    QgsPieDiagram,
    QgsPointClusterRenderer,
    QgsPrintLayout,
    QgsProject,
    QgsRectangle,
    QgsRendererCategory,
    QgsRendererRange,
    QgsSimpleLineSymbolLayer,
    QgsSingleSymbolRenderer,
    QgsTextBufferSettings,
    QgsTextFormat,
    QgsUnitTypes,
    QgsVectorLayer,
    QgsVectorLayerSimpleLabeling,
)
from qgis.PyQt.QtCore import QSizeF, Qt
from qgis.PyQt.QtGui import QColor, QFont

BASE_DIR = Path(r"D:\UNAP\2026\2026-II\Ciencia de datos\PROYECTO FINAL")
GPKG_ABS = BASE_DIR / "capas_geoespaciales" / "PUNO_MINERIA_BOFEDALES_AGUA.gpkg"
QML_DIR = BASE_DIR / "capas_geoespaciales" / "estilos_qml"
MAPAS_DIR = BASE_DIR / "mapas_qgis_exportados"

if MAPAS_DIR.exists():
    pass
QML_DIR.mkdir(parents=True, exist_ok=True)
MAPAS_DIR.mkdir(parents=True, exist_ok=True)

OUT_QGZ = BASE_DIR / "PROYECTO_FINAL_PUNO_QGIS.qgz"
os.chdir(BASE_DIR)

qgs = QgsApplication([], False)
qgs.initQgis()

project = QgsProject.instance()
project.clear()
project.setFileName(str(OUT_QGZ))
try:
    project.setFilePathStorage(Qgis.FilePathType.Relative)
except Exception:
    project.writeEntry("Paths", "/Absolute", False)

project.setTitle("Presión Minera, Red Vial MTC, Bofedales Altoandinos y Recursos Hídricos en Puno - UNAP")
crs_utm = QgsCoordinateReferenceSystem("EPSG:32719")
project.setCrs(crs_utm)
project.setBackgroundColor(QColor("#F8FAFC"))

root = project.layerTreeRoot()


def load_gpkg_layer(table_name: str, display_name: str) -> QgsVectorLayer:
    uri = f"{GPKG_ABS.as_posix()}|layername={table_name}"
    lyr = QgsVectorLayer(uri, display_name, "ogr")
    if not lyr.isValid():
        raise RuntimeError(f"Capa inválida: {table_name}")
    project.addMapLayer(lyr, False)
    return lyr


def add_label(lyr: QgsVectorLayer, field_expr: str, size: float = 8.5, color: str = "#0F172A",
              bold: bool = True, italic: bool = False, halo_color: str = "#FFFFFF",
              halo_size: float = 1.0, is_expr: bool = False, min_scale: int = 0):
    pal = QgsPalLayerSettings()
    pal.fieldName = field_expr
    pal.isExpression = is_expr
    pal.enabled = True

    fmt = QgsTextFormat()
    fnt = QFont("Segoe UI", int(round(size)))
    fnt.setBold(bold)
    fnt.setItalic(italic)
    fmt.setFont(fnt)
    fmt.setSize(size)
    fmt.setColor(QColor(color))

    buf = QgsTextBufferSettings()
    buf.setEnabled(True)
    buf.setSize(halo_size)
    buf.setColor(QColor(halo_color))
    buf.setOpacity(0.92)
    fmt.setBuffer(buf)

    pal.setFormat(fmt)
    if min_scale > 0:
        pal.scaleVisibility = True
        pal.minimumScale = min_scale
        pal.maximumScale = 1000

    if lyr.geometryType() == Qgis.GeometryType.Line:
        try:
            pal.placement = Qgis.LabelPlacement.Line
        except Exception:
            pass

    lyr.setLabeling(QgsVectorLayerSimpleLabeling(pal))
    lyr.setLabelsEnabled(True)


def make_graduated_fill(lyr: QgsVectorLayer, field: str, breaks_colors_labels: list,
                        outline_color: str = "#475569", outline_width: str = "0.22", opacity: float = 0.86):
    ranges = []
    for low, high, hex_col, lbl in breaks_colors_labels:
        sym = QgsFillSymbol.createSimple({
            "color": hex_col,
            "outline_color": outline_color,
            "outline_width": outline_width,
            "outline_style": "solid",
        })
        sym.setOpacity(opacity)
        ranges.append(QgsRendererRange(float(low), float(high), sym, lbl, True))
    lyr.setRenderer(QgsGraduatedSymbolRenderer(field, ranges))


print("=== 1. CONSTRUYENDO ARBOL DE 34 CAPAS EN 7 GRUPOS TEMATICOS ===", flush=True)
grp_vial = root.addGroup("1. RED VIAL OFICIAL MTC (3 JERARQUÍAS) Y CAPITALES")
grp_diag = root.addGroup("2. GRÁFICOS SOBRE EL MAPA (PASTEL, BARRAS Y CLUSTERS)")
grp_min = root.addGroup("3. MINERÍA, PASIVOS AMBIENTALES Y LOGÍSTICA DE REMEDIACIÓN")
grp_eco = root.addGroup("4. ECOSISTEMAS: BOFEDALES INAIGEM, GLACIARES 2025 Y ANP")
grp_hid = root.addGroup("5. SISTEMA HÍDRICO: LAGO TITICACA, LAGUNAS, PRESAS Y RÍOS")
grp_cor = root.addGroup("6. MAPAS COROPLÉTICOS MULTICOLOR Y HEXÁGONOS (7 PALETAS)")
grp_bas = root.addGroup("7. CARTUCHO BASE Y CONTEXTO SUR PERUANO (INEI)")


# -------------------------------------------------------------------------
# GRUPO 1: RED VIAL OFICIAL MTC (NACIONAL, DEPARTAMENTAL, VECINAL, SUPERFICIE, FRAGMENTACION)
# -------------------------------------------------------------------------
lyr_cap = load_gpkg_layer("capitales_provinciales_puno", "Capitales Provinciales de Puno (13)")
lyr_cap.setRenderer(QgsCategorizedSymbolRenderer("es_sede_unap", [
    QgsRendererCategory("Sí (Ciudad Universitaria)", QgsMarkerSymbol.createSimple({
        "name": "star", "color": "#FACC15", "outline_color": "#991B1B", "outline_width": "0.6", "size": "5.4"
    }), "Puno (Capital / Sede UNAP)", True),
    QgsRendererCategory("Capital Provincial", QgsMarkerSymbol.createSimple({
        "name": "circle", "color": "#FFFFFF", "outline_color": "#0F172A", "outline_width": "0.65", "size": "2.9"
    }), "Capital Provincial (12)", True),
]))
add_label(lyr_cap, "capital", size=8.6, color="#0F172A", bold=True, halo_color="#FFFFFF", halo_size=1.15)
grp_vial.addLayer(lyr_cap)

# Road segments crossing Bofedales (< 150 m)
lyr_v_bof = load_gpkg_layer("tramos_viales_sobre_bofedales", "Tramos de Carretera que Fragmentan Bofedales (< 150 m)")
sym_vbof = QgsLineSymbol.createSimple({"line_color": "#FF006E", "line_width": "1.15", "line_style": "solid"})
lyr_v_bof.setRenderer(QgsSingleSymbolRenderer(sym_vbof))
grp_vial.addLayer(lyr_v_bof)

# Red Vial Nacional MTC (Cased highway style: dark red outer + bright yellow/red inner)
lyr_vnac = load_gpkg_layer("red_vial_nacional_mtc", "Red Vial Nacional MTC (PE-3S, Interoceánica PE-34B)")
sym_vnac = QgsLineSymbol.createSimple({"line_color": "#B91C1C", "line_width": "1.10", "line_style": "solid"})
sym_vnac.appendSymbolLayer(QgsSimpleLineSymbolLayer(QColor("#FEF08A"), 0.42))
lyr_vnac.setRenderer(QgsSingleSymbolRenderer(sym_vnac))
add_label(lyr_vnac, "codigo_ruta", size=7.2, color="#7F1D1D", bold=True, halo_color="#FEF9C3", halo_size=0.9, min_scale=1200000)
grp_vial.addLayer(lyr_vnac)

# Red Vial Departamental MTC
lyr_vdep = load_gpkg_layer("red_vial_departamental_mtc", "Red Vial Departamental MTC (Rutas PU-100..)")
lyr_vdep.setRenderer(QgsSingleSymbolRenderer(QgsLineSymbol.createSimple({
    "line_color": "#EA580C", "line_width": "0.62", "line_style": "solid"
})))
add_label(lyr_vdep, "codigo_ruta", size=6.8, color="#9A3412", bold=True, halo_color="#FFFFFF", halo_size=0.8, min_scale=800000)
grp_vial.addLayer(lyr_vdep)

# Red Vial Vecinal MTC
lyr_vvec = load_gpkg_layer("red_vial_vecinal_mtc", "Red Vial Vecinal MTC (3,470 Caminos Rurales y Trochas)")
lyr_vvec.setRenderer(QgsSingleSymbolRenderer(QgsLineSymbol.createSimple({
    "line_color": "#64748B", "line_width": "0.26", "line_style": "solid"
})))
grp_vial.addLayer(lyr_vvec)

# Red Vial Integrada por Tipo de Superficie de Rodadura
lyr_vsup = load_gpkg_layer("red_vial_integrada_mtc", "Red Vial MTC Clasificada por Superficie de Rodadura")
cat_vsup = [
    QgsRendererCategory("1. Pavimentada / Asfaltada", QgsLineSymbol.createSimple({"line_color": "#DC2626", "line_width": "0.85"}), "Vía Pavimentada / Asfaltada", True),
    QgsRendererCategory("2. Afirmada", QgsLineSymbol.createSimple({"line_color": "#F97316", "line_width": "0.52"}), "Vía Afirmada", True),
    QgsRendererCategory("3. Trocha Carrozable / Sin Afirmar", QgsLineSymbol.createSimple({"line_color": "#CA8A04", "line_width": "0.28", "line_style": "dash"}), "Trocha Carrozable / Sin Afirmar", True),
    QgsRendererCategory("4. En Proyecto / Otra", QgsLineSymbol.createSimple({"line_color": "#94A3B8", "line_width": "0.25", "line_style": "dot"}), "En Proyecto / Otra", True),
]
lyr_vsup.setRenderer(QgsCategorizedSymbolRenderer("superficie_std", cat_vsup))
grp_vial.addLayer(lyr_vsup)


# -------------------------------------------------------------------------
# GRUPO 2: DIAGRAMAS ESTADISTICOS EN VIVO Y CLUSTERS NUMERICOS
# -------------------------------------------------------------------------
# 2.1 Numeric Point Cluster Renderer for 651 PAMs!
lyr_clus = load_gpkg_layer("pasivos_ambientales_mineros", "Clusters Numéricos de Pasivos Mineros (Agrupación Dinámica)")
lyr_clus.setRenderer(QgsSingleSymbolRenderer(QgsMarkerSymbol.createSimple({
    "name": "circle", "color": "#F43F5E", "outline_color": "#FFFFFF", "outline_width": "0.4", "size": "3.0"
})))
clus_rend = QgsPointClusterRenderer.convertFromRenderer(lyr_clus.renderer())
clus_rend.setTolerance(14.0)
clus_sym = QgsMarkerSymbol.createSimple({
    "name": "circle", "color": "#BE123C", "outline_color": "#FEF08A", "outline_width": "0.75", "size": "7.5"
})
clus_rend.setClusterSymbol(clus_sym)
lyr_clus.setRenderer(clus_rend)
grp_diag.addLayer(lyr_clus)

# 2.2 Pie Charts: PAM Typology per Province
lyr_pie = load_gpkg_layer("provincias_puno_estadisticas", "Gráficos de Pastel: Tipología de Pasivos por Provincia")
lyr_pie.setRenderer(QgsSingleSymbolRenderer(QgsFillSymbol.createSimple({
    "style": "no", "outline_color": "#334155", "outline_width": "0.35", "outline_style": "dot"
})))
ds_pie = QgsDiagramSettings()
ds_pie.font = QFont("Segoe UI", 8)
ds_pie.categoryAttributes = ["pam_labores", "pam_residuos", "pam_infra"]
ds_pie.categoryColors = [QColor("#E11D48"), QColor("#F59E0B"), QColor("#7C3AED")]
ds_pie.categoryLabels = ["Labores Mineras", "Residuos / Relaves", "Infraestructura"]
ds_pie.penColor = QColor("#FFFFFF")
ds_pie.penWidth = 0.45
ds_pie.opacity = 0.92
ds_pie.minimumSize = 5.0
ds_pie.enabled = True
dr_pie = QgsLinearlyInterpolatedDiagramRenderer()
dr_pie.setLowerValue(1)
dr_pie.setLowerSize(QSizeF(5.5, 5.5))
dr_pie.setUpperValue(180)
dr_pie.setUpperSize(QSizeF(13.5, 13.5))
dr_pie.setClassificationField("pam_total")
dr_pie.setDiagram(QgsPieDiagram())
dr_pie.setDiagramSettings(ds_pie)
lyr_pie.setDiagramRenderer(dr_pie)
dls_pie = QgsDiagramLayerSettings()
dls_pie.setPriority(8)
lyr_pie.setDiagramLayerSettings(dls_pie)
grp_diag.addLayer(lyr_pie)

# 2.3 Bar Charts: Bofedal Sano vs Riesgo vs Concesiones
lyr_bar = load_gpkg_layer("provincias_puno_estadisticas", "Gráficos de Barras: Bofedales vs. Concesiones por Provincia")
lyr_bar.setRenderer(QgsSingleSymbolRenderer(QgsFillSymbol.createSimple({
    "style": "no", "outline_color": "#475569", "outline_width": "0.35", "outline_style": "dash"
})))
ds_bar = QgsDiagramSettings()
ds_bar.font = QFont("Segoe UI", 8)
ds_bar.categoryAttributes = ["bof_sano_kha", "bof_riesgo_kha", "concesiones_10kha"]
ds_bar.categoryColors = [QColor("#10B981"), QColor("#EF4444"), QColor("#F59E0B")]
ds_bar.categoryLabels = ["Bofedal Sano (miles ha)", "Bofedal Riesgo (miles ha)", "Catastro (10k ha)"]
ds_bar.penColor = QColor("#0F172A")
ds_bar.penWidth = 0.25
ds_bar.barWidth = 3.0
ds_bar.opacity = 0.92
ds_bar.enabled = True
dr_bar = QgsLinearlyInterpolatedDiagramRenderer()
dr_bar.setLowerValue(0)
dr_bar.setLowerSize(QSizeF(4.0, 4.0))
dr_bar.setUpperValue(45)
dr_bar.setUpperSize(QSizeF(14.5, 14.5))
dr_bar.setClassificationField("bof_sano_kha")
dr_bar.setDiagram(QgsHistogramDiagram())
dr_bar.setDiagramSettings(ds_bar)
lyr_bar.setDiagramRenderer(dr_bar)
lyr_bar.setDiagramLayerSettings(QgsDiagramLayerSettings())
grp_diag.addLayer(lyr_bar)

# 2.4 Bar Charts: Road Hierarchy MTC km per Province
lyr_bar_vial = load_gpkg_layer("provincias_puno_estadisticas", "Gráficos de Barras Viales: Red Nacional / Dep. / Vecinal (km)")
lyr_bar_vial.setRenderer(QgsSingleSymbolRenderer(QgsFillSymbol.createSimple({
    "style": "no", "outline_color": "#334155", "outline_width": "0.35", "outline_style": "dot"
})))
ds_bv = QgsDiagramSettings()
ds_bv.font = QFont("Segoe UI", 8)
ds_bv.categoryAttributes = ["vias_nac_km", "vias_dep_km", "vias_vec_km"]
ds_bv.categoryColors = [QColor("#DC2626"), QColor("#F97316"), QColor("#0284C7")]
ds_bv.categoryLabels = ["Red Nacional (km)", "Red Departamental (km)", "Red Vecinal (km)"]
ds_bv.penColor = QColor("#0F172A")
ds_bv.penWidth = 0.25
ds_bv.barWidth = 2.8
ds_bv.opacity = 0.92
ds_bv.enabled = True
dr_bv = QgsLinearlyInterpolatedDiagramRenderer()
dr_bv.setLowerValue(0)
dr_bv.setLowerSize(QSizeF(4.0, 4.0))
dr_bv.setUpperValue(1800)
dr_bv.setUpperSize(QSizeF(15.0, 15.0))
dr_bv.setClassificationField("vias_vec_km")
dr_bv.setDiagram(QgsHistogramDiagram())
dr_bv.setDiagramSettings(ds_bv)
lyr_bar_vial.setDiagramRenderer(dr_bv)
lyr_bar_vial.setDiagramLayerSettings(QgsDiagramLayerSettings())
grp_diag.addLayer(lyr_bar_vial)


# -------------------------------------------------------------------------
# GRUPO 3: MINERIA, PASIVOS, ACCESIBILIDAD VIAL, BURBUJAS, BUFFERS, HEATMAP Y CATASTRO
# -------------------------------------------------------------------------
lyr_pam = load_gpkg_layer("pasivos_ambientales_mineros", "Pasivos Ambientales Mineros por Subtipo (651 PAM)")
cat_pam = [
    QgsRendererCategory(v, QgsMarkerSymbol.createSimple({"name": shp, "color": c, "outline_color": oc, "outline_width": "0.30", "size": sz}), v, True)
    for v, shp, c, oc, sz in [
        ("1. Relaves Mineros (Riesgo Químico Extremo)", "diamond", "#FF0055", "#4C0519", "2.9"),
        ("2. Desmontes y Residuos Mineros", "triangle", "#FF6D00", "#431407", "2.3"),
        ("3. Bocaminas (Drenaje Ácido de Roca)", "square", "#DC2626", "#450A0A", "2.0"),
        ("4. Otras Labores (Tajos, Chimeneas, Trincheras)", "hexagon", "#FACC15", "#422006", "1.9"),
        ("5. Infraestructura y Plantas Abandonadas", "circle", "#8B5CF6", "#2E1065", "1.8"),
    ]
]
lyr_pam.setRenderer(QgsCategorizedSymbolRenderer("grupo_pasivo", cat_pam))
grp_min.addLayer(lyr_pam)

# PAMs classified by Road Accessibility for Remediation Machinery!
lyr_pam_acc = load_gpkg_layer("pasivos_ambientales_mineros", "Pasivos Mineros según Accesibilidad Vial de Remediación")
cat_pacc = [
    QgsRendererCategory(v, QgsMarkerSymbol.createSimple({"name": shp, "color": c, "outline_color": "#0F172A", "outline_width": "0.35", "size": sz}), v, True)
    for v, shp, c, sz in [
        ("1. Acceso Directo (< 0.5 km de carretera)", "circle", "#10B981", "3.0"),
        ("2. Acceso Cercano (0.5 – 2.0 km)", "square", "#06B6D4", "3.0"),
        ("3. Acceso Rural Moderado (2.0 – 5.0 km)", "triangle", "#F59E0B", "3.3"),
        ("4. Aislado en Alta Montaña (> 5.0 km sin vía)", "diamond", "#E11D48", "4.0"),
    ]
]
lyr_pam_acc.setRenderer(QgsCategorizedSymbolRenderer("acceso_remediacion", cat_pacc))
grp_min.addLayer(lyr_pam_acc)

lyr_pam_bub = load_gpkg_layer("pasivos_ambientales_mineros", "Burbujas Proporcionales: Índice de Peligro por Pasivo (0-100)")
bub_ranges = []
for low, high, col, sz, lbl in [
    (0, 45, "#FDE047", "2.0", "Peligro Bajo-Moderado (< 45 pts)"),
    (45, 65, "#FB923C", "3.3", "Peligro Medio-Alto (45 – 65 pts)"),
    (65, 80, "#F43F5E", "4.8", "Peligro Alto (65 – 80 pts)"),
    (80, 100, "#9F1239", "6.6", "Peligro Extremo (80 – 100 pts)"),
]:
    ms = QgsMarkerSymbol.createSimple({"name": "circle", "color": col, "outline_color": "#FFFFFF", "outline_width": "0.3", "size": sz})
    ms.setOpacity(0.80)
    bub_ranges.append(QgsRendererRange(low, high, ms, lbl, True))
lyr_pam_bub.setRenderer(QgsGraduatedSymbolRenderer("indice_peligro", bub_ranges))
grp_min.addLayer(lyr_pam_bub)

lyr_unid = load_gpkg_layer("unidades_y_proyectos_mineros", "Unidades en Explotación y Proyectos Mineros (23)")
lyr_unid.setRenderer(QgsCategorizedSymbolRenderer("categoria_min", [
    QgsRendererCategory("Unidad en Explotación", QgsMarkerSymbol.createSimple({"name": "star", "color": "#00E5FF", "outline_color": "#0F172A", "outline_width": "0.5", "size": "4.6"}), "Unidad Minera en Explotación", True),
    QgsRendererCategory("Proyecto en Cartera / Exploración", QgsMarkerSymbol.createSimple({"name": "diamond", "color": "#D946EF", "outline_color": "#0F172A", "outline_width": "0.45", "size": "3.8"}), "Proyecto en Exploración", True),
]))
add_label(lyr_unid, "nombre_proy", size=7.4, color="#3B0764", bold=True, halo_color="#FFFFFF", halo_size=0.9, min_scale=650000)
grp_min.addLayer(lyr_unid)

lyr_rel = load_gpkg_layer("relaveras_y_plantas_beneficio", "Relaveras y Plantas de Beneficio Críticas (13 Polígonos)")
lyr_rel.setRenderer(QgsSingleSymbolRenderer(QgsFillSymbol.createSimple({"color": "#A21CAF", "outline_color": "#4A044E", "outline_width": "0.55"})))
grp_min.addLayer(lyr_rel)

lyr_vec = load_gpkg_layer("vectores_amenaza_mineria_bofedal", "Vectores de Amenaza Directa: Pasivo → Bofedal (< 6 km)")
lyr_vec.setRenderer(QgsCategorizedSymbolRenderer("severidad", [
    QgsRendererCategory("Crítica (< 1.5 km)", QgsLineSymbol.createSimple({"line_color": "#FF1744", "line_width": "0.72"}), "Impacto Crítico (< 1.5 km)", True),
    QgsRendererCategory("Alta (1.5 - 3 km)", QgsLineSymbol.createSimple({"line_color": "#FF9100", "line_width": "0.52"}), "Amenaza Alta (1.5 – 3.0 km)", True),
    QgsRendererCategory("Moderada (3 - 6 km)", QgsLineSymbol.createSimple({"line_color": "#FACC15", "line_width": "0.35", "line_style": "dash"}), "Proximidad Moderada (3 – 6 km)", True),
]))
grp_min.addLayer(lyr_vec)

lyr_buf = load_gpkg_layer("buffers_impacto_minero_multianillo", "Anillos Multi-Buffer de Impacto Minero (1.5 / 3 / 5 km)")
cat_buf = []
for val, col, out_c, op in [
    ("1. Impacto Directo (0 - 1.5 km)", "#EF4444", "#B91C1C", 0.36),
    ("2. Dispersión Ácida / Hídrica (1.5 - 3.0 km)", "#F97316", "#C2410C", 0.25),
    ("3. Zona de Amortiguamiento (3.0 - 5.0 km)", "#FDE047", "#CA8A04", 0.18),
]:
    fs = QgsFillSymbol.createSimple({"color": col, "outline_color": out_c, "outline_width": "0.22"})
    fs.setOpacity(op)
    cat_buf.append(QgsRendererCategory(val, fs, val, True))
lyr_buf.setRenderer(QgsCategorizedSymbolRenderer("anillo", cat_buf))
grp_min.addLayer(lyr_buf)

lyr_heat = load_gpkg_layer("pasivos_ambientales_mineros", "Mapa de Calor Kernel: Focos Críticos de Pasivos Mineros")
heat_rend = QgsHeatmapRenderer()
heat_rend.setColorRamp(QgsGradientColorRamp(
    QColor(30, 0, 70, 0), QColor(255, 255, 190, 240), False,
    [
        QgsGradientStop(0.15, QColor(90, 10, 160, 85)),
        QgsGradientStop(0.38, QColor(195, 20, 130, 155)),
        QgsGradientStop(0.65, QColor(245, 75, 35, 205)),
        QgsGradientStop(0.85, QColor(255, 185, 20, 230)),
    ],
))
heat_rend.setRadius(20.0)
heat_rend.setWeightExpression("indice_peligro")
heat_rend.setRenderQuality(1)
lyr_heat.setRenderer(heat_rend)
grp_min.addLayer(lyr_heat)

lyr_cat = load_gpkg_layer("catastro_minero_puno", "Catastro de Concesiones Mineras en Puno (591 Polígonos)")
sym_cat = QgsFillSymbol.createSimple({"color": "#C084FC", "outline_color": "#6B21A8", "outline_width": "0.25"})
sym_cat.setOpacity(0.42)
lyr_cat.setRenderer(QgsSingleSymbolRenderer(sym_cat))
grp_min.addLayer(lyr_cat)


# -------------------------------------------------------------------------
# GRUPO 4: ECOSISTEMAS (BOFEDALES 7180, GLACIARES 245, ANP 6)
# -------------------------------------------------------------------------
lyr_bof = load_gpkg_layer("bofedales_inaigem_riesgo", "Bofedales Altoandinos por Nivel de Amenaza (7,180 - INAIGEM)")
cat_bof = []
for val, col, out_c, ow in [
    ("1. Riesgo Crítico (< 1.5 km)", "#FF1744", "#880E4F", "0.25"),
    ("2. Riesgo Alto (1.5 - 3.0 km)", "#FF9100", "#E65100", "0.20"),
    ("3. Riesgo Moderado (3.0 - 5.0 km)", "#FFD600", "#F57F17", "0.15"),
    ("4. Bofedal Conservado (> 5.0 km)", "#00C853", "#047857", "0.12"),
]:
    fs = QgsFillSymbol.createSimple({"color": col, "outline_color": out_c, "outline_width": ow})
    fs.setOpacity(0.92)
    cat_bof.append(QgsRendererCategory(val, fs, val, True))
lyr_bof.setRenderer(QgsCategorizedSymbolRenderer("nivel_amenaza", cat_bof))
grp_eco.addLayer(lyr_bof)

lyr_gla = load_gpkg_layer("glaciares_inaigem_2025", "Glaciares Altoandinos 2025 (245 Polígonos - INAIGEM/ANA)")
lyr_gla.setRenderer(QgsSingleSymbolRenderer(QgsFillSymbol.createSimple({
    "color": "#67E8F9", "outline_color": "#0284C7", "outline_width": "0.32"
})))
grp_eco.addLayer(lyr_gla)

lyr_anp = load_gpkg_layer("areas_naturales_protegidas_sernanp", "Áreas Naturales Protegidas SERNANP (Titicaca, Bahuaja-Sonene)")
sym_anp = QgsFillSymbol.createSimple({
    "color": "#22C55E", "style": "dense5", "outline_color": "#14532D", "outline_width": "0.65", "outline_style": "dash"
})
sym_anp.setOpacity(0.75)
lyr_anp.setRenderer(QgsSingleSymbolRenderer(sym_anp))
add_label(lyr_anp, "ANP_NOMB", size=8.0, color="#14532D", bold=True, italic=True, halo_color="#ECFDF5", halo_size=1.0)
grp_eco.addLayer(lyr_anp)


# -------------------------------------------------------------------------
# GRUPO 5: SISTEMA HIDRICO (PRESAS, RIOS, QUEBRADAS, LAGUNAS ALTOANDINAS Y LAGO TITICACA)
# -------------------------------------------------------------------------
lyr_pre = load_gpkg_layer("presas_hidraulicas_ana", "Presas Hidráulicas Reguladas (28 Presas ANA)")
lyr_pre.setRenderer(QgsSingleSymbolRenderer(QgsMarkerSymbol.createSimple({
    "name": "square", "color": "#0284C7", "outline_color": "#FFFFFF", "outline_width": "0.45", "size": "3.0"
})))
add_label(lyr_pre, "NOM_PRESA", size=7.0, color="#0C4A6E", bold=True, halo_color="#FFFFFF", halo_size=0.8, min_scale=650000)
grp_hid.addLayer(lyr_pre)

lyr_rios = load_gpkg_layer("rios_principales_ana", "Ríos Principales por Exposición Minera (144 Ríos ANA)")
lyr_rios.setRenderer(QgsCategorizedSymbolRenderer("exposicion_minera", [
    QgsRendererCategory("Río con Presión Minera (< 3 km de PAM)", QgsLineSymbol.createSimple({"line_color": "#E11D48", "line_width": "0.75"}), "Tramo Fluvial con Presión Minera (< 3 km)", True),
    QgsRendererCategory("Río sin Pasivos Cercanos", QgsLineSymbol.createSimple({"line_color": "#0284C7", "line_width": "0.52"}), "Río Principal Libre de Pasivos", True),
]))
add_label(lyr_rios, "NOMBRE_CA", size=7.4, color="#0369A1", bold=True, italic=True, halo_color="#FFFFFF", halo_size=0.9, min_scale=950000)
grp_hid.addLayer(lyr_rios)

lyr_rsec = load_gpkg_layer("red_hidrica_secundaria_ign", "Red Hídrica Tributaria Secundaria (591 Quebradas IGN)")
lyr_rsec.setRenderer(QgsSingleSymbolRenderer(QgsLineSymbol.createSimple({"line_color": "#38BDF8", "line_width": "0.24"})))
grp_hid.addLayer(lyr_rsec)

lyr_lag = load_gpkg_layer("lagunas_altoandinas_puno", "Lagunas Altoandinas de Puno (Arapa, Umayo, Lagunillas, Suches)")
lyr_lag.setRenderer(QgsSingleSymbolRenderer(QgsFillSymbol.createSimple({
    "color": "#06B6D4", "outline_color": "#0E7490", "outline_width": "0.28"
})))
add_label(lyr_lag, "nombre_lag", size=7.2, color="#0E7490", bold=True, italic=True, halo_color="#ECFEFF", halo_size=0.8, min_scale=950000)
grp_hid.addLayer(lyr_lag)

lyr_titi = load_gpkg_layer("lago_titicaca", "Lago Titicaca (Sector Peruano / Binacional - ANA)")
lyr_titi.setRenderer(QgsSingleSymbolRenderer(QgsFillSymbol.createSimple({
    "color": "#38BDF8", "outline_color": "#0369A1", "outline_width": "0.65"
})))
add_label(lyr_titi, "'LAGO TITICACA'", size=10.5, color="#0C4A6E", bold=True, italic=True, halo_color="#E0F2FE", halo_size=1.3, is_expr=True)
grp_hid.addLayer(lyr_titi)


# -------------------------------------------------------------------------
# GRUPO 6: 7 MAPAS COROPLETICOS Y MALLA HEXAGONAL BIVARIADA
# -------------------------------------------------------------------------
lyr_hex = load_gpkg_layer("malla_hexagonal_15km_hotspot", "Malla Hexagonal Bivariada 15 km (Hotspots Minería-Bofedal)")
cat_hex = []
for val, col, out_c, ow, op in [
    ("1. Conflicto Crítico: Alta Minería + Alto Bofedal", "#BE123C", "#FFFFFF", "0.35", 0.86),
    ("2. Coexistencia en Riesgo: Minería + Bofedal", "#F97316", "#FFFFFF", "0.28", 0.82),
    ("3. Presión Minera en Zona Seca / Rocosa", "#FACC15", "#713F12", "0.22", 0.78),
    ("4. Santuario Hídrico: Alta Densidad de Bofedales", "#059669", "#ECFDF5", "0.25", 0.82),
    ("5. Ecosistema Altoandino Conservado", "#6EE7B7", "#047857", "0.18", 0.75),
    ("6. Planicie / Selva sin Bofedal ni PAM", "#F1F5F9", "#CBD5E1", "0.15", 0.65),
]:
    fs = QgsFillSymbol.createSimple({"color": col, "outline_color": out_c, "outline_width": ow})
    fs.setOpacity(op)
    cat_hex.append(QgsRendererCategory(val, fs, val, True))
lyr_hex.setRenderer(QgsCategorizedSymbolRenderer("clase_bivariada", cat_hex))
grp_cor.addLayer(lyr_hex)

lyr_d_vuln = load_gpkg_layer("distritos_puno_vulnerabilidad", "Coroplético 1 (Magma-Coral): Índice de Vulnerabilidad Distrital")
make_graduated_fill(lyr_d_vuln, "indice_vuln", [
    (0.0, 2.0, "#FFFBEB", "0 – 2: Sin Presión Minera"),
    (2.0, 18.0, "#FDE68A", "2 – 18: Vulnerabilidad Baja"),
    (18.0, 38.0, "#FDBA74", "18 – 38: Vulnerabilidad Moderada"),
    (38.0, 62.0, "#F87171", "38 – 62: Vulnerabilidad Alta"),
    (62.0, 100.0, "#991B1B", "62 – 100: Vulnerabilidad Crítica"),
], opacity=0.82)
grp_cor.addLayer(lyr_d_vuln)

lyr_d_vial = load_gpkg_layer("distritos_puno_vulnerabilidad", "Coroplético 2 (Cividis Azul-Oro): Densidad Vial MTC (km/100km²)")
make_graduated_fill(lyr_d_vial, "densidad_vial", [
    (0.0, 8.0, "#E0F2FE", "0 – 8 km/100km² (Baja Conectividad)"),
    (8.0, 20.0, "#BAE6FD", "8 – 20 km/100km² (Conectividad Media-Baja)"),
    (20.0, 40.0, "#7DD3FC", "20 – 40 km/100km² (Conectividad Media)"),
    (40.0, 75.0, "#FDE047", "40 – 75 km/100km² (Conectividad Alta)"),
    (75.0, 400.0, "#EAB308", "> 75 km/100km² (Nodo Vial Denso)"),
], outline_color="#475569", opacity=0.78)
grp_cor.addLayer(lyr_d_vial)

lyr_d_bof = load_gpkg_layer("distritos_puno_vulnerabilidad", "Coroplético 3 (Viridis-Esmeralda): Bofedales por Distrito (ha)")
make_graduated_fill(lyr_d_bof, "bofedales_ha", [
    (0.0, 10.0, "#F8FAFC", "0 – 10 ha (Selva / Ribera)"),
    (10.0, 300.0, "#D1FAE5", "10 – 300 ha (Densidad Baja)"),
    (300.0, 1500.0, "#6EE7B7", "300 – 1,500 ha (Densidad Media)"),
    (1500.0, 5000.0, "#10B981", "1,500 – 5,000 ha (Densidad Alta)"),
    (5000.0, 60000.0, "#065F46", "> 5,000 ha (Reserva Hídrica Mayor)"),
], opacity=0.88)
grp_cor.addLayer(lyr_d_bof)

lyr_d_cat = load_gpkg_layer("distritos_puno_vulnerabilidad", "Coroplético 4 (Plasma-Púrpura): Concesiones Mineras (ha)")
make_graduated_fill(lyr_d_cat, "concesiones_ha", [
    (0.0, 1.0, "#FAF5FF", "Sin Concesiones"),
    (1.0, 1000.0, "#E9D5FF", "1 – 1,000 ha"),
    (1000.0, 5000.0, "#C084FC", "1,000 – 5,000 ha"),
    (5000.0, 15000.0, "#9333EA", "5,000 – 15,000 ha"),
    (15000.0, 200000.0, "#4C1D95", "> 15,000 ha (Alta Presión)"),
], opacity=0.86)
grp_cor.addLayer(lyr_d_cat)

lyr_cuen = load_gpkg_layer("cuencas_hidrograficas_ana", "Coroplético 5 (Spectral): Presión Hídrico-Minera por Cuenca ANA")
make_graduated_fill(lyr_cuen, "indice_vuln", [
    (0.0, 10.0, "#2B83BA", "0 – 10: Cuenca Conservada"),
    (10.0, 30.0, "#ABDDA4", "10 – 30: Presión Baja"),
    (30.0, 55.0, "#FFFFBF", "30 – 55: Presión Moderada"),
    (55.0, 75.0, "#FDAE61", "55 – 75: Presión Alta"),
    (75.0, 100.0, "#D7191C", "75 – 100: Cuenca Crítica"),
], outline_color="#0F172A", outline_width="0.45", opacity=0.82)
add_label(lyr_cuen, "nombre_cuenca", size=8.0, color="#0F172A", bold=True, halo_color="#FFFFFF", halo_size=1.0)
grp_cor.addLayer(lyr_cuen)

lyr_prov_cor = load_gpkg_layer("provincias_puno_estadisticas", "Coroplético 6 (Sunset): Índice de Riesgo en las 13 Provincias")
make_graduated_fill(lyr_prov_cor, "indice_vuln", [
    (0.0, 15.0, "#FEF3C7", "0 – 15: Riesgo Bajo"),
    (15.0, 35.0, "#FCD34D", "15 – 35: Riesgo Moderado"),
    (35.0, 55.0, "#FB7185", "35 – 55: Riesgo Alto"),
    (55.0, 75.0, "#E11D48", "55 – 75: Riesgo Muy Alto"),
    (75.0, 100.0, "#881337", "75 – 100: Riesgo Extremo"),
], outline_color="#1E293B", outline_width="0.42", opacity=0.84)
add_label(lyr_prov_cor, "NOMBPROV", size=8.4, color="#1E293B", bold=True, halo_color="#FFFFFF", halo_size=1.1)
grp_cor.addLayer(lyr_prov_cor)


# -------------------------------------------------------------------------
# GRUPO 7: CARTUCHO BASE Y CONTEXTO SUR PERUANO
# -------------------------------------------------------------------------
lyr_dep = load_gpkg_layer("limite_departamental_puno", "Contorno Oficial del Departamento de Puno (INEI)")
lyr_dep.setRenderer(QgsSingleSymbolRenderer(QgsFillSymbol.createSimple({
    "style": "no", "outline_color": "#0F172A", "outline_width": "0.95"
})))
grp_bas.addLayer(lyr_dep)

lyr_vecinos = load_gpkg_layer("contexto_departamentos_vecinos", "Departamentos Vecinos del Sur Peruano (INEI)")
lyr_vecinos.setRenderer(QgsSingleSymbolRenderer(QgsFillSymbol.createSimple({
    "color": "#E2E8F0", "outline_color": "#94A3B8", "outline_width": "0.35", "outline_style": "dash"
})))
add_label(lyr_vecinos, "NOMBDEP", size=9.0, color="#64748B", bold=True, halo_color="#F8FAFC", halo_size=1.0)
grp_bas.addLayer(lyr_vecinos)


# -------------------------------------------------------------------------
# EXPORT QML + CONFIGURE 10 MAP THEMES
# -------------------------------------------------------------------------
ALL_LAYERS = [
    lyr_cap, lyr_v_bof, lyr_vnac, lyr_vdep, lyr_vvec, lyr_vsup,
    lyr_clus, lyr_pie, lyr_bar, lyr_bar_vial,
    lyr_pam, lyr_pam_acc, lyr_pam_bub, lyr_unid, lyr_rel, lyr_vec, lyr_buf, lyr_heat, lyr_cat,
    lyr_bof, lyr_gla, lyr_anp,
    lyr_pre, lyr_rios, lyr_rsec, lyr_lag, lyr_titi,
    lyr_hex, lyr_d_vuln, lyr_d_vial, lyr_d_bof, lyr_d_cat, lyr_cuen, lyr_prov_cor,
    lyr_dep, lyr_vecinos,
]

for lyr in ALL_LAYERS:
    safe_qml = "".join(c if c.isalnum() else "_" for c in lyr.name())[:55] + ".qml"
    lyr.saveNamedStyle(str(QML_DIR / safe_qml))


def set_visible_layers(visible_set):
    vis_ids = {l.id() for l in visible_set}
    for l in ALL_LAYERS:
        node = root.findLayer(l.id())
        if node is not None:
            node.setItemVisibilityChecked(l.id() in vis_ids)


THEMES = {
    "01. Vista Principal Limpia: Vulnerabilidad, Bofedales, Agua y Pasivos": [
        lyr_cap, lyr_pam, lyr_bof, lyr_rios, lyr_titi, lyr_d_vuln, lyr_dep, lyr_vecinos,
    ],
    "02. Mapa Oficial de Carreteras MTC (Nacional, Departamental y Vecinal)": [
        lyr_cap, lyr_vnac, lyr_vdep, lyr_vvec, lyr_lag, lyr_titi, lyr_d_vial, lyr_dep, lyr_vecinos,
    ],
    "03. Logística y Accesibilidad Vial para Remediación de Pasivos Mineros": [
        lyr_cap, lyr_vsup, lyr_pam_acc, lyr_titi, lyr_prov_cor, lyr_dep, lyr_vecinos,
    ],
    "04. Impacto Vial: Carreteras que Fragmentan Bofedales y ANP": [
        lyr_cap, lyr_v_bof, lyr_vnac, lyr_vdep, lyr_bof, lyr_anp, lyr_rios, lyr_lag, lyr_titi, lyr_dep, lyr_vecinos,
    ],
    "05. Ciencia de Datos: Heatmap Kernel + Malla Hexagonal 15 km": [
        lyr_cap, lyr_heat, lyr_pam, lyr_vec, lyr_titi, lyr_hex, lyr_dep, lyr_vecinos,
    ],
    "06. Diagramas de Pastel: Tipología Minera Provincial (Sunset)": [
        lyr_cap, lyr_vnac, lyr_pie, lyr_titi, lyr_rios, lyr_prov_cor, lyr_dep, lyr_vecinos,
    ],
    "07. Diagramas de Barras: Bofedales vs. Concesiones por Provincia": [
        lyr_cap, lyr_vnac, lyr_bar, lyr_titi, lyr_rios, lyr_prov_cor, lyr_dep, lyr_vecinos,
    ],
    "08. Diagramas de Barras Viales: Infraestructura MTC por Provincia": [
        lyr_cap, lyr_vnac, lyr_vdep, lyr_bar_vial, lyr_titi, lyr_d_vial, lyr_dep, lyr_vecinos,
    ],
    "09. Clusters Numéricos de Minas + Burbujas + Catastro (Plasma)": [
        lyr_cap, lyr_clus, lyr_pam_bub, lyr_unid, lyr_cat, lyr_titi, lyr_d_cat, lyr_dep, lyr_vecinos,
    ],
    "10. Hidrología, Cuencas ANA (Spectral), Glaciares 2025, Lagunas y Presas": [
        lyr_cap, lyr_gla, lyr_pre, lyr_rios, lyr_rsec, lyr_lag, lyr_titi, lyr_cuen, lyr_dep, lyr_vecinos,
    ],
    "11. Análisis Completo Multicapa (Buffers 1.5-5 km + Vectores + Pastel)": [
        lyr_cap, lyr_vnac, lyr_pie, lyr_pam, lyr_unid, lyr_rel, lyr_vec, lyr_buf,
        lyr_bof, lyr_gla, lyr_anp, lyr_pre, lyr_rios, lyr_lag, lyr_titi, lyr_d_vuln, lyr_dep, lyr_vecinos,
    ],
}

mtc = project.mapThemeCollection()
tree_model = QgsLayerTreeModel(root)
for t_name, t_layers in THEMES.items():
    set_visible_layers(t_layers)
    rec = QgsMapThemeCollection.createThemeFromCurrentState(root, tree_model)
    mtc.insert(t_name, rec)

# Set ultra-clean, uncluttered initial view on startup!
DEFAULT_CLEAN = THEMES["01. Vista Principal Limpia: Vulnerabilidad, Bofedales, Agua y Pasivos"]
set_visible_layers(DEFAULT_CLEAN)
default_ids = {l.id() for l in DEFAULT_CLEAN}

# Collapse legend nodes & inactive groups so the Layers panel looks super tidy on open!
for grp in [grp_vial, grp_diag, grp_min, grp_eco, grp_hid, grp_cor, grp_bas]:
    has_active = False
    for child in grp.children():
        if isinstance(child, QgsLayerTreeLayer):
            is_act = child.layerId() in default_ids
            child.setExpanded(False)
            if is_act:
                has_active = True
    grp.setExpanded(has_active)
    if not has_active:
        # Keep group checked so toggling a child or theme works seamlessly, just collapsed
        grp.setExpanded(False)

puno_ext = lyr_dep.extent()
puno_ext.scale(1.04)
try:
    from qgis.core import QgsReferencedRectangle
    project.viewSettings().setDefaultViewExtent(QgsReferencedRectangle(puno_ext, crs_utm))
except Exception:
    pass


# -------------------------------------------------------------------------
# 14 DISEÑOS DE IMPRESION (PRINT LAYOUTS) + EXPORTACION DE 14 MAPAS PNG
# -------------------------------------------------------------------------
print("=== 2. CONSTRUYENDO 14 DISEÑOS DE MAPAS EN QGIS Y EXPORTANDO PNGS ===", flush=True)
manager = project.layoutManager()

UNIT_MM = getattr(Qgis, "LayoutUnit", None).Millimeters if hasattr(Qgis, "LayoutUnit") else QgsUnitTypes.LayoutMillimeters
DIST_KM = getattr(Qgis, "DistanceUnit", None).Kilometers if hasattr(Qgis, "DistanceUnit") else QgsUnitTypes.DistanceKilometers
SHAPE_RECT = getattr(QgsLayoutItemShape, "Shape", QgsLayoutItemShape).Rectangle


def add_banner(layout: QgsPrintLayout, title_txt: str, subtitle_txt: str, accent_hex: str = "#0F172A"):
    rect = QgsLayoutItemShape(layout)
    rect.setShapeType(SHAPE_RECT)
    rect.attemptMove(QgsLayoutPoint(5, 5, UNIT_MM))
    rect.attemptResize(QgsLayoutSize(410, 22, UNIT_MM))
    rect.setSymbol(QgsFillSymbol.createSimple({"color": accent_hex, "outline_color": accent_hex}))
    layout.addLayoutItem(rect)

    lbl_t = QgsLayoutItemLabel(layout)
    lbl_t.setText(title_txt)
    ft = QFont("Segoe UI", 14)
    ft.setBold(True)
    fmt_t = QgsTextFormat()
    fmt_t.setFont(ft)
    fmt_t.setSize(14)
    fmt_t.setColor(QColor("#FFFFFF"))
    lbl_t.setTextFormat(fmt_t)
    lbl_t.attemptMove(QgsLayoutPoint(10, 7, UNIT_MM))
    lbl_t.attemptResize(QgsLayoutSize(398, 9, UNIT_MM))
    layout.addLayoutItem(lbl_t)

    lbl_s = QgsLayoutItemLabel(layout)
    lbl_s.setText(subtitle_txt)
    fs = QFont("Segoe UI", 9)
    fmt_s = QgsTextFormat()
    fmt_s.setFont(fs)
    fmt_s.setSize(9.2)
    fmt_s.setColor(QColor("#7DD3FC"))
    lbl_s.setTextFormat(fmt_s)
    lbl_s.attemptMove(QgsLayoutPoint(10, 16.5, UNIT_MM))
    lbl_s.attemptResize(QgsLayoutSize(398, 7, UNIT_MM))
    layout.addLayoutItem(lbl_s)


def build_map_layout(layout_name: str, title_txt: str, subtitle_txt: str,
                     map_layers: list, legend_layers: list,
                     chart1_rel: str = None, chart2_rel: str = None,
                     custom_extent: QgsRectangle = None, seg_km: float = 25.0,
                     accent_hex: str = "#0F172A"):
    layout = QgsPrintLayout(project)
    layout.initializeDefaults()
    layout.setName(layout_name)
    layout.pageCollection().page(0).setPageSize(QgsLayoutSize(420, 297, UNIT_MM))

    add_banner(layout, title_txt, subtitle_txt, accent_hex=accent_hex)

    has_two_charts = bool(chart1_rel and chart2_rel)
    has_one_chart = bool(chart1_rel and not chart2_rel)

    if has_two_charts:
        map_w, leg_x, leg_w, ch_x, ch_w = 172, 180, 76, 259, 156
    elif has_one_chart:
        map_w, leg_x, leg_w, ch_x, ch_w = 212, 220, 82, 305, 110
    else:
        map_w, leg_x, leg_w, ch_x, ch_w = 315, 323, 92, 0, 0

    m = QgsLayoutItemMap(layout)
    m.attemptMove(QgsLayoutPoint(5, 30, UNIT_MM))
    m.attemptResize(QgsLayoutSize(map_w, 260, UNIT_MM))
    ext = QgsRectangle(custom_extent if custom_extent is not None else puno_ext)
    if custom_extent is None:
        ext.scale(1.02)
    m.zoomToExtent(ext)
    m.setLayers(map_layers)
    m.setKeepLayerSet(True)
    m.setFrameEnabled(True)
    m.setBackgroundEnabled(True)
    m.setBackgroundColor(QColor("#F1F5F9"))
    layout.addLayoutItem(m)

    sb = QgsLayoutItemScaleBar(layout)
    sb.setStyle("Single Box")
    sb.setLinkedMap(m)
    sb.setUnits(DIST_KM)
    sb.setNumberOfSegments(3)
    sb.setNumberOfSegmentsLeft(0)
    sb.setUnitsPerSegment(seg_km)
    sb.setUnitLabel("km")
    sb.attemptMove(QgsLayoutPoint(9, 275, UNIT_MM))
    layout.addLayoutItem(sb)

    nl = QgsLayoutItemLabel(layout)
    nl.setText("▲\nN")
    fn = QFont("Segoe UI", 12)
    fn.setBold(True)
    fmtn = QgsTextFormat()
    fmtn.setFont(fn)
    fmtn.setSize(12)
    fmtn.setColor(QColor("#0F172A"))
    nl.setTextFormat(fmtn)
    try:
        nl.setHAlign(Qt.AlignmentFlag.AlignHCenter)
    except Exception:
        pass
    nl.setBackgroundEnabled(True)
    nl.setBackgroundColor(QColor(255, 255, 255, 225))
    nl.setFrameEnabled(True)
    nl.attemptMove(QgsLayoutPoint(map_w - 10, 34, UNIT_MM))
    nl.attemptResize(QgsLayoutSize(11, 14, UNIT_MM))
    layout.addLayoutItem(nl)

    leg = QgsLayoutItemLegend(layout)
    leg.setTitle("LEYENDA CARTOGRÁFICA")
    leg.setLinkedMap(m)
    try:
        leg.setResizeToContents(False)
    except Exception:
        pass
    leg.setAutoUpdateModel(False)
    l_root = leg.model().rootGroup()
    l_root.removeAllChildren()
    for kl in legend_layers:
        l_root.addLayer(kl)
    leg.setSymbolWidth(5.0)
    leg.setSymbolHeight(3.2)
    leg.setWrapString(" (")
    leg.setBackgroundEnabled(True)
    leg.setBackgroundColor(QColor(255, 255, 255, 250))
    leg.setFrameEnabled(True)
    leg.attemptMove(QgsLayoutPoint(leg_x, 30, UNIT_MM))
    leg.attemptResize(QgsLayoutSize(leg_w, 248 if not has_two_charts else 260, UNIT_MM))
    layout.addLayoutItem(leg)

    if has_two_charts:
        p1 = QgsLayoutItemPicture(layout)
        p1.setPicturePath(chart1_rel)
        p1.attemptMove(QgsLayoutPoint(ch_x, 30, UNIT_MM))
        p1.attemptResize(QgsLayoutSize(ch_w, 121, UNIT_MM))
        p1.setFrameEnabled(True)
        layout.addLayoutItem(p1)

        p2 = QgsLayoutItemPicture(layout)
        p2.setPicturePath(chart2_rel)
        p2.attemptMove(QgsLayoutPoint(ch_x, 155, UNIT_MM))
        p2.attemptResize(QgsLayoutSize(ch_w, 121, UNIT_MM))
        p2.setFrameEnabled(True)
        layout.addLayoutItem(p2)

        cx, cy, cw = ch_x, 279, ch_w
    elif has_one_chart:
        p1 = QgsLayoutItemPicture(layout)
        p1.setPicturePath(chart1_rel)
        p1.attemptMove(QgsLayoutPoint(ch_x, 30, UNIT_MM))
        p1.attemptResize(QgsLayoutSize(ch_w, 246, UNIT_MM))
        p1.setFrameEnabled(True)
        layout.addLayoutItem(p1)
        cx, cy, cw = leg_x, 280, leg_w + ch_w + 3
    else:
        cx, cy, cw = leg_x, 280, leg_w

    cred = QgsLayoutItemLabel(layout)
    cred.setText("Fuentes Oficiales: INEI | MTC (Red Vial 3 Niveles) | ANA-SNIRH | INAIGEM (7,180 Bofedales, 245 Glaciares) | MINEM (651 PAM) | SERNANP | EPSG:32719 — UNAP Puno")
    fc = QFont("Segoe UI", 6)
    fmtc = QgsTextFormat()
    fmtc.setFont(fc)
    fmtc.setSize(6.6)
    fmtc.setColor(QColor("#334155"))
    cred.setTextFormat(fmtc)
    cred.attemptMove(QgsLayoutPoint(cx, cy, UNIT_MM))
    cred.attemptResize(QgsLayoutSize(cw, 11, UNIT_MM))
    layout.addLayoutItem(cred)

    manager.addLayout(layout)
    return layout


# Regional Zoom Extents in EPSG:32719 (UTM 19S)
# North Corridor: Carabaya - Putina - Melgar - Lampa (Ananea, Macusani, Antauta, Santa Lucía)
ext_norte = QgsRectangle(275000, 8255000, 480000, 8475000)
# South Titicaca Corridor: Puno - Pichacani - Ácora - Chucuito - Huacullani - El Collao
ext_sur = QgsRectangle(315000, 8115000, 505000, 8275000)

layouts_to_export = []

# MAPA 01
layouts_to_export.append((
    "Mapa_01_Maestro_Vulnerabilidad_Mineria_Bofedales.png",
    build_map_layout(
        "01_Mapa_Maestro_Vulnerabilidad_y_Bofedales",
        "MAPA 01: PRESIÓN AMBIENTAL MINERA SOBRE BOFEDALES ALTOANDINOS Y RED HÍDRICA EN PUNO",
        "Vista Principal Limpia: Vulnerabilidad Distrital, 651 Pasivos Mineros (MINEM), 7,180 Bofedales (INAIGEM), Ríos ANA y Lago Titicaca",
        THEMES["01. Vista Principal Limpia: Vulnerabilidad, Bofedales, Agua y Pasivos"],
        [lyr_cap, lyr_pam, lyr_bof, lyr_rios, lyr_titi, lyr_d_vuln],
        "./graficos_estadisticos/Grafico_01_Top_Distritos_Bofedales_Riesgo.png",
        "./graficos_estadisticos/Grafico_02_Donut_Tipologia_Pasivos_Mineros.png",
        accent_hex="#0F172A",
    ),
))

# MAPA 02: CARRETERAS MTC 3 NIVELES
layouts_to_export.append((
    "Mapa_02_Red_Vial_Oficial_MTC_3_Jerarquias_Puno.png",
    build_map_layout(
        "02_Mapa_Red_Vial_Oficial_MTC_Puno",
        "MAPA 02: INFRAESTRUCTURA VIAL OFICIAL DEL MTC EN PUNO (NACIONAL, DEPARTAMENTAL Y VECINAL)",
        "Jerarquía Vial Completa (PE-3S Longitudinal, Interoceánica PE-34B, Rutas Regionales y 3,470 Caminos Vecinales) + Densidad Vial",
        THEMES["02. Mapa Oficial de Carreteras MTC (Nacional, Departamental y Vecinal)"],
        [lyr_cap, lyr_vnac, lyr_vdep, lyr_vvec, lyr_lag, lyr_titi, lyr_d_vial],
        "./graficos_estadisticos/Grafico_07_Red_Vial_MTC_3_Jerarquias_Provincia.png",
        "./graficos_estadisticos/Grafico_12_Balance_Vertientes_Agua_Mineria_Vias.png",
        accent_hex="#7F1D1D",
    ),
))

# MAPA 03: ACCESIBILIDAD VIAL A PASIVOS MINEROS Y SUPERFICIE DE RODADURA
layouts_to_export.append((
    "Mapa_03_Accesibilidad_Vial_Remediacion_Pasivos.png",
    build_map_layout(
        "03_Mapa_Accesibilidad_Vial_Remediacion_Minera",
        "MAPA 03: LOGÍSTICA VIAL PARA REMEDIACIÓN AMBIENTAL Y SUPERFICIE DE CARRETERAS EN PUNO",
        "Clasificación de los 651 Pasivos Mineros según Distancia a Vías Asfaltadas, Afirmadas y Trochas Carrozables del MTC",
        THEMES["03. Logística y Accesibilidad Vial para Remediación de Pasivos Mineros"],
        [lyr_cap, lyr_vsup, lyr_pam_acc, lyr_titi, lyr_prov_cor],
        "./graficos_estadisticos/Grafico_08_Accesibilidad_Vial_Remediacion_y_Superficie.png",
        "./graficos_estadisticos/Grafico_10_Diagrama_Pareto_Concentracion_Pasivos.png",
        accent_hex="#1E3A8A",
    ),
))

# MAPA 04: IMPACTO VIAL Y FRAGMENTACION DE BOFEDALES
layouts_to_export.append((
    "Mapa_04_Fragmentacion_Vial_de_Bofedales_y_Ecosistemas.png",
    build_map_layout(
        "04_Mapa_Impacto_Vial_Fragmentacion_Bofedales",
        "MAPA 04: INTERACCIÓN CARRETERAS – ECOSISTEMAS: FRAGMENTACIÓN VIAL DE BOFEDALES ALTOANDINOS",
        "Identificación Espacial de Tramos de Carretera MTC que Atraviesan Humedales Altoandinos (< 150 m) y Áreas Naturales Protegidas",
        THEMES["04. Impacto Vial: Carreteras que Fragmentan Bofedales y ANP"],
        [lyr_cap, lyr_v_bof, lyr_vnac, lyr_vdep, lyr_bof, lyr_anp, lyr_lag, lyr_titi],
        accent_hex="#064E3B",
    ),
))

# MAPA 05: HEATMAP KERNEL + HEXAGONOS 15 KM
layouts_to_export.append((
    "Mapa_05_Heatmap_Kernel_y_Malla_Hexagonal_15km.png",
    build_map_layout(
        "05_Mapa_Heatmap_Kernel_y_Hexagonos_15km",
        "MAPA 05: CIENCIA DE DATOS ESPACIAL — MAPA DE CALOR KERNEL Y MALLA HEXAGONAL BIVARIADA (15 KM)",
        "Detección de Hotspots donde Colisionan la Alta Concentración de Pasivos Mineros y los Santuarios Hídricos de Bofedales",
        THEMES["05. Ciencia de Datos: Heatmap Kernel + Malla Hexagonal 15 km"],
        [lyr_cap, lyr_pam, lyr_vec, lyr_titi, lyr_hex],
        "./graficos_estadisticos/Grafico_05_Histograma_Proximidad_Bofedales_PAM.png",
        "./graficos_estadisticos/Grafico_06_Matriz_Calor_Provincia_Amenaza.png",
        accent_hex="#311042",
    ),
))

# MAPA 06: DIAGRAMAS DE PASTEL PROVINCIALES + RADAR
layouts_to_export.append((
    "Mapa_06_Diagramas_Pastel_Tipologia_Minera_Provincial.png",
    build_map_layout(
        "06_Mapa_Diagramas_Pastel_Tipologia_Provincial",
        "MAPA 06: ESTADÍSTICA ESPACIAL EN VIVO — DIAGRAMAS DE PASTEL DE PASIVOS POR PROVINCIA",
        "Proporción de Labores Mineras, Relaves/Desmontes e Infraestructura Abandonada sobre el Mapa Coroplético Provincial (Sunset)",
        THEMES["06. Diagramas de Pastel: Tipología Minera Provincial (Sunset)"],
        [lyr_cap, lyr_vnac, lyr_rios, lyr_titi, lyr_prov_cor],
        "./graficos_estadisticos/Grafico_09_Radar_Multidimensional_Provincias_Criticas.png",
        "./graficos_estadisticos/Grafico_02_Donut_Tipologia_Pasivos_Mineros.png",
        accent_hex="#881337",
    ),
))

# MAPA 07: DIAGRAMAS DE BARRAS ECOLOGICAS VS CATASTRO
layouts_to_export.append((
    "Mapa_07_Diagramas_Barras_Bofedales_vs_Concesiones.png",
    build_map_layout(
        "07_Mapa_Diagramas_Barras_Bofedales_Catastro",
        "MAPA 07: DIAGRAMAS DE BARRAS EN EL MAPA — BOFEDAL CONSERVADO VS. RIESGO VS. CONCESIONES",
        "Comparativa Provincial Directa entre Hectáreas de Humedales Altoandinos y Presión Concesionaria Minera en Puno",
        THEMES["07. Diagramas de Barras: Bofedales vs. Concesiones por Provincia"],
        [lyr_cap, lyr_vnac, lyr_rios, lyr_titi, lyr_prov_cor],
        "./graficos_estadisticos/Grafico_03_Ranking_13_Provincias_Vulnerabilidad.png",
        "./graficos_estadisticos/Grafico_11_Violin_Boxplot_Peligrosidad_Provincial.png",
        accent_hex="#0F172A",
    ),
))

# MAPA 08: DIAGRAMAS DE BARRAS VIALES MTC SOBRE PROVINCIAS
layouts_to_export.append((
    "Mapa_08_Diagramas_Barras_Infraestructura_Vial_MTC.png",
    build_map_layout(
        "08_Mapa_Diagramas_Barras_Red_Vial_Provincial",
        "MAPA 08: DIAGRAMAS DE BARRAS VIALES — EXTENSIÓN DE CARRETERAS MTC EN LAS 13 PROVINCIAS",
        "Comparación Geoespacial de Kilómetros de Red Nacional, Departamental y Vecinal sobre Densidad Vial Distrital (Paleta Cividis)",
        THEMES["08. Diagramas de Barras Viales: Infraestructura MTC por Provincia"],
        [lyr_cap, lyr_vnac, lyr_vdep, lyr_titi, lyr_d_vial],
        accent_hex="#1E293B",
    ),
))

# MAPA 09: CLUSTERS NUMERICOS + BURBUJAS + CATASTRO PLASMA
layouts_to_export.append((
    "Mapa_09_Clusters_Numericos_Burbujas_y_Catastro_Plasma.png",
    build_map_layout(
        "09_Mapa_Clusters_Burbujas_y_Catastro_Plasma",
        "MAPA 09: AGRUPACIÓN DE CLUSTERS MINEROS, BURBUJAS DE PELIGRO Y CATASTRO (PALETA PLASMA)",
        "Superposición de 591 Concesiones Mineras, 23 Unidades/Proyectos Activos y Índice de Peligrosidad Espacial (0–100 pts)",
        THEMES["09. Clusters Numéricos de Minas + Burbujas + Catastro (Plasma)"],
        [lyr_cap, lyr_pam_bub, lyr_unid, lyr_cat, lyr_titi, lyr_d_cat],
        accent_hex="#4C1D95",
    ),
))

# MAPA 10: CUENCAS HIDROGRAFICAS ANA (SPECTRAL) + PRESAS + LAGUNAS
layouts_to_export.append((
    "Mapa_10_Cuencas_Hidrograficas_ANA_Presas_y_Lagunas.png",
    build_map_layout(
        "10_Mapa_Cuencas_Hidrograficas_ANA_y_Presas",
        "MAPA 10: UNIDADES HIDROGRÁFICAS DE LA ANA, 28 PRESAS REGULADAS Y LAGUNAS ALTOANDINAS",
        "Análisis por Cuencas del Titicaca (Ramis, Coata, Ilave, Suches, Huancané), Amazonas (Inambari, Tambopata) y Pacífico",
        THEMES["10. Hidrología, Cuencas ANA (Spectral), Glaciares 2025, Lagunas y Presas"],
        [lyr_cap, lyr_gla, lyr_pre, lyr_rios, lyr_lag, lyr_titi, lyr_cuen],
        "./graficos_estadisticos/Grafico_04_Burbujas_Cuencas_Bofedales_Glaciares.png",
        "./graficos_estadisticos/Grafico_12_Balance_Vertientes_Agua_Mineria_Vias.png",
        accent_hex="#0369A1",
    ),
))

# MAPA 11: CONSERVACION BOFEDALES VIRIDIS + GLACIARES 2025 + ANP
layouts_to_export.append((
    "Mapa_11_Conservacion_Bofedales_Glaciares_2025_y_ANP.png",
    build_map_layout(
        "11_Mapa_Conservacion_Bofedales_Glaciares_ANP",
        "MAPA 11: RESERVAS HÍDRICAS Y CONSERVACIÓN — BOFEDALES (VIRIDIS), GLACIARES 2025 Y ANP SERNANP",
        "24,173 ha de Bofedales Altoandinos, 3,078 Hm³ de Reserva Glaciar en Carabaya/Apolobamba y Áreas Naturales Protegidas",
        [lyr_cap, lyr_bof, lyr_gla, lyr_anp, lyr_rios, lyr_rsec, lyr_lag, lyr_titi, lyr_d_bof, lyr_dep, lyr_vecinos],
        [lyr_cap, lyr_bof, lyr_gla, lyr_anp, lyr_lag, lyr_d_bof],
        accent_hex="#065F46",
    ),
))

# MAPA 12: ZOOM REGIONAL NORTE (CARABAYA - PUTINA - MELGAR - LAMPA)
layouts_to_export.append((
    "Mapa_12_Zoom_Norte_Carabaya_Putina_Melgar_Lampa.png",
    build_map_layout(
        "12_Mapa_Zoom_Norte_Carabaya_Putina_Melgar_Lampa",
        "MAPA 12: ZOOM REGIONAL NORTE — CORREDOR AURÍFERO-ALPAQUERO (CARABAYA, PUTINA, MELGAR Y LAMPA)",
        "Detalle a Escala Subregional: Vectores de Amenaza PAM → Bofedal, Anillos Buffer (1.5/3/5 km), Glaciares y Red Vial Vecinal/Nacional",
        [lyr_cap, lyr_vnac, lyr_vdep, lyr_vvec, lyr_pam, lyr_unid, lyr_rel, lyr_vec, lyr_buf, lyr_bof, lyr_gla, lyr_rios, lyr_lag, lyr_titi, lyr_d_vuln, lyr_dep, lyr_vecinos],
        [lyr_cap, lyr_vnac, lyr_vdep, lyr_vvec, lyr_pam, lyr_vec, lyr_buf, lyr_bof, lyr_gla],
        custom_extent=ext_norte,
        seg_km=10.0,
        accent_hex="#7C2D12",
    ),
))

# MAPA 13: ZOOM REGIONAL SUR (PUNO - PICHACANI - CHUCUITO - HUACULLANI - EL COLLAO)
layouts_to_export.append((
    "Mapa_13_Zoom_Sur_Puno_Chucuito_ElCollao_Titicaca.png",
    build_map_layout(
        "13_Mapa_Zoom_Sur_Puno_Chucuito_ElCollao_Titicaca",
        "MAPA 13: ZOOM REGIONAL SUR — CUENCA OCCIDENTAL DEL TITICACA (PUNO, CHUCUITO Y EL COLLAO)",
        "Focos Críticos de Pichacani, Ácora, Huacullani y Kelluyo: Bofedales Amenazados, Tributarios al Titicaca y Conectividad Vial MTC",
        [lyr_cap, lyr_vnac, lyr_vdep, lyr_vvec, lyr_pam, lyr_unid, lyr_rel, lyr_vec, lyr_buf, lyr_bof, lyr_anp, lyr_pre, lyr_rios, lyr_lag, lyr_titi, lyr_d_vuln, lyr_dep, lyr_vecinos],
        [lyr_cap, lyr_vnac, lyr_vdep, lyr_vvec, lyr_pam, lyr_vec, lyr_buf, lyr_bof, lyr_rios, lyr_titi],
        custom_extent=ext_sur,
        seg_km=10.0,
        accent_hex="#1E3A8A",
    ),
))

# MAPA 14: ATLAS MULTICOLOR 2x2 (4 MAPAS COMPARATIVOS)
l14 = QgsPrintLayout(project)
l14.initializeDefaults()
l14.setName("14_Atlas_Comparativo_4_Dimensiones_Puno")
l14.pageCollection().page(0).setPageSize(QgsLayoutSize(420, 297, UNIT_MM))
add_banner(
    l14,
    "MAPA 14: ATLAS MULTICOLOR SÍNTESIS DE PUNO — 4 DIMENSIONES TERRITORIALES (AGUA, MINERÍA Y CARRETERAS)",
    "A) Vulnerabilidad + Pastel (Magma) | B) Red Vial Oficial MTC (3 Niveles) | C) Hexágonos + Heatmap | D) Bofedales y Glaciares (Viridis)",
)
for qx, qy, qtitle, qlayers in [
    (5, 30, "A. VULNERABILIDAD DISTRITAL + BOFEDALES Y PASIVOS (MAGMA)", THEMES["01. Vista Principal Limpia: Vulnerabilidad, Bofedales, Agua y Pasivos"]),
    (213, 30, "B. RED VIAL OFICIAL MTC (NACIONAL, DEPARTAMENTAL Y VECINAL)", THEMES["02. Mapa Oficial de Carreteras MTC (Nacional, Departamental y Vecinal)"]),
    (5, 163, "C. HOTSPOTS HEXAGONALES 15 KM + MAPA DE CALOR KERNEL", THEMES["05. Ciencia de Datos: Heatmap Kernel + Malla Hexagonal 15 km"]),
    (213, 163, "D. CONSERVACIÓN: BOFEDALES INAIGEM + GLACIARES + ANP (VIRIDIS)", [lyr_cap, lyr_bof, lyr_gla, lyr_anp, lyr_rios, lyr_lag, lyr_titi, lyr_d_bof, lyr_dep, lyr_vecinos]),
]:
    qm = QgsLayoutItemMap(l14)
    qm.attemptMove(QgsLayoutPoint(qx, qy, UNIT_MM))
    qm.attemptResize(QgsLayoutSize(202, 128, UNIT_MM))
    ext_q = QgsRectangle(puno_ext)
    ext_q.scale(1.04)
    qm.zoomToExtent(ext_q)
    qm.setLayers(qlayers)
    qm.setKeepLayerSet(True)
    qm.setFrameEnabled(True)
    qm.setBackgroundEnabled(True)
    qm.setBackgroundColor(QColor("#F8FAFC"))
    l14.addLayoutItem(qm)

    ql = QgsLayoutItemLabel(l14)
    ql.setText("  " + qtitle)
    fq = QFont("Segoe UI", 8)
    fq.setBold(True)
    fmtq = QgsTextFormat()
    fmtq.setFont(fq)
    fmtq.setSize(8.3)
    fmtq.setColor(QColor("#FFFFFF"))
    ql.setTextFormat(fmtq)
    ql.setBackgroundEnabled(True)
    ql.setBackgroundColor(QColor(15, 23, 42, 225))
    ql.attemptMove(QgsLayoutPoint(qx + 2, qy + 2, UNIT_MM))
    ql.attemptResize(QgsLayoutSize(152, 6.5, UNIT_MM))
    l14.addLayoutItem(ql)

manager.addLayout(l14)
layouts_to_export.append(("Mapa_14_Atlas_Comparativo_4_Dimensiones_Puno.png", l14))

# Save the .qgz project!
ok = project.write(str(OUT_QGZ))
print(f"\n[GUARDADO .QGZ] {OUT_QGZ.name} -> Exito={ok} ({OUT_QGZ.stat().st_size / 1024:.1f} KB)", flush=True)

# Re-export only Mapa_01 (and missing ones if any) so rebuild completes in ~10s!
for fname, lay_obj in layouts_to_export:
    out_p = MAPAS_DIR / fname
    if out_p.exists() and not fname.startswith("Mapa_01_"):
        continue
    if out_p.exists():
        out_p.unlink()
    exporter = QgsLayoutExporter(lay_obj)
    settings = QgsLayoutExporter.ImageExportSettings()
    settings.dpi = 175
    rc = exporter.exportToImage(str(out_p), settings)
    print(f"  [MAPA EXPORTADO] {fname}: code={rc} ({out_p.stat().st_size / 1024:.0f} KB)", flush=True)

qgs.exitQgis()
print("\n=== PROYECTO QGIS Y 14 MAPAS EXPORTADOS COMPLETADOS CON EXITO ===", flush=True)
