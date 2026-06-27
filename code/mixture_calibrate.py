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
i_train_end=int(n*0.6); i_val_end=int(n*0.8)
idx_val = np.arange(i_train_end, i_val_end)
idx_test = np.arange(i_val_end, n)

idx_bg_train = np.load("idx_bg_train.npy")
pts_bg = np.column_stack([x_km[idx_bg_train], y_km[idx_bg_train]])
kde_bg = KernelDensity(bandwidth=30, kernel="gaussian", metric="euclidean").fit(pts_bg)

WC_A, WC_B = -2.42, 0.58
def sigma_wc(M, scale=0.2, smin=20.0):
    return np.maximum(scale*10**(WC_A+WC_B*np.asarray(M)), smin)

# precomputar termino de disparo y densidad de fondo por separado para variar mu_bg rapido
def precomp(idx):
    lam_disparo = np.empty(len(idx)); dens_bg = np.empty(len(idx))
    for j,i in enumerate(idx):
        te,xe,ye = t_days[i], x_km[i], y_km[i]
        dt = te - t_days[:i]; dx=xe-x_km[:i]; dy=ye-y_km[:i]
        sigma_i = sigma_wc(m_hist[:i])
        g = np.exp(-(dx**2+dy**2)/(2*sigma_i**2))/(2*np.pi*sigma_i**2)
        lam_disparo[j] = k_hat*decay_hat*np.sum(np.exp(-decay_hat*dt)*g)
        dens_bg[j] = np.exp(kde_bg.score_samples(np.array([[xe,ye]])))[0]
    return lam_disparo, dens_bg

ld_val, db_val = precomp(idx_val)

grid_mu = [0.10,0.169,0.2,0.25,0.3,0.314647,0.35,0.4,0.5,0.6,0.8,1.0,1.5,2.0]
results=[]
for mu_bg in grid_mu:
    lam = mu_bg*db_val + ld_val
    ll = np.log(np.maximum(lam,1e-300)).mean()
    results.append((mu_bg, ll))
    print("mu_bg=%.4f -> loglik_val=%.4f" % (mu_bg, ll))

best_mu = max(results, key=lambda r:r[1])
print("\nMejor mu_bg en validacion: %.4f -> %.4f" % best_mu)

ld_test, db_test = precomp(idx_test)
lam_test = best_mu[0]*db_test + ld_test
ll_test_mix_calibrado = np.log(np.maximum(lam_test,1e-300)).mean()
print("Mezcla con mu_bg calibrado, en TEST: %.4f" % ll_test_mix_calibrado)

json.dump({"grid": results, "best_mu_bg": best_mu[0], "ll_val_best": best_mu[1],
           "ll_test_mix_calibrado": ll_test_mix_calibrado}, open("mixture_calibrate_results.json","w"), indent=2)
