import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

labels = ["Fijo\n(KDE 30km,\ntodo el catálogo)", "M-dependiente\n(KDE todo el catálogo,\nkernel W&C)", "Mezcla\n(KDE solo\nindependientes G&K,\nmu_bg=0.169)", "Mezcla\n(KDE solo\nindependientes G&K,\nmu_bg=0.315 orig.)"]
val_vals  = [-13.7630, -13.0939, -13.5221, -13.2860]
test_vals = [-15.0224, -15.0078, -15.4967, -15.2122]

x = np.arange(len(labels)); w=0.35
fig, ax = plt.subplots(figsize=(10,5))
ax.bar(x-w/2, val_vals, w, label="Validación (n=2,403)", color="#2b6cb0")
ax.bar(x+w/2, test_vals, w, label="Test (n=2,403)", color="#888888")
ax.set_xticks(x); ax.set_xticklabels(labels, fontsize=8)
ax.set_ylabel("Log-verosimilitud completa por evento\n(incluye término compensador)")
ax.set_title("Comparación de modelos con log-verosimilitud corregida (con compensador)")
ax.legend()
for i,v in enumerate(val_vals):
    ax.text(i-w/2, v-0.25, f"{v:.2f}", ha="center", fontsize=8)
for i,v in enumerate(test_vals):
    ax.text(i+w/2, v-0.25, f"{v:.2f}", ha="center", fontsize=8)
plt.tight_layout()
plt.savefig("fig_mixture_comparacion.png", dpi=150)
print("ok")
