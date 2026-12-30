# -*- coding: utf-8 -*-
"""
PROYECTO FINAL - CIENCIA DE DATOS GEOESPACIAL (UNA PUNO - INGENIERÍA DE SISTEMAS)
Script 04: Generador OOXML Nativo del Informe Académico en Microsoft Word (.docx)
Diseño inspirado fielmente en la plantilla institucional UNA PUNO:
 - Fuente global: Times New Roman, interlineado 1.5 (w:line="360")
 - Encabezado institucional en todas las páginas con Escudo UNA PUNO + Ingeniería de Sistemas
 - Pie de página con cinta geométrica carmesí y gris pizarra oscuro (#D81B43 / #18222B) + numeración
 - Portada formal con metadatos, enlace clicable a GitHub, Índices completos, Tablas estilizadas,
   Recuadros destacados y las 35 Figuras (Guía QGIS + 8 Vistas Directas de Lienzo QGIS +
   14 Composiciones Cartográficas + 12 Gráficos Estadísticos) cada una con su descripción analítica.
"""

import html
import struct
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
import pandas as pd

BASE_DIR = Path(r"D:\UNAP\2026\2026-II\Ciencia de datos\PROYECTO FINAL")
REC_DIR = BASE_DIR / "recursos_informe"
LIENZO_DIR = BASE_DIR / "vistas_directas_lienzo_qgis"
MAPAS_DIR = BASE_DIR / "mapas_qgis_exportados"
GRAF_DIR = BASE_DIR / "graficos_estadisticos"
RES_DIR = BASE_DIR / "resultados_estadisticos"

OUT_DOCX = BASE_DIR / "INFORME_PROYECTO_FINAL_CIENCIA_DATOS_RENSO_CHOQUEPATA_UNAP.docx"
GITHUB_URL = "https://github.com/Renso-Choquepata/An-lisis-Geoespacial-de-la-Presi-n-Ambiental-Minera-Qgis"

# Colors matching user's UNA PUNO template PDF
COL_CRIMSON = "C81E45"
COL_DARK = "18222B"
COL_GRAY = "5A6572"
COL_BLUSH_BG = "FDF2F4"
COL_CALLOUT_BG = "FCEEF2"
COL_BORDER_SOFT = "E5C7CF"


def esc(text: str) -> str:
    return html.escape(str(text), quote=True)


def get_png_size(path: Path):
    data = path.read_bytes()
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        w, h = struct.unpack(">II", data[16:24])
        return w, h
    raise ValueError(f"Archivo no es PNG válido: {path}")


class DocxBuilder:
    def __init__(self):
        self.body_xml = []
        self.images = []  # (rId, media_name, Path)
        self.hyperlinks = []  # (rId, url)
        self.img_counter = 0
        self.link_counter = 0
        self.doc_pr_id = 10

    def register_image(self, path: Path) -> str:
        self.img_counter += 1
        rid = f"rIdImg{self.img_counter}"
        mname = f"image_{self.img_counter:03d}.png"
        self.images.append((rid, mname, path))
        return rid

    def register_link(self, url: str) -> str:
        self.link_counter += 1
        rid = f"rIdLnk{self.link_counter}"
        self.hyperlinks.append((rid, url))
        return rid

    def add_raw(self, xml_str: str):
        self.body_xml.append(xml_str)

    def add_page_break(self):
        self.body_xml.append('<w:p><w:r><w:br w:type="page"/></w:r></w:p>')

    def add_hr(self, color=COL_CRIMSON, sz="12", space_before=120, space_after=120):
        self.body_xml.append(f"""
        <w:p>
          <w:pPr>
            <w:spacing w:before="{space_before}" w:after="{space_after}" w:line="240" w:lineRule="auto"/>
            <w:pBdr><w:bottom w:val="single" w:sz="{sz}" w:space="1" w:color="{color}"/></w:pBdr>
          </w:pPr>
        </w:p>""")

    def add_p(self, text="", bold=False, italic=False, size_pt=12, color=COL_DARK,
              align="both", space_before=0, space_after=140, line=360, style=None,
              first_line_indent=0, runs=None):
        """
        runs: optional list of dicts [{'text':..., 'bold':..., 'italic':..., 'color':..., 'size_pt':...}]
        line=360 -> 1.5 line spacing (240 = 1.0)
        """
        p_style = f'<w:pStyle w:val="{style}"/>' if style else ""
        ind_xml = f'<w:ind w:firstLine="{first_line_indent}"/>' if first_line_indent else ""
        ppr = f"""
        <w:pPr>
          {p_style}
          <w:spacing w:before="{space_before}" w:after="{space_after}" w:line="{line}" w:lineRule="auto"/>
          {ind_xml}
          <w:jc w:val="{align}"/>
        </w:pPr>"""

        if runs is None:
            runs = [{"text": text, "bold": bold, "italic": italic, "size_pt": size_pt, "color": color}]

        runs_xml = []
        for r in runs:
            b_xml = "<w:b/><w:bCs/>" if r.get("bold", False) else ""
            i_xml = "<w:i/><w:iCs/>" if r.get("italic", False) else ""
            sz_val = int(round(r.get("size_pt", size_pt) * 2))
            c_val = r.get("color", color)
            t_str = esc(r.get("text", ""))
            if "link_url" in r:
                rid = self.register_link(r["link_url"])
                runs_xml.append(f"""
                <w:hyperlink r:id="{rid}" w:history="1">
                  <w:r>
                    <w:rPr>
                      <w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/>
                      {b_xml}{i_xml}
                      <w:color w:val="{c_val}"/>
                      <w:u w:val="single"/>
                      <w:sz w:val="{sz_val}"/><w:szCs w:val="{sz_val}"/>
                    </w:rPr>
                    <w:t xml:space="preserve">{t_str}</w:t>
                  </w:r>
                </w:hyperlink>""")
            else:
                runs_xml.append(f"""
                <w:r>
                  <w:rPr>
                    <w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/>
                    {b_xml}{i_xml}
                    <w:color w:val="{c_val}"/>
                    <w:sz w:val="{sz_val}"/><w:szCs w:val="{sz_val}"/>
                  </w:rPr>
                  <w:t xml:space="preserve">{t_str}</w:t>
                </w:r>""")

        self.body_xml.append(f"<w:p>{ppr}{''.join(runs_xml)}</w:p>")

    def add_h1(self, num_str: str, title_str: str):
        self.add_p(
            runs=[
                {"text": f"{num_str}  ", "bold": True, "color": COL_CRIMSON, "size_pt": 14.5},
                {"text": title_str, "bold": True, "color": COL_DARK, "size_pt": 14.5},
            ],
            align="left", space_before=280, space_after=140, line=360, style="Heading1",
        )
        self.add_hr(color=COL_CRIMSON, sz="8", space_before=0, space_after=140)

    def add_h2(self, num_str: str, title_str: str):
        self.add_p(
            runs=[
                {"text": f"{num_str} ", "bold": True, "color": COL_CRIMSON, "size_pt": 12.5},
                {"text": title_str, "bold": True, "color": COL_DARK, "size_pt": 12.5},
            ],
            align="left", space_before=220, space_after=100, line=360, style="Heading2",
        )

    def add_h3(self, title_str: str):
        self.add_p(
            text=title_str, bold=True, color=COL_CRIMSON, size_pt=12,
            align="left", space_before=160, space_after=80, line=360, style="Heading3",
        )

    def add_bullet(self, lead_bold: str, rest_text: str):
        self.add_p(
            runs=[
                {"text": "•  ", "bold": True, "color": COL_CRIMSON, "size_pt": 12},
                {"text": lead_bold, "bold": True, "color": COL_DARK, "size_pt": 12},
                {"text": rest_text, "bold": False, "color": COL_DARK, "size_pt": 12},
            ],
            align="both", space_before=30, space_after=90, line=360,
        )

    def add_callout(self, title_txt: str, body_paragraphs: list, link_row=None):
        """Styled callout box matching the soft blush box on Page 2 of UNA PUNO template."""
        inner_ps = []
        t_esc = esc(title_txt)
        inner_ps.append(f"""
        <w:p>
          <w:pPr><w:spacing w:before="60" w:after="80" w:line="340" w:lineRule="auto"/></w:pPr>
          <w:r>
            <w:rPr>
              <w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/>
              <w:b/><w:color w:val="{COL_CRIMSON}"/><w:sz w:val="23"/><w:szCs w:val="23"/>
            </w:rPr>
            <w:t>{t_esc}</w:t>
          </w:r>
        </w:p>""")
        for bp in body_paragraphs:
            b_esc = esc(bp)
            inner_ps.append(f"""
            <w:p>
              <w:pPr><w:spacing w:before="20" w:after="70" w:line="340" w:lineRule="auto"/><w:jc w:val="both"/></w:pPr>
              <w:r>
                <w:rPr>
                  <w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/>
                  <w:color w:val="{COL_DARK}"/><w:sz w:val="22"/><w:szCs w:val="22"/>
                </w:rPr>
                <w:t xml:space="preserve">{b_esc}</w:t>
              </w:r>
            </w:p>""")
        if link_row:
            lbl, url = link_row
            rid = self.register_link(url)
            inner_ps.append(f"""
            <w:p>
              <w:pPr><w:spacing w:before="40" w:after="60" w:line="340" w:lineRule="auto"/></w:pPr>
              <w:r>
                <w:rPr>
                  <w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/>
                  <w:b/><w:color w:val="{COL_DARK}"/><w:sz w:val="22"/><w:szCs w:val="22"/>
                </w:rPr>
                <w:t xml:space="preserve">{esc(lbl)} </w:t>
              </w:r>
              <w:hyperlink r:id="{rid}" w:history="1">
                <w:r>
                  <w:rPr>
                    <w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/>
                    <w:b/><w:color w:val="{COL_CRIMSON}"/><w:u w:val="single"/><w:sz w:val="22"/><w:szCs w:val="22"/>
                  </w:rPr>
                  <w:t>{esc(url)}</w:t>
                </w:r>
              </w:hyperlink>
            </w:p>""")

        self.body_xml.append(f"""
        <w:tbl>
          <w:tblPr>
            <w:tblW w:w="5000" w:type="pct"/>
            <w:tblBorders>
              <w:top w:val="none"/>
              <w:left w:val="single" w:sz="24" w:space="0" w:color="{COL_CRIMSON}"/>
              <w:bottom w:val="none"/>
              <w:right w:val="none"/>
            </w:tblBorders>
            <w:tblCellMar>
              <w:top w:w="120" w:type="dxa"/>
              <w:left w:w="220" w:type="dxa"/>
              <w:bottom w:w="120" w:type="dxa"/>
              <w:right w:w="180" w:type="dxa"/>
            </w:tblCellMar>
          </w:tblPr>
          <w:tr>
            <w:tc>
              <w:tcPr><w:shd w:val="clear" w:color="auto" w:fill="{COL_CALLOUT_BG}"/></w:tcPr>
              {''.join(inner_ps)}
            </w:tc>
          </w:tr>
        </w:tbl>
        <w:p><w:pPr><w:spacing w:before="0" w:after="100"/></w:pPr></w:p>""")

    def add_table(self, caption: str, headers: list, rows: list, col_pcts: list = None):
        if caption:
            self.add_p(
                runs=[
                    {"text": caption.split(":")[0] + ":", "bold": True, "color": COL_CRIMSON, "size_pt": 11},
                    {"text": caption[len(caption.split(":")[0]) + 1:], "bold": True, "color": COL_DARK, "size_pt": 11},
                ],
                align="left", space_before=140, space_after=60, line=300,
            )

        if col_pcts is None:
            col_pcts = [int(5000 / len(headers))] * len(headers)

        # Header row
        hdr_cells = []
        for h_txt, w_pct in zip(headers, col_pcts):
            hdr_cells.append(f"""
            <w:tc>
              <w:tcPr>
                <w:tcW w:w="{w_pct}" w:type="pct"/>
                <w:tcBorders>
                  <w:top w:val="single" w:sz="12" w:space="0" w:color="{COL_CRIMSON}"/>
                  <w:bottom w:val="single" w:sz="10" w:space="0" w:color="{COL_CRIMSON}"/>
                </w:tcBorders>
              </w:tcPr>
              <w:p>
                <w:pPr><w:spacing w:before="60" w:after="60" w:line="280" w:lineRule="auto"/></w:pPr>
                <w:r>
                  <w:rPr>
                    <w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/>
                    <w:b/><w:color w:val="{COL_DARK}"/><w:sz w:val="21"/><w:szCs w:val="21"/>
                  </w:rPr>
                  <w:t>{esc(h_txt)}</w:t>
                </w:r>
              </w:p>
            </w:tc>""")

        body_trs = [f"<w:tr><w:trPr><w:tblHeader/></w:trPr>{''.join(hdr_cells)}</w:tr>"]
        for r_idx, row in enumerate(rows):
            fill_xml = f'<w:shd w:val="clear" w:color="auto" w:fill="{COL_BLUSH_BG}"/>' if (r_idx % 2 == 0) else ""
            is_last = (r_idx == len(rows) - 1)
            bot_bdr = f'<w:tcBorders><w:bottom w:val="single" w:sz="12" w:space="0" w:color="{COL_CRIMSON}"/></w:tcBorders>' if is_last else ""
            tcs = []
            for c_idx, (cell_val, w_pct) in enumerate(zip(row, col_pcts)):
                b_tag = "<w:b/>" if c_idx == 0 else ""
                tcs.append(f"""
                <w:tc>
                  <w:tcPr>
                    <w:tcW w:w="{w_pct}" w:type="pct"/>
                    {fill_xml}
                    {bot_bdr}
                  </w:tcPr>
                  <w:p>
                    <w:pPr><w:spacing w:before="45" w:after="45" w:line="280" w:lineRule="auto"/></w:pPr>
                    <w:r>
                      <w:rPr>
                        <w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/>
                        {b_tag}<w:color w:val="{COL_DARK}"/><w:sz w:val="20"/><w:szCs w:val="20"/>
                      </w:rPr>
                      <w:t xml:space="preserve">{esc(cell_val)}</w:t>
                    </w:r>
                  </w:p>
                </w:tc>""")
            body_trs.append(f"<w:tr>{''.join(tcs)}</w:tr>")

        self.body_xml.append(f"""
        <w:tbl>
          <w:tblPr>
            <w:tblW w:w="5000" w:type="pct"/>
            <w:tblCellMar>
              <w:top w:w="50" w:type="dxa"/>
              <w:left w:w="110" w:type="dxa"/>
              <w:bottom w:w="50" w:type="dxa"/>
              <w:right w:w="110" w:type="dxa"/>
            </w:tblCellMar>
          </w:tblPr>
          {''.join(body_trs)}
        </w:tbl>
        <w:p><w:pPr><w:spacing w:before="0" w:after="120"/></w:pPr></w:p>""")

    def add_figure(self, img_path: Path, fig_num: int, title: str, description: str,
                   source_note: str = "Elaboración propia en QGIS 4.4.0 / Python Geoespacial con datos oficiales (2026).",
                   max_w_cm: float = 15.8, max_h_cm: float = 10.6):
        rid = self.register_image(img_path)
        px_w, px_h = get_png_size(img_path)
        emu_per_cm = 360000
        max_w_emu = int(max_w_cm * emu_per_cm)
        max_h_emu = int(max_h_cm * emu_per_cm)

        scale = min(max_w_emu / px_w, max_h_emu / px_h)
        cx = int(px_w * scale)
        cy = int(px_h * scale)
        self.doc_pr_id += 1
        did = self.doc_pr_id

        # Figure caption header
        self.add_p(
            runs=[
                {"text": f"Figura {fig_num}. ", "bold": True, "color": COL_CRIMSON, "size_pt": 11.5},
                {"text": title, "bold": True, "color": COL_DARK, "size_pt": 11.5},
            ],
            align="center", space_before=180, space_after=60, line=300,
        )

        # Centered image drawing
        self.body_xml.append(f"""
        <w:p>
          <w:pPr>
            <w:spacing w:before="20" w:after="60" w:line="240" w:lineRule="auto"/>
            <w:jc w:val="center"/>
          </w:pPr>
          <w:r>
            <w:drawing>
              <wp:inline distT="0" distB="0" distL="0" distR="0">
                <wp:extent cx="{cx}" cy="{cy}"/>
                <wp:docPr id="{did}" name="Figura_{fig_num}"/>
                <wp:cNvGraphicFramePr>
                  <a:graphicFrameLocks xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" noChangeAspect="1"/>
                </wp:cNvGraphicFramePr>
                <a:graphic xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">
                  <a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">
                    <pic:pic xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture">
                      <pic:nvPicPr>
                        <pic:cNvPr id="{did}" name="Figura_{fig_num}.png"/>
                        <pic:cNvPicPr/>
                      </pic:nvPicPr>
                      <pic:blipFill>
                        <a:blip r:embed="{rid}"/>
                        <a:stretch><a:fillRect/></a:stretch>
                      </pic:blipFill>
                      <pic:spPr>
                        <a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm>
                        <a:prstGeom prst="rect"><a:avLst/></a:prstGeom>
                        <a:ln w="9525"><a:solidFill><a:srgbClr val="CBD5E1"/></a:solidFill></a:ln>
                      </pic:spPr>
                    </pic:pic>
                  </a:graphicData>
                </a:graphic>
              </wp:inline>
            </w:drawing>
          </w:r>
        </w:p>""")

        # Source note
        self.add_p(
            runs=[
                {"text": "Fuente: ", "bold": True, "italic": True, "color": COL_GRAY, "size_pt": 10},
                {"text": source_note, "italic": True, "color": COL_GRAY, "size_pt": 10},
            ],
            align="center", space_before=0, space_after=80, line=280,
        )

        # Analytical description block
        self.add_p(
            runs=[
                {"text": "Descripción e interpretación analítica: ", "bold": True, "color": COL_CRIMSON, "size_pt": 11.5},
                {"text": description, "bold": False, "color": COL_DARK, "size_pt": 11.5},
            ],
            align="both", space_before=20, space_after=180, line=360,
        )

    def save(self, out_path: Path, logo_path: Path, ribbon_path: Path):
        logo_w, logo_h = get_png_size(logo_path)
        l_cy = int(1.18 * 360000)
        l_cx = int(logo_w * (l_cy / logo_h))

        rib_w, rib_h = get_png_size(ribbon_path)
        r_cx = int(16.5 * 360000)
        r_cy = int(rib_h * (r_cx / rib_w))

        content_types = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Default Extension="png" ContentType="image/png"/>
  <Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
  <Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>
  <Override PartName="/word/settings.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.settings+xml"/>
  <Override PartName="/word/header1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.header+xml"/>
  <Override PartName="/word/footer1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"/>
