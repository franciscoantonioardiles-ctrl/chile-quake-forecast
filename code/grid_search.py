import pickle, numpy as np, pandas as pd, warnings, time
warnings.filterwarnings("ignore")

with open("full_model.pkl","rb") as f:
    fm = pickle.load(f)
mu_hat, k_hat, decay_hat = fm["mu_hat"], fm["k_hat"], fm["decay_hat"]
kde = fm["kde"]
lat0, lon0 = fm["lat0"], fm["lon0"]
km_per_deg_lat, km_per_deg_lon = fm["km_per_deg_lat"], fm["km_per_deg_lon"]

df = pd.read_csv("chile_catalog_features.csv", parse_dates=["time"])
df = df.sort_values("time").reset_index(drop=True)
t_days = df["t_days"].values
x_km = (df["longitude"].values - lon0) * km_per_deg_lon
y_km = (df["latitude"].values - lat0) * km_per_deg_lat
m_hist = df["Mw_est"].values
n = len(df)

WC_A, WC_B = -2.42, 0.58
def rupture_length_km(M):
    return 10 ** (WC_A + WC_B * np.asarray(M))

def lambda_fixed(i):
    te, xe, ye = t_days[i], x_km[i], y_km[i]
    dt = te - t_days[:i]
    lam_t = mu_hat + k_hat*decay_hat*np.sum(np.exp(-decay_hat*dt))
    dens = np.exp(kde.score_samples(np.array([[xe,ye]])))[0]
    return lam_t*dens

def lambda_v2(i, scale, sigma_min):
    te, xe, ye = t_days[i], x_km[i], y_km[i]
    dt = te - t_days[:i]
    dx = xe - x_km[:i]; dy = ye - y_km[:i]
    M_i = m_hist[:i]
    sigma_i = np.maximum(scale*rupture_length_km(M_i), sigma_min)
    r2 = dx**2+dy**2
    g = np.exp(-r2/(2*sigma_i**2))/(2*np.pi*sigma_i**2)
    lam_disparo = k_hat*decay_hat*np.sum(np.exp(-decay_hat*dt)*g)
    dens_fondo = np.exp(kde.score_samples(np.array([[xe,ye]])))[0]
    return mu_hat*dens_fondo + lam_disparo

split = int(n*0.8)
rng = np.random.default_rng(42)
idx = rng.choice(np.arange(split, n), size=300, replace=False)
idx.sort()

ll_fixed = np.array([np.log(max(lambda_fixed(i),1e-300)) for i in idx])
baseline = ll_fixed.mean()
print("Baseline (kernel fijo, 30km):  %.4f" % baseline)
print()
print(f"{'scale':>6}{'sigma_min(km)':>14}{'loglik_medio':>16}{'delta_vs_fijo':>16}")

results = []
for scale in [0.1,0.2,0.3,0.5,0.8,1.0]:
    for sigma_min in [0,2,5,10,15,20]:
        ll = np.array([np.log(max(lambda_v2(i,scale,sigma_min),1e-300)) for i in idx])
        m = ll.mean()
        results.append((scale,sigma_min,m,m-baseline))
        print(f"{scale:>6.1f}{sigma_min:>14d}{m:>16.4f}{m-baseline:>16.4f}")

best = max(results, key=lambda r: r[2])
print("\nMejor configuracion: scale=%.1f, sigma_min=%dkm -> loglik=%.4f (delta=%.4f vs fijo)" % best)
