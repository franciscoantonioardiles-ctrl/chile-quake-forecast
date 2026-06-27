import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

fig, axes = plt.subplots(1, 2, figsize=(10,4.2))

# Panel 1: overall test log-lik
labels = ["Fijo\n(KDE 30km)", "W&C\n(σ=0.2L, min 20km)", "Strasser\n(σ=0.25√A, min 20km)"]
vals = [-14.0491, -14.0345, -14.0345]
colors = ["#888888", "#2b6cb0", "#2b6cb0"]
axes[0].bar(labels, vals, color=colors)
axes[0].set_ylabel("Log-verosimilitud media por evento (test)")
axes[0].set_title("Desempeño global en test (n=2,403)")
axes[0].set_ylim(-14.2, -13.9)
for i,v in enumerate(vals):
    axes[0].text(i, v+0.01, f"{v:.3f}", ha="center", fontsize=9)

# Panel 2: aftershock vs mainshock breakdown
groups = ["Réplicas\n(n=829)", "Independientes\n(n=1,574)"]
fijo = [-13.2553, -14.4671]
mdep = [-12.3112, -14.9421]
x = np.arange(len(groups)); w=0.35
axes[1].bar(x-w/2, fijo, w, label="Fijo (KDE 30km)", color="#888888")
axes[1].bar(x+w/2, mdep, w, label="M-dependiente (W&C)", color="#2b6cb0")
axes[1].set_xticks(x); axes[1].set_xticklabels(groups)
axes[1].set_ylabel("Log-verosimilitud media por evento")
axes[1].set_title("Desglose por tipo de evento (test)")
axes[1].legend(fontsize=8)
for i,v in enumerate(fijo):
    axes[1].text(i-w/2, v-0.35 if v<0 else v+0.1, f"{v:.2f}", ha="center", fontsize=8)
for i,v in enumerate(mdep):
    axes[1].text(i+w/2, v-0.35 if v<0 else v+0.1, f"{v:.2f}", ha="center", fontsize=8)

plt.tight_layout()
plt.savefig("fig_kernel_validacion.png", dpi=150)
print("ok")
