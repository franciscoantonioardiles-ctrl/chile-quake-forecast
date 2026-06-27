import pickle, numpy as np, pandas as pd, warnings, json
from sklearn.neighbors import KernelDensity
warnings.filterwarnings("ignore")

with open("full_model.pkl","rb") as f: fm = pickle.load(f)
mu_hat_orig, k_hat, decay_hat = fm["mu_hat"], fm["k_hat"], fm["decay_hat"]
kde_orig = fm["kde"]; lat0, lon0 = fm["lat0"], fm["lon0"]
km_per_deg_lat, km_per_deg_lon = fm["km_per_deg_lat"], fm["km_per_deg_lon"]

with open("em_zhuang_params.json") as f: emp = json.load(f)
mu_em, k_em, theta_em = emp["mu_final"], emp["k_final"], emp["theta_final"]
with open("kde_bg_em.pkl","rb") as f: kde_bg_em = pickle.load(f)

df = pd.read_csv("chile_catalog_features.csv", parse_dates=["time"]).sort_values("time").reset_index(drop=True)
t_days = df["t_days"].values
x_km = (df["longitude"].values - lon0) * km_per_deg_lon
y_km = (df["latitude"].values - lat0) * km_per_deg_lat
m_hist = df["Mw_est"].values
n = len(df)
i_train_end=int(n*0.6); i_val_end=int(n*0.8)
idx_val = np.arange(i_train_end, i_val_end)
idx_test = np.arange(i_val_end, n)

WC_A, WC_B = -2.42, 0.58
def sigma_wc(M, scale=0.2, smin=20.0):
    return np.maximum(scale*10**(WC_A+WC_B*np.asarray(M)), smin)

def compensador(mu_bg, k, theta, T0, T1):
    mask = t_days < T1
    ti = t_days[mask]
    a = np.where(ti < T0, T0 - ti, 0.0)
    contrib = np.exp(-theta*a) - np.exp(-theta*(T1-ti))
    return mu_bg*(T1-T0) + k*np.sum(contrib)

def lambda_mdep(i):
    te,xe,ye = t_days[i], x_km[i], y_km[i]
    dt = te - t_days[:i]; dx=xe-x_km[:i]; dy=ye-y_km[:i]
    sigma_i = sigma_wc(m_hist[:i])
    g = np.exp(-(dx**2+dy**2)/(2*sigma_i**2))/(2*np.pi*sigma_i**2)
    lam_disparo = k_hat*decay_hat*np.sum(np.exp(-decay_hat*dt)*g)
    dens_fondo = np.exp(kde_orig.score_samples(np.array([[xe,ye]])))[0]
    return mu_hat_orig*dens_fondo + lam_disparo

def lambda_em(i):
    te,xe,ye = t_days[i], x_km[i], y_km[i]
    dt = te - t_days[:i]; dx=xe-x_km[:i]; dy=ye-y_km[:i]
    sigma_i = sigma_wc(m_hist[:i])
    g = np.exp(-(dx**2+dy**2)/(2*sigma_i**2))/(2*np.pi*sigma_i**2)
    lam_disparo = k_em*theta_em*np.sum(np.exp(-theta_em*dt)*g)
    dens_fondo = np.exp(kde_bg_em.score_samples(np.array([[xe,ye]])))[0]
    return mu_em*dens_fondo + lam_disparo

k_em_, theta_em_ = k_em, theta_em
globals()['k_em']=k_em; globals()['theta_em']=theta_em

results = {}
for split_name, idx, T0, T1 in [
    ("VALIDACION", idx_val, t_days[i_train_end], t_days[i_val_end-1]),
    ("TEST",       idx_test, t_days[i_val_end],   t_days[n-1]),
]:
    ll_mdep_arr = np.array([np.log(max(lambda_mdep(i),1e-300)) for i in idx])
    ll_em_arr   = np.array([np.log(max(lambda_em(i),1e-300)) for i in idx])

    Lam_mdep = compensador(mu_hat_orig, k_hat, decay_hat, T0, T1)
    Lam_em   = compensador(mu_em, k_em, theta_em, T0, T1)

    full_mdep_arr = ll_mdep_arr - Lam_mdep/len(idx)
    full_em_arr   = ll_em_arr   - Lam_em/len(idx)

    full_mdep = ll_mdep_arr.sum() - Lam_mdep
    full_em   = ll_em_arr.sum()   - Lam_em

    print(f"\n=== {split_name} (n={len(idx)}) ===")
    print(f"M-dependiente (9.5): LL_completa={full_mdep:.2f}  por evento={full_mdep/len(idx):.4f}")
    print(f"EM Zhuang (9.7):     LL_completa={full_em:.2f}  por evento={full_em/len(idx):.4f}")
    print(f"Delta (EM - 9.5) por evento: {(full_em-full_mdep)/len(idx):.4f}")

    diff = full_em_arr - full_mdep_arr
    rng = np.random.default_rng(42)
    B = 1000
    boot_means = np.array([rng.choice(diff, size=len(diff), replace=True).mean() for _ in range(B)])
    ci_lo, ci_hi = np.percentile(boot_means, [2.5, 97.5])
    print(f"Bootstrap 95% CI de la diferencia por evento (B=1000): [{ci_lo:.4f}, {ci_hi:.4f}]")

    results[split_name] = {
        "ll_mdep_per_event": float(full_mdep/len(idx)),
        "ll_em_per_event": float(full_em/len(idx)),
        "delta_per_event": float((full_em-full_mdep)/len(idx)),
        "boot_ci_lo": float(ci_lo), "boot_ci_hi": float(ci_hi)
    }

with open("em_evaluate_results.json","w") as f:
    json.dump(results, f, indent=2)
