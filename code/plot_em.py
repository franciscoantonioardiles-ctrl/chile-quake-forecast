import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np, json

with open("em_zhuang_params.json") as f: emp = json.load(f)
with open("em_evaluate_results.json") as f: res = json.load(f)

fig, axes = plt.subplots(1, 2, figsize=(11,4.5))

# Panel 1: convergencia de parametros EM
iters = [h["iter"] for h in emp["history"]]
mus = [h["mu"] for h in emp["history"]]
ks = [h["k"] for h in emp["history"]]
thetas = [h["theta"] for h in emp["history"]]
ax = axes[0]
ax.plot(iters, mus, "o-", label="mu (fondo)", color="#2b6cb0")
ax.plot(iters, ks, "s-", label="k (productividad)", color="#c0392b")
ax.plot(iters, thetas, "^-", label="theta (decaimiento)", color="#27ae60")
ax.set_xlabel("Iteración EM")
ax.set_ylabel("Valor del parámetro")
ax.set_title("Convergencia EM tipo Zhuang et al. (2002)")
ax.legend(fontsize=8)
ax.set_xticks(iters)

# Panel 2: comparacion val/test con IC bootstrap
ax2 = axes[1]
labels = ["Validación", "Test"]
deltas = [res["VALIDACION"]["delta_per_event"], res["TEST"]["delta_per_event"]]
ci_lo = [res["VALIDACION"]["boot_ci_lo"], res["TEST"]["boot_ci_lo"]]
ci_hi = [res["VALIDACION"]["boot_ci_hi"], res["TEST"]["boot_ci_hi"]]
x = np.arange(2)
err_low = [deltas[i]-ci_lo[i] for i in range(2)]
err_high = [ci_hi[i]-deltas[i] for i in range(2)]
colors = ["#c0392b" if d<0 else "#27ae60" for d in deltas]
ax2.bar(x, deltas, yerr=[err_low, err_high], capsize=6, color=colors, alpha=0.85)
ax2.axhline(0, color="black", linewidth=0.8)
ax2.set_xticks(x); ax2.set_xticklabels(labels)
ax2.set_ylabel("Δ log-verosimilitud/evento\n(EM Zhuang − M-dependiente 9.5)")
ax2.set_title("Resultado vs. criterio de parada\n(IC bootstrap 95%, B=1000)")
for i,d in enumerate(deltas):
    ax2.text(i, d + (0.02 if d>=0 else -0.04), f"{d:+.3f}", ha="center", fontsize=9)

plt.tight_layout()
plt.savefig("fig_em_zhuang.png", dpi=150)
print("ok")
