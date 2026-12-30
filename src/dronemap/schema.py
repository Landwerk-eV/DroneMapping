"""Class scheme: load, validate, document and export (QGIS style, Markdown)."""
from __future__ import annotations

import re
import sqlite3
from dataclasses import dataclass
from importlib import resources
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr

import yaml


@dataclass(frozen=True)
class LulcClass:
    id: int
    key: str
    name: str
    name_de: str
    color: str
    clc: str
    eunis: str
    description: str
    hint: str

    @property
    def rgb(self) -> tuple[int, int, int]:
        h = self.color.lstrip("#")
        return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


@dataclass(frozen=True)
class ClassScheme:
    classes: tuple[LulcClass, ...]
    unknown_id: int = 99
    nodata_id: int = 0

    @property
    def ids(self) -> list[int]:
        return [c.id for c in self.classes]

    @property
    def trainable(self) -> list[LulcClass]:
        """Classes a model is trained on (everything except the 'unknown' placeholder)."""
        return [c for c in self.classes if c.id != self.unknown_id]

    def by_id(self, class_id: int) -> LulcClass:
        for c in self.classes:
            if c.id == class_id:
                return c
        raise KeyError(f"class id {class_id} is not in the scheme")

    def by_key(self, key: str) -> LulcClass:
        for c in self.classes:
            if c.key == key:
                return c
        raise KeyError(f"class key {key!r} is not in the scheme")

    def name_map(self) -> dict[int, str]:
        return {c.id: c.name for c in self.classes}


def _validate(raw: dict) -> ClassScheme:
    if not isinstance(raw, dict) or "classes" not in raw:
        raise ValueError("The class file needs a top-level 'classes:' list.")
    classes = []
    seen_ids, seen_keys = set(), set()
    for i, c in enumerate(raw["classes"], start=1):
        for field in ("id", "key", "name", "color"):
            if field not in c:
                raise ValueError(f"Class #{i} lacks the required field {field!r}.")
        if not re.fullmatch(r"#[0-9a-fA-F]{6}", str(c["color"])):
            raise ValueError(f"Class {c['key']!r}: color must look like '#aabbcc'.")
        if c["id"] in seen_ids or c["key"] in seen_keys:
            raise ValueError(f"Duplicate class id/key: {c['id']}/{c['key']}")
        if not isinstance(c["id"], int) or not 0 < c["id"] < 10000:
            raise ValueError(f"Class {c['key']!r}: id must be an integer between 1 and 9999 (10000+ is reserved internally).")
        seen_ids.add(c["id"])
        seen_keys.add(c["key"])
        classes.append(
            LulcClass(
                id=c["id"], key=str(c["key"]), name=str(c["name"]), name_de=str(c.get("name_de", "")),
                color=str(c["color"]), clc=str(c.get("clc", "")), eunis=str(c.get("eunis", "")),
                description=str(c.get("description", "")), hint=str(c.get("hint", "")),
            )
        )
    scheme = ClassScheme(tuple(classes), raw.get("unknown_id", 99), raw.get("nodata_id", 0))
    if scheme.unknown_id not in seen_ids:
        raise ValueError(f"The scheme must define the 'unknown' class (id {scheme.unknown_id}).")
    if len(scheme.trainable) < 2:
        raise ValueError("At least two classes besides 'unknown' are required.")
    return scheme


def load_scheme(path: str | Path | None = None) -> ClassScheme:
    """Load the class scheme from ``path`` or the default packaged ``classes.yaml``."""
    if path is None:
        text = resources.files("dronemap").joinpath("data/classes.yaml").read_text(encoding="utf-8")
    else:
        text = Path(path).read_text(encoding="utf-8")
    return _validate(yaml.safe_load(text))


def scheme_table(scheme: ClassScheme) -> str:
    lines = ["ID | Key | Name | Colour | CORINE (indicative) | EUNIS (indicative)", "---|-----|------|--------|---------------------|-------------------"]
    for c in scheme.classes:
        lines.append(f"{c.id} | {c.key} | {c.name} | {c.color} | {c.clc or '-'} | {c.eunis or '-'}")
    return "\n".join(lines)


def scheme_markdown(scheme: ClassScheme) -> str:
    rows = ["| ID | Key | Class | Colour | CORINE | EUNIS | Description |", "|---:|-----|-------|--------|--------|-------|-------------|"]
    for c in scheme.classes:
        rows.append(f"| {c.id} | `{c.key}` | {c.name} | `{c.color}` | {c.clc or '–'} | {c.eunis or '–'} | {c.description} |")
    return "\n".join(rows)


