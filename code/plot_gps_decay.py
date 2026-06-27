import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import csv

rows = []
with open("gps_decay_table.csv") as f:
    r = csv.DictReader(f)
    for row in r:
        rows.append(row)

rows.sort(key=lambda r: float(r["dist_km_from_epicenter"]))
dist = [float(r["dist_km_from_epicenter"]) for r in rows]
horiz = [float(r["horiz_disp_m"]) for r in rows]
codes = [r["station"] for r in rows]

fig, ax = plt.subplots(figsize=(7,5))
ax.scatter(dist, horiz, color="#c0392b", s=60, zorder=3)
ax.plot(dist, horiz, color="#c0392b", alpha=0.4, linestyle="--", zorder=2)
for d, h, c in zip(dist, horiz, codes):
    ax.annotate(c, (d, h), textcoords="offset points", xytext=(6,6), fontsize=9)
ax.set_yscale("log")
ax.set_xlabel("Distancia al epicentro (km)")
ax.set_ylabel("Desplazamiento horizontal coseísmico (m, escala log)")
ax.set_title("Decaimiento del desplazamiento GPS coseísmico\ncon la distancia — Maule 2010 (Mw 8.8)")
ax.grid(True, which="both", alpha=0.3)
plt.tight_layout()
plt.savefig("fig_gps_decay.png", dpi=150)
print("saved")
