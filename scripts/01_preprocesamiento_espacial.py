# -*- coding: utf-8 -*-
"""
PROYECTO FINAL - CIENCIA DE DATOS GEOESPACIAL (UNAP - PUNO)
Script 01: Preprocesamiento Espacial Completo (24 Capas GPKG) + 12 Gráficos Estadísticos Distintos (300 DPI)
Fuentes Oficiales:
 - INEI (Límites Departamentales, Provinciales y 108 Distritos de Puno)
 - MTC / OEFA (Red Vial Nacional, Red Vial Departamental y Red Vial Vecinal de Puno)
 - ANA - SNIRH (Lago Titicaca, 23 Unidades Hidrográficas, Ríos Principales, Quebradas IGN, 28 Presas, Lagunas)
 - INAIGEM (Inventario 2023 de 7,180 Bofedales Altoandinos + Inventario 2025 de 245 Glaciares)
 - MINEM / OSINERGMIN (651 Pasivos Ambientales Mineros, Relaveras, Plantas, Unidades Activas y Catastro Minero)
 - SERNANP (Áreas Naturales Protegidas en Puno)
CRS Oficial: EPSG:32719 (WGS 84 / UTM Zona 19S)
"""

import json
import math
import os
import shutil
import warnings
from pathlib import Path

os.environ["MPLCONFIGDIR"] = r"C:\Users\choqu\.gemini\antigravity\brain\5c3b1bbc-e96d-4a51-97d0-6ed9342b889c\scratch\mpl_cache"
Path(os.environ["MPLCONFIGDIR"]).mkdir(parents=True, exist_ok=True)

import geopandas as gpd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from shapely.geometry import LineString, MultiLineString, MultiPolygon, Point, Polygon
from shapely.ops import unary_union

warnings.filterwarnings("ignore")

BASE_DIR = Path(r"D:\UNAP\2026\2026-II\Ciencia de datos\PROYECTO FINAL")
RAW_DIR = BASE_DIR / "datos_crudos"
CAPAS_DIR = BASE_DIR / "capas_geoespaciales"
GRAF_DIR = BASE_DIR / "graficos_estadisticos"
RES_DIR = BASE_DIR / "resultados_estadisticos"

# Clean previous charts folder so numbering Grafico_01..Grafico_12 is 100% tidy
if GRAF_DIR.exists():
    shutil.rmtree(GRAF_DIR)
old_sample_dir = BASE_DIR / "mapas_exportados_muestra"
if old_sample_dir.exists():
    shutil.rmtree(old_sample_dir)

for d in (CAPAS_DIR, GRAF_DIR, RES_DIR):
    d.mkdir(parents=True, exist_ok=True)

GPKG_PATH = CAPAS_DIR / "PUNO_MINERIA_BOFEDALES_AGUA.gpkg"
if GPKG_PATH.exists():
    GPKG_PATH.unlink()

CRS_UTM = "EPSG:32719"


def load_gj_utm(filename: str) -> gpd.GeoDataFrame:
    gdf = gpd.read_file(RAW_DIR / filename)
    if gdf.crs is None:
        gdf = gdf.set_crs("EPSG:4326")
    gdf = gdf[gdf.geometry.notnull() & ~gdf.geometry.is_empty].copy()
    gdf["geometry"] = gdf.geometry.make_valid()
    return gdf.to_crs(CRS_UTM)


def extract_homogeneous_geom(geom):
    if geom is None or geom.is_empty:
        return geom
    if geom.geom_type == "GeometryCollection":
        polys = [g for g in geom.geoms if g.geom_type in ("Polygon", "MultiPolygon") and not g.is_empty]
        if polys:
            return unary_union(polys)
        lines = [g for g in geom.geoms if g.geom_type in ("LineString", "MultiLineString") and not g.is_empty]
        if lines:
            return unary_union(lines)
        pts = [g for g in geom.geoms if g.geom_type in ("Point", "MultiPoint") and not g.is_empty]
        if pts:
            return pts[0]
    return geom


def save_layer(gdf: gpd.GeoDataFrame, layer_name: str):
    gdf = gdf[gdf.geometry.notnull() & ~gdf.geometry.is_empty].copy()
    gdf["geometry"] = gdf.geometry.apply(extract_homogeneous_geom)
    gdf = gdf[gdf.geometry.notnull() & ~gdf.geometry.is_empty].copy()
    gtypes = set(gdf.geom_type.unique())
    if gtypes <= {"Polygon", "MultiPolygon"} and len(gtypes) > 1:
        gdf["geometry"] = gdf.geometry.apply(lambda g: MultiPolygon([g]) if g.geom_type == "Polygon" else g)
    elif gtypes <= {"LineString", "MultiLineString"} and len(gtypes) > 1:
        gdf["geometry"] = gdf.geometry.apply(lambda g: MultiLineString([g]) if g.geom_type == "LineString" else g)
    for col in gdf.columns:
        if col == "geometry":
            continue
        if gdf[col].dtype == "object":
            gdf[col] = gdf[col].astype(str).replace({"None": "", "nan": ""})
    gdf.to_file(GPKG_PATH, layer=layer_name, driver="GPKG")
    print(f"  [GPKG] {layer_name}: {len(gdf)} entidades ({gdf.geom_type.unique().tolist()})", flush=True)


print("=== 1. LIMITES POLITICO-ADMINISTRATIVOS (INEI) ===", flush=True)
peru_dep = load_gj_utm("inei_peru_departamentos.geojson")
puno_dep_raw = peru_dep[peru_dep["NOMBDEP"].str.upper() == "PUNO"].copy()
puno_bbox_poly = Polygon([
    (puno_dep_raw.total_bounds[0] - 80000, puno_dep_raw.total_bounds[1] - 80000),
    (puno_dep_raw.total_bounds[2] + 80000, puno_dep_raw.total_bounds[1] - 80000),
    (puno_dep_raw.total_bounds[2] + 80000, puno_dep_raw.total_bounds[3] + 80000),
    (puno_dep_raw.total_bounds[0] - 80000, puno_dep_raw.total_bounds[3] + 80000),
])
vecinos_dep = peru_dep[
    (peru_dep["NOMBDEP"].str.upper() != "PUNO") & (peru_dep.intersects(puno_bbox_poly))
][["NOMBDEP", "HECTARES", "geometry"]].copy()
save_layer(vecinos_dep, "contexto_departamentos_vecinos")

dist = load_gj_utm("inei_puno_distritos.geojson")
dist["NOMBDIST"] = dist["NOMBDIST"].str.strip().str.upper()
dist["NOMBPROV"] = dist["NOMBPROV"].str.strip().str.upper()
dist["area_km2"] = (dist.geometry.area / 1e6).round(2)

prov = dist.dissolve(by="NOMBPROV", as_index=False)[["NOMBPROV", "IDPROV", "geometry"]].copy()
prov["area_km2"] = (prov.geometry.area / 1e6).round(2)
prov["num_distritos"] = prov["NOMBPROV"].map(dist.groupby("NOMBPROV")["IDDIST"].count()).fillna(0).astype(int)

puno_dep_clean = dist.dissolve()[["NOMBDEP", "geometry"]].copy()
puno_dep_clean["NOMBDEP"] = "PUNO"
puno_dep_clean["area_km2"] = (puno_dep_clean.geometry.area / 1e6).round(2)
puno_poly = unary_union(puno_dep_clean.geometry).buffer(0)
save_layer(puno_dep_clean, "limite_departamental_puno")


print("\n=== 2. RED VIAL OFICIAL MTC (NACIONAL, DEPARTAMENTAL Y VECINAL) ===", flush=True)
def norm_superficie(val: str) -> str:
    v = str(val).upper().strip()
    if any(k in v for k in ["PAV", "ASF", "CARPETA", "CONCRETO"]):
        return "1. Pavimentada / Asfaltada"
    if "AFIRM" in v and "SIN" not in v:
        return "2. Afirmada"
    if any(k in v for k in ["SIN AFIRM", "TROCHA"]):
        return "3. Trocha Carrozable / Sin Afirmar"
    return "4. En Proyecto / Otra"


v_nac = load_gj_utm("mtc_red_vial_nacional_puno.json")
v_nac = v_nac[v_nac.intersects(puno_poly)].copy()
v_nac["geometry"] = v_nac.geometry.intersection(puno_poly)
v_nac = v_nac[~v_nac.geometry.is_empty].copy()
v_nac["codigo_ruta"] = v_nac["CCODRUTA"].fillna("PE-3S").astype(str).str.strip()
v_nac["nombre_tramo"] = v_nac["CNOMRUTA"].fillna(v_nac["CCLASIFICADO"]).fillna("Red Vial Nacional").astype(str).str.strip()
v_nac["superficie_std"] = v_nac["CSUPERFICIE"].apply(norm_superficie)
v_nac["estado_via"] = v_nac["CESTADO"].fillna("Bueno").astype(str).str.strip()
v_nac["jerarquia_vial"] = "1. Red Vial Nacional (MTC)"
v_nac["long_km"] = (v_nac.geometry.length / 1000.0).round(3)
v_nac = v_nac[v_nac["long_km"] > 0.05][["codigo_ruta", "nombre_tramo", "jerarquia_vial", "superficie_std", "estado_via", "long_km", "geometry"]].copy()
save_layer(v_nac, "red_vial_nacional_mtc")

