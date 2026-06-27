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

# --- relaciones de escalamiento ---
WC_A, WC_B = -2.42, 0.58      # Wells & Coppersmith 1994, reverse, log10(RLD)=a+b*M
ST_A, ST_B = -3.476, 0.952    # Strasser, Arango & Bommer 2010, interface, log10(Area_km2)=a+b*M

def sigma_wc(M, scale, sigma_min):
    L = 10**(WC_A + WC_B*np.asarray(M))
    return np.maximum(scale*L, sigma_min)

def sigma_st(M, scale, sigma_min):
    A = 10**(ST_A + ST_B*np.asarray(M))
    Lchar = np.sqrt(A)   # dimension característica ~ sqrt(area)
    return np.maximum(scale*Lchar, sigma_min)

def lambda_fixed(i):
    te, xe, ye = t_days[i], x_km[i], y_km[i]
    dt = te - t_days[:i]
    lam_t = mu_hat + k_hat*decay_hat*np.sum(np.exp(-decay_hat*dt))
    dens = np.exp(kde.score_samples(np.array([[xe,ye]])))[0]
    return lam_t*dens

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

# --- split cronologico 60/20/20, sin fuga ---
i_train_end = int(n*0.6)
i_val_end   = int(n*0.8)
idx_val  = np.arange(i_train_end, i_val_end)
idx_test = np.arange(i_val_end, n)
print("train:", i_train_end, " val:", len(idx_val), " test:", len(idx_test))

def mean_loglik(idx, fn):
    ll = np.empty(len(idx))
    for j,i in enumerate(idx):
        ll[j] = np.log(max(fn(i), 1e-300))
    return ll.mean()

t0=time.time()
ll_fixed_val = mean_loglik(idx_val, lambda_fixed)
print("baseline fijo (val): %.4f  (%.1fs)" % (ll_fixed_val, time.time()-t0))

grid_scale = [0.1,0.2,0.3]
grid_smin  = [5,10,15]

results = {"wc":[], "st":[]}
t0=time.time()
for scale in grid_scale:
    for smin in grid_smin:
        f = lambda i, s=scale, m=smin: lambda_v2(i, sigma_wc, s, m)
        ll = mean_loglik(idx_val, f)
        results["wc"].append((scale,smin,ll))
for scale in grid_scale:
    for smin in grid_smin:
        f = lambda i, s=scale, m=smin: lambda_v2(i, sigma_st, s, m)
        ll = mean_loglik(idx_val, f)
        results["st"].append((scale,smin,ll))
print("grid search val (%.1fs)" % (time.time()-t0))

best_wc = max(results["wc"], key=lambda r:r[2])
best_st = max(results["st"], key=lambda r:r[2])
print("Mejor W&C  en val: scale=%.1f sigma_min=%d -> %.4f (delta=%.4f)" % (best_wc[0],best_wc[1],best_wc[2], best_wc[2]-ll_fixed_val))
print("Mejor STR  en val: scale=%.1f sigma_min=%d -> %.4f (delta=%.4f)" % (best_st[0],best_st[1],best_st[2], best_st[2]-ll_fixed_val))

with open("grid_results.json","w") as f:
    json.dump({"wc":results["wc"],"st":results["st"],
               "best_wc":best_wc,"best_st":best_st,
               "ll_fixed_val":ll_fixed_val,
               "i_train_end":i_train_end,"i_val_end":i_val_end,"n":n}, f, indent=2)
