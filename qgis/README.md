# QGIS example project
Open `GeoAI_Step_08_Demo.qgs` in QGIS 3.40 or newer. Keep the fixtures directory next to the project. Both layers use relative paths. The print layout is named Step 08 Synthetic Overview; its exported PNG is in [maps](../maps/step08_synthetic_overview.png). All features are fictional, for demonstrating styling, coordinate transformations and the API workflow—not a Tehran analysis.

To regenerate with the QGIS Python environment:

```bash
QT_QPA_PLATFORM=offscreen /usr/bin/python3 qgis/build_demo_project.py
```

For API data, run the [client notebook](../notebooks/GeoAI_Spatial_API_Client.ipynb) with the optional write demonstration enabled. Open the exported bare GeoJSON FeatureCollection via Layer → Add Layer → Add Vector Layer. For actual analysis, replace these fixtures with licensed, QA-checked datasets; update the legend, source, dates and map extent.