v_dep = load_gj_utm("mtc_red_vial_departamental_puno.json")
v_dep = v_dep[v_dep.intersects(puno_poly)].copy()
v_dep["geometry"] = v_dep.geometry.intersection(puno_poly)
v_dep = v_dep[~v_dep.geometry.is_empty].copy()
v_dep["codigo_ruta"] = v_dep["RUTA"].fillna(v_dep["COD_CARRE"]).fillna("PU-100").astype(str).str.strip()
v_dep["nombre_tramo"] = v_dep["TRAMOS"].fillna("Vía Departamental Puno").astype(str).str.strip()
v_dep["superficie_std"] = v_dep["SUPERFICIE"].apply(norm_superficie)
v_dep["estado_via"] = v_dep["ESTADO"].fillna("Regular").astype(str).str.strip()
v_dep["jerarquia_vial"] = "2. Red Vial Departamental (MTC)"
v_dep["long_km"] = (v_dep.geometry.length / 1000.0).round(3)
v_dep = v_dep[v_dep["long_km"] > 0.05][["codigo_ruta", "nombre_tramo", "jerarquia_vial", "superficie_std", "estado_via", "long_km", "geometry"]].copy()
save_layer(v_dep, "red_vial_departamental_mtc")

v_vec = load_gj_utm("mtc_red_vial_vecinal_puno.json")
v_vec = v_vec[v_vec.intersects(puno_poly)].copy()
v_vec["geometry"] = v_vec.geometry.intersection(puno_poly)
v_vec = v_vec[~v_vec.geometry.is_empty].copy()
v_vec["codigo_ruta"] = v_vec["RUTA"].fillna("PU-VEC").astype(str).str.strip()
v_vec["nombre_tramo"] = v_vec["TRAMOS"].fillna("Camino Vecinal Altoandino").astype(str).str.strip()
v_vec["superficie_std"] = v_vec["SUPERFICIE"].apply(norm_superficie)
v_vec["estado_via"] = v_vec["ESTADO"].fillna("Regular").astype(str).str.strip()
v_vec["jerarquia_vial"] = "3. Red Vial Vecinal / Trochas (MTC)"
v_vec["long_km"] = (v_vec.geometry.length / 1000.0).round(3)
v_vec = v_vec[v_vec["long_km"] > 0.05][["codigo_ruta", "nombre_tramo", "jerarquia_vial", "superficie_std", "estado_via", "long_km", "geometry"]].copy()
save_layer(v_vec, "red_vial_vecinal_mtc")

vias_mtc_all = gpd.GeoDataFrame(
    pd.concat([v_nac, v_dep, v_vec], ignore_index=True),
    geometry="geometry",
    crs=CRS_UTM,
)
save_layer(vias_mtc_all, "red_vial_integrada_mtc")
print(
    f"  Resumen Red Vial MTC en Puno: Nacional={v_nac['long_km'].sum():,.1f} km | "
    f"Departamental={v_dep['long_km'].sum():,.1f} km | Vecinal={v_vec['long_km'].sum():,.1f} km",
    flush=True,
)


print("\n=== 3. LAGO TITICACA, LAGUNAS ALTOANDINAS, CUENCAS Y RIOS (ANA / OEFA) ===", flush=True)
uh = load_gj_utm("ana_ONRH_Disponibilidad_Per_Capita_por_Unidad_Hidrografica_0.json")

titicaca = uh[uh["NOMBRE"].str.contains("Titicaca", case=False, na=False)].copy()
titi_geom = unary_union(titicaca.geometry).buffer(0)
titicaca_union = gpd.GeoDataFrame(
    [{"nombre": "Lago Titicaca (Sector Peruano / Binacional)", "tipo": "Lago Navegable Altoandino", "codigo_uh": "015-017"}],
    geometry=[titi_geom],
    crs=CRS_UTM,
)
titicaca_union["area_km2"] = (titicaca_union.geometry.area / 1e6).round(2)
save_layer(titicaca_union, "lago_titicaca")

# Andean Lagoons (Laguna Arapa, Lagunillas, Umayo, Saracocha, Ananta, Suches, etc.)
lag_raw = load_gj_utm("ana_oefa_lagunas_puno.json")
lag = lag_raw[lag_raw.intersects(puno_poly)].copy()
lag["geometry"] = lag.geometry.intersection(puno_poly).difference(titi_geom.buffer(150))
lag = lag[~lag.geometry.is_empty].copy()
lag["area_ha"] = (lag.geometry.area / 1e4).round(2)
lag = lag[lag["area_ha"] >= 5.0].copy()  # Significant lagoons >= 5 ha for crisp rendering
lag["nombre_lag"] = lag["NOMBRE"].fillna("").astype(str).str.strip()
lag["clase_laguna"] = np.where(lag["area_ha"] >= 500, "Gran Laguna Altoandina (> 500 ha)", "Laguna / Cocha Altoandina (5 – 500 ha)")
lag = lag[["nombre_lag", "clase_laguna", "area_ha", "geometry"]].reset_index(drop=True)
save_layer(lag, "lagunas_altoandinas_puno")

cuencas = uh[~uh["NOMBRE"].str.contains("Titicaca", case=False, na=False)].copy()
cuencas["geometry"] = cuencas.geometry.intersection(puno_poly)
cuencas = cuencas[~cuencas.geometry.is_empty & (cuencas.geometry.area > 5e6)].copy()
cuencas["area_puno_km2"] = (cuencas.geometry.area / 1e6).round(2)
cuencas["vertiente"] = np.where(
    cuencas["NOMB_UH_N1"].str.contains("Titicaca", case=False, na=False),
    "Vertiente del Titicaca",
    np.where(
        cuencas["NOMB_UH_N1"].str.contains("Amazonas", case=False, na=False),
        "Vertiente del Atlántico (Amazonas)",
        "Vertiente del Pacífico",
    ),
)
cuencas = cuencas[[
    "CODIGO", "NOMBRE", "NOMB_UH_N1", "vertiente", "RANGO", "DESCRIPCION", "area_puno_km2", "geometry"
]].rename(columns={
    "CODIGO": "codigo_uh",
    "NOMBRE": "nombre_cuenca",
    "NOMB_UH_N1": "region_hidro",
    "RANGO": "disp_per_capita",
    "DESCRIPCION": "estres_hidrico",
}).reset_index(drop=True)

rios_ana = load_gj_utm("ana_ONRH_Rios_Quebradas_RJ_056_2018_ANA_0.json")
rios_ana["geometry"] = rios_ana.geometry.intersection(puno_poly)
rios_ana = rios_ana[~rios_ana.geometry.is_empty].copy()
rios_ana["long_puno_km"] = (rios_ana.geometry.length / 1000.0).round(2)
rios_ana = rios_ana[rios_ana["long_puno_km"] > 0.2].copy()

rios_sec = load_gj_utm("ana_ONRH_Rios_Quebradas_Estudios_0.json")
rios_sec = rios_sec[rios_sec.intersects(puno_poly)].copy()
rios_sec["geometry"] = rios_sec.geometry.intersection(puno_poly)
rios_sec = rios_sec[~rios_sec.geometry.is_empty].copy()
rios_sec["long_km"] = (rios_sec.geometry.length / 1000.0).round(2)
rios_sec = rios_sec[rios_sec["long_km"] >= 2.5].copy()


print("\n=== 4. PASIVOS MINEROS, RELAVERAS, CATASTRO Y ACCESIBILIDAD VIAL (MINEM / MTC) ===", flush=True)
pam_raw = load_gj_utm("osinergmin_mineria_25.json")
pam = pam_raw[
    (pam_raw["DEPARTAMEN"].astype(str).str.strip().str.upper() == "PUNO") | pam_raw.within(puno_poly)
].copy()
pam["TIPO_COMPO"] = pam["TIPO_COMPO"].fillna("OTROS").str.strip().str.upper()
pam["DESCRIPCIO"] = pam["DESCRIPCIO"].fillna("NO DETERMINADO").str.strip().str.upper().replace({"": "NO DETERMINADO"})
pam["NOMBRE_EX_"] = pam["NOMBRE_EX_"].fillna("S/N").str.strip().str.upper()
pam["PROVINCIA"] = pam["PROVINCIA"].fillna("").str.strip().str.upper()
pam["DISTRITO"] = pam["DISTRITO"].fillna("").str.strip().str.upper()
pam["CUENCA"] = pam["CUENCA"].fillna("SIN DATO").str.strip().str.upper()