</Types>"""

        root_rels = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
</Relationships>"""

        doc_rels_items = [
            '<Relationship Id="rIdStyles" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>',
            '<Relationship Id="rIdSettings" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/settings" Target="settings.xml"/>',
            '<Relationship Id="rIdHdr1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/header" Target="header1.xml"/>',
            '<Relationship Id="rIdFtr1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/footer" Target="footer1.xml"/>',
        ]
        for rid, mname, _ in self.images:
            doc_rels_items.append(
                f'<Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/{mname}"/>'
            )
        for rid, url in self.hyperlinks:
            doc_rels_items.append(
                f'<Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink" Target="{esc(url)}" TargetMode="External"/>'
            )
        doc_rels = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  {''.join(doc_rels_items)}
</Relationships>"""

        hdr_rels = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rIdLogo" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/logo_unap.png"/>
</Relationships>"""

        ftr_rels = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rIdRibbon" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/cinta_inferior_unap.png"/>
</Relationships>"""

        styles_xml = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:docDefaults>
    <w:rPrDefault>
      <w:rPr>
        <w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:eastAsia="Times New Roman" w:cs="Times New Roman"/>
        <w:color w:val="{COL_DARK}"/>
        <w:sz w:val="24"/><w:szCs w:val="24"/>
        <w:lang w:val="es-PE"/>
      </w:rPr>
    </w:rPrDefault>
    <w:pPrDefault>
      <w:pPr><w:spacing w:after="140" w:line="360" w:lineRule="auto"/></w:pPr>
    </w:pPrDefault>
  </w:docDefaults>
  <w:style w:type="paragraph" w:default="1" w:styleId="Normal">
    <w:name w:val="Normal"/>
    <w:qFormat/>
  </w:style>
  <w:style w:type="paragraph" w:styleId="Heading1">
    <w:name w:val="heading 1"/>
    <w:basedOn w:val="Normal"/>
    <w:qFormat/>
    <w:pPr><w:keepNext/><w:outlineLvl w:val="0"/></w:pPr>
  </w:style>
  <w:style w:type="paragraph" w:styleId="Heading2">
    <w:name w:val="heading 2"/>
    <w:basedOn w:val="Normal"/>
    <w:qFormat/>
    <w:pPr><w:keepNext/><w:outlineLvl w:val="1"/></w:pPr>
  </w:style>
  <w:style w:type="paragraph" w:styleId="Heading3">
    <w:name w:val="heading 3"/>
    <w:basedOn w:val="Normal"/>
    <w:qFormat/>
    <w:pPr><w:keepNext/><w:outlineLvl w:val="2"/></w:pPr>
  </w:style>
</w:styles>"""

        settings_xml = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:settings xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:zoom w:percent="100"/>
  <w:defaultTabStop w:val="708"/>
</w:settings>"""

        header1_xml = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:hdr xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
       xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
       xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing">
  <w:tbl>
    <w:tblPr><w:tblW w:w="5000" w:type="pct"/></w:tblPr>
    <w:tr>
      <w:tc>
        <w:tcPr><w:tcW w:w="480" w:type="pct"/><w:vAlign w:val="center"/></w:tcPr>
        <w:p>
          <w:pPr><w:spacing w:before="0" w:after="0" w:line="240" w:lineRule="auto"/></w:pPr>
          <w:r>
            <w:drawing>
              <wp:inline distT="0" distB="0" distL="0" distR="0">
                <wp:extent cx="{l_cx}" cy="{l_cy}"/>
                <wp:docPr id="1" name="Escudo_UNAP"/>
                <a:graphic xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">
                  <a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">
                    <pic:pic xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture">
                      <pic:nvPicPr><pic:cNvPr id="1" name="logo_unap.png"/><pic:cNvPicPr/></pic:nvPicPr>
                      <pic:blipFill><a:blip r:embed="rIdLogo"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>
                      <pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{l_cx}" cy="{l_cy}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr>
                    </pic:pic>
                  </a:graphicData>
                </a:graphic>
              </wp:inline>
            </w:drawing>
          </w:r>
        </w:p>
      </w:tc>
      <w:tc>
        <w:tcPr><w:tcW w:w="3020" w:type="pct"/><w:vAlign w:val="center"/></w:tcPr>
        <w:p>
          <w:pPr><w:spacing w:before="0" w:after="20" w:line="240" w:lineRule="auto"/></w:pPr>
          <w:r>
            <w:rPr>
              <w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/>
              <w:b/><w:color w:val="{COL_DARK}"/><w:sz w:val="23"/><w:szCs w:val="23"/>
            </w:rPr>
            <w:t>UNA PUNO</w:t>
          </w:r>
        </w:p>
        <w:p>
          <w:pPr><w:spacing w:before="0" w:after="0" w:line="240" w:lineRule="auto"/></w:pPr>
          <w:r>
            <w:rPr>
              <w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/>
              <w:color w:val="{COL_GRAY}"/><w:sz w:val="17"/><w:szCs w:val="17"/>
            </w:rPr>
            <w:t>INGENIERÍA DE SISTEMAS · FIMEES</w:t>
          </w:r>
        </w:p>
      </w:tc>
      <w:tc>
        <w:tcPr><w:tcW w:w="1500" w:type="pct"/><w:vAlign w:val="center"/></w:tcPr>
        <w:p>
          <w:pPr><w:spacing w:before="0" w:after="0" w:line="240" w:lineRule="auto"/><w:jc w:val="right"/></w:pPr>
          <w:r>
            <w:rPr>
              <w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/>
              <w:i/><w:color w:val="{COL_GRAY}"/><w:sz w:val="17"/><w:szCs w:val="17"/>
            </w:rPr>
            <w:t>Ciencia de Datos · 2026–II</w:t>
          </w:r>
        </w:p>
      </w:tc>
    </w:tr>
  </w:tbl>
  <w:p><w:pPr><w:spacing w:before="40" w:after="80"/></w:pPr></w:p>
</w:hdr>"""

        footer1_xml = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:ftr xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
       xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
       xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing">
  <w:p>
    <w:pPr><w:spacing w:before="0" w:after="40" w:line="240" w:lineRule="auto"/><w:jc w:val="right"/></w:pPr>
    <w:r>
      <w:rPr>
        <w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/>
        <w:color w:val="{COL_GRAY}"/><w:sz w:val="18"/><w:szCs w:val="18"/>
      </w:rPr>
      <w:t xml:space="preserve">Choquepata Puma, Renso Erik — Proyecto Final Ciencia de Datos (QGIS)   |   Página </w:t>
    </w:r>
    <w:fldSimple w:instr="PAGE">
      <w:r>
        <w:rPr>
          <w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/>
          <w:b/><w:color w:val="{COL_CRIMSON}"/><w:sz w:val="18"/><w:szCs w:val="18"/>
        </w:rPr>
        <w:t>1</w:t>
      </w:r>
    </w:fldSimple>
  </w:p>
  <w:p>
    <w:pPr><w:spacing w:before="0" w:after="0" w:line="240" w:lineRule="auto"/><w:jc w:val="center"/></w:pPr>
    <w:r>
      <w:drawing>
        <wp:inline distT="0" distB="0" distL="0" distR="0">
          <wp:extent cx="{r_cx}" cy="{r_cy}"/>
          <wp:docPr id="2" name="Cinta_UNAP"/>
          <a:graphic xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">
            <a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">
              <pic:pic xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture">
                <pic:nvPicPr><pic:cNvPr id="2" name="cinta_inferior_unap.png"/><pic:cNvPicPr/></pic:nvPicPr>
                <pic:blipFill><a:blip r:embed="rIdRibbon"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>
                <pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{r_cx}" cy="{r_cy}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr>
              </pic:pic>
            </a:graphicData>
          </a:graphic>
        </wp:inline>
      </w:drawing>
    </w:r>
  </w:p>
</w:ftr>"""

        document_xml = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
            xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
            xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing">
  <w:body>
    {''.join(self.body_xml)}
    <w:sectPr>
      <w:headerReference w:type="default" r:id="rIdHdr1"/>
      <w:footerReference w:type="default" r:id="rIdFtr1"/>
      <w:pgSz w:w="11906" w:h="16838"/>
      <w:pgMar w:top="1350" w:right="1417" w:bottom="1300" w:left="1417" w:header="560" w:footer="340" w:gutter="0"/>
    </w:sectPr>
  </w:body>
</w:document>"""

        # Validate every generated XML string for strict OOXML well-formedness!
        for xml_label, xml_content in [
            ("[Content_Types].xml", content_types),
            ("_rels/.rels", root_rels),
            ("document.xml.rels", doc_rels),
            ("styles.xml", styles_xml),
            ("settings.xml", settings_xml),
            ("header1.xml", header1_xml),
            ("footer1.xml", footer1_xml),
            ("document.xml", document_xml),
        ]:
            ET.fromstring(xml_content.encode("utf-8"))

        with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("[Content_Types].xml", content_types)
            zf.writestr("_rels/.rels", root_rels)
            zf.writestr("word/_rels/document.xml.rels", doc_rels)
            zf.writestr("word/_rels/header1.xml.rels", hdr_rels)
            zf.writestr("word/_rels/footer1.xml.rels", ftr_rels)
            zf.writestr("word/styles.xml", styles_xml)
            zf.writestr("word/settings.xml", settings_xml)
            zf.writestr("word/header1.xml", header1_xml)
            zf.writestr("word/footer1.xml", footer1_xml)
            zf.writestr("word/document.xml", document_xml)
            zf.write(logo_path, "word/media/logo_unap.png")
            zf.write(ribbon_path, "word/media/cinta_inferior_unap.png")
            for _, mname, img_p in self.images:
                zf.write(img_p, f"word/media/{mname}")


# =========================================================================
# CONSTRUCCION DEL CONTENIDO COMPLETO DEL INFORME WORD
# =========================================================================
doc = DocxBuilder()

