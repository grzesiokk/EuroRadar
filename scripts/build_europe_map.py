"""Convert public-domain Natural Earth 1:50m Admin-0 GeoJSON to fixed Europe SVG paths."""
import hashlib
import json
import math
import sys
from pathlib import Path

src=Path(sys.argv[1]).read_bytes()
features=json.loads(src)["features"]
selected=set("AT BE BG HR CY CZ DK EE FI FR DE EL HU IE IT LV LT LU MT NL PL PT RO SK SI ES SE".split())
neighbors=set("GB NO CH IS BA RS ME MK AL XK TR UA BY MD RU GE".split())
map_data={}
def merc(lat):
    return math.log(math.tan(math.pi/4+math.radians(max(-84,min(84,lat)))/2))
def point(lon,lat):
    return round((lon+26)*13,1),round(15+(merc(72)-merc(lat))*550,1)
for feature in features:
    props=feature["properties"]
    iso=props["ISO_A2"]
    if iso=="-99": iso=props["ISO_A2_EH"]
    if iso=="GR": iso="EL"
    if props["ADMIN"]=="Kosovo":iso="XK"
    if iso not in selected|neighbors:continue
    geom=feature["geometry"]
    polys=geom["coordinates"] if geom["type"]=="MultiPolygon" else [geom["coordinates"]]
    paths=[]
    for poly in polys:
        if not any(-27<=x<=49 and 33<=y<=73 for x,y,*_ in poly[0]):continue
        for ring in poly:
            local=[point(x,y) for x,y,*_ in ring]
            paths.append("M"+"L".join(f"{x:g} {y:g}" for x,y in local)+"Z")
    if paths: map_data[iso]=map_data.get(iso,"")+"".join(paths)
assert selected<=map_data.keys(),sorted(selected-map_data.keys())
data={"source_sha256":hashlib.sha256(src).hexdigest(),"paths":map_data}
Path("europe/map.json").write_text(json.dumps(data,separators=(",",":"))+"\n")
print(len(selected),len(map_data),len(data["paths"]["PL"]))