def classify_pam_group(row):
    tc = row["TIPO_COMPO"]
    desc = row["DESCRIPCIO"]
    if "RELAVE" in desc:
        return "1. Relaves Mineros (Riesgo Químico Extremo)"
    if tc == "RESIDUO MINERO" or "DESMONTE" in desc:
        return "2. Desmontes y Residuos Mineros"
    if "BOCAMINA" in desc:
        return "3. Bocaminas (Drenaje Ácido de Roca)"
    if tc == "LABOR MINERA":
        return "4. Otras Labores (Tajos, Chimeneas, Trincheras)"
    return "5. Infraestructura y Plantas Abandonadas"


pam["grupo_pasivo"] = pam.apply(classify_pam_group, axis=1)

relav = load_gj_utm("osinergmin_mineria_14.json")
relav = relav[relav.intersects(puno_poly)].copy()
relav["tipo_instalacion"] = "Relavera"
relav["nombre"] = relav["NOMBRE_D_1"].fillna("Relavera") + " (" + relav["NOMBRE_C_1"].fillna("") + ")"
relav["estado"] = relav["ESTADO_1"].fillna("Registrado")

benef = load_gj_utm("osinergmin_mineria_16.json")
benef = benef[benef.intersects(puno_poly)].copy()
benef["tipo_instalacion"] = "Planta de Beneficio (" + benef["SISTEMA"].fillna("Procesamiento") + ")"
benef["nombre"] = benef["TITULAR_1"].fillna("Planta Minera")
benef["estado"] = benef["SUSTANCIA_"].fillna("METÁLICA")

instalaciones_criticas = gpd.GeoDataFrame(
    pd.concat([
        relav[["nombre", "tipo_instalacion", "estado", "geometry"]],
        benef[["nombre", "tipo_instalacion", "estado", "geometry"]],
    ], ignore_index=True),
    geometry="geometry",
    crs=CRS_UTM,
)
instalaciones_criticas["area_ha"] = (instalaciones_criticas.geometry.area / 1e4).round(2)
save_layer(instalaciones_criticas, "relaveras_y_plantas_beneficio")

u_prod = load_gj_utm("osinergmin_mineria_5.json")
u_prod = u_prod[u_prod.within(puno_poly)].copy()
u_prod["categoria_min"] = "Unidad en Explotación"
u_prod["nombre_proy"] = u_prod["NOMBRE"].fillna("Unidad Minera")
u_prod["empresa"] = u_prod["TITULAR"].fillna("Titular Minero")
u_prod["mineral"] = u_prod["SUSTANCIA"].fillna("Polimetálico")

p_expl = load_gj_utm("osinergmin_mineria_2.json")
p_expl = p_expl[p_expl.within(puno_poly)].copy()
p_expl["categoria_min"] = "Proyecto en Cartera / Exploración"
p_expl["nombre_proy"] = p_expl["PROYECTO"].fillna("Proyecto Minero")
p_expl["empresa"] = p_expl["EMPRESA"].fillna("Empresa")
p_expl["mineral"] = p_expl["PRODUCTO"].fillna("Au/Ag/Cu/Sn")

unidades_proy = gpd.GeoDataFrame(
    pd.concat([
        u_prod[["nombre_proy", "empresa", "categoria_min", "mineral", "geometry"]],
        p_expl[["nombre_proy", "empresa", "categoria_min", "mineral", "geometry"]],
    ], ignore_index=True),
    geometry="geometry",
    crs=CRS_UTM,
)
save_layer(unidades_proy, "unidades_y_proyectos_mineros")

catastro = load_gj_utm("osinergmin_mineria_11.json")
catastro = catastro[catastro.intersects(puno_poly)].copy()
catastro["geometry"] = catastro.geometry.intersection(puno_poly)
catastro = catastro[~catastro.geometry.is_empty].copy()
catastro["area_ha"] = (catastro.geometry.area / 1e4).round(2)
catastro = catastro[["CODIGOU", "CONCESION", "TIT_CONCES", "D_ESTADO", "SUSTANCIA", "PROVI", "DISTRI", "area_ha", "geometry"]].copy()
save_layer(catastro, "catastro_minero_puno")


print("\n=== 5. BOFEDALES (7,180), GLACIARES (245), ANP, PRESAS Y CRUCE VIAL-ECOLOGICO ===", flush=True)
bof_raw = load_gj_utm("ana_ONRH_Inventario_Bofedales_2023_INAIGEM_0.json")
bof = bof_raw[
    (bof_raw["ubig_dep"].astype(str).str.strip() == "21")
    | (bof_raw["nomb_dep"].astype(str).str.upper().str.contains("PUNO", na=False))
].copy()
bof["area_ha"] = (bof.geometry.area / 1e4).round(3)
bof = bof[[
    "fid_invent", "nomb_prov", "nomb_dist", "NOMBRE_UH", "vertiente", "area_ha", "geometry"
]].rename(columns={"nomb_prov": "provincia", "nomb_dist": "distrito", "NOMBRE_UH": "cuenca_uh"}).reset_index(drop=True)

hazard_pts = gpd.GeoDataFrame(
    pd.concat([
        pam[["NOMBRE_EX_", "grupo_pasivo", "geometry"]].rename(columns={"NOMBRE_EX_": "fuente_nombre", "grupo_pasivo": "fuente_tipo"}),
        gpd.GeoDataFrame(
            {"fuente_nombre": instalaciones_criticas["nombre"].values, "fuente_tipo": instalaciones_criticas["tipo_instalacion"].values},
            geometry=instalaciones_criticas.geometry.centroid.values,
            crs=CRS_UTM,
        ),
    ], ignore_index=True),
    geometry="geometry",
    crs=CRS_UTM,
)

bof_nearest = gpd.sjoin_nearest(bof, hazard_pts[["fuente_nombre", "fuente_tipo", "geometry"]], how="left", distance_col="dist_m")
bof_nearest = bof_nearest[~bof_nearest.index.duplicated(keep="first")].copy()
bof["dist_pam_km"] = (bof_nearest["dist_m"] / 1000.0).round(2)
bof["pam_cercano"] = bof_nearest["fuente_nombre"].fillna("N/A")
bof["nivel_amenaza"] = np.select(
    [
        bof["dist_pam_km"] <= 1.5,
        (bof["dist_pam_km"] > 1.5) & (bof["dist_pam_km"] <= 3.0),
        (bof["dist_pam_km"] > 3.0) & (bof["dist_pam_km"] <= 5.0),
        bof["dist_pam_km"] > 5.0,
    ],
    [
        "1. Riesgo Crítico (< 1.5 km)",
        "2. Riesgo Alto (1.5 - 3.0 km)",
        "3. Riesgo Moderado (3.0 - 5.0 km)",
        "4. Bofedal Conservado (> 5.0 km)",
    ],
    default="4. Bofedal Conservado (> 5.0 km)",
)
save_layer(bof, "bofedales_inaigem_riesgo")

# Road segments crossing / fragmenting Bofedales (< 150 m)
vias_bof_join = gpd.sjoin_nearest(
    vias_mtc_all,
    bof[["area_ha", "nivel_amenaza", "geometry"]],
    how="inner",
    max_distance=150,
    distance_col="dist_bof_m",
)
vias_bof_join = vias_bof_join[~vias_bof_join.index.duplicated(keep="first")].copy()
vias_conflicto = vias_mtc_all.loc[vias_bof_join.index].copy()
vias_conflicto["dist_bof_m"] = vias_bof_join["dist_bof_m"].round(1)
save_layer(vias_conflicto, "tramos_viales_sobre_bofedales")

gla_raw = load_gj_utm("ana_ONRH_Inventario_de_Glaciares_N4_2016_2024_Actualizado_22072025_0.json")
gla = gla_raw[
    gla_raw["DEPARTAMEN"].astype(str).str.upper().str.contains("PUNO", na=False) | gla_raw.intersects(puno_poly)
].copy()
gla["Area_Km2"] = pd.to_numeric(gla["Area_Km2"], errors="coerce").fillna(gla.geometry.area / 1e6).round(4)
gla["Vol_Hm3"] = pd.to_numeric(gla["Vol_Hm3"], errors="coerce").fillna(0.0).round(3)
gla_near = gpd.sjoin_nearest(gla, hazard_pts[["geometry"]], how="left", distance_col="dist_m")
gla_near = gla_near[~gla_near.index.duplicated(keep="first")]
gla["dist_pam_km"] = (gla_near["dist_m"] / 1000.0).round(2)
gla = gla[["nombre", "PROVINCIA", "DISTRITO", "cordillera", "cuenca", "Area_Km2", "Vol_Hm3", "dist_pam_km", "geometry"]].copy()
save_layer(gla, "glaciares_inaigem_2025")

anp = load_gj_utm("oefa_SERV_BASE_MFICAM_6.json")
anp = anp[anp.intersects(puno_poly)].copy()
anp["geometry"] = anp.geometry.intersection(puno_poly.buffer(15000))
anp = anp[~anp.geometry.is_empty].copy()
anp["area_puno_km2"] = (anp.geometry.area / 1e6).round(2)
anp = anp[["ANP_CATE", "ANP_NOMB", "ANP_FECREA", "ANP_UICN", "area_puno_km2", "geometry"]].copy()
save_layer(anp, "areas_naturales_protegidas_sernanp")

