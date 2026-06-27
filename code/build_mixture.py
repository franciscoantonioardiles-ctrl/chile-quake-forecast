import pickle, numpy as np, pandas as pd, warnings, json
from sklearn.neighbors import KernelDensity
warnings.filterwarnings("ignore")

with open("full_model.pkl","rb") as f: fm = pickle.load(f)
mu_hat_orig, k_hat, decay_hat = fm["mu_hat"], fm["k_hat"], fm["decay_hat"]
kde_orig = fm["kde"]
lat0, lon0 = fm["lat0"], fm["lon0"]
km_per_deg_lat, km_per_deg_lon = fm["km_per_deg_lat"], fm["km_per_deg_lon"]

df = pd.read_csv("chile_catalog_features.csv", parse_dates=["time"]).sort_values("time").reset_index(drop=True)
t_days = df["t_days"].values
x_km = (df["longitude"].values - lon0) * km_per_deg_lon
y_km = (df["latitude"].values - lat0) * km_per_deg_lat
m_hist = df["Mw_est"].values
n = len(df)

i_train_end = int(n*0.6)
idx_bg_train = np.load("idx_bg_train.npy")

# KDE de fondo re-ajustado SOLO con eventos independientes de entrenamiento (mismo bandwidth=30km que el original)
pts_bg = np.column_stack([x_km[idx_bg_train], y_km[idx_bg_train]])
kde_bg = KernelDensity(bandwidth=30, kernel="gaussian", metric="euclidean").fit(pts_bg)

T_train_days = t_days[i_train_end-1] - t_days[0]
mu_bg = len(idx_bg_train) / T_train_days
print("mu_hat original (todo el catalogo, con clustering inflado): %.6f /dia" % mu_hat_orig)
print("mu_bg recalibrado (solo independientes G&K, train):          %.6f /dia" % mu_bg)
print("n_independientes_train=%d, T_train=%.1f dias" % (len(idx_bg_train), T_train_days))

WC_A, WC_B = -2.42, 0.58
def sigma_wc(M, scale=0.2, smin=20.0):
    return np.maximum(scale*10**(WC_A+WC_B*np.asarray(M)), smin)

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

def lambda_mix(i):
    te,xe,ye = t_days[i], x_km[i], y_km[i]
    dt = te - t_days[:i]; dx=xe-x_km[:i]; dy=ye-y_km[:i]
    sigma_i = sigma_wc(m_hist[:i])
    g = np.exp(-(dx**2+dy**2)/(2*sigma_i**2))/(2*np.pi*sigma_i**2)
    lam_disparo = k_hat*decay_hat*np.sum(np.exp(-decay_hat*dt)*g)
    dens_fondo_bg = np.exp(kde_bg.score_samples(np.array([[xe,ye]])))[0]
    return mu_bg*dens_fondo_bg + lam_disparo

i_val_end = int(n*0.8)
idx_test = np.arange(i_val_end, n)

ll_fixed = np.array([np.log(max(lambda_fixed(i),1e-300)) for i in idx_test])
ll_mdep  = np.array([np.log(max(lambda_mdep(i),1e-300)) for i in idx_test])
ll_mix   = np.array([np.log(max(lambda_mix(i),1e-300)) for i in idx_test])

print("\n=== TEST FINAL (n=%d) ===" % len(idx_test))
print("Fijo (KDE 30km, todo el catalogo):         %.4f" % ll_fixed.mean())
print("M-dependiente (KDE 30km, todo el catalogo):%.4f  (delta=%.4f)" % (ll_mdep.mean(), ll_mdep.mean()-ll_fixed.mean()))
print("Mezcla (KDE fondo=solo independientes G&K):%.4f  (delta=%.4f)" % (ll_mix.mean(), ll_mix.mean()-ll_fixed.mean()))

json.dump({
  "mu_hat_orig": mu_hat_orig, "mu_bg": mu_bg,
  "n_independientes_train": int(len(idx_bg_train)), "T_train_days": float(T_train_days),
  "ll_fixed_test": float(ll_fixed.mean()), "ll_mdep_test": float(ll_mdep.mean()), "ll_mix_test": float(ll_mix.mean()),
}, open("mixture_results.json","w"), indent=2)
