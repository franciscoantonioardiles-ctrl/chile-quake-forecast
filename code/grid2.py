import pickle, numpy as np, pandas as pd, warnings, time, json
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
ST_A, ST_B = -3.476, 0.952

def sigma_wc(M, scale, sigma_min):
    L = 10**(WC_A + WC_B*np.asarray(M))
    return np.maximum(scale*L, sigma_min)
def sigma_st(M, scale, sigma_min):
    A = 10**(ST_A + ST_B*np.asarray(M))
    return np.maximum(scale*np.sqrt(A), sigma_min)

def lambda_v2(i, sigma_fn, scale, sigma_min):
    te, xe, ye = t_days[i], x_km[i], y_km[i]
    dt = te - t_days[:i]
    dx = xe - x_km[:i]; dy = ye - y_km[:i]
    sigma_i = sigma_fn(m_hist[:i], scale, sigma_min)
    r2 = dx**2+dy**2
    g = np.exp(-r2/(2*sigma_i**2))/(2*np.pi*sigma_i**2)
    lam_disparo = k_hat*decay_hat*np.sum(np.exp(-decay_hat*dt)*g)
    dens_fondo = np.exp(kde.score_samples(np.array([[xe,ye]])))[0]
    return mu_hat*dens_fondo + lam_disparo

i_train_end = int(n*0.6); i_val_end = int(n*0.8)
idx_val = np.arange(i_train_end, i_val_end)

def mean_loglik(idx, fn):
    ll = np.empty(len(idx))
    for j,i in enumerate(idx):
        ll[j] = np.log(max(fn(i), 1e-300))
    return ll.mean()

grid_scale = [0.3, 0.5, 0.7, 1.0]
grid_smin  = [15, 25, 35, 50]
results = {"wc":[], "st":[]}
t0=time.time()
for scale in grid_scale:
    for smin in grid_smin:
        f = lambda i, s=scale, m=smin: lambda_v2(i, sigma_wc, s, m)
        results["wc"].append((scale,smin, mean_loglik(idx_val, f)))
for scale in grid_scale:
    for smin in grid_smin:
        f = lambda i, s=scale, m=smin: lambda_v2(i, sigma_st, s, m)
        results["st"].append((scale,smin, mean_loglik(idx_val, f)))
print("tiempo:", time.time()-t0)
best_wc = max(results["wc"], key=lambda r:r[2])
best_st = max(results["st"], key=lambda r:r[2])
print("Mejor W&C  ampliado: scale=%.1f sigma_min=%d -> %.4f" % best_wc)
print("Mejor STR  ampliado: scale=%.1f sigma_min=%d -> %.4f" % best_st)
for r in sorted(results["wc"], key=lambda r:-r[2])[:5]:
    print("wc top:", r)
for r in sorted(results["st"], key=lambda r:-r[2])[:5]:
    print("st top:", r)

json.dump({"wc":results["wc"],"st":results["st"],"best_wc":best_wc,"best_st":best_st},
          open("grid_results2.json","w"), indent=2)