presas_raw = load_gj_utm("ana_ONRH_Inventario_de_Presas_0.json")
presas = presas_raw[
    presas_raw["DEPARTAMEN"].astype(str).str.upper().str.contains("PUNO", na=False) | presas_raw.within(puno_poly)
].copy()
presas["CAP_RES_HM3"] = pd.to_numeric(presas["CAP_RES_HM3"], errors="coerce").fillna(0.5).round(2)
presas = presas[["NOM_PRESA", "RIO_PRESA", "UH", "PROVINCIA", "DISTRITO", "TIP_PRESA", "CAP_RES_HM3", "FINALIDAD_USO", "geometry"]].copy()
save_layer(presas, "presas_hidraulicas_ana")


print("\n=== 6. ENRIQUECIMIENTO DE PASIVOS CON ACCESIBILIDAD VIAL MTC, BUFFERS Y VECTORES ===", flush=True)
pam_bof = gpd.sjoin_nearest(pam, bof[["area_ha", "geometry"]], how="left", distance_col="d_bof")
pam_bof = pam_bof[~pam_bof.index.duplicated(keep="first")]
pam_rio = gpd.sjoin_nearest(pam, rios_ana[["NOMBRE_CA", "geometry"]], how="left", distance_col="d_rio")
pam_rio = pam_rio[~pam_rio.index.duplicated(keep="first")]
pam_via = gpd.sjoin_nearest(pam, vias_mtc_all[["codigo_ruta", "jerarquia_vial", "superficie_std", "geometry"]], how="left", distance_col="d_via")
pam_via = pam_via[~pam_via.index.duplicated(keep="first")]

pam["dist_bofedal_km"] = (pam_bof["d_bof"] / 1000.0).round(2)
pam["dist_rio_km"] = (pam_rio["d_rio"] / 1000.0).round(2)
pam["rio_cercano"] = pam_rio["NOMBRE_CA"].fillna("Quebrada Tributaria")
pam["dist_via_km"] = (pam_via["d_via"] / 1000.0).round(2)
pam["via_cercana"] = pam_via["codigo_ruta"].fillna("S/C")
pam["jerarquia_via_cercana"] = pam_via["jerarquia_vial"].fillna("3. Red Vial Vecinal / Trochas (MTC)")

pam["acceso_remediacion"] = np.select(
    [
        pam["dist_via_km"] <= 0.5,
        (pam["dist_via_km"] > 0.5) & (pam["dist_via_km"] <= 2.0),
        (pam["dist_via_km"] > 2.0) & (pam["dist_via_km"] <= 5.0),
        pam["dist_via_km"] > 5.0,
    ],
    [
        "1. Acceso Directo (< 0.5 km de carretera)",
        "2. Acceso Cercano (0.5 – 2.0 km)",
        "3. Acceso Rural Moderado (2.0 – 5.0 km)",
        "4. Aislado en Alta Montaña (> 5.0 km sin vía)",
    ],
    default="3. Acceso Rural Moderado (2.0 – 5.0 km)",
)

w_type = pam["grupo_pasivo"].map({
    "1. Relaves Mineros (Riesgo Químico Extremo)": 1.0,
    "2. Desmontes y Residuos Mineros": 0.82,
    "3. Bocaminas (Drenaje Ácido de Roca)": 0.88,
    "4. Otras Labores (Tajos, Chimeneas, Trincheras)": 0.65,
    "5. Infraestructura y Plantas Abandonadas": 0.50,
}).fillna(0.6)
s_bof = np.exp(-pam["dist_bofedal_km"] / 3.0)
s_rio = np.exp(-pam["dist_rio_km"] / 5.0)
pam["indice_peligro"] = np.clip((w_type * 40 + s_bof * 38 + s_rio * 22), 5, 100).round(1)

pam_clean = pam[[
    "ID_EX_UNID", "NOMBRE_EX_", "TIPO_COMPO", "DESCRIPCIO", "grupo_pasivo",
    "SITUACION", "PROVINCIA", "DISTRITO", "CUENCA",
    "dist_bofedal_km", "dist_rio_km", "rio_cercano",
    "dist_via_km", "via_cercana", "jerarquia_via_cercana", "acceso_remediacion",
    "indice_peligro", "geometry"
]].reset_index(drop=True)
save_layer(pam_clean, "pasivos_ambientales_mineros")

haz_union = unary_union(hazard_pts.geometry)
b15 = haz_union.buffer(1500).intersection(puno_poly)
b30 = haz_union.buffer(3000).difference(b15).intersection(puno_poly)
b50 = haz_union.buffer(5000).difference(haz_union.buffer(3000)).intersection(puno_poly)
buffers_gdf = gpd.GeoDataFrame(
    [
        {"anillo": "1. Impacto Directo (0 - 1.5 km)", "radio_km": 1.5, "nivel": 1, "area_km2": round(b15.area / 1e6, 2)},
        {"anillo": "2. Dispersión Ácida / Hídrica (1.5 - 3.0 km)", "radio_km": 3.0, "nivel": 2, "area_km2": round(b30.area / 1e6, 2)},
        {"anillo": "3. Zona de Amortiguamiento (3.0 - 5.0 km)", "radio_km": 5.0, "nivel": 3, "area_km2": round(b50.area / 1e6, 2)},
    ],
    geometry=[b15, b30, b50],
    crs=CRS_UTM,
)
save_layer(buffers_gdf, "buffers_impacto_minero_multianillo")

b30_full = haz_union.buffer(3000)
rios_ana["exposicion_minera"] = np.where(
    rios_ana.geometry.intersects(b30_full),
    "Río con Presión Minera (< 3 km de PAM)",
    "Río sin Pasivos Cercanos",
)
rios_ana_clean = rios_ana[[
    "CODIGO_CA", "NOMBRE_CA", "TIPO_CA", "CATEGORIA", "NOMBRE_UH", "long_puno_km", "exposicion_minera", "geometry"
]].copy()
save_layer(rios_ana_clean, "rios_principales_ana")
save_layer(rios_sec[["NOM_CUENCA", "long_km", "geometry"]], "red_hidrica_secundaria_ign")

bof_pts_gdf = gpd.GeoDataFrame(
    bof[["provincia", "distrito", "area_ha"]].copy(),
    geometry=bof.geometry.representative_point(),
    crs=CRS_UTM,
)
vec_join = gpd.sjoin_nearest(
    pam_clean[["NOMBRE_EX_", "grupo_pasivo", "PROVINCIA", "indice_peligro", "geometry"]],
    bof_pts_gdf,
    how="inner",
    max_distance=6000,
    distance_col="dist_m",
)
vec_join = vec_join[~vec_join.index.duplicated(keep="first")].copy()
vec_lines = []
for idx, row in vec_join.iterrows():
    p1 = row.geometry
    p2 = bof_pts_gdf.geometry.loc[row["index_right"]]
    if p1.distance(p2) > 5:
        vec_lines.append({
            "ex_unidad": row["NOMBRE_EX_"],
            "grupo_pasivo": row["grupo_pasivo"],
            "provincia": row["PROVINCIA"],
            "bofedal_ha": row["area_ha"],
            "dist_km": round(row["dist_m"] / 1000.0, 2),
            "severidad": "Crítica (< 1.5 km)" if row["dist_m"] <= 1500 else ("Alta (1.5 - 3 km)" if row["dist_m"] <= 3000 else "Moderada (3 - 6 km)"),
            "geometry": LineString([p1, p2]),
        })
vectores_gdf = gpd.GeoDataFrame(vec_lines, geometry="geometry", crs=CRS_UTM)
save_layer(vectores_gdf, "vectores_amenaza_mineria_bofedal")

# Connect PAMs to nearest MTC Road (Remediation Access Vectors!)
via_pts_rep = gpd.GeoDataFrame(
    vias_mtc_all[["codigo_ruta", "jerarquia_vial"]].copy(),
    geometry=vias_mtc_all.geometry.interpolate(0.5, normalized=True),
    crs=CRS_UTM,
)
# Capitales provinciales
osm_raw = json.loads((RAW_DIR / "osm_puno_ciudades_vias_minas.json").read_text("utf-8"))
places_list = [
    {
        "nombre": el["tags"]["name"],
        "tipo_lugar": el["tags"]["place"],
        "geometry": Point(el["lon"], el["lat"]),
    }
    for el in osm_raw.get("elements", [])
    if el.get("type") == "node" and "place" in el.get("tags", {}) and el.get("tags", {}).get("name")
]
places_gdf = gpd.GeoDataFrame(places_list, geometry="geometry", crs="EPSG:4326").to_crs(CRS_UTM)
places_gdf = places_gdf[places_gdf.within(puno_poly)].copy()