# Load summary statistics for accurate dynamic tables
df_prov = pd.read_csv(RES_DIR / "resumen_13_provincias_puno.csv")
df_dist = pd.read_csv(RES_DIR / "resumen_108_distritos_puno.csv")
df_cuen = pd.read_csv(RES_DIR / "resumen_23_cuencas_ana_puno.csv")

# -------------------------------------------------------------------------
# PAGINA 1: PORTADA INSTITUCIONAL UNA PUNO (ESTILO FIEL A PLANTILLA ADJUNTA)
# -------------------------------------------------------------------------
doc.add_p("UNIVERSIDAD NACIONAL DEL ALTIPLANO – PUNO", bold=True, size_pt=13.5, color=COL_DARK, align="left", space_before=60, space_after=30, line=280)
doc.add_p("FACULTAD DE INGENIERÍA MECÁNICA ELÉCTRICA, ELECTRÓNICA Y SISTEMAS", bold=False, size_pt=10.5, color=COL_GRAY, align="left", space_before=0, space_after=20, line=260)
doc.add_p("ESCUELA PROFESIONAL DE INGENIERÍA DE SISTEMAS", bold=True, size_pt=11, color=COL_CRIMSON, align="left", space_before=0, space_after=220, line=260)

# Two-column cover metadata block matching Page 1 of user's PDF
doc.add_raw(f"""
<w:tbl>
  <w:tblPr><w:tblW w:w="5000" w:type="pct"/></w:tblPr>
  <w:tr>
    <w:tc>
      <w:tcPr><w:tcW w:w="3200" w:type="pct"/></w:tcPr>
      <w:p><w:pPr><w:spacing w:before="0" w:after="40" w:line="300" w:lineRule="auto"/></w:pPr>
        <w:r><w:rPr><w:b/><w:color w:val="{COL_CRIMSON}"/><w:sz w:val="21"/></w:rPr><w:t>DIRIGIDO A</w:t></w:r>
      </w:p>
      <w:p><w:pPr><w:spacing w:before="0" w:after="30" w:line="300" w:lineRule="auto"/></w:pPr>
        <w:r><w:rPr><w:b/><w:color w:val="{COL_DARK}"/><w:sz w:val="23"/></w:rPr><w:t>Ing. TAPIA CATACORA PABLO CESAR</w:t></w:r>
      </w:p>
      <w:p><w:pPr><w:spacing w:before="0" w:after="70" w:line="300" w:lineRule="auto"/></w:pPr>
        <w:r><w:rPr><w:color w:val="{COL_GRAY}"/><w:sz w:val="21"/></w:rPr><w:t>Curso: Ciencia de Datos</w:t></w:r>
      </w:p>
      <w:p><w:pPr><w:spacing w:before="0" w:after="30" w:line="300" w:lineRule="auto"/></w:pPr>
        <w:r><w:rPr><w:b/><w:color w:val="{COL_CRIMSON}"/><w:sz w:val="21"/></w:rPr><w:t xml:space="preserve">Autor: </w:t></w:r>
        <w:r><w:rPr><w:b/><w:color w:val="{COL_DARK}"/><w:sz w:val="21"/></w:rPr><w:t>Choquepata Puma, Renso Erik</w:t></w:r>
      </w:p>
      <w:p><w:pPr><w:spacing w:before="0" w:after="0" w:line="300" w:lineRule="auto"/></w:pPr>
        <w:r><w:rPr><w:b/><w:color w:val="{COL_CRIMSON}"/><w:sz w:val="21"/></w:rPr><w:t xml:space="preserve">Semestre Académico: </w:t></w:r>
        <w:r><w:rPr><w:color w:val="{COL_DARK}"/><w:sz w:val="21"/></w:rPr><w:t>2026–II</w:t></w:r>
      </w:p>
    </w:tc>
    <w:tc>
      <w:tcPr><w:tcW w:w="1800" w:type="pct"/></w:tcPr>
      <w:p><w:pPr><w:spacing w:before="0" w:after="40" w:line="300" w:lineRule="auto"/><w:jc w:val="right"/></w:pPr>
        <w:r><w:rPr><w:b/><w:color w:val="{COL_CRIMSON}"/><w:sz w:val="21"/></w:rPr><w:t>PROYECTO FINAL</w:t></w:r>
      </w:p>
      <w:p><w:pPr><w:spacing w:before="0" w:after="30" w:line="300" w:lineRule="auto"/><w:jc w:val="right"/></w:pPr>
        <w:r><w:rPr><w:b/><w:color w:val="{COL_CRIMSON}"/><w:sz w:val="21"/></w:rPr><w:t>Fecha de entrega</w:t></w:r>
      </w:p>
      <w:p><w:pPr><w:spacing w:before="0" w:after="0" w:line="300" w:lineRule="auto"/><w:jc w:val="right"/></w:pPr>
        <w:r><w:rPr><w:color w:val="{COL_DARK}"/><w:sz w:val="21"/></w:rPr><w:t>29 de diciembre de 2026</w:t></w:r>
      </w:p>
    </w:tc>
  </w:tr>
</w:tbl>""")

doc.add_p(
    "Análisis Geoespacial de la Presión Ambiental Minera, Conectividad Vial (MTC) y Vulnerabilidad de Bofedales Altoandinos y Recursos Hídricos en la Región Puno",
    bold=True, size_pt=18.5, color=COL_DARK, align="left", space_before=280, space_after=90, line=340,
)
doc.add_p(
    "Procesamiento Multidepartamental en QGIS 4.4.0 y Python · Proyecto de Fin de Semestre, 2026–II",
    bold=False, size_pt=11.5, color=COL_GRAY, align="left", space_before=0, space_after=220, line=300,
)

doc.add_hr(color=COL_CRIMSON, sz="12", space_before=80, space_after=160)
doc.add_p("MODELAMIENTO GEOESPACIAL Y CIENCIA DE DATOS EN QGIS 4.4.0", bold=True, size_pt=13, color=COL_DARK, align="center", space_before=20, space_after=40, line=320)
doc.add_p("INEI · ANA · MTC · INAIGEM · MINEM · OSINERGMIN · SERNANP", bold=True, size_pt=11, color=COL_CRIMSON, align="center", space_before=0, space_after=140, line=300)
doc.add_hr(color=COL_CRIMSON, sz="8", space_before=0, space_after=220)

doc.add_p("ESTUDIANTE RESPONSABLE", bold=True, size_pt=12, color=COL_CRIMSON, align="left", space_before=60, space_after=60, line=320)
doc.add_p("1. Choquepata Puma, Renso Erik — Escuela Profesional de Ingeniería de Sistemas (UNA PUNO).", bold=False, size_pt=12, color=COL_DARK, align="left", space_before=0, space_after=180, line=340)

doc.add_callout(
    "ENLACE OFICIAL DEL REPOSITORIO EN GITHUB (PROYECTO PROCESADO + DOCUMENTACIÓN)",
    [
        "El proyecto completo procesado en QGIS 4.4.0 (PROYECTO_FINAL_PUNO_QGIS.qgz), la geodatabase espacial indexada (PUNO_MINERIA_BOFEDALES_AGUA.gpkg), los scripts reproducibles en Python, las 22 vistas cartográficas y los 12 gráficos estadísticos se encuentran alojados en el siguiente repositorio público:"
    ],
    link_row=("Repositorio GitHub:", GITHUB_URL),
)
doc.add_page_break()


# -------------------------------------------------------------------------
# PAGINA 2: PROPOSITO DEL TRABAJO Y FICHA DE DATOS GENERALES
# -------------------------------------------------------------------------
doc.add_p("PROPÓSITO DEL TRABAJO", bold=True, size_pt=14, color=COL_CRIMSON, align="left", space_before=40, space_after=60, line=340)
doc.add_hr(color=COL_CRIMSON, sz="10", space_before=0, space_after=140)
doc.add_p(
    "El presente proyecto final de Ciencia de Datos tiene como propósito integrar, preprocesar, modelar y visualizar conjuntos de datos espaciales oficiales de múltiples entidades del Estado peruano (INEI, Autoridad Nacional del Agua - ANA, Ministerio de Transportes y Comunicaciones - MTC, INAIGEM, Ministerio de Energía y Minas - MINEM/OSINERGMIN y SERNANP) mediante el software geoespacial QGIS 4.4.0 y librerías científicas de Python. El análisis se centra exclusivamente en el departamento de Puno para cuantificar la presión ambiental que ejercen 651 pasivos ambientales mineros y la red vial sobre 7,180 bofedales altoandinos, 245 glaciares, 822 lagunas y la red hidrográfica tributaria del Lago Titicaca.",
    align="both", space_after=160, line=360,
)

doc.add_callout(
    "ENFOQUE DIFERENCIADOR Y OPTIMIZACIÓN COMPUTACIONAL",
    [
        "A diferencia de estudios descriptivos convencionales, este proyecto cruza seis dimensiones territoriales reales del Altiplano puneño (minería histórica, humedales bofedales, reservas glaciares 2025, cuencas hidrográficas, áreas protegidas y las 3 jerarquías de carreteras del MTC). Asimismo, conforme a los lineamientos técnicos del curso, el alcance geométrico nacional fue recortado estrictamente al departamento de Puno (13 provincias y 108 distritos) en proyección métrica oficial WGS 84 / UTM Zona 19S (EPSG:32719), garantizando fluidez gráfica y precisión milimétrica en QGIS."
    ],
)

doc.add_p("I. Datos Generales del Proyecto", bold=True, size_pt=13, color=COL_DARK, align="left", space_before=140, space_after=80, line=340)
doc.add_table(
    "",
    ["Atributo Institucional", "Descripción Detallada del Proyecto"],
    [
        ["Título del proyecto", "Análisis Geoespacial de la Presión Ambiental Minera, Conectividad Vial (MTC) y Vulnerabilidad de Bofedales Altoandinos y Recursos Hídricos en la Región Puno."],
        ["Universidad / Facultad", "Universidad Nacional del Altiplano (UNA PUNO) — Facultad de Ingeniería Mecánica Eléctrica, Electrónica y Sistemas (FIMEES)."],
        ["Escuela Profesional", "Ingeniería de Sistemas."],
        ["Asignatura y Periodo", "Ciencia de Datos — Semestre Académico 2026–II."],
        ["Docente del Curso", "Ing. TAPIA CATACORA PABLO CESAR."],
        ["Autor del Proyecto", "Choquepata Puma, Renso Erik."],
        ["Ámbito Geográfico", "Departamento de Puno (13 provincias, 108 distritos, 23 unidades hidrográficas) — CRS: EPSG:32719 (UTM Zona 19S)."],
        ["Software Geoespacial", "QGIS 4.4.0-Auckland + Motor Espacial PyQGIS / Python 3.12 (GeoPandas, Shapely, Matplotlib, GDAL/OGR)."],
        ["Volumen Procesado", "25 tablas vectoriales en GeoPackage (36 capas estilizadas en 7 grupos, 11 temas interactivos, 14 composiciones y 35 figuras)."],
        ["Repositorio GitHub", GITHUB_URL],
    ],
    col_pcts=[1550, 3450],
)
doc.add_page_break()


# -------------------------------------------------------------------------
# PAGINAS 3-4: INDICE GENERAL, INDICE DE FIGURAS E INDICE DE TABLAS
# -------------------------------------------------------------------------
doc.add_p("ÍNDICE GENERAL DE CONTENIDOS", bold=True, size_pt=14, color=COL_CRIMSON, align="left", space_before=40, space_after=60, line=340)
doc.add_hr(color=COL_CRIMSON, sz="10", space_before=0, space_after=120)

toc_items = [
    ("PORTADA INSTITUCIONAL Y ENLACE AL REPOSITORIO GITHUB", "Pág. 1", True),
    ("PROPÓSITO DEL TRABAJO Y FICHA DE DATOS GENERALES", "Pág. 2", True),
    ("ÍNDICE GENERAL, ÍNDICE DE FIGURAS E ÍNDICE DE TABLAS", "Pág. 3", True),
    ("1. CONTEXTO TERRITORIAL, ENTORNO REGIONAL Y PLANTEAMIENTO DEL PROBLEMA", "Cap. 1", True),
    ("    1.1. El entorno geográfico, hídrico y ecológico del departamento de Puno", "Secc. 1.1", False),
    ("    1.2. Planteamiento del problema: pasivos ambientales mineros y presión vial", "Secc. 1.2", False),
    ("    1.3. Propósito analítico y objetivos del proyecto geoespacial", "Secc. 1.3", False),
    ("2. HERRAMIENTAS TECNOLÓGICAS Y FUENTES DE DATOS ESPACIALES OFICIALES", "Cap. 2", True),
    ("    2.1. Entorno de software geoespacial (QGIS 4.4.0, PyQGIS y stack de Ciencia de Datos)", "Secc. 2.1", False),
    ("    2.2. Fuentes institucionales y catálogo de datasets espaciales seleccionados", "Secc. 2.2", False),
    ("    2.3. Sistema de Referencia de Coordenadas adoptado (WGS 84 / UTM Zona 19S)", "Secc. 2.3", False),
    ("3. PROCEDIMIENTO METODOLÓGICO Y CONSTRUCCIÓN DEL PROYECTO", "Cap. 3", True),
    ("    3.1. Selección, extracción, limpieza topológica y preprocesamiento de datasets", "Secc. 3.1", False),
    ("    3.2. Organización en capas en QGIS y reducción departamental/distrital (rendimiento)", "Secc. 3.2", False),
    ("    3.3. Mejoras visuales: simbología geométrica, 7 paletas de colores, diagramas y algoritmos", "Secc. 3.3", False),
    ("    3.4. formulación matemática del Índice Compuesto de Vulnerabilidad Hídrico-Minera", "Secc. 3.4", False),
    ("4. RESULTADOS GEOESPACIALES, ANÁLISIS EN QGIS Y ESTADÍSTICA MULTIVARIADA", "Cap. 4", True),
    ("    4.1. Guía práctica de ingreso a Capas, Temas (Ojito) y Composiciones en QGIS 4.4.0", "Secc. 4.1", False),
    ("    4.2. Resultados directos en el Lienzo de Trabajo de QGIS (Vistas solo en QGIS)", "Secc. 4.2", False),
    ("    4.3. Resultados en Composiciones Cartográficas de Impresión (14 Mapas Temáticos)", "Secc. 4.3", False),
    ("    4.4. Resultados estadísticos de Ciencia de Datos y tablas cuantitativas regionales", "Secc. 4.4", False),
    ("5. CONCLUSIONES Y RECOMENDACIONES", "Cap. 5", True),
    ("    5.1. Conclusiones basadas en la evidencia espacial y estadística hallada", "Secc. 5.1", False),
    ("    5.2. Recomendaciones técnicas para la remediación ambiental y gestión territorial en Puno", "Secc. 5.2", False),
    ("6. REFERENCIAS BIBLIOGRÁFICAS Y FUENTES DE DATOS ABIERTOS", "Cap. 6", True),
]
for t_label, t_ref, is_top in toc_items:
    doc.add_p(
        runs=[
            {"text": t_label, "bold": is_top, "color": COL_DARK if is_top else COL_GRAY, "size_pt": 11.5 if is_top else 11},
            {"text": f"   ................................   {t_ref}", "bold": is_top, "color": COL_CRIMSON if is_top else COL_GRAY, "size_pt": 10.5},
        ],
        align="left", space_before=35 if is_top else 10, space_after=45 if is_top else 25, line=300,
    )

