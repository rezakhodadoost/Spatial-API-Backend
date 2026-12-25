"""Generate and validate the actual QGIS project and synthetic overview layout.

Run with a Python environment containing PyQGIS (e.g. QGIS Desktop Python).
No external basemap or actual administrative boundaries are used.
"""
from pathlib import Path
import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from qgis.core import (
    Qgis, QgsApplication, QgsProject, QgsVectorLayer, QgsCoordinateReferenceSystem,
    QgsCoordinateTransform, QgsFillSymbol, QgsMarkerSymbol, QgsPrintLayout, QgsLayoutItemMap,
    QgsLayoutItemLabel, QgsLayoutItemLegend, QgsLayoutItemScaleBar, QgsLayoutPoint, QgsLayoutSize,
    QgsLayoutExporter, QgsRectangle,
)
from qgis.PyQt.QtGui import QFont, QColor

ROOT = Path(__file__).resolve().parents[1]
QGIS = ROOT / "qgis"
app = QgsApplication([], False)
app.initQgis()
project = QgsProject.instance()
project.setTitle("GeoAI Step 08 — synthetic spatial API demo")
project.setFilePathStorage(Qgis.FilePathType.Relative)
project.setCrs(QgsCoordinateReferenceSystem("EPSG:32639"))
areas = QgsVectorLayer(str(QGIS / "fixtures/demo_neighborhoods.geojson"), "Illustrative cells", "ogr")
points = QgsVectorLayer(str(QGIS / "fixtures/demo_services.geojson"), "Fictional service points", "ogr")
if not areas.isValid() or not points.isValid():
    raise RuntimeError("Demo GeoJSON layers failed to load")
areas.renderer().setSymbol(QgsFillSymbol.createSimple({"color":"#dceefc","outline_color":"#306991","outline_width":"0.5"}))
points.renderer().setSymbol(QgsMarkerSymbol.createSimple({"name":"circle","color":"#cf6c24","outline_color":"#ffffff","outline_width":"0.45","size":"4"}))
project.addMapLayer(areas)
project.addMapLayer(points)
transform = QgsCoordinateTransform(areas.crs(), project.crs(), project)
extent = transform.transformBoundingBox(areas.extent())
extent.scale(1.13)
project.viewSettings().setDefaultViewExtent(__import__("qgis.core", fromlist=["QgsReferencedRectangle"]).QgsReferencedRectangle(extent, project.crs()))

layout = QgsPrintLayout(project)
layout.initializeDefaults()
layout.setName("Synthetic GeoAI overview")
layout.pageCollection().pages()[0].setPageSize("A4", __import__("qgis.core", fromlist=["QgsLayoutItemPage"]).QgsLayoutItemPage.Landscape)
def label(text, x, y, w, h, size, bold=False, color="#263746"):
    item=QgsLayoutItemLabel(layout)
    item.setText(text)
    font=QFont("DejaVu Sans",size)
    font.setBold(bold)
    item.setFont(font)
    item.setFontColor(QColor(color))
    layout.addLayoutItem(item)
    item.attemptMove(QgsLayoutPoint(x,y))
    item.attemptResize(QgsLayoutSize(w,h))
    return item

label("GeoAI Step 08 | Spatial API demonstration", 10, 7, 276, 12, 19, True)
label("SYNTHETIC DATA — not real Tehran administrative boundaries or facilities",10,21,276,12,11,True,"#9f3c1f")
map_item = QgsLayoutItemMap(layout)
layout.addLayoutItem(map_item)
map_item.attemptMove(QgsLayoutPoint(10,36))
map_item.attemptResize(QgsLayoutSize(190,148))
map_item.setCrs(project.crs())
map_item.setLayers([points,areas])
map_item.zoomToExtent(extent)
map_item.setFrameEnabled(True)
legend=QgsLayoutItemLegend(layout)
legend.setTitle("Legend")
legend.setLinkedMap(map_item)
layout.addLayoutItem(legend)
legend.attemptMove(QgsLayoutPoint(208,42))
legend.attemptResize(QgsLayoutSize(78,55))
scale=QgsLayoutItemScaleBar(layout)
scale.setStyle("Single Box")
scale.setLinkedMap(map_item)
scale.setUnits(Qgis.DistanceUnit.Kilometers)
scale.setUnitLabel("km")
scale.setUnitsPerSegment(1)
scale.setNumberOfSegments(2)
scale.setNumberOfSegmentsLeft(0)
layout.addLayoutItem(scale)
scale.attemptMove(QgsLayoutPoint(208,115))
label("CRS: WGS 84 / UTM 39N\nEPSG:32639; input EPSG:4326\nSource: generated fixture\nCreated: 2026-12-25\nNo actual data or model results.",208,137,80,43,9)
label("Educational illustration only | Dataset and code: qgis/fixtures/ | GeoAI Spatial API",10,190,276,12,9)
project.layoutManager().addLayout(layout)
path=QGIS / "GeoAI_Step_08_Demo.qgs"
project.setFileName(str(path))
if not project.write():
    raise RuntimeError("Could not save QGIS project")
# QGIS also writes a layout layer-source fallback as an absolute path.
# Normalize that fallback to the same portable relative path as the data sources.
xml = path.read_text(encoding="utf-8")
path.write_text(xml.replace(str(QGIS) + "/fixtures/", "./fixtures/"), encoding="utf-8")
ROOT.joinpath("maps").mkdir(exist_ok=True)
exporter=QgsLayoutExporter(layout)
settings=QgsLayoutExporter.ImageExportSettings()
settings.dpi=150
if exporter.exportToImage(str(ROOT/"maps/step08_synthetic_overview.png"),settings) != QgsLayoutExporter.Success:
    raise RuntimeError("Map export failed")
print("Project and map written:", path.name, "layers", areas.featureCount(), points.featureCount())
# Check reopen independently rather than trusting serialization.
project.clear()
if not project.read(str(path)):
    raise RuntimeError("QGIS project did not reopen")
if len(project.mapLayers()) != 2 or not all(layer.isValid() for layer in project.mapLayers().values()):
    raise RuntimeError("QGIS project has invalid layer paths")
if not project.layoutManager().layouts():
    raise RuntimeError("Missing print layout after reload")
print("QGIS reopen verified: two valid relative-path layers and one saved print layout")
project.clear()
app.exitQgis()
