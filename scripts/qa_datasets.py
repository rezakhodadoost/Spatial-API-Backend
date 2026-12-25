"""Audit local datasets using GDAL/OGR; missing inputs fail unless explicitly allowed."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
from osgeo import gdal, ogr
import numpy as np

def inspect(path, row):
    out = {"dataset": row["dataset"], "path": row["path"], "provenance_status": row["status"]}
    if not path.is_file():
        return dict(out, status="missing")
    with path.open("rb") as stream:
        out["sha256"] = hashlib.file_digest(stream, "sha256").hexdigest()
    if path.suffix == ".json":
        json.loads(path.read_text())
        return dict(out, status="manual_catalog_validation_required")
    expected = row["expected_epsg"]
    if path.suffix == ".geojson":
        ds = ogr.Open(str(path))
        if not ds:
            raise ValueError("OGR cannot open vector")
        layer = ds.GetLayer()
        srs = layer.GetSpatialRef()
        epsg = srs.GetAuthorityCode(None) if srs else None
        seen = set()
        invalid = duplicates = 0
        for feat in layer:
            geom = feat.GetGeometryRef()
            if geom is None or geom.IsEmpty() or not geom.IsValid():
                invalid += 1
                continue
            key = bytes(geom.ExportToWkb())
            duplicates += key in seen
            seen.add(key)
        count = layer.GetFeatureCount()
        out.update(epsg=epsg, count=count, bounds=layer.GetExtent(),
                   bounds_order="minX,maxX,minY,maxY", invalid=invalid, duplicate_geometry=duplicates)
        failed = invalid or duplicates or not count
    else:
        ds = gdal.Open(str(path))
        if not ds:
            raise ValueError("GDAL cannot open raster")
        srs = ds.GetSpatialRef()
        epsg = srs.GetAuthorityCode(None) if srs else None
        gt = ds.GetGeoTransform()
        band = ds.GetRasterBand(1)
        nodata = band.GetNoDataValue()
        valid = 0
        low, high = float("inf"), float("-inf")
        for y in range(0, ds.RasterYSize, 256):
            for x in range(0, ds.RasterXSize, 256):
                arr = band.ReadAsArray(x,y,min(256,ds.RasterXSize-x),min(256,ds.RasterYSize-y))
                mask = np.isfinite(arr)
                if nodata is not None:
                    mask &= arr != nodata
                if mask.any():
                    vals = arr[mask]
                    valid += vals.size
                    low, high = min(low,float(vals.min())),max(high,float(vals.max()))
        out.update(epsg=epsg, size=[ds.RasterXSize,ds.RasterYSize],
                   pixel_size=[abs(gt[1]),abs(gt[5])], geotransform=gt,
                   valid_pixels=valid, nodata_pixels=ds.RasterXSize*ds.RasterYSize-valid,
                   min=low if valid else None,max=high if valid else None)
        failed = not valid
        if row["resolution"].endswith("m"):
            target = float(row["resolution"][:-1])
            failed |= not all(abs(v-target)<0.01 for v in out["pixel_size"])
    return dict(out,status="fail" if failed or (expected and epsg != expected) else "pass")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest",type=Path,default=Path("metadata/datasets.csv"))
    parser.add_argument("--output",type=Path,default=Path("metadata/qa_report.json"))
    parser.add_argument("--allow-missing",action="store_true")
    args = parser.parse_args()
    with args.manifest.open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    report = []
    for row in rows:
        try:
            report.append(inspect(Path(row["path"]),row))
        except Exception as exc:
            report.append({"dataset":row["dataset"],"status":"fail","error":str(exc)})
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    for result in report:
        print(result["dataset"],result["status"])
    return int(any(r["status"] != "pass" and not (args.allow_missing and r["status"]=="missing") for r in report))

if __name__ == "__main__":
    raise SystemExit(main())