doc.add_p("ÍNDICE DE FIGURAS, MAPAS EN QGIS Y GRÁFICOS ESTADÍSTICOS (35 FIGURAS)", bold=True, size_pt=13, color=COL_CRIMSON, align="left", space_before=220, space_after=60, line=340)
doc.add_hr(color=COL_CRIMSON, sz="8", space_before=0, space_after=100)

fig_index_list = [
    "Figura 1. Guía visual anotada de la interfaz de QGIS 4.4.0: Panel de Capas, Temas (Ojito) y Menú Proyecto → Composiciones.",
    "Figura 2. [Vista Directa en Lienzo QGIS] Vista Principal Limpia: Vulnerabilidad distrital, bofedales, ríos, Lago Titicaca y pasivos mineros.",
    "Figura 3. [Vista Directa en Lienzo QGIS] Red Vial Oficial del MTC en Puno (Nacional, Departamental y Vecinal) sobre densidad vial.",
    "Figura 4. [Vista Directa en Lienzo QGIS] Accesibilidad vial a los 651 pasivos mineros según tipo de superficie de rodadura.",
    "Figura 5. [Vista Directa en Lienzo QGIS] Ciencia de Datos en el lienzo: Mapa de Calor Kernel y Malla Hexagonal Bivariada de 15 km.",
    "Figura 6. [Vista Directa en Lienzo QGIS] Diagramas de Pastel nativos renderizados dinámicamente sobre las 13 provincias de Puno.",
    "Figura 7. [Vista Directa en Lienzo QGIS] Agrupación dinámica de Clusters Numéricos de minas, burbujas de peligro y catastro minero.",
    "Figura 8. [Vista Directa en Lienzo QGIS] Acercamiento en el lienzo Zona Norte: Anillos Multi-Buffer (1.5–5 km) y Vectores de Amenaza.",
    "Figura 9. [Vista Directa en Lienzo QGIS] Acercamiento en el lienzo Zona Sur: Bofedales críticos, red vial y ribera occidental del Titicaca.",
    "Figura 10. [Composición QGIS 01] Mapa Maestro de Presión Ambiental Minera sobre Bofedales Altoandinos y Red Hídrica en Puno.",
    "Figura 11. [Composición QGIS 02] Mapa de Infraestructura Vial Oficial del MTC en Puno (Nacional, Departamental y Vecinal).",
    "Figura 12. [Composición QGIS 03] Mapa de Logística Vial para Remediación Ambiental y Superficie de Carreteras en Puno.",
    "Figura 13. [Composición QGIS 04] Mapa de Interacción Carreteras – Ecosistemas: Fragmentación Vial de Bofedales Altoandinos.",
    "Figura 14. [Composición QGIS 05] Mapa de Calor Kernel y Teselación Hexagonal Bivariada de 15 km (Hotspots Minería-Agua).",
    "Figura 15. [Composición QGIS 06] Mapa Estadístico con Diagramas de Pastel de Tipología de Pasivos por Provincia (Paleta Sunset).",
    "Figura 16. [Composición QGIS 07] Mapa con Diagramas de Barras: Bofedal Conservado vs. Bofedal en Riesgo vs. Concesiones.",
    "Figura 17. [Composición QGIS 08] Mapa con Diagramas de Barras Viales: Extensión de Carreteras MTC en las 13 Provincias.",
    "Figura 18. [Composición QGIS 09] Mapa de Clusters Mineros, Burbujas Proporcionales de Peligro y Catastro Minero (Paleta Plasma).",
    "Figura 19. [Composición QGIS 10] Mapa de Unidades Hidrográficas ANA (Paleta Spectral), 28 Presas Reguladas y 822 Lagunas.",
    "Figura 20. [Composición QGIS 11] Mapa de Reservas Hídricas y Conservación: Bofedales (Viridis), 245 Glaciares 2025 y ANP SERNANP.",
    "Figura 21. [Composición QGIS 12] Zoom Regional Norte: Corredor Aurífero-Alpaquero (Carabaya, Putina, Melgar y Lampa).",
    "Figura 22. [Composición QGIS 13] Zoom Regional Sur: Cuenca Occidental del Titicaca (Puno, Pichacani, Chucuito y El Collao).",
    "Figura 23. [Composición QGIS 14] Póster Atlas Multicolor Comparativo 2×2: Cuatro Dimensiones Territoriales de Puno.",
    "Figura 24. [Gráfico Estadístico 01] Barras apiladas horizontales: Distritos de Puno con mayor superficie de bofedales en riesgo minero.",
    "Figura 25. [Gráfico Estadístico 02] Gráfico de anillo (Donut): Tipología de los 651 pasivos ambientales mineros en Puno.",
    "Figura 26. [Gráfico Estadístico 03] Gráfico combinado de doble eje: Ranking de las 13 provincias de Puno e Índice de Vulnerabilidad.",
    "Figura 27. [Gráfico Estadístico 04] Gráfico de burbujas 4D por Cuenca ANA: Bofedales vs. Pasivos Mineros vs. Reserva Glaciar (Hm³).",
    "Figura 28. [Gráfico Estadístico 05] Histograma con umbral crítico: Proximidad espacial de los 7,180 bofedales a pasivos mineros.",
    "Figura 29. [Gráfico Estadístico 06] Matriz de calor (Heatmap 2D): Superficie de bofedales por provincia y nivel de amenaza.",
    "Figura 30. [Gráfico Estadístico 07] Barras apiladas de infraestructura: Red Vial MTC (Nacional, Departamental y Vecinal) por provincia.",
    "Figura 31. [Gráfico Estadístico 08] Panel doble: Accesibilidad vial para maquinaria de remediación y estado de superficie de rodadura.",
    "Figura 32. [Gráfico Estadístico 09] Gráfico Polar Radar (Spider) multidimensional de las 6 provincias críticas de Puno.",
    "Figura 33. [Gráfico Estadístico 10] Diagrama de Pareto (Curva 80/20) de concentración distrital de pasivos ambientales mineros.",
    "Figura 34. [Gráfico Estadístico 11] Gráfico de Violín y Boxplot de la distribución de peligrosidad espacial por provincia minera.",
    "Figura 35. [Gráfico Estadístico 12] Balance territorial 100 % apilado entre las vertientes del Titicaca, Amazonas y Pacífico.",
]
for fi in fig_index_list:
    p_head, p_rest = fi.split(".", 1)
    doc.add_p(
        runs=[
            {"text": p_head + ".", "bold": True, "color": COL_CRIMSON, "size_pt": 10.5},
            {"text": p_rest, "bold": False, "color": COL_DARK, "size_pt": 10.5},
        ],
        align="left", space_before=12, space_after=24, line=280,
    )

doc.add_p("ÍNDICE DE TABLAS", bold=True, size_pt=12.5, color=COL_CRIMSON, align="left", space_before=160, space_after=60, line=320)
for ti in [
    "Tabla 1: Catálogo consolidado de datasets espaciales oficiales seleccionados y procesados para Puno.",
    "Tabla 2: Arquitectura de los 7 grupos temáticos y 36 capas vectoriales configuradas en QGIS 4.4.0.",
    "Tabla 3: Resultados cuantitativos agregados para las 13 provincias del departamento de Puno.",
    "Tabla 4: Top 10 distritos críticos de Puno con mayor superficie de bofedales altoandinos bajo amenaza minera.",
    "Tabla 5: Síntesis de la infraestructura vial oficial del MTC en Puno por jerarquía y tipo de superficie.",
]:
    th, tr = ti.split(":", 1)
    doc.add_p(
        runs=[
            {"text": th + ":", "bold": True, "color": COL_CRIMSON, "size_pt": 10.5},
            {"text": tr, "bold": False, "color": COL_DARK, "size_pt": 10.5},
        ],
        align="left", space_before=12, space_after=24, line=280,
    )
doc.add_page_break()


# =========================================================================
# CAPITULO 1: CONTEXTO, ENTORNO, PROBLEMA Y OBJETIVOS
# =========================================================================
doc.add_h1("1.", "Contexto Territorial, Entorno Regional y Planteamiento del Problema")

doc.add_h2("1.1", "El entorno geográfico, hídrico y ecológico del departamento de Puno")
doc.add_p(
    "El departamento de Puno, situado en el extremo suroriental del Perú sobre la meseta del Collao, constituye uno de los territorios hidrográficos y ecológicos más estratégicos de los Andes sudamericanos. Con una superficie cartográfica procesada de 67,962.8 km² distribuida en 13 provincias y 108 distritos, Puno articula tres grandes vertientes hidrográficas continentales: la sistema endorreico de la Región Hidrográfica del Titicaca (62.5 % del territorio departamental), la vertiente del Atlántico o Amazonas hacia las cuencas de Inambari y Tambopata (34.9 %), y las cabeceras altas de la vertiente del Pacífico (2.6 %).",
    first_line_indent=420,
)
doc.add_p(
    "En las zonas altoandinas situadas por encima de los 3,800 m s. n. m., la regulación del ciclo del agua depende directamente de la interacción entre tres componentes naturales críticos: (a) los glaciares tropicales de las cordilleras Carabaya, Apolobamba y La Raya, donde el inventario actualizado registra 245 masas glaciares que almacenan 3,078.1 hectómetros cúbicos (Hm³) de agua dulce; (b) una red de 822 lagunas altoandinas mayores a 5 hectáreas (como Arapa, Lagunillas, Umayo, Saracocha, Ananta y Suches) complementada por 28 presas hidráulicas reguladas; y (c) 7,180 polígonos de bofedales altoandinos (24,173.0 hectáreas inventariadas oficialmente por el INAIGEM), que operan como esponjas biogeoquímicas naturales encargadas de almacenar escorrentía, filtrar sedimentos, sostener la principal cabaña alpaquera del país y alimentar de forma permanente los ríos Ramis, Coata, Ilave, Huancané y Suches que desembocan en el Lago Titicaca.",
    first_line_indent=420,
)

doc.add_h2("1.2", "Planteamiento del problema: pasivos ambientales mineros y presión vial")
doc.add_p(
    "Paralelamente a su riqueza hídrica, Puno posee una intensa historia extractiva polimetálica y aurífera que ha dejado una severa deuda ambiental en las cabeceras de cuenca. Los registros georreferenciados del Ministerio de Energía y Minas (MINEM) y OSINERGMIN revelan la presencia de 651 Pasivos Ambientales Mineros (PAM) abandonados o inactivos dentro de los límites departamentales de Puno —compuestos por 225 bocaminas generadoras de drenaje ácido de roca (DAR), 205 desmontes de mina, 26 depósitos de relaves con potencial lixiviación de metales pesados, 150 labores abiertas (tajos, trincheras, chimeneas y piques) y 44 instalaciones de plantas y campamentos abandonados—, además de 13 polígonos críticos de relaveras y plantas de beneficio y 591 concesiones del catastro minero.",
    first_line_indent=420,
)
doc.add_p(
    "A esta presión química puntual se suma el rol dual de la infraestructura de transporte terrestre: Puno cuenta con 13,268.8 kilómetros de carreteras oficiales registradas por el Ministerio de Transportes y Comunicaciones (MTC), divididos en Red Vial Nacional (2,023.2 km), Red Vial Departamental (1,961.3 km) y Red Vial Vecinal o caminos rurales (9,284.3 km). Por un lado, la cercanía de una carretera determina si la maquinaria pesada del Estado puede ingresar a remediar y encapsular un pasivo minero abandonado; por otro lado, el trazado de caminos sobre zonas húmedas provoca la fragmentación física e hidrológica de decenas de bofedales altoandinos. Hasta el momento, la ausencia de un modelo espacial integrado impedía identificar con exactitud matemática qué distritos, qué cuencas y qué hectáreas de bofedales sufren simultáneamente el asedio de pasivos mineros y fragmentación vial.",
    first_line_indent=420,
)

doc.add_h2("1.3", "Qué queremos demostrar: objetivos del proyecto de Ciencia de Datos")
doc.add_p(
    "Mediante la Ciencia de Datos Geoespacial, este trabajo busca hacer visible lo que una tabla estadística convencional oculta: la colisión espacial exacta entre las fuentes de contaminación minera, las redes de carreteras y los ecosistemas proveedores de agua del Altiplano puneño.",
    first_line_indent=420,
)
doc.add_bullet("Objetivo general: ", "Modelar, cuantificar y visualizar en QGIS 4.4.0 la presión espacial de los pasivos ambientales mineros y la infraestructura vial del MTC sobre los bofedales altoandinos, glaciares y cuencas hidrográficas del departamento de Puno, integrando datasets abiertos multiinstitucionales.")
doc.add_bullet("Objetivo específico 1 (Preprocesamiento e ingeniería de datos): ", "Seleccionar, limpiar topológicamente y estandarizar en proyección métrica UTM Zona 19S (EPSG:32719) veinticinco capas vectoriales provenientes del INEI, ANA, MTC, INAIGEM, MINEM/OSINERGMIN y SERNANP dentro de una arquitectura GeoPackage de alto rendimiento.")
doc.add_bullet("Objetivo específico 2 (Modelamiento espacial y accesibilidad vial): ", "Calcular distancias euclidianas al vecino más cercano (Nearest-Neighbor), anillos concéntricos de contaminación (1.5, 3.0 y 5.0 km), vectores directos de amenaza, teselaciones hexagonales bivariadas de 15 km, logística vial de remediación y un Índice Compuesto de Vulnerabilidad Hídrico-Minera (0–100) a escala distrital, provincial y de cuenca.")
doc.add_bullet("Objetivo específico 3 (Cartografía temática avanzada y divulgación reproducible): ", "Diseñar en QGIS 4.4.0 un proyecto interactivo con 36 capas estilizadas, 7 paletas coropléticas, diagramas estadísticos nativos (pastel, barras y clusters numéricos), 14 composiciones cartográficas y 12 gráficos estadísticos multivariados, publicando el flujo completo en un repositorio abierto de GitHub.")