CAP_MAP = {
    "PUNO": "Puno", "SAN ROMAN": "Juliaca", "CARABAYA": "Macusani",
    "SAN ANTONIO DE PUTINA": "Putina", "LAMPA": "Lampa", "MELGAR": "Ayaviri",
    "AZANGARO": "Azángaro", "SANDIA": "Sandia", "HUANCANE": "Huancané",
    "MOHO": "Moho", "EL COLLAO": "Ilave", "CHUCUITO": "Juli", "YUNGUYO": "Yunguyo",
}
cap_rows = []
for _, prow in prov.iterrows():
    p_upper = prow["NOMBPROV"].translate(str.maketrans("ÁÉÍÓÚ", "AEIOU"))
    cap_name = CAP_MAP.get(p_upper, prow["NOMBPROV"].title())
    cand = places_gdf[places_gdf.within(prow.geometry) & (places_gdf["nombre"].str.upper().str.contains(cap_name.upper()[:5], na=False))]
    pt = cand.iloc[0].geometry if len(cand) > 0 else prow.geometry.representative_point()
    cap_rows.append({
        "capital": cap_name,
        "provincia": prow["NOMBPROV"],
        "es_sede_unap": "Sí (Ciudad Universitaria)" if p_upper == "PUNO" else "Capital Provincial",
        "geometry": pt,
    })
capitales_gdf = gpd.GeoDataFrame(cap_rows, geometry="geometry", crs=CRS_UTM)
save_layer(capitales_gdf, "capitales_provinciales_puno")


print("\n=== 7. AGREGACION MULTIVARIADA EN DISTRITOS (108), PROVINCIAS (13), CUENCAS Y HEXAGONOS ===", flush=True)
bof_pts_full = bof.copy()
bof_pts_full["geometry"] = bof.geometry.representative_point()
cat_pts = catastro.copy()
cat_pts["geometry"] = catastro.geometry.representative_point()
gla_pts = gla.copy()
gla_pts["geometry"] = gla.geometry.representative_point()
vias_mid = vias_mtc_all.copy()
vias_mid["geometry"] = vias_mtc_all.geometry.representative_point()


def enrich_polygons(poly_gdf: gpd.GeoDataFrame, id_col: str) -> gpd.GeoDataFrame:
    out = poly_gdf.copy()
    j_pam = gpd.sjoin(pam_clean, out[[id_col, "geometry"]], how="inner", predicate="within")
    out["pam_total"] = out[id_col].map(j_pam.groupby(id_col).size()).fillna(0).astype(int)
    out["pam_labores"] = out[id_col].map(j_pam[j_pam["TIPO_COMPO"] == "LABOR MINERA"].groupby(id_col).size()).fillna(0).astype(int)
    out["pam_residuos"] = out[id_col].map(j_pam[j_pam["TIPO_COMPO"] == "RESIDUO MINERO"].groupby(id_col).size()).fillna(0).astype(int)
    out["pam_infra"] = out[id_col].map(j_pam[j_pam["TIPO_COMPO"] == "INFRAESTRUCTURA"].groupby(id_col).size()).fillna(0).astype(int)

    j_bof = gpd.sjoin(bof_pts_full[["area_ha", "dist_pam_km", "geometry"]], out[[id_col, "geometry"]], how="inner", predicate="within")
    out["bofedales_cnt"] = out[id_col].map(j_bof.groupby(id_col).size()).fillna(0).astype(int)
    out["bofedales_ha"] = out[id_col].map(j_bof.groupby(id_col)["area_ha"].sum()).fillna(0.0).round(2)
    out["bof_critico_ha"] = out[id_col].map(j_bof[j_bof["dist_pam_km"] <= 1.5].groupby(id_col)["area_ha"].sum()).fillna(0.0).round(2)
    out["bof_riesgo3km_ha"] = out[id_col].map(j_bof[j_bof["dist_pam_km"] <= 3.0].groupby(id_col)["area_ha"].sum()).fillna(0.0).round(2)
    out["bof_sano_ha"] = np.maximum(0.0, out["bofedales_ha"] - out["bof_riesgo3km_ha"]).round(2)

    j_cat = gpd.sjoin(cat_pts[["area_ha", "geometry"]], out[[id_col, "geometry"]], how="inner", predicate="within")
    out["concesiones_ha"] = out[id_col].map(j_cat.groupby(id_col)["area_ha"].sum()).fillna(0.0).round(2)

    j_gla = gpd.sjoin(gla_pts[["Area_Km2", "Vol_Hm3", "geometry"]], out[[id_col, "geometry"]], how="inner", predicate="within")
    out["glaciares_km2"] = out[id_col].map(j_gla.groupby(id_col)["Area_Km2"].sum()).fillna(0.0).round(3)
    out["glaciares_hm3"] = out[id_col].map(j_gla.groupby(id_col)["Vol_Hm3"].sum()).fillna(0.0).round(2)

    # Road lengths per hierarchy inside polygon
    j_via = gpd.sjoin(vias_mid[["jerarquia_vial", "long_km", "geometry"]], out[[id_col, "geometry"]], how="inner", predicate="within")
    out["vias_nac_km"] = out[id_col].map(j_via[j_via["jerarquia_vial"].str.startswith("1.")].groupby(id_col)["long_km"].sum()).fillna(0.0).round(1)
    out["vias_dep_km"] = out[id_col].map(j_via[j_via["jerarquia_vial"].str.startswith("2.")].groupby(id_col)["long_km"].sum()).fillna(0.0).round(1)
    out["vias_vec_km"] = out[id_col].map(j_via[j_via["jerarquia_vial"].str.startswith("3.")].groupby(id_col)["long_km"].sum()).fillna(0.0).round(1)
    out["vias_total_km"] = (out["vias_nac_km"] + out["vias_dep_km"] + out["vias_vec_km"]).round(1)
    if "area_km2" in out.columns:
        out["densidad_vial"] = (out["vias_total_km"] / np.maximum(out["area_km2"], 1.0) * 100.0).round(2)  # km per 100 km2

    n_pam = np.log1p(out["pam_total"]) / max(np.log1p(out["pam_total"]).max(), 1e-6)
    n_bof_r = np.log1p(out["bof_riesgo3km_ha"]) / max(np.log1p(out["bof_riesgo3km_ha"]).max(), 1e-6)
    n_cat = np.log1p(out["concesiones_ha"]) / max(np.log1p(out["concesiones_ha"]).max(), 1e-6)
    n_res = np.log1p(out["pam_residuos"]) / max(np.log1p(out["pam_residuos"]).max(), 1e-6)
    out["indice_vuln"] = (100.0 * (0.35 * n_pam + 0.35 * n_bof_r + 0.15 * n_res + 0.15 * n_cat)).round(1)
    return out


dist_enr = enrich_polygons(dist[["IDDIST", "NOMBDIST", "NOMBPROV", "NOM_CAP", "area_km2", "geometry"]], "IDDIST")
save_layer(dist_enr, "distritos_puno_vulnerabilidad")

prov_enr = enrich_polygons(prov, "NOMBPROV")
prov_enr["bof_sano_kha"] = (prov_enr["bof_sano_ha"] / 1000.0).round(2)
prov_enr["bof_riesgo_kha"] = (prov_enr["bof_riesgo3km_ha"] / 1000.0).round(2)
prov_enr["concesiones_10kha"] = (prov_enr["concesiones_ha"] / 10000.0).round(2)
save_layer(prov_enr, "provincias_puno_estadisticas")

cuencas_enr = enrich_polygons(cuencas, "codigo_uh")
save_layer(cuencas_enr, "cuencas_hidrograficas_ana")

xmin, ymin, xmax, ymax = puno_dep_clean.total_bounds
R = 9000.0
dx, dy = 1.5 * R, math.sqrt(3) * R
hex_polys, hid, col_idx = [], 1, 0
x = xmin - R
while x <= xmax + R:
    y = ymin - R + ((dy / 2.0) if (col_idx % 2 == 1) else 0.0)
    while y <= ymax + R:
        hp = Polygon([(x + R * math.cos(math.radians(60 * k)), y + R * math.sin(math.radians(60 * k))) for k in range(6)])
        if hp.intersects(puno_poly):
            clipped = hp.intersection(puno_poly)
            if not clipped.is_empty and clipped.area > 5e6:
                hex_polys.append({"hex_id": f"HEX_{hid:04d}", "geometry": clipped})
                hid += 1
        y += dy
    x += dx
    col_idx += 1

hex_gdf = gpd.GeoDataFrame(hex_polys, geometry="geometry", crs=CRS_UTM)
hex_enr = enrich_polygons(hex_gdf, "hex_id")
hex_enr["clase_bivariada"] = np.select(
    [
        (hex_enr["pam_total"] >= 5) & (hex_enr["bofedales_ha"] >= 150),
        (hex_enr["pam_total"] >= 1) & (hex_enr["bofedales_ha"] >= 50),
        (hex_enr["pam_total"] >= 1) & (hex_enr["bofedales_ha"] < 50),
        (hex_enr["pam_total"] == 0) & (hex_enr["bofedales_ha"] >= 400),
        (hex_enr["pam_total"] == 0) & (hex_enr["bofedales_ha"] >= 50),
    ],
    [
        "1. Conflicto Crítico: Alta Minería + Alto Bofedal",
        "2. Coexistencia en Riesgo: Minería + Bofedal",
        "3. Presión Minera en Zona Seca / Rocosa",
        "4. Santuario Hídrico: Alta Densidad de Bofedales",
        "5. Ecosistema Altoandino Conservado",
    ],
    default="6. Planicie / Selva sin Bofedal ni PAM",
)
save_layer(hex_enr, "malla_hexagonal_15km_hotspot")