# --------------------------------------------------------------------------- QGIS style

def qml_style(scheme: ClassScheme, field: str = "class_final", opacity: float = 0.55) -> str:
    """QGIS layer style: categorised fill by ``field`` plus drop-down (value map) edit widgets.

    The XML follows the structure QGIS 3.x writes itself. It has been generated but not opened in
    QGIS in this project's test suite; see docs/development/validation-status.md.
    """
    cats, symbols, vmap = [], [], []
    for k, c in enumerate(scheme.classes):
        r, g, b = c.rgb
        cats.append(f'<category symbol="{k}" value="{c.id}" label={quoteattr(c.name)} render="true"/>')
        symbols.append(
            f'<symbol type="fill" name="{k}" alpha="{opacity}" clip_to_extent="1" force_rhr="0">'
            f'<layer class="SimpleFill" enabled="1" pass="0" locked="0"><Option type="Map">'
            f'<Option name="color" value="{r},{g},{b},255" type="QString"/>'
            f'<Option name="outline_color" value="35,35,35,255" type="QString"/>'
            f'<Option name="outline_style" value="solid" type="QString"/>'
            f'<Option name="outline_width" value="0.15" type="QString"/>'
            f'<Option name="outline_width_unit" value="MM" type="QString"/>'
            f'<Option name="style" value="solid" type="QString"/>'
            f"</Option></layer></symbol>"
        )
        vmap.append(f'<Option type="Map"><Option name={quoteattr(c.name)} value="{c.id}" type="QString"/></Option>')

    def value_map(name: str, options: list[str]) -> str:
        return (
            f'<field name="{name}" configurationFlags="None"><editWidget type="ValueMap"><config>'
            f'<Option type="Map"><Option name="map" type="List">{"".join(options)}</Option></Option>'
            f"</config></editWidget></field>"
        )

    review_opts = [
        f'<Option type="Map"><Option name={quoteattr(v)} value={quoteattr(v)} type="QString"/></Option>'
        for v in ("auto", "todo", "ok", "changed", "skip")
    ]
    return (
        "<!DOCTYPE qgis PUBLIC 'http://mrcc.com/qgis.dtd' 'SYSTEM'>\n"
        '<qgis version="3.34.0" styleCategories="Symbology|Fields">\n'
        f'  <renderer-v2 type="categorizedSymbol" attr="{escape(field)}" symbollevels="0" enableorderby="0" forceraster="0">\n'
        f'    <categories>{"".join(cats)}</categories>\n'
        f'    <symbols>{"".join(symbols)}</symbols>\n'
        "  </renderer-v2>\n"
        f'  <fieldConfiguration>{value_map("class_final", vmap)}{value_map("review", review_opts)}</fieldConfiguration>\n'
        "</qgis>\n"
    )


def embed_style_in_gpkg(gpkg: str | Path, layer: str, scheme: ClassScheme, field: str = "class_final", geometry_column: str = "geom") -> None:
    """Store the style in the GeoPackage so QGIS applies it on load (default style of the layer)."""
    qml = qml_style(scheme, field)
    con = sqlite3.connect(str(gpkg))
    try:
        con.execute(
            """CREATE TABLE IF NOT EXISTS layer_styles (
                id INTEGER PRIMARY KEY AUTOINCREMENT, f_table_catalog TEXT, f_table_schema TEXT,
                f_table_name TEXT, f_geometry_column TEXT, styleName TEXT, styleQML TEXT, styleSLD TEXT,
                useAsDefault INTEGER, description TEXT, owner TEXT, ui TEXT,
                update_time DATETIME DEFAULT CURRENT_TIMESTAMP)"""
        )
        con.execute("DELETE FROM layer_styles WHERE f_table_name = ?", (layer,))
        con.execute(
            "INSERT INTO layer_styles (f_table_catalog, f_table_schema, f_table_name, f_geometry_column, styleName, styleQML, styleSLD, useAsDefault, description) "
            "VALUES ('', '', ?, ?, 'dronemap lulc', ?, '', 1, 'Generated by dronemap')",
            (layer, geometry_column, qml),
        )
        con.commit()
    finally:
        con.close()