# =========================================================================
# CAPITULO 2: HERRAMIENTAS TECNOLOGICAS Y FUENTES DE DATOS
# =========================================================================
doc.add_h1("2.", "Herramientas Tecnológicas y Fuentes de Datos Espaciales Oficiales")

doc.add_h2("2.1", "Entorno de software geoespacial y stack de Ciencia de Datos")
doc.add_p(
    "Para garantizar rigor científico, reproducibilidad automatizada y excelencia visual, se implementó una arquitectura híbrida que articula el software de Sistemas de Información Geográfica de escritorio con programación espacial en Python:",
    first_line_indent=420,
)
doc.add_bullet("QGIS 4.4.0-Auckland (64 bits sobre Qt6): ", "Plataforma principal de organización de capas, renderizado simbólico avanzado, generación de diagramas estadísticos dinámicos sobre el lienzo (QgsPieDiagram, QgsHistogramDiagram, QgsPointClusterRenderer, QgsHeatmapRenderer), gestión de 11 Temas de Mapa interactivos y maquetación de 14 Composiciones de Impresión.")
doc.add_bullet("API Nativa PyQGIS y Motor GDAL/OGR: ", "Interfaz programática en C++/Python integrada en QGIS 4.4.0 utilizada para automatizar sin errores manuales la construcción del archivo maestro PROYECTO_FINAL_PUNO_QGIS.qgz con almacenamiento estricto de rutas relativas.")
doc.add_bullet("Stack Científico Python 3.12 (GeoPandas, Shapely 2.0, SciPy, NumPy y Pandas): ", "Empleado para la descarga desde servicios ArcGIS REST institucionales, reparación topológica de geometrías, indexación espacial R-Tree, consultas espaciales de vecino más cercano (sjoin_nearest) y agregación multivariada.")
doc.add_bullet("Matplotlib 3.11 (300 DPI): ", "Motor gráfico utilizado para producir los 12 gráficos estadísticos de Ciencia de Datos (barras apiladas, donut, doble eje, burbujas 4D, histograma umbralizado, matriz de calor, radar polar, curva de Pareto 80/20, violín+boxplot y balance de vertientes).")
doc.add_bullet("Formato Estándar OGC GeoPackage (.gpkg): ", "Base de datos espacial SQLite única (PUNO_MINERIA_BOFEDALES_AGUA.gpkg, 74.6 MB) que reemplaza decenas de archivos Shapefile dispersos, soporta nombres de atributos completos en UTF-8 e incorpora índices espaciales nativos.")

doc.add_h2("2.2", "Fuentes institucionales y catálogo de datasets seleccionados")
doc.add_p(
    "Todos los conjuntos de datos empleados provienen de infraestructuras de datos espaciales (IDE) y geoportales oficiales del Estado peruano. En la Tabla 1 se detalla la procedencia institucional, el tipo geométrico y el volumen exacto de entidades espaciales resultantes para el departamento de Puno tras el preprocesamiento.",
    first_line_indent=420,
)

doc.add_table(
    "Tabla 1: Catálogo consolidado de datasets espaciales oficiales seleccionados y procesados para Puno",
    ["Entidad Oficial", "Dataset Geoespacial Procesado", "Geometría", "Registros Puno", "Rol Analítico en el Proyecto"],
    [
        ["INEI", "Límites Departamentales, Provinciales y Distritales", "Polígono", "1 dep. / 13 prov. / 108 dist.", "Unidades político-administrativas para agregación del Índice de Vulnerabilidad."],
        ["INEI / OSM", "Capitales Provinciales de Puno (incluye Sede UNAP)", "Punto", "13 capitales", "Nodos urbanos de referencia territorial y jerarquía administrativa."],
        ["MTC / OEFA", "Red Vial Nacional (PE-3S, Interoceánica PE-34B, etc.)", "Línea", "250 tramos (2,023.2 km)", "Ejes troncales asfaltados y logística primaria de acceso regional."],
        ["MTC / OEFA", "Red Vial Departamental (Rutas PU-100 a PU-135)", "Línea", "194 tramos (1,961.3 km)", "Articulación interprovincial hacia corredores mineros y alpaqueros."],
        ["MTC / OEFA", "Red Vial Vecinal (Caminos Rurales y Trochas)", "Línea", "2,600 tramos (9,284.3 km)", "Accesibilidad de último kilómetro hacia minas abandonadas y fragmentación."],
        ["ANA (SNIRH)", "Unidades Hidrográficas y Disponibilidad Hídrica", "Polígono", "23 cuencas + Lago Titicaca", "Evaluación de presión minera por cuenca Pfafstetter y vertiente."],
        ["ANA / IGN", "Ríos Principales (R.J. 056-2018) y Quebradas", "Línea", "144 ríos + 591 quebradas", "Identificación de tramos fluviales expuestos a menos de 3 km de PAM."],
        ["ANA / OEFA", "Inventario de Presas Reguladas y Lagunas (>= 5 ha)", "Punto / Políg.", "28 presas + 822 lagunas", "Infraestructura hidráulica estratégica y cuerpos lénticos altoandinos."],
        ["INAIGEM (2023)", "Inventario Nacional de Bofedales Altoandinos", "Polígono", "7,180 bofedales (24,173 ha)", "Ecosistemas esponja evaluados según distancia crítica a fuentes mineras."],
        ["INAIGEM / ANA", "Inventario de Glaciares N.° 4 (Actualizado 2025)", "Polígono", "245 glaciares (3,078.1 Hm³)", "Reservas sólidas de agua en cordilleras Carabaya, Apolobamba y La Raya."],
        ["MINEM / GISEM", "Inventario Oficial de Pasivos Ambientales Mineros", "Punto", "651 pasivos mineros (PAM)", "Fuentes puntuales de contaminación (bocaminas, relaves, desmontes)."],
        ["OSINERGMIN", "Relaveras, Plantas de Beneficio, Unidades y Catastro", "Políg. / Punto", "13 plantas + 23 unid. + 591 conc.", "Presión extractiva activa, depósitos de relaves y tenencia concesionaria."],
        ["SERNANP", "Áreas Naturales Protegidas Nacionales y Regionales", "Polígono", "6 ANP en ámbito Puno", "Zonas de conservación legal (Titicaca, Bahuaja-Sonene, Cerro Khapia)."],
    ],
    col_pcts=[800, 1450, 580, 870, 1300],
)

doc.add_h2("2.3", "Sistema de Referencia de Coordenadas (CRS: EPSG:32719)")
doc.add_p(
    "Los datos crudos descargados de los servidores REST gubernamentales se encontraban originalmente en coordenadas geográficas angulares (WGS 84, EPSG:4326, expresadas en grados de latitud y longitud), las cuales distorsionan severamente el cálculo de áreas y distancias métricas a la latitud del Altiplano (-13° a -17.3° Sur). Por ello, la totalidad de las 25 tablas espaciales fue reproyectada rigurosamente al sistema proyectado oficial WGS 84 / UTM Zona 19S (EPSG:32719), permitiendo calcular buffers en metros exactos, superficies reales en hectáreas (ha) y kilómetros cuadrados (km²), y mallas hexagonales regulares de 15 km sin deformación.",
    first_line_indent=420,
)


# =========================================================================
# CAPITULO 3: PROCEDIMIENTO METODOLOGICO Y CONSTRUCCION DEL PROYECTO
# =========================================================================
doc.add_h1("3.", "Procedimiento Metodológico y Construcción del Proyecto Geoespacial")
doc.add_p(
    "El flujo de ingeniería de datos y cartografía se estructuró siguiendo secuencialmente las tareas académicas establecidas para el proyecto de fin de semestre, automatizando cada fase mediante dos scripts modulares en Python (01_preprocesamiento_espacial.py y 02_construir_proyecto_qgis.py).",
    first_line_indent=420,
)

doc.add_h2("3.1", "Selección, extracción, limpieza topológica y preprocesamiento de datos")
doc.add_p(
    "El proceso técnico de preparación de datos espaciales comprendió cinco etapas ordenadas de limpieza y enriquecimiento:",
    first_line_indent=420,
)
doc.add_bullet("1. Extracción paginada desde servicios REST oficiales: ", "Se programaron consultas espaciales filtradas por la caja delimitadora (Bounding Box) del departamento de Puno [-71.25°, -17.35°, -68.70°, -12.95°] sobre los servidores ArcGIS REST de la ANA (SNIRH), OSINERGMIN (GISEM Minería), OEFA (Cartografía Base y Red Vial MTC) y repositorios censales del INEI.")
doc.add_bullet("2. Reparación topológica y homogeneización geométrica: ", "Al recortar polígonos complejos (como cuencas, bofedales y anillos buffer) contra el límite departamental de Puno, las intersecciones de borde suelen producir colecciones mixtas (GeometryCollection) que impiden el renderizado en SIG. Se implementó una función de saneamiento topológico basada en make_valid() y promoción estricta a MultiPolygon y MultiLineString, logrando cero geometrías inválidas.")
doc.add_bullet("3. Estandarización semántica de atributos: ", "Se normalizaron las categorías de los 651 pasivos mineros en cinco niveles de peligrosidad geoquímica (Relaves, Desmontes/Residuos, Bocaminas, Otras Labores e Infraestructura) y se homologó el estado de rodadura de los 3,044 tramos viales del MTC en cuatro clases (Pavimentada/Asfaltada, Afirmada, Trocha Carrozable/Sin Afirmar y En Proyecto).")
doc.add_bullet("4. Cruce espacial de Vecino Más Cercano (Nearest-Neighbor): ", "Utilizando árboles espaciales indexados (geopandas.sjoin_nearest en EPSG:32719), se calculó para cada uno de los 7,180 bofedales su distancia exacta en kilómetros a la fuente minera más próxima, y para cada uno de los 651 pasivos mineros su distancia exacta al bofedal más cercano, al río principal más cercano y a la carretera del MTC más próxima.")
doc.add_bullet("5. Generación de capas analíticas derivadas: ", "Se construyeron cuatro nuevas capas de Ciencia de Datos Espacial: (i) Anillos Multi-Buffer sin solapamiento (0–1.5 km, 1.5–3.0 km y 3.0–5.0 km); (ii) 332 Vectores lineales de amenaza directa conectando cada pasivo con el bofedal vulnerable más próximo (< 6 km); (iii) 96 Tramos críticos de carretera que fragmentan bofedales (< 150 m); y (iv) una Malla Hexagonal Bivariada de 378 celdas de 15 km de diámetro.")

doc.add_h2("3.2", "Organización en capas en QGIS y reducción espacial para optimizar el rendimiento")
doc.add_p(
    "Un desafío clásico al trabajar con inventarios nacionales (como las decenas de miles de bofedales, ríos IGN o caminos vecinales de todo el Perú) es la saturación de memoria RAM y lentitud de redibujado en el software SIG. Cumpliendo expresamente el lineamiento del curso sobre optimización de capacidad computacional, se aplicó un recorte geométrico exacto (Spatial Clip) al contorno departamental de Puno y una agregación estadística hacia sus 108 distritos y 13 provincias, descartando además micro-fragmentos residuales externos. Gracias a ello y al empaquetamiento indexado en GeoPackage, las 36 capas cargan en QGIS 4.4.0 en menos de cuatro segundos.",
    first_line_indent=420,
)

doc.add_table(
    "Tabla 2: Arquitectura de los 7 grupos temáticos y 36 capas configuradas en PROYECTO_FINAL_PUNO_QGIS.qgz",
    ["Grupo Jerárquico en QGIS", "N.° Capas", "Capas Vectoriales Incluidas", "Simbología / Técnica Aplicada"],
    [
        ["1. Red Vial Oficial MTC y Capitales", "6 capas", "Capitales (13), Red Nacional, Departamental, Vecinal, Superficie y Fragmentación de Bofedales.", "Trazo doble carretero (rojo/amarillo), líneas categorizadas y estrellas."],
        ["2. Gráficos sobre el Mapa (Diagramas)", "4 capas", "Clusters Numéricos de Minas, Pastel de Pasivos, Barras Ecológicas y Barras Viales MTC.", "QgsPointClusterRenderer, QgsPieDiagram y QgsHistogramDiagram."],
        ["3. Minería, Pasivos y Remediación", "9 capas", "651 PAM por subtipo, PAM por acceso vial, Burbujas, Unidades, Relaveras, Vectores, Buffers, Heatmap y Catastro.", "5 formas geométricas, burbujas graduadas, Kernel Density y anillos translúcidos."],
        ["4. Ecosistemas: Bofedales, Glaciares y ANP", "3 capas", "7,180 Bofedales INAIGEM por riesgo, 245 Glaciares 2025 y 6 ANP SERNANP.", "Semáforo ecológico (rojo-naranja-oro-esmeralda), cian glaciar y achurado ANP."],
        ["5. Sistema Hídrico ANA", "5 capas", "28 Presas reguladas, 144 Ríos principales, 591 Quebradas IGN, 822 Lagunas y Lago Titicaca.", "Ríos bicolores según exposición minera (< 3 km) y azul batimétrico."],
        ["6. Mapas Coropléticos y Hexágonos", "7 capas", "Malla Hexagonal 15 km + 6 Coropléticos (Vulnerabilidad, Densidad Vial, Bofedales, Catastro, Cuencas y Provincias).", "7 paletas científicas: Bivariada, Magma, Cividis, Viridis, Plasma, Spectral y Sunset."],
        ["7. Cartucho Base y Contexto INEI", "2 capas", "Contorno Oficial del Departamento de Puno y Departamentos Vecinos del Sur.", "Borde maestro oscuro (0.95 mm) y fondo gris cartográfico."],
    ],
    col_pcts=[1250, 550, 1750, 1450],
)