# Save clean statistical CSVs
dist_enr.drop(columns="geometry").sort_values("indice_vuln", ascending=False).to_csv(RES_DIR / "resumen_108_distritos_puno.csv", index=False, encoding="utf-8-sig")
prov_enr.drop(columns="geometry").sort_values("indice_vuln", ascending=False).to_csv(RES_DIR / "resumen_13_provincias_puno.csv", index=False, encoding="utf-8-sig")
cuencas_enr.drop(columns="geometry").sort_values("indice_vuln", ascending=False).to_csv(RES_DIR / "resumen_23_cuencas_ana_puno.csv", index=False, encoding="utf-8-sig")
vias_mtc_all.drop(columns="geometry").groupby(["jerarquia_vial", "superficie_std"])["long_km"].agg(["count", "sum"]).reset_index().to_csv(RES_DIR / "resumen_red_vial_mtc_puno.csv", index=False, encoding="utf-8-sig")


print("\n=== 8. GENERANDO 12 GRAFICOS ESTADISTICOS DE CIENCIA DE DATOS (300 DPI) ===", flush=True)
plt.rcParams["font.sans-serif"] = "Segoe UI"
plt.rcParams["axes.edgecolor"] = "#CBD5E1"
plt.rcParams["axes.linewidth"] = 0.8

# GRAFICO 01: Barras Apiladas Horizontales - Top Distritos con Bofedales en Riesgo
fig, ax = plt.subplots(figsize=(9.5, 5.5), dpi=300)
top_d = dist_enr[dist_enr["bof_riesgo3km_ha"] > 0].sort_values("bof_riesgo3km_ha", ascending=True).tail(12)
labels_d = [f"{r['NOMBDIST'].title()} ({r['NOMBPROV'].title()})" for _, r in top_d.iterrows()]
s_crit = top_d["bof_critico_ha"].values
s_alto = np.maximum(0, top_d["bof_riesgo3km_ha"].values - s_crit)
ax.barh(labels_d, s_crit, color="#E11D48", label="Riesgo Crítico (< 1.5 km de PAM)", height=0.68)
ax.barh(labels_d, s_alto, left=s_crit, color="#F59E0B", label="Riesgo Alto (1.5 – 3.0 km de PAM)", height=0.68)
for i, tot in enumerate(top_d["bof_riesgo3km_ha"].values):
    ax.text(tot + max(top_d["bof_riesgo3km_ha"]) * 0.015, i, f"{tot:,.1f} ha", va="center", fontsize=8.5, fontweight="bold", color="#1E293B")
ax.set_title("Gráfico 01: Distritos de Puno con Mayor Superficie de Bofedales en Riesgo Minero", fontsize=12, fontweight="bold", color="#0F172A", pad=12)
ax.set_xlabel("Hectáreas de Bofedal Amenazado (ha - Inventario INAIGEM 2023)", fontsize=9.8, fontweight="bold")
ax.grid(axis="x", linestyle="--", alpha=0.4)
ax.set_xlim(0, max(top_d["bof_riesgo3km_ha"]) * 1.18)
ax.legend(loc="lower right", frameon=True, facecolor="white", fontsize=8.8)
fig.savefig(GRAF_DIR / "Grafico_01_Top_Distritos_Bofedales_Riesgo.png", dpi=300, bbox_inches="tight")
plt.close(fig)

# GRAFICO 02: Donut Multicolor - Tipología de 651 Pasivos Mineros
fig, ax = plt.subplots(figsize=(8.6, 5.4), dpi=300)
grp_counts = pam_clean["grupo_pasivo"].value_counts().sort_index()
colors_pie = ["#DC2626", "#EA580C", "#D97706", "#7C3AED", "#2563EB"]
wedges, _, _ = ax.pie(
    grp_counts.values,
    autopct=lambda pct: f"{pct:.1f}%\n({int(round(pct/100.*sum(grp_counts.values)))})",
    pctdistance=0.75, startangle=140, colors=colors_pie[:len(grp_counts)],
    wedgeprops=dict(width=0.48, edgecolor="white", linewidth=2.2),
    textprops=dict(color="white", fontweight="bold", fontsize=8.3),
)
ax.text(0, 0, f"{len(pam_clean)}\nPasivos\nen Puno", ha="center", va="center", fontsize=12.5, fontweight="bold", color="#0F172A")
ax.legend(wedges, [g.split(". ")[1] for g in grp_counts.index], title="Categoría de Pasivo Minero (MINEM)", loc="center left", bbox_to_anchor=(0.94, 0.5), frameon=False, fontsize=8.6)
ax.set_title("Gráfico 02: Tipología de Pasivos Ambientales Mineros en la Región Puno", fontsize=12, fontweight="bold", color="#0F172A", pad=10)
fig.savefig(GRAF_DIR / "Grafico_02_Donut_Tipologia_Pasivos_Mineros.png", dpi=300, bbox_inches="tight")
plt.close(fig)

# GRAFICO 03: Combo Doble Eje - Ranking de las 13 Provincias
fig, ax1 = plt.subplots(figsize=(10, 5.4), dpi=300)
p_ord = prov_enr.sort_values("indice_vuln", ascending=False)
x_pos = np.arange(len(p_ord))
w = 0.36
ax1.bar(x_pos - w/2, p_ord["pam_total"], width=w, color="#7C3AED", label="N° Pasivos Mineros (PAM)")
ax1.bar(x_pos + w/2, p_ord["bof_riesgo_kha"] * 10, width=w, color="#10B981", label="Bofedal en Riesgo (×100 ha)")
ax1.set_xticks(x_pos)
ax1.set_xticklabels([p.title() for p in p_ord["NOMBPROV"]], rotation=30, ha="right", fontsize=8.8, fontweight="bold")
ax1.set_ylabel("Cantidad de PAM / Bofedal Expuesto (×100 ha)", fontsize=9.5, fontweight="bold")
ax2 = ax1.twinx()
ax2.plot(x_pos, p_ord["indice_vuln"], color="#E11D48", marker="o", linewidth=2.4, markersize=6.5, label="Índice Vulnerabilidad (0–100)")
ax2.set_ylabel("Índice Compuesto de Vulnerabilidad (0–100)", fontsize=9.5, fontweight="bold", color="#E11D48")
ax2.set_ylim(0, 108)
ax1.grid(axis="y", linestyle="--", alpha=0.35)
l1, lb1 = ax1.get_legend_handles_labels()
l2, lb2 = ax2.get_legend_handles_labels()
ax1.legend(l1 + l2, lb1 + lb2, loc="upper right", frameon=True, facecolor="white", fontsize=8.6)
ax1.set_title("Gráfico 03: Ranking de las 13 Provincias de Puno por Pasivos, Bofedales e Índice de Riesgo", fontsize=11.6, fontweight="bold", pad=12)
fig.savefig(GRAF_DIR / "Grafico_03_Ranking_13_Provincias_Vulnerabilidad.png", dpi=300, bbox_inches="tight")
plt.close(fig)

# GRAFICO 04: Scatter Burbujas 4D por Cuenca Hidrográfica ANA
fig, ax = plt.subplots(figsize=(9.2, 5.5), dpi=300)
c_sub = cuencas_enr[(cuencas_enr["bofedales_ha"] > 50) | (cuencas_enr["pam_total"] > 0)].copy()
vert_colors = {"Vertiente del Titicaca": "#0284C7", "Vertiente del Atlántico (Amazonas)": "#16A34A", "Vertiente del Pacífico": "#D97706"}
for vert, grp in c_sub.groupby("vertiente"):
    sizes = np.clip(grp["glaciares_hm3"] * 0.45 + 90, 90, 1200)
    ax.scatter(grp["bofedales_ha"] / 1000.0, grp["pam_total"], s=sizes, c=vert_colors.get(vert, "#6366F1"), alpha=0.78, edgecolors="#0F172A", linewidth=1.2, label=vert)
for _, r in c_sub.iterrows():
    if r["pam_total"] >= 10 or r["bofedales_ha"] >= 2000:
        ax.annotate(r["nombre_cuenca"].replace("Cuenca ", "").replace("Intercuenca ", "Int. "), (r["bofedales_ha"] / 1000.0, r["pam_total"]), xytext=(5, 5), textcoords="offset points", fontsize=8.2, fontweight="bold")
