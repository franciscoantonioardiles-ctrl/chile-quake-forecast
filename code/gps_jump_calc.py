import math, csv

epicenter = (-36.122, -72.898)  # USGS Maule 2010 Mw8.8

stations = {
    "CONZ": {"lat": -36.84, "lon": -73.03, "east": 2.92998, "north": 0.65525, "up": 0.0447},
    "ANTC": {"lat": -37.34, "lon": -71.53, "east": 0.7838, "north": 0.1749, "up": 0.0248},
    "SANT": {"lat": -33.15, "lon": -70.67, "east": 0.2447, "north": 0.1363, "up": 0.0215},
    "IQQE": {"lat": -20.27, "lon": -70.13, "east": 0.0024, "north": 0.0003, "up": 0.0008},
    "COPO": {"lat": -27.39, "lon": -70.34, "east": 0.0024, "north": 0.0041, "up": 0.0025},
    "COYQ": {"lat": -45.51, "lon": -71.89, "east": 0.0008, "north": 0.0023, "up": 0.0030},
    "PARC": {"lat": -53.14, "lon": -70.88, "east": 0.0009, "north": 0.0006, "up": 0.0010},
}

def haversine(lat1, lon1, lat2, lon2):
    R = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2-lat1)
    dl = math.radians(lon2-lon1)
    a = math.sin(dp/2)**2 + math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return 2*R*math.asin(math.sqrt(a))

rows = []
for code, d in stations.items():
    dist = haversine(epicenter[0], epicenter[1], d["lat"], d["lon"])
    horiz = math.sqrt(d["east"]**2 + d["north"]**2)
    rows.append((code, d["lat"], d["lon"], round(dist,1), round(horiz,4), d["east"], d["north"], d["up"]))

rows.sort(key=lambda r: r[3])
with open("gps_decay_table.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["station","lat","lon","dist_km_from_epicenter","horiz_disp_m","east_m","north_m","up_m"])
    for r in rows:
        w.writerow(r)
    print(r)
for r in rows:
    print(r)