doc.add_h2("3.3", "Mejoras visuales, diseño cromático y formulación del Índice de Vulnerabilidad")
doc.add_p(
    "Para evitar la sobrecarga visual al abrir el proyecto por primera vez en QGIS, se diseñó una Vista Principal Limpia que activa únicamente las ocho capas estructurales más claras y mantiene plegados los grupos secundarios, permitiendo al usuario alternar instantáneamente entre 11 combinaciones temáticas preconfiguradas mediante la herramienta Temas de Mapa. Asimismo, para sintetizar las múltiples variables en cada distrito, provincia y cuenca, se formuló el Índice Compuesto de Vulnerabilidad Hídrico-Minera (ICV, escalado de 0 a 100) mediante normalización logarítmica ponderada: 35 % por densidad de pasivos mineros, 35 % por hectáreas de bofedales amenazados a menos de 3 km, 15 % por presencia de residuos/relaves y 15 % por superficie concesionada.",
    first_line_indent=420,
)
doc.add_page_break()


# =========================================================================
# CAPITULO 4: RESULTADOS GEOESPACIALES EN QGIS Y ESTADISTICA MULTIVARIADA
# =========================================================================
doc.add_h1("4.", "Resultados Geoespaciales, Análisis en QGIS y Estadística Multivariada")

doc.add_h2("4.1", "Guía práctica de ingreso y navegación en QGIS 4.4.0 (Capas, Temas y Composiciones)")
doc.add_p(
    "Con el fin de facilitar la revisión interactiva del proyecto procesado por parte del docente y cualquier evaluador, a continuación se detallan los pasos exactos para explorar tanto el lienzo de capas en vivo como las 14 composiciones cartográficas integradas dentro del archivo único PROYECTO_FINAL_PUNO_QGIS.qgz:",
    first_line_indent=420,
)

doc.add_callout(
    "INSTRUCCIONES PASO A PASO PARA NAVEGAR Y VER LAS COMPOSICIONES EN QGIS 4.4.0",
    [
        "PASO 1 (Abrir el proyecto): Ingrese a la carpeta raíz del repositorio y haga doble clic sobre el archivo PROYECTO_FINAL_PUNO_QGIS.qgz. Todas las capas se cargarán automáticamente con rutas relativas sin requerir configuración adicional.",
        "PASO 2 (Ver la leyenda y cambiar entre los 11 mapas en el Lienzo de QGIS): En el panel izquierdo 'Capas' (si estuviese oculto, actívelo en Ver → Paneles → Capas o presionando Ctrl+1), haga clic en la flecha ▶ junto a cualquier capa para desplegar su simbología. Para cambiar automáticamente de mapa a todo color, haga clic en el icono del Ojito celeste (Gestionar temas de mapa) en la barra superior del panel Capas y elija cualquiera de los 11 Temas numerados.",
        "PASO 3 (Cómo ingresar a las 14 Composiciones Cartográficas con Leyenda, Norte, Escala y Gráficos): En la barra de menú superior de QGIS, haga clic en 'Proyecto' → baje hasta la opción 'Composiciones ▶' (ubicada dos líneas arriba de Salir de QGIS; también accesible desde 'Proyecto → Administrador de composiciones...'). Al hacer clic en cualquiera de las 14 composiciones de la lista, se abrirá la lámina terminada en alta resolución lista para visualizar o exportar a PDF/PNG."
    ],
)

fig_num = 1
doc.add_figure(
    REC_DIR / "guia_interfaz_qgis_navegacion.png",
    fig_num,
    "Guía visual de navegación en la interfaz real de QGIS 4.4.0: acceso a Composiciones, Panel de Capas y Lienzo UTM 19S",
    "La captura real del entorno de trabajo en QGIS 4.4.0 muestra los tres componentes operativos del proyecto: (1) en el menú desplegable 'Proyecto → Composiciones' se accede directamente a las 14 láminas maquetadas con leyenda, norte, barra de escala y gráficos incrustados; (2) en el panel inferior izquierdo 'Capas' se administran los 7 grupos temáticos y el botón del Ojito para conmutar los 11 temas; y (3) en el área central se visualiza el lienzo vectorial interactivo en coordenadas métricas EPSG:32719.",
    source_note="Captura directa de la interfaz QGIS 4.4.0 ejecutando PROYECTO_FINAL_PUNO_QGIS.qgz.",
    max_h_cm=9.4,
)


# -------------------------------------------------------------------------
# SECCION 4.2: VISTAS DIRECTAS DEL LIENZO DE QGIS ("SOLO EN QGIS")
# -------------------------------------------------------------------------
doc.add_h2("4.2", "Resultados directos en el Lienzo de Trabajo de QGIS (Vistas solo en el visor QGIS)")
doc.add_p(
    "Antes de presentar las láminas de composición editorial, se documentan ocho capturas renderizadas directamente desde el motor del lienzo vectorial de QGIS (QgsMapCanvas / QgsMapRenderer), tal como el analista observa e inspecciona las geometrías puras al activar los distintos temas de capas dentro del software.",
    first_line_indent=420,
)

lienzo_specs = [
    ("Lienzo_QGIS_01_Vista_Principal_Limpia.png",
     "Vista directa en el lienzo de QGIS: Configuración inicial limpia (Vulnerabilidad distrital, bofedales, ríos y pasivos)",
     "Representa la vista predeterminada al abrir el archivo .qgz. Se observa con total nitidez la distribución espacial de los 651 pasivos mineros sobre el gradiente coroplético distrital Magma-Coral, destacando cómo las mayores concentraciones mineras coinciden con las cabeceras fluviales del occidente del Lago Titicaca (Puno, Pichacani, Chucuito) y la franja norte cordillerana (Carabaya, Putina y Lampa)."),
    ("Lienzo_QGIS_02_Red_Vial_Oficial_MTC.png",
     "Vista directa en el lienzo de QGIS: Red Vial Oficial del MTC en sus 3 jerarquías sobre densidad vial distrital",
     "Muestra la superposición pura de los 13,268.8 km de infraestructura vial del MTC recortados a Puno. Los ejes nacionales asfaltados (doble trazo rojo-amarillo, como la Longitudinal de la Sierra PE-3S y la Interoceánica Sur PE-34B) vertebran el eje Juliaca–Puno–Desaguadero y Juliaca–Macusani, mientras los 2,600 tramos de caminos vecinales penetran densamente las planicies circunlacustres."),
    ("Lienzo_QGIS_03_Accesibilidad_Vial_Pasivos.png",
     "Vista directa en el lienzo de QGIS: Clasificación de pasivos mineros según distancia logística a carreteras MTC",
     "Cruza el estado físico de las carreteras (pavimentadas, afirmadas y trochas) con la ubicación exacta de cada mina abandonada sobre el fondo coroplético Sunset provincial. Los marcadores verdes y turquesas evidencian que más del 82 % de los pasivos se ubican a menos de 2 km de una vía existente, facilitando operativamente las labores estatales de cierre y remediación."),
    ("Lienzo_QGIS_04_Heatmap_y_Malla_Hexagonal.png",
     "Vista directa en el lienzo de QGIS: Superposición del Mapa de Calor Kernel sobre la Malla Hexagonal Bivariada de 15 km",
     "Combina dos técnicas avanzadas de Ciencia de Datos Espacial en el visor de QGIS: la teselación de 378 celdas hexagonales regulares de 15 km y la estimación de densidad por núcleos (Kernel Heatmap) ponderada por peligrosidad. Los focos incandescentes amarillo-rojizos revelan tres clústeres críticos en Huacullani-Pichacani (sur), Santa Lucía-Lampa (centro-oeste) y Ananea-Putina-Macusani (norte)."),
    ("Lienzo_QGIS_05_Diagramas_Pastel_en_Lienzo.png",
     "Vista directa en el lienzo de QGIS: Diagramas estadísticos nativos de pastel renderizados sobre cada provincia",
     "Demuestra la capacidad de QGIS para dibujar gráficos vectoriales dinámicos (QgsPieDiagram) escalados proporcionalmente al número total de pasivos de cada provincia. Se aprecia visualmente que en provincias como Chucuito y Lampa predominan las labores subterráneas (bocaminas en rojo), mientras que en San Antonio de Putina y Carabaya cobra gran peso la fracción naranja de desmontes y residuos."),
    ("Lienzo_QGIS_06_Clusters_y_Catastro_Minero.png",
     "Vista directa en el lienzo de QGIS: Agrupación dinámica de Clusters Mineros, burbujas graduadas y Catastro Minero",
     "Al activar el renderizador QgsPointClusterRenderer junto con los 591 polígonos del catastro minero en tonos púrpura (paleta Plasma), el lienzo agrupa automáticamente las minas cercanas en nodos circulares y resalta la intensa presión concesionaria sobre la cordillera norte y suroeste del departamento, contrastando con la zona intangible del Parque Nacional Bahuaja-Sonene al noreste."),
    ("Lienzo_QGIS_07_Zoom_Lienzo_Buffers_Vectores_Norte.png",
     "Acercamiento directo en el lienzo de QGIS (Zona Norte): Anillos Multi-Buffer (1.5–5 km), vectores y glaciares",
     "Al realizar zoom en el lienzo interactivo sobre el corredor Carabaya–Putina–Melgar–Lampa, se distinguen claramente los tres anillos concéntricos translúcidos de impacto minero (rojo 1.5 km, naranja 3 km, amarillo 5 km), las líneas rojas de los vectores de amenaza conectando pasivos directamente con los bofedales cercanos y las masas celestes de los glaciares de Carabaya y Apolobamba."),
    ("Lienzo_QGIS_08_Zoom_Lienzo_Bofedales_Titicaca_Sur.png",
     "Acercamiento directo en el lienzo de QGIS (Zona Sur): Bofedales amenazados y ríos tributarios al Lago Titicaca",
     "Este acercamiento sobre Puno, Pichacani, Ácora, Ilave, Juli y Huacullani permite observar a escala de detalle cómo los anillos de contaminación minera interceptan extensos complejos de bofedales pintados en rojo y naranja (riesgo crítico y alto), así como tramos fluviales en rojo pertenecientes a las cuencas Ilpa, Ilave y Callaccame que drenan hacia el Lago Titicaca."),
]

for fname, ftitle, fdesc in lienzo_specs:
    fig_num += 1
    is_zoom = "Zoom" in fname
    doc.add_figure(
        LIENZO_DIR / fname,
        fig_num,
        ftitle,
        fdesc,
        source_note="Renderizado directo del lienzo vectorial de QGIS 4.4.0 (sin marco de composición).",
        max_w_cm=14.8 if is_zoom else 11.2,
        max_h_cm=9.8 if is_zoom else 10.6,
    )


# -------------------------------------------------------------------------
# SECCION 4.3: LAS 14 COMPOSICIONES CARTOGRAFICAS DE IMPRESION EN QGIS
# -------------------------------------------------------------------------
doc.add_h2("4.3", "Resultados en Composiciones Cartográficas de Impresión (14 Mapas Temáticos en Proyecto → Composiciones)")
doc.add_p(
    "A continuación se documentan las 14 composiciones cartográficas completas diseñadas dentro del Administrador de Composiciones de QGIS 4.4.0 (accesibles desde el menú Proyecto → Composiciones). Cada lámina integra su propio mapa temático bloqueado, leyenda cartográfica depurada, flecha de norte, barra de escala métrica y gráficos estadísticos complementarios.",
    first_line_indent=420,
)