ax.set_xlabel("Superficie Total de Bofedales en la Cuenca (Miles de ha)", fontsize=9.8, fontweight="bold")
ax.set_ylabel("Cantidad de Pasivos Ambientales Mineros (N° PAM)", fontsize=9.8, fontweight="bold")
ax.set_title("Gráfico 04: Análisis Multivariado por Cuenca ANA (Tamaño de Burbuja = Reserva Glaciar Hm³)", fontsize=11.3, fontweight="bold", pad=12)
ax.grid(True, linestyle="--", alpha=0.4)
ax.legend(title="Vertiente Hidrográfica", loc="upper right", frameon=True, facecolor="white", fontsize=8.6)
fig.savefig(GRAF_DIR / "Grafico_04_Burbujas_Cuencas_Bofedales_Glaciares.png", dpi=300, bbox_inches="tight")
plt.close(fig)

# GRAFICO 05: Histograma de Proximidad Espacial Bofedal -> Mina
fig, ax = plt.subplots(figsize=(9.2, 5.2), dpi=300)
d_clip = np.clip(bof["dist_pam_km"].values, 0, 35)
n_vals, bins_out, patches = ax.hist(d_clip, bins=np.linspace(0, 35, 36), edgecolor="white", linewidth=0.8)
for patch, b_left in zip(patches, bins_out[:-1]):
    patch.set_facecolor("#E11D48" if b_left < 1.5 else ("#F59E0B" if b_left < 3.0 else ("#EAB308" if b_left < 5.0 else "#0D9488")))
ax.axvline(3.0, color="#B91C1C", linestyle="--", linewidth=2, label="Umbral de Riesgo Hídrico Directo (3.0 km)")
cnt_5km = int((bof["dist_pam_km"] <= 5.0).sum())
pct_5km = (bof["dist_pam_km"] <= 5.0).mean() * 100
ax.text(5.5, max(n_vals) * 0.80, f"{cnt_5km:,} bofedales ({pct_5km:.1f}%)\na menos de 5 km de minería", fontsize=9.6, fontweight="bold", color="#991B1B", bbox=dict(boxstyle="round,pad=0.4", facecolor="#FEF2F2", edgecolor="#F87171"))
ax.set_xlabel("Distancia Euclidiana al Pasivo Minero / Relavera más Cercano (km)", fontsize=9.8, fontweight="bold")
ax.set_ylabel("Número de Bofedales (Inventario INAIGEM)", fontsize=9.8, fontweight="bold")
ax.set_title("Gráfico 05: Distribución de Proximidad de los 7,180 Bofedales de Puno a Pasivos Mineros", fontsize=11.4, fontweight="bold", pad=12)
ax.legend(loc="upper right", frameon=True, facecolor="white")
ax.grid(axis="y", linestyle="--", alpha=0.35)
fig.savefig(GRAF_DIR / "Grafico_05_Histograma_Proximidad_Bofedales_PAM.png", dpi=300, bbox_inches="tight")
plt.close(fig)

# GRAFICO 06: Matriz Heatmap 2D Provincia x Nivel de Amenaza
fig, ax = plt.subplots(figsize=(9.2, 5.6), dpi=300)
piv = bof.pivot_table(index="provincia", columns="nivel_amenaza", values="area_ha", aggfunc="sum", fill_value=0.0)
piv["tot"] = piv.sum(axis=1)
piv = piv.sort_values("tot", ascending=False).drop(columns="tot").head(11)
mat = np.log1p(piv.values)
im = ax.imshow(mat, cmap="YlOrRd", aspect="auto")
ax.set_yticks(np.arange(len(piv.index)))
ax.set_yticklabels([str(x).title() for x in piv.index], fontsize=9, fontweight="bold")
ax.set_xticks(np.arange(len(piv.columns)))
ax.set_xticklabels([c.split(". ")[1] for c in piv.columns], rotation=18, ha="right", fontsize=8.6, fontweight="bold")
for i in range(piv.shape[0]):
    for j in range(piv.shape[1]):
        val = piv.values[i, j]
        ax.text(j, i, f"{val:,.0f} ha", ha="center", va="center", color=("white" if mat[i, j] > mat.max() * 0.62 else "#0F172A"), fontsize=8.2, fontweight="bold")
ax.set_title("Gráfico 06: Matriz de Superficie de Bofedales (ha) por Provincia y Nivel de Amenaza", fontsize=11.6, fontweight="bold", pad=12)
plt.colorbar(im, ax=ax, label="Escala Logarítmica log(1 + ha)")
fig.savefig(GRAF_DIR / "Grafico_06_Matriz_Calor_Provincia_Amenaza.png", dpi=300, bbox_inches="tight")
plt.close(fig)

# GRAFICO 07: Infraestructura Vial MTC por Provincia (3 Jerarquías Apiladas)
fig, ax = plt.subplots(figsize=(9.8, 5.6), dpi=300)
pv = prov_enr.sort_values("vias_total_km", ascending=True)
y_p = [p.title() for p in pv["NOMBPROV"]]
v1 = pv["vias_nac_km"].values
v2 = pv["vias_dep_km"].values
v3 = pv["vias_vec_km"].values
ax.barh(y_p, v1, color="#DC2626", label="Red Vial Nacional (MTC)", height=0.68)
ax.barh(y_p, v2, left=v1, color="#F97316", label="Red Vial Departamental (MTC)", height=0.68)
ax.barh(y_p, v3, left=v1 + v2, color="#0284C7", label="Red Vial Vecinal / Rural (MTC)", height=0.68)
for i, tot in enumerate(pv["vias_total_km"].values):
    ax.text(tot + max(pv["vias_total_km"]) * 0.012, i, f"{tot:,.0f} km", va="center", fontsize=8.3, fontweight="bold", color="#0F172A")
ax.set_xlim(0, max(pv["vias_total_km"]) * 1.15)
ax.set_xlabel("Longitud de Red Vial Oficial MTC (Kilómetros)", fontsize=9.8, fontweight="bold")
ax.set_title("Gráfico 07: Extensión de la Red Vial MTC (Nacional, Departamental y Vecinal) por Provincia en Puno", fontsize=11.4, fontweight="bold", pad=12)
ax.legend(loc="lower right", frameon=True, facecolor="white", fontsize=8.8)
ax.grid(axis="x", linestyle="--", alpha=0.35)
fig.savefig(GRAF_DIR / "Grafico_07_Red_Vial_MTC_3_Jerarquias_Provincia.png", dpi=300, bbox_inches="tight")
plt.close(fig)

# GRAFICO 08: Accesibilidad Vial para Remediación de Pasivos Mineros + Superficie Vial (Panel Doble)
fig, (ax_l, ax_r) = plt.subplots(1, 2, figsize=(10.6, 5.0), dpi=300)
acc_cnt = pam_clean["acceso_remediacion"].value_counts().sort_index()
acc_cols = ["#10B981", "#38BDF8", "#F59E0B", "#E11D48"]
y_acc = [a.split(". ")[1] for a in acc_cnt.index]
ax_l.barh(y_acc[::-1], acc_cnt.values[::-1], color=acc_cols[::-1], height=0.58, edgecolor="#0F172A", linewidth=0.6)
for i, v in enumerate(acc_cnt.values[::-1]):
    ax_l.text(v + max(acc_cnt.values) * 0.02, i, f"{v} PAM ({v/len(pam_clean)*100:.1f}%)", va="center", fontsize=8.5, fontweight="bold")
ax_l.set_xlim(0, max(acc_cnt.values) * 1.28)
ax_l.set_title("A) Accesibilidad Vial a los 651 Pasivos\npara Maquinaria de Remediación", fontsize=10.5, fontweight="bold")
ax_l.set_xlabel("Cantidad de Pasivos Mineros", fontsize=9, fontweight="bold")
ax_l.grid(axis="x", linestyle="--", alpha=0.35)

sup_km = vias_mtc_all.groupby("superficie_std")["long_km"].sum().sort_index()
sup_cols = ["#1E293B", "#F97316", "#CA8A04", "#94A3B8"]
w_s, _, _ = ax_r.pie(
    sup_km.values,
    autopct=lambda p: f"{p:.1f}%",
    pctdistance=0.72, startangle=120, colors=sup_cols[:len(sup_km)],
    wedgeprops=dict(width=0.50, edgecolor="white", linewidth=2),
    textprops=dict(color="white", fontweight="bold", fontsize=8.5),
)
ax_r.text(0, 0, f"{sup_km.sum():,.0f}\nkm viales", ha="center", va="center", fontsize=11, fontweight="bold")
ax_r.legend(w_s, [s.split(". ")[1] for s in sup_km.index], loc="lower center", bbox_to_anchor=(0.5, -0.22), ncol=2, frameon=False, fontsize=8.2)
ax_r.set_title("B) Estado de Superficie de Rodadura\nde toda la Red Vial de Puno (MTC)", fontsize=10.5, fontweight="bold")
fig.suptitle("Gráfico 08: Diagnóstico de Conectividad Vial MTC y Logística de Remediación Ambiental en Puno", fontsize=12, fontweight="bold", y=1.02)
fig.savefig(GRAF_DIR / "Grafico_08_Accesibilidad_Vial_Remediacion_y_Superficie.png", dpi=300, bbox_inches="tight")
plt.close(fig)

