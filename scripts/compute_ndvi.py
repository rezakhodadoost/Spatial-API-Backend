"""Generate NDVI from aligned, QA-masked red/NIR product bands (GDAL + NumPy)."""
import argparse
from pathlib import Path
import numpy as np
from osgeo import gdal

def compute(red, nir, mask, output, scale, offset):
    datasets = [gdal.Open(str(p)) for p in (red,nir,mask)]
    if not all(datasets):
        raise ValueError("All three input rasters must be readable")
    ref = datasets[0]
    shape = (ref.RasterXSize,ref.RasterYSize)
    srs = ref.GetSpatialRef()
    if not srs or srs.GetAuthorityCode(None) != "32639":
        raise ValueError("Expected EPSG:32639 pre-aligned inputs")
    for ds in datasets[1:]:
        if ((ds.RasterXSize,ds.RasterYSize)!=shape or ds.GetGeoTransform()!=ref.GetGeoTransform()
                or not ds.GetSpatialRef() or not srs.IsSame(ds.GetSpatialRef())):
            raise ValueError("Input rasters must share an identical grid and CRS")
    if Path(output).exists():
        raise FileExistsError(output)
    if not np.isfinite(scale) or scale <= 0 or not np.isfinite(offset):
        raise ValueError("Invalid product scale or offset")
    dst = gdal.GetDriverByName("GTiff").Create(str(output),*shape,1,gdal.GDT_Float32,["COMPRESS=DEFLATE","TILED=YES"])
    if not dst:
        raise RuntimeError("Could not create output")
    dst.SetGeoTransform(ref.GetGeoTransform())
    dst.SetProjection(ref.GetProjection())
    dst.GetRasterBand(1).SetNoDataValue(-9999)
    bands = [ds.GetRasterBand(1) for ds in datasets]
    for y in range(0,shape[1],256):
        for x in range(0,shape[0],256):
            arrays=[b.ReadAsArray(x,y,min(256,shape[0]-x),min(256,shape[1]-y)) for b in bands]
            valid = arrays[2] == 1
            for b,a in zip(bands,arrays):
                valid &= np.isfinite(a)
                if b.GetNoDataValue() is not None:
                    valid &= a != b.GetNoDataValue()
            r,n = [a.astype("float64")*scale+offset for a in arrays[:2]]
            valid &= (r>=0) & (n>=0) & (n+r>0)
            result=np.full(r.shape,-9999,dtype="float32")
            np.divide(n-r,n+r,out=result,where=valid)
            dst.GetRasterBand(1).WriteArray(result,x,y)
    dst.FlushCache()

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("red","nir","mask","output"):
        p.add_argument(name,type=Path)
    p.add_argument("--scale",type=float,required=True)
    p.add_argument("--offset",type=float,required=True)
    args=p.parse_args()
    compute(args.red,args.nir,args.mask,args.output,args.scale,args.offset)