comp_specs = [
    ("Mapa_01_Maestro_Vulnerabilidad_Mineria_Bofedales.png",
     "Composición QGIS 01 — Mapa Maestro de Presión Ambiental Minera sobre Bofedales Altoandinos y Red Hídrica",
     "Accesible en Proyecto → Composiciones → 01_Mapa_Maestro_Vulnerabilidad_y_Bofedales. Integra el Índice de Vulnerabilidad Distrital (paleta Magma-Coral), los 7,180 bofedales clasificados por nivel de amenaza, los 144 ríos principales de la ANA y los 651 pasivos mineros diferenciados por forma geométrica. Los paneles derechos confirman que Huacullani (132.6 ha) y Pichacani (80.0 ha) lideran la superficie de bofedales amenazados en toda la región."),
    ("Mapa_02_Red_Vial_Oficial_MTC_3_Jerarquias_Puno.png",
     "Composición QGIS 02 — Infraestructura Vial Oficial del MTC en Puno (Nacional, Departamental y Vecinal)",
     "Accesible en Proyecto → Composiciones → 02_Mapa_Red_Vial_Oficial_MTC_Puno. Representa la totalidad de la red carretera oficial del MTC (13,268.8 km) sobre el mapa coroplético Cividis (azul-oro) de densidad vial (km de vía por cada 100 km²). Destaca que Carabaya (1,700 km), Chucuito (1,506 km) y Puno (1,482 km) poseen la mayor longitud vial acumulada, mientras el anillo circunlacustre concentra la mayor densidad por unidad de superficie."),
    ("Mapa_03_Accesibilidad_Vial_Remediacion_Pasivos.png",
     "Composición QGIS 03 — Logística Vial para Remediación Ambiental y Superficie de Carreteras en Puno",
     "Accesible en Proyecto → Composiciones → 03_Mapa_Accesibilidad_Vial_Remediacion_Minera. Evalúa la viabilidad física de trasladar maquinaria para remediar los pasivos mineros cruzándolos con el tipo de superficie vial. Revela un hallazgo clave de política pública: 327 pasivos (50.2 %) tienen acceso vial directo (< 0.5 km) y 209 pasivos (32.1 %) acceso cercano (0.5–2.0 km), mientras solo 51 pasivos (7.8 %) están aislados a más de 5 km de cualquier carretera."),
    ("Mapa_04_Fragmentacion_Vial_de_Bofedales_y_Ecosistemas.png",
     "Composición QGIS 04 — Interacción Carreteras – Ecosistemas: Fragmentación Vial de Bofedales Altoandinos",
     "Accesible en Proyecto → Composiciones → 04_Mapa_Impacto_Vial_Fragmentacion_Bofedales. Resalta en trazo fucsia intenso los 96 tramos críticos de carreteras del MTC que atraviesan o bordean a menos de 150 metros los bofedales altoandinos, alterando su flujo subsuperficial de agua, en contraste con las Áreas Naturales Protegidas del SERNANP (Reserva Nacional del Titicaca, Bahuaja-Sonene y Cerro Khapia)."),
    ("Mapa_05_Heatmap_Kernel_y_Malla_Hexagonal_15km.png",
     "Composición QGIS 05 — Ciencia de Datos Espacial: Mapa de Calor Kernel y Malla Hexagonal Bivariada (15 km)",
     "Accesible en Proyecto → Composiciones → 05_Mapa_Heatmap_Kernel_y_Hexagonos_15km. Sustituye los límites políticos arbitrarios por una grilla regular de 378 hexágonos de 15 km clasificados en seis categorías bivariadas. Las celdas carmesí ('Conflicto Crítico: Alta Minería + Alto Bofedal') y naranjas identifican con precisión quirúrgica las zonas donde coexisten más de 5 pasivos mineros y más de 150 ha de humedales por celda."),
    ("Mapa_06_Diagramas_Pastel_Tipologia_Minera_Provincial.png",
     "Composición QGIS 06 — Estadística Espacial en Vivo: Diagramas de Pastel de Pasivos por Provincia",
     "Accesible en Proyecto → Composiciones → 06_Mapa_Diagramas_Pastel_Tipologia_Provincial. Combina el mapa coroplético provincial Sunset con diagramas de pastel nativos y el gráfico polar Radar de 6 ejes, permitiendo comparar simultáneamente el volumen y la composición interna de los pasivos ambientales entre Puno, Chucuito, Carabaya, Lampa, San Antonio de Putina y Azángaro."),
    ("Mapa_07_Diagramas_Barras_Bofedales_vs_Concesiones.png",
     "Composición QGIS 07 — Diagramas de Barras sobre el Mapa: Bofedal Conservado vs. Riesgo vs. Concesiones",
     "Accesible en Proyecto → Composiciones → 07_Mapa_Diagramas_Barras_Bofedales_Catastro. Despliega histogramas de tres barras sobre cada provincia comparando miles de hectáreas de bofedal conservado (verde), bofedal en riesgo (rojo) y decenas de miles de hectáreas concesionadas (ámbar). Evidencia la enorme reserva de bofedales en El Collao (10,211 ha) y Puno (10,331 ha) frente a la intensa presión concesionaria en Carabaya y Lampa."),
    ("Mapa_08_Diagramas_Barras_Infraestructura_Vial_MTC.png",
     "Composición QGIS 08 — Diagramas de Barras Viales: Extensión de Carreteras MTC en las 13 Provincias",
     "Accesible en Proyecto → Composiciones → 08_Mapa_Diagramas_Barras_Red_Vial_Provincial. Presenta en pantalla completa la comparación mediante barras verticales de la infraestructura vial Nacional (rojo), Departamental (naranja) y Vecinal (azul) sobre cada provincia, demostrando el predominio absoluto de las redes vecinales rurales (70.0 % del total vial departamental) que requieren mantenimiento para gestión ambiental."),
    ("Mapa_09_Clusters_Numericos_Burbujas_y_Catastro_Plasma.png",
     "Composición QGIS 09 — Clusters Mineros, Burbujas Proporcionales de Peligro y Catastro (Paleta Plasma)",
     "Accesible en Proyecto → Composiciones → 09_Mapa_Clusters_Burbujas_y_Catastro_Plasma. Superpone las burbujas graduadas según el Índice de Peligro Espacial de cada pasivo (0–100 puntos), las 23 unidades en explotación y proyectos en exploración (estrellas cian y rombos magenta) y el mapa coroplético púrpura de hectáreas concesionadas por distrito."),
    ("Mapa_10_Cuencas_Hidrograficas_ANA_Presas_y_Lagunas.png",
     "Composición QGIS 10 — Unidades Hidrográficas de la ANA (Spectral), 28 Presas Reguladas y Lagunas",
     "Accesible en Proyecto → Composiciones → 10_Mapa_Cuencas_Hidrograficas_ANA_y_Presas. Evalúa el territorio bajo el enfoque de gestión integrada de cuencas hidrográficas de la ANA. Las cuencas pintadas en rojo y naranja (Intercuenca 0155, Cuenca Inambari, Cuenca Ilpa, Cuenca Azángaro y Cuenca Coata) concentran la mayor presión hidro-minera, aguas arriba del Lago Titicaca y de las 28 presas hidráulicas registradas."),
    ("Mapa_11_Conservacion_Bofedales_Glaciares_2025_y_ANP.png",
     "Composición QGIS 11 — Reservas Hídricas y Conservación: Bofedales (Viridis), Glaciares 2025 y ANP SERNANP",
     "Accesible en Proyecto → Composiciones → 11_Mapa_Conservacion_Bofedales_Glaciares_ANP. Destaca el patrimonio hídrico natural de Puno mediante la paleta Viridis-Esmeralda: 24,173 ha de bofedales, los 245 glaciares actualizados al 2025 en las cordilleras Carabaya, Apolobamba y La Raya, las 591 quebradas tributarias del IGN y los espacios protegidos por SERNANP."),
    ("Mapa_12_Zoom_Norte_Carabaya_Putina_Melgar_Lampa.png",
     "Composición QGIS 12 — Zoom Regional Norte: Corredor Aurífero-Alpaquero (Carabaya, Putina, Melgar y Lampa)",
     "Accesible en Proyecto → Composiciones → 12_Mapa_Zoom_Norte_Carabaya_Putina_Melgar_Lampa. Ofrece una cartografía subregional de alta resolución sobre Macusani, Ananea, Putina, Antauta, Ayaviri y Santa Lucía. Permite inspeccionar con precisión las rutas PE-34B, PE-34H y PE-3S, las lagunas Arapa, Lagunillas y Suches, los glaciares afectados por minería aurífera y los vectores de amenaza en torno a Santa Lucía y Ananea."),
    ("Mapa_13_Zoom_Sur_Puno_Chucuito_ElCollao_Titicaca.png",
     "Composición QGIS 13 — Zoom Regional Sur: Cuenca Occidental del Titicaca (Puno, Chucuito y El Collao)",
     "Accesible en Proyecto → Composiciones → 13_Mapa_Zoom_Sur_Puno_Chucuito_ElCollao_Titicaca. Examina a escala detallada el sector sur del departamento, revelando los complejos mineros históricos de Pichacani, Esquilache, San Antonio, Berenguela (Tacaza), Ácora y Huacullani (Santa Ana), donde decenas de vectores críticos (< 1.5 km) impactan bofedales altoandinos que alimentan los ríos Ilpa, Ilave, Huenque y Callaccame."),
    ("Mapa_14_Atlas_Comparativo_4_Dimensiones_Puno.png",
     "Composición QGIS 14 — Póster Atlas Multicolor Síntesis de Puno: Cuatro Dimensiones Territoriales",
     "Accesible en Proyecto → Composiciones → 14_Atlas_Comparativo_4_Dimensiones_Puno. Presenta en un diseño comparativo 2×2 las cuatro visiones fundamentales del estudio: (A) Vulnerabilidad distrital Magma, (B) Red Vial Oficial del MTC en tres niveles, (C) Hotspots Hexagonales de 15 km con Mapa de Calor Kernel, y (D) Reservas de Bofedales, Glaciares y Áreas Naturales Protegidas Viridis."),
]

for fname, ftitle, fdesc in comp_specs:
    fig_num += 1
    doc.add_figure(
        MAPAS_DIR / fname,
        fig_num,
        ftitle,
        fdesc,
        source_note="Composición cartográfica exportada desde QGIS 4.4.0 (Menú Proyecto → Composiciones).",
        max_w_cm=16.0,
        max_h_cm=10.5,
    )


# -------------------------------------------------------------------------
# SECCION 4.4: TABLAS CUANTITATIVAS Y LOS 12 GRAFICOS ESTADISTICOS (300 DPI)
# -------------------------------------------------------------------------
doc.add_h2("4.4", "Análisis estadístico multivariado de Ciencia de Datos y tablas resumen de hallazgos")
doc.add_p(
    "El procesamiento geoespacial generó matrices cuantitativas exactas para las 13 provincias, los 108 distritos y las 23 unidades hidrográficas de Puno (almacenadas en la carpeta resultados_estadisticos/). En las Tablas 3, 4 y 5 se sintetizan los indicadores principales, seguidos por los 12 gráficos estadísticos de alta resolución.",
    first_line_indent=420,
)

# Tabla 3: 13 Provincias
prov_rows = []
for _, r in df_prov.sort_values("indice_vuln", ascending=False).iterrows():
    prov_rows.append([
        str(r["NOMBPROV"]).title(),
        f"{int(r['pam_total'])}",
        f"{r['bofedales_ha']:,.1f}",
        f"{r['bof_riesgo3km_ha']:,.1f}",
        f"{r['glaciares_hm3']:,.1f}",
        f"{r['vias_total_km']:,.1f}",
        f"{r['indice_vuln']:.1f}",
    ])
doc.add_table(
    "Tabla 3: Resultados cuantitativos integrados para las 13 provincias del departamento de Puno",
    ["Provincia", "Pasivos (PAM)", "Bofedales (ha)", "Bof. Riesgo (ha)", "Glaciares (Hm³)", "Red Vial (km)", "Índice ICV"],
    prov_rows,
    col_pcts=[1150, 580, 720, 720, 680, 630, 520],
)

# Tabla 4: Top 10 Distritos con bofedales en riesgo
dist_rows = []
for _, r in df_dist.sort_values("bof_riesgo3km_ha", ascending=False).head(10).iterrows():
    dist_rows.append([
        str(r["NOMBDIST"]).title(),
        str(r["NOMBPROV"]).title(),
        f"{int(r['pam_total'])}",
        f"{r['bofedales_ha']:,.1f}",
        f"{r['bof_critico_ha']:,.1f}",
        f"{r['bof_riesgo3km_ha']:,.1f}",
        f"{r['indice_vuln']:.1f}",
    ])
doc.add_table(
    "Tabla 4: Top 10 distritos de Puno con mayor superficie de bofedales altoandinos bajo amenaza minera (< 3 km)",
    ["Distrito", "Provincia", "N.° PAM", "Bofedal Total (ha)", "Crítico <1.5km (ha)", "Riesgo <3km (ha)", "Índice ICV"],
    dist_rows,
    col_pcts=[1050, 950, 500, 680, 650, 650, 520],
)

# Tabla 5: Red Vial MTC
doc.add_table(
    "Tabla 5: Síntesis de la infraestructura vial oficial del MTC procesada en el departamento de Puno",
    ["Jerarquía Vial Oficial (MTC)", "N.° Tramos Vectoriales", "Longitud Total en Puno (km)", "Participación (%)", "Rol Territorial y Ambiental"],
    [
        ["1. Red Vial Nacional (MTC)", "250 tramos", "2,023.2 km", "15.25 %", "Corredores asfaltados PE-3S e Interoceánica Sur PE-34B; alta capacidad logística."],
        ["2. Red Vial Departamental (MTC)", "194 tramos", "1,961.3 km", "14.78 %", "Conexión interprovincial (rutas PU-100..); acceso intermedio a cuencas mineras."],
        ["3. Red Vial Vecinal / Trochas (MTC)", "2,600 tramos", "9,284.3 km", "69.97 %", "Acceso directo a bocaminas rurales y principal factor de cruce sobre bofedales."],
        ["TOTAL DEPARTAMENTO DE PUNO", "3,044 tramos", "13,268.8 km", "100.00 %", "96 tramos interceptan bofedales (< 150 m); 82.3 % de PAM a < 2 km de vía."],
    ],
    col_pcts=[1200, 700, 850, 600, 1650],
)