# GRAFICO 09: Radar / Spider Chart Multidimensional de las 6 Provincias Críticas
fig = plt.figure(figsize=(8.6, 6.2), dpi=300)
ax = fig.add_subplot(111, polar=True)
top6_p = prov_enr.sort_values("indice_vuln", ascending=False).head(6).copy()
metrics = ["pam_total", "bof_riesgo3km_ha", "concesiones_ha", "glaciares_hm3", "vias_total_km", "indice_vuln"]
metric_labels = ["Pasivos Mineros\n(N° PAM)", "Bofedal en Riesgo\n(< 3 km)", "Catastro Minero\n(Hectáreas)", "Reserva Glaciar\n(Hm³ Agua)", "Conectividad Vial\n(km MTC)", "Índice Global\nVulnerabilidad"]
angles = np.linspace(0, 2 * np.pi, len(metrics), endpoint=False).tolist()
angles += angles[:1]
radar_cols = ["#E11D48", "#2563EB", "#10B981", "#F59E0B", "#7C3AED", "#06B6D4"]
max_vals = {m: max(prov_enr[m].max(), 1e-6) for m in metrics}
for idx_r, (_, prow) in enumerate(top6_p.iterrows()):
    vals = [(prow[m] / max_vals[m]) * 100.0 for m in metrics]
    vals += vals[:1]
    c = radar_cols[idx_r % len(radar_cols)]
    ax.plot(angles, vals, color=c, linewidth=2.1, marker="o", markersize=4.5, label=prow["NOMBPROV"].title())
    ax.fill(angles, vals, color=c, alpha=0.10)
ax.set_xticks(angles[:-1])
ax.set_xticklabels(metric_labels, fontsize=8.8, fontweight="bold", color="#0F172A")
ax.set_ylim(0, 105)
ax.set_yticks([25, 50, 75, 100])
ax.set_yticklabels(["25%", "50%", "75%", "100%"], fontsize=7.5, color="#64748B")
ax.legend(loc="upper right", bbox_to_anchor=(1.34, 1.10), title="Top 6 Provincias Críticas", frameon=True, facecolor="white", fontsize=8.8)
ax.set_title("Gráfico 09: Perfil Multidimensional (Radar) de las 6 Provincias con Mayor Presión Minero-Hídrica", fontsize=11.5, fontweight="bold", pad=22)
fig.savefig(GRAF_DIR / "Grafico_09_Radar_Multidimensional_Provincias_Criticas.png", dpi=300, bbox_inches="tight")
plt.close(fig)

# GRAFICO 10: Diagrama de Pareto (Curva 80/20) de Concentración Distrital de Pasivos Mineros
fig, ax1 = plt.subplots(figsize=(9.8, 5.3), dpi=300)
d_pam = dist_enr[dist_enr["pam_total"] > 0].sort_values("pam_total", ascending=False).head(18).copy()
cum_pct = (d_pam["pam_total"].cumsum() / pam_clean.shape[0]) * 100.0
x_i = np.arange(len(d_pam))
ax1.bar(x_i, d_pam["pam_total"], color="#0284C7", edgecolor="#0F172A", linewidth=0.6, width=0.68, label="Pasivos Mineros por Distrito")
ax1.set_xticks(x_i)
ax1.set_xticklabels([d.title() for d in d_pam["NOMBDIST"]], rotation=38, ha="right", fontsize=8.3, fontweight="bold")
ax1.set_ylabel("N° de Pasivos Ambientales Mineros", fontsize=9.5, fontweight="bold", color="#0369A1")
ax2 = ax1.twinx()
ax2.plot(x_i, cum_pct, color="#E11D48", marker="D", markersize=5.5, linewidth=2.3, label="% Acumulado sobre Total Regional (651 PAM)")
ax2.axhline(80, color="#16A34A", linestyle="--", linewidth=1.6, label="Umbral de Pareto (80% de Pasivos)")
ax2.set_ylabel("Porcentaje Acumulado Regional (%)", fontsize=9.5, fontweight="bold", color="#E11D48")
ax2.set_ylim(0, 105)
ax1.grid(axis="y", linestyle="--", alpha=0.35)
l1, lb1 = ax1.get_legend_handles_labels()
l2, lb2 = ax2.get_legend_handles_labels()
ax1.legend(l1 + l2, lb1 + lb2, loc="center right", frameon=True, facecolor="white", fontsize=8.5)
ax1.set_title("Gráfico 10: Análisis de Pareto (80/20) — Concentración Espacial de Pasivos Mineros por Distrito en Puno", fontsize=11.4, fontweight="bold", pad=12)
fig.savefig(GRAF_DIR / "Grafico_10_Diagrama_Pareto_Concentracion_Pasivos.png", dpi=300, bbox_inches="tight")
plt.close(fig)

# GRAFICO 11: Violin + Boxplot del Índice de Peligro Espacial por Provincia Minera
fig, ax = plt.subplots(figsize=(9.6, 5.3), dpi=300)
top_p_names = pam_clean["PROVINCIA"].value_counts().head(8).index.tolist()
data_vio = [pam_clean[pam_clean["PROVINCIA"] == p]["indice_peligro"].values for p in top_p_names]
parts = ax.violinplot(data_vio, showmeans=False, showmedians=False, showextrema=False)
v_cols = ["#E11D48", "#F97316", "#EAB308", "#10B981", "#06B6D4", "#3B82F6", "#8B5CF6", "#EC4899"]
for pc, c in zip(parts["bodies"], v_cols):
    pc.set_facecolor(c)
    pc.set_edgecolor("#0F172A")
    pc.set_alpha(0.65)
ax.boxplot(data_vio, widths=0.18, patch_artist=True, boxprops=dict(facecolor="white", edgecolor="#0F172A"), medianprops=dict(color="#DC2626", linewidth=2))
ax.set_xticks(np.arange(1, len(top_p_names) + 1))
ax.set_xticklabels([p.title() for p in top_p_names], rotation=22, ha="right", fontsize=8.8, fontweight="bold")
ax.set_ylabel("Índice de Peligro Espacial del Pasivo (0 – 100 pts)", fontsize=9.8, fontweight="bold")
ax.set_title("Gráfico 11: Distribución Estadística (Violín + Boxplot) de Peligrosidad Minera en las 8 Provincias Críticas", fontsize=11.3, fontweight="bold", pad=12)
ax.grid(axis="y", linestyle="--", alpha=0.38)
fig.savefig(GRAF_DIR / "Grafico_11_Violin_Boxplot_Peligrosidad_Provincial.png", dpi=300, bbox_inches="tight")
plt.close(fig)

# GRAFICO 12: Balance Comparativo 100% Apilado entre las 3 Vertientes Hidrográficas de Puno
fig, ax = plt.subplots(figsize=(9.5, 5.0), dpi=300)
v_agg = cuencas_enr.groupby("vertiente")[["area_puno_km2", "bofedales_ha", "glaciares_hm3", "pam_total", "vias_total_km"]].sum()
cat_names = ["Superficie\nTerritorial (km²)", "Bofedales\nINAIGEM (ha)", "Reserva Glaciar\n2025 (Hm³)", "Pasivos Mineros\nMINEM (PAM)", "Red Vial\nMTC (km)"]
cols_agg = ["area_puno_km2", "bofedales_ha", "glaciares_hm3", "pam_total", "vias_total_km"]
pct_mat = v_agg[cols_agg].div(v_agg[cols_agg].sum(axis=0), axis=1) * 100.0
bottom = np.zeros(len(cols_agg))
v_palette = {"Vertiente del Titicaca": "#0284C7", "Vertiente del Atlántico (Amazonas)": "#10B981", "Vertiente del Pacífico": "#F59E0B"}
for v_name in pct_mat.index:
    vals = pct_mat.loc[v_name].values
    ax.bar(cat_names, vals, bottom=bottom, color=v_palette.get(v_name, "#6366F1"), width=0.52, edgecolor="white", linewidth=1.5, label=v_name)
    for i, v in enumerate(vals):
        if v >= 7.0:
            ax.text(i, bottom[i] + v / 2.0, f"{v:.1f}%", ha="center", va="center", color="white", fontweight="bold", fontsize=8.8)
    bottom += vals
ax.set_ylim(0, 105)
ax.set_ylabel("Participación Porcentual Regional (%)", fontsize=9.8, fontweight="bold")
ax.set_title("Gráfico 12: Balance Territorial por Vertiente Hidrográfica en Puno (Agua, Bofedales, Minería y Carreteras)", fontsize=11.3, fontweight="bold", pad=12)
ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.13), ncol=3, frameon=False, fontsize=9)
ax.grid(axis="y", linestyle="--", alpha=0.35)
fig.savefig(GRAF_DIR / "Grafico_12_Balance_Vertientes_Agua_Mineria_Vias.png", dpi=300, bbox_inches="tight")
plt.close(fig)

print("\n=== PREPROCESAMIENTO Y 12 GRAFICOS ESTADISTICOS COMPLETADOS CON EXITO ===", flush=True)
