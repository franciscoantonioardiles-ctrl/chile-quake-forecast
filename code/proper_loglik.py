import pickle, numpy as np, pandas as pd, warnings, json
from sklearn.neighbors import KernelDensity
warnings.filterwarnings("ignore")

with open("full_model.pkl","rb") as f: fm = pickle.load(f)
mu_hat_orig, k_hat, decay_hat = fm["mu_hat"], fm["k_hat"], fm["decay_hat"]
kde_orig = fm["kde"]; lat0, lon0 = fm["lat0"], fm["lon0"]
km_per_deg_lat, km_per_deg_lon = fm["km_per_deg_lat"], fm["km_per_deg_lon"]
df = pd.read_csv("chile_catalog_features.csv", parse_dates=["time"]).sort_values("time").reset_index(drop=True)
t_days = df["t_days"].values
x_km = (df["longitude"].values - lon0) * km_per_deg_lon
y_km = (df["latitude"].values - lat0) * km_per_deg_lat
m_hist = df["Mw_est"].values
n = len(df)
i_train_end=int(n*0.6); i_val_end=int(n*0.8)
idx_val = np.arange(i_train_end, i_val_end)
idx_test = np.arange(i_val_end, n)
idx_bg_train = np.load("idx_bg_train.npy")
pts_bg = np.column_stack([x_km[idx_bg_train], y_km[idx_bg_train]])
kde_bg = KernelDensity(bandwidth=30, kernel="gaussian", metric="euclidean").fit(pts_bg)

WC_A, WC_B = -2.42, 0.58
def sigma_wc(M, scale=0.2, smin=20.0):
    return np.maximum(scale*10**(WC_A+WC_B*np.asarray(M)), smin)

def compensador(mu_bg, T0, T1):
    """ Lambda([T0,T1]) = integral espacio-temporal de la intensidad.
        Como toda densidad espacial (KDE o gaussiana) esta normalizada a 1,
        la integral espacial se cancela y solo queda la parte temporal. """
    mask = t_days < T1
    ti = t_days[mask]
    a = np.where(ti < T0, T0 - ti, 0.0)
    contrib = np.exp(-decay_hat*a) - np.exp(-decay_hat*(T1-ti))
    return mu_bg*(T1-T0) + k_hat*np.sum(contrib)

def sum_loglik(idx, lambda_fn):
    return np.array([np.log(max(lambda_fn(i),1e-300)) for i in idx])

def lambda_fixed(i):
    te,xe,ye = t_days[i], x_km[i], y_km[i]
    dt = te - t_days[:i]
    lam_t = mu_hat_orig + k_hat*decay_hat*np.sum(np.exp(-decay_hat*dt))
    dens = np.exp(kde_orig.score_samples(np.array([[xe,ye]])))[0]
    return lam_t*dens

def lambda_mdep(i):
    te,xe,ye = t_days[i], x_km[i], y_km[i]
    dt = te - t_days[:i]; dx=xe-x_km[:i]; dy=ye-y_km[:i]
    sigma_i = sigma_wc(m_hist[:i])
    g = np.exp(-(dx**2+dy**2)/(2*sigma_i**2))/(2*np.pi*sigma_i**2)
    lam_disparo = k_hat*decay_hat*np.sum(np.exp(-decay_hat*dt)*g)
    dens_fondo = np.exp(kde_orig.score_samples(np.array([[xe,ye]])))[0]
    return mu_hat_orig*dens_fondo + lam_disparo

def lambda_mix(i, mu_bg):
    te,xe,ye = t_days[i], x_km[i], y_km[i]
    dt = te - t_days[:i]; dx=xe-x_km[:i]; dy=ye-y_km[:i]
    sigma_i = sigma_wc(m_hist[:i])
    g = np.exp(-(dx**2+dy**2)/(2*sigma_i**2))/(2*np.pi*sigma_i**2)
    lam_disparo = k_hat*decay_hat*np.sum(np.exp(-decay_hat*dt)*g)
    dens_fondo_bg = np.exp(kde_bg.score_samples(np.array([[xe,ye]])))[0]
    return mu_bg*dens_fondo_bg + lam_disparo

for split_name, idx, T0, T1 in [
    ("VALIDACION", idx_val, t_days[i_train_end], t_days[i_val_end-1]),
    ("TEST",       idx_test, t_days[i_val_end],   t_days[n-1]),
]:
    print(f"\n=== {split_name} (n={len(idx)}, T0={T0:.0f}, T1={T1:.0f}, dur={T1-T0:.0f} dias) ===")
    ll_fixed = sum_loglik(idx, lambda_fixed).sum()
    ll_mdep  = sum_loglik(idx, lambda_mdep).sum()

    Lam_fixed = compensador(mu_hat_orig, T0, T1)
    Lam_mdep  = compensador(mu_hat_orig, T0, T1)  # mismo mu, solo cambia forma espacial (se cancela en la integral)

    full_fixed = ll_fixed - Lam_fixed
    full_mdep  = ll_mdep  - Lam_mdep
    print(f"Fijo:          sum_loglik={ll_fixed:.2f}  Lambda={Lam_fixed:.2f}  LL_completa={full_fixed:.2f}  (por evento: {full_fixed/len(idx):.4f})")
    print(f"M-dependiente: sum_loglik={ll_mdep:.2f}  Lambda={Lam_mdep:.2f}  LL_completa={full_mdep:.2f}  (por evento: {full_mdep/len(idx):.4f})")

    for mu_bg in [0.169215, mu_hat_orig]:
        ll_mix = sum_loglik(idx, lambda x=mu_bg: None, ) if False else np.array([np.log(max(lambda_mix(i, mu_bg),1e-300)) for i in idx]).sum()
        Lam_mix = compensador(mu_bg, T0, T1)
        full_mix = ll_mix - Lam_mix
        print(f"Mezcla (mu_bg={mu_bg:.4f}): sum_loglik={ll_mix:.2f}  Lambda={Lam_mix:.2f}  LL_completa={full_mix:.2f}  (por evento: {full_mix/len(idx):.4f})")