graf_specs = [
    ("Grafico_01_Top_Distritos_Bofedales_Riesgo.png",
     "Gráfico Estadístico 01 — Distritos de Puno con mayor superficie de bofedales bajo amenaza minera",
     "Desagrega las hectáreas de bofedales ubicadas dentro del radio de riesgo crítico (< 1.5 km, en rojo) y alto (1.5–3.0 km, en ámbar). Huacullani (Chucuito) encabeza la alerta regional con 132.6 ha expuestas, seguido por Pichacani (80.0 ha), Kelluyo (44.8 ha), Ácora (33.0 ha) y Tiquillaca (23.4 ha), concentrando en el sur aymara y la cuenca occidental del Titicaca la mayor urgencia ecológica."),
    ("Grafico_02_Donut_Tipologia_Pasivos_Mineros.png",
     "Gráfico Estadístico 02 — Distribución porcentual de los 651 pasivos ambientales mineros por tipología",
     "Muestra que el 34.7 % (226 registros) corresponde a bocaminas susceptibles de drenar aguas ácidas subterráneas hacia acuíferos y manantiales, seguido muy de cerca por el 31.5 % (205 registros) de desmontes y residuos sólidos expuestos a erosión pluvial, el 23.0 % (150) de otras labores mineras abiertas, el 6.8 % (44) de infraestructura abandonada y un 4.0 % (26) de relaves mineros de toxicidad química extrema."),
    ("Grafico_03_Ranking_13_Provincias_Vulnerabilidad.png",
     "Gráfico Estadístico 03 — Comparativa de las 13 provincias de Puno: pasivos, bofedales afectados e Índice ICV",
     "Relaciona en doble eje las variables absolutas y el Índice Compuesto de Vulnerabilidad (curva roja). Las provincias de Puno (ICV = 95.3; 139 PAM) y Chucuito (ICV = 87.0; 200 PAM) ocupan los dos primeros lugares debido a la superposición directa entre minas y bofedales, seguidas por Carabaya (128 PAM), Lampa (69 PAM), San Antonio de Putina (62 PAM) y Azángaro (29 PAM)."),
    ("Grafico_04_Burbujas_Cuencas_Bofedales_Glaciares.png",
     "Gráfico Estadístico 04 — Análisis multivariado 4D por Cuenca Hidrográfica ANA y reserva glaciar",
     "Representa cada unidad hidrográfica posicionando la superficie de bofedales en el eje X, el número de pasivos mineros en el eje Y, el volumen de agua glaciar (Hm³) en el tamaño de la burbuja y la vertiente hidrográfica en el color. Destaca que la Cuenca Inambari (burbuja verde gigante) almacena la mayor reserva glaciar con 127 PAM, mientras en la vertiente del Titicaca destacan la Intercuenca 0155 (171 PAM), Ilpa, Azángaro y Coata."),
    ("Grafico_05_Histograma_Proximidad_Bofedales_PAM.png",
     "Gráfico Estadístico 05 — Distribución de distancias euclidianas de los 7,180 bofedales a pasivos mineros",
     "Cuantifica la frecuencia estadística de humedales según su lejanía al foco minero más próximo. Se demuestra que 572 bofedales (el 8.0 % de todos los humedales altoandinos del departamento) se sitúan a menos de 5 kilómetros de una instalación minera o pasivo ambiental, conformando la población prioritaria para monitoreo de calidad de agua y metales pesados."),
    ("Grafico_06_Matriz_Calor_Provincia_Amenaza.png",
     "Gráfico Estadístico 06 — Matriz de calor (Heatmap 2D) de hectáreas de bofedal por provincia y nivel de riesgo",
     "Cruza matricialmente las provincias con los cuatro umbrales de proximidad minera en escala logarítmica. Permite verificar que El Collao conserva intactas sus 10,211 ha de bofedales (> 5 km), mientras que Chucuito presenta 66 ha en riesgo crítico (< 1.5 km) y 111 ha en riesgo alto, y la provincia de Puno registra 11 ha en riesgo crítico y 141 ha en riesgo alto."),
    ("Grafico_07_Red_Vial_MTC_3_Jerarquias_Provincia.png",
     "Gráfico Estadístico 07 — Extensión de la Red Vial MTC (Nacional, Departamental y Vecinal) por provincia",
     "Desglosa los 13,268.8 km viales entre las 13 provincias. Carabaya lidera la extensión total con 1,700 km (impulsada por la Interoceánica Sur y rutas hacia valles y zonas auríferas), seguida por Chucuito (1,506 km), Puno (1,482 km), Melgar (1,355 km) y Lampa (1,339 km), evidenciando el peso estructural de los caminos vecinales azules en todas las provincias."),
    ("Grafico_08_Accesibilidad_Vial_Remediacion_y_Superficie.png",
     "Gráfico Estadístico 08 — Diagnóstico logístico: accesibilidad vial a pasivos mineros y superficie de carreteras",
     "El subpanel izquierdo demuestra que el 82.3 % de los pasivos ambientales mineros de Puno (536 de 651 PAM) se ubican a menos de 2.0 km de una vía registrada por el MTC, desmitificando que la inaccesibilidad física impida su remediación. El subpanel derecho revela que el 58.2 % de la red vial departamental aún corresponde a trochas carrozables, el 22.1 % a vías afirmadas y solo el 3.0 % a vías pavimentadas."),
    ("Grafico_09_Radar_Multidimensional_Provincias_Criticas.png",
     "Gráfico Estadístico 09 — Perfil multidimensional (Radar Polar) de las 6 provincias más críticas de Puno",
     "Compara en seis ejes normalizados (0–100 %) la huella territorial de Puno, Chucuito, Carabaya, Lampa, Azángaro y San Antonio de Putina. Carabaya domina simultáneamente en reserva glaciar, catastro minero y longitud vial; Chucuito domina en cantidad absoluta de pasivos y bofedales afectados; y la provincia de Puno exhibe el perfil más equilibrado y severo de presión combinada."),
    ("Grafico_10_Diagrama_Pareto_Concentracion_Pasivos.png",
     "Gráfico Estadístico 10 — Análisis de Pareto (80/20) de la concentración distrital de pasivos mineros",
     "Confirma que la contaminación histórica minera en Puno obedece fuertemente al principio de Pareto: de los 108 distritos del departamento, tan solo 9 distritos (Huacullani con 200 PAM, Corani con 118, San Antonio con 59, Mañazo con 31, Santa Lucía con 30, Potoni con 30, Putina con 29, Quilcapuncu con 24 y Tiquillaca con 23) concentran más del 80 % de todos los pasivos ambientales mineros de la región."),
    ("Grafico_11_Violin_Boxplot_Peligrosidad_Provincial.png",
     "Gráfico Estadístico 11 — Distribución estadística (Violín + Boxplot) de peligrosidad espacial por provincia",
     "Ilustra la dispersión interna, mediana y cuartiles del Índice de Peligro Espacial (0–100) de los pasivos en las ocho provincias con mayor actividad minera. Chucuito, Puno y Melgar presentan medianas superiores a 55 puntos debido a la cercanía de sus minas a ríos y bofedales, mientras que Sandia muestra una distribución más compacta en valores moderados."),
    ("Grafico_12_Balance_Vertientes_Agua_Mineria_Vias.png",
     "Gráfico Estadístico 12 — Balance territorial porcentual entre las vertientes del Titicaca, Amazonas y Pacífico",
     "Sintetiza la asimetría hidro-ecológica de Puno: la vertiente del Titicaca alberga el 99.4 % de la superficie de bofedales inventariados, el 80.2 % de la red vial y soporta el 71.1 % de los pasivos ambientales mineros; en cambio, la vertiente amazónica (Inambari-Tambopata) concentra el 74.9 % del volumen de agua glaciar de Puno y recibe el 19.7 % de los pasivos mineros."),
]

for fname, ftitle, fdesc in graf_specs:
    fig_num += 1
    doc.add_figure(
        GRAF_DIR / fname,
        fig_num,
        ftitle,
        fdesc,
        source_note="Elaboración propia mediante Python (GeoPandas / Matplotlib 300 DPI) a partir del GeoPackage procesado.",
        max_w_cm=15.0,
        max_h_cm=9.4,
    )


# =========================================================================
# CAPITULO 5: CONCLUSIONES Y RECOMENDACIONES
# =========================================================================
doc.add_h1("5.", "Conclusiones y Recomendaciones")

doc.add_h2("5.1", "Conclusiones")
doc.add_bullet("1. Magnitud y concentración espacial del riesgo minero en Puno: ", "El procesamiento geoespacial integrado permitió identificar exactamente 651 Pasivos Ambientales Mineros dentro del departamento de Puno, demostrando mediante el análisis de Pareto que solo 9 de los 108 distritos (liderados por Huacullani, Corani, San Antonio, Mañazo, Santa Lucía, Potoni y Putina) concentran más del 80 % de estos focos contaminantes.")
doc.add_bullet("2. Presión crítica sobre bofedales altoandinos y la cuenca del Titicaca: ", "De los 7,180 bofedales oficiales inventariados en Puno (24,173.0 ha), el 99.4 % se localiza en la vertiente endorreica del Lago Titicaca. El modelo de proximidad espacial determinó que 572 bofedales se ubican a menos de 5 km de pasivos mineros y 331.7 hectáreas se encuentran bajo amenaza hídrica directa (< 3.0 km), con focos críticos urgentes en Huacullani (132.6 ha), Pichacani (80.0 ha), Kelluyo (44.8 ha) y Ácora (33.0 ha).")
doc.add_bullet("3. Predominio de fuentes generadoras de drenaje ácido y sedimentos tóxicos: ", "El análisis tipológico reveló que el 66.2 % de los pasivos mineros de Puno corresponde a bocaminas abiertas (34.7 %) y desmontes de mina (31.5 %), seguidos por labores expuestas y 26 depósitos de relaves (4.0 %), lo que explica la vulnerabilidad química de los tramos fluviales expuestos en las cuencas Ilpa, Coata, Azángaro, Inambari e Intercuenca 0155.")
doc.add_bullet("4. Doble rol de la Red Vial MTC (viabilidad logística vs. fragmentación ecológica): ", "La integración de los 13,268.8 km de carreteras del MTC demostró que el 82.3 % de los pasivos mineros (536 PAM) dispone de acceso vial directo o cercano (< 2.0 km de carretera), haciendo logísticamente viable el ingreso de maquinaria de remediación. Simultáneamente, se detectaron 96 tramos viales críticos que cortan bofedales a menos de 150 metros.")
doc.add_bullet("5. Eficiencia computacional y riqueza analítica en QGIS 4.4.0: ", "La reducción espacial al ámbito departamental y distrital de Puno en proyección métrica EPSG:32719, almacenada en una geodatabase única GeoPackage con 36 capas, 11 temas interactivos y 14 composiciones cartográficas, evitó por completo cualquier sobrecarga computacional y permitió desplegar diagramas nativos de pastel, barras, clusters numéricos, mapas de calor Kernel y teselaciones hexagonales de 15 km.")

doc.add_h2("5.2", "Recomendaciones")
doc.add_bullet("1. Priorización focalizada de cierre y remediación ambiental (MINEM / Activos Mineros S.A.C.): ", "Focalizar los presupuestos públicos de remediación en los 9 distritos identificados en la curva de Pareto —especialmente en los 327 pasivos con acceso vial inmediato (< 0.5 km)— comenzando por el sellado geoquímico de bocaminas y encapsulamiento de relaves en Huacullani, Pichacani, Santa Lucía y Corani.")
doc.add_bullet("2. Monitoreo hidroquímico permanente en bofedales y ríos expuestos (ANA / OEFA / UNAP): ", "Instalar estaciones centinela de monitoreo de pH, conductividad y metales pesados aguas abajo de las 331.7 ha de bofedales clasificados en riesgo crítico/alto y en los tramos fluviales rojos identificados a menos de 3 km de pasivos mineros.")
doc.add_bullet("3. Obras de drenaje transversal ecológico en carreteras altoandinas (MTC / Provías Descentralizado): ", "En los 96 tramos de carretera que fragmentan bofedales en Puno, implementar alcantarillas multicelda de flujo difuso durante el mantenimiento vial para evitar la desecación del humedal aguas abajo del terraplén.")
doc.add_bullet("4. Protección de cabeceras glaciares en Carabaya y Apolobamba (INAIGEM / Gobierno Regional de Puno): ", "Establecer zonas de exclusión y amortiguamiento estricto alrededor de los 245 glaciares (3,078.1 Hm³ de reserva hídrica) frente a la expansión de pasivos y concesiones en las cuencas altas de Inambari, Azángaro y Suches.")
doc.add_bullet("5. Continuidad académica mediante Ciencia de Datos Abierta: ", "Reutilizar y ampliar el repositorio público en GitHub incorporando series temporales multianuales de imágenes satelitales Sentinel-2 (índice NDVI/NDWI) para medir estacionalmente la pérdida o recuperación de vigor vegetal en los 572 bofedales cercanos a minería.")


# =========================================================================
# CAPITULO 6: REFERENCIAS BIBLIOGRAFICAS
# =========================================================================
doc.add_h1("6.", "Referencias Bibliográficas y Fuentes Institucionales")

refs = [
    "1. Autoridad Nacional del Agua [ANA]. (2025). Sistema Nacional de Información de Recursos Hídricos (SNIRH) — Geoservidor de Unidades Hidrográficas, Ríos, Presas y Disponibilidad Hídrica. Ministerio de Desarrollo Agrario y Riego. https://geosnirh.ana.gob.pe/",
    "2. Instituto Nacional de Estadística e Informática [INEI]. (2024). Cartografía Censal y Límites Político-Administrativos Distritales, Provinciales y Departamentales del Perú. Infraestructura de Datos Espaciales del INEI. https://ide.inei.gob.pe/",
    "3. Instituto Nacional de Investigación en Glaciares y Ecosistemas de Montaña [INAIGEM]. (2023). Inventario Nacional de Bofedales del Perú 2023 (Capas vectoriales departamentales: Región Puno). Ministerio del Ambiente. https://geoportal.inaigem.gob.pe/",
    "4. Instituto Nacional de Investigación en Glaciares y Ecosistemas de Montaña [INAIGEM] & Autoridad Nacional del Agua [ANA]. (2025). Inventario Nacional de Glaciares N.° 4 (2016–2024, actualización julio 2025): Cordilleras Carabaya, Apolobamba y La Raya.",
    "5. Ministerio de Energía y Minas [MINEM]. (2025). Actualización del Inventario Oficial de Pasivos Ambientales Mineros del Perú (Ley N.° 28271). Dirección General de Minería. https://www.gob.pe/minem",
    "6. Ministerio de Transportes y Comunicaciones [MTC]. (2025). Clasificador de Rutas del Sistema Nacional de Carreteras (SINAC): Red Vial Nacional, Departamental y Vecinal del Departamento de Puno. Portal de Datos Geoespaciales MTC.",
    "7. Organismo de Evaluación y Fiscalización Ambiental [OEFA]. (2025). Portal Interactivo de Fiscalización Ambiental (PIFA) — Servicios Cartográficos Base y Áreas Naturales Protegidas. https://sistemas.oefa.gob.pe/pifa/",
    "8. Organismo Supervisor de la Inversión en Energía y Minería [OSINERGMIN]. (2025). Sistema de Información Geográfica Energético Minero (GISEM): Catastro Minero, Relaveras, Plantas de Beneficio y Unidades en Producción. https://gisem.osinergmin.gob.pe/",
    "9. QGIS Development Team. (2026). QGIS Geographic Information System (Versión 4.4.0-Auckland) y Documentación Oficial de la API PyQGIS. Open Source Geospatial Foundation (OSGeo). https://qgis.org/",
    "10. Servicio Nacional de Áreas Naturales Protegidas por el Estado [SERNANP]. (2025). Cartografía Oficial de Áreas Naturales Protegidas de Administración Nacional (Reserva Nacional del Titicaca, Parque Nacional Bahuaja-Sonene y Zona Reservada Cerro Khapia).",
]
for rf in refs:
    doc.add_p(rf, size_pt=11, color=COL_DARK, align="both", space_before=30, space_after=95, line=360)

# Save final Word document!
doc.save(OUT_DOCX, REC_DIR / "logo_unap.png", REC_DIR / "cinta_inferior_unap.png")
print(f"[EXITO WORD .DOCX] {OUT_DOCX} generado ({OUT_DOCX.stat().st_size / (1024*1024):.2f} MB) con {fig_num} figuras incrustadas.", flush=True)
