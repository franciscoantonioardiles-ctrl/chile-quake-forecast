import pickle, numpy as np, pandas as pd, warnings, time, json
warnings.filterwarnings("ignore")
with open("full_model.pkl","rb") as f: fm = pickle.load(f)
mu_hat, k_hat, decay_hat = fm["mu_hat"], fm["k_hat"], fm["decay_hat"]
kde = fm["kde"]; lat0, lon0 = fm["lat0"], fm["lon0"]
km_per_deg_lat, km_per_deg_lon = fm["km_per_deg_lat"], fm["km_per_deg_lon"]
df = pd.read_csv("chile_catalog_features.csv", parse_dates=["time"]).sort_values("time").reset_index(drop=True)
t_days = df["t_days"].values
x_km = (df["longitude"].values - lon0) * km_per_deg_lon
y_km = (df["latitude"].values - lat0) * km_per_deg_lat
m_hist = df["Mw_est"].values
n = len(df)
WC_A, WC_B = -2.42, 0.58
ST_A, ST_B = -3.476, 0.952
def sigma_wc(M, scale, smin):
    return np.maximum(scale*10**(WC_A+WC_B*np.asarray(M)), smin)
def sigma_st(M, scale, smin):
    return np.maximum(scale*np.sqrt(10**(ST_A+ST_B*np.asarray(M))), smin)
def lambda_v2(i, sigma_fn, scale, smin):
    te,xe,ye = t_days[i], x_km[i], y_km[i]
    dt = te - t_days[:i]; dx = xe-x_km[:i]; dy = ye-y_km[:i]
    sigma_i = sigma_fn(m_hist[:i], scale, smin)
    g = np.exp(-(dx**2+dy**2)/(2*sigma_i**2))/(2*np.pi*sigma_i**2)
    lam_disparo = k_hat*decay_hat*np.sum(np.exp(-decay_hat*dt)*g)
    dens_fondo = np.exp(kde.score_samples(np.array([[xe,ye]])))[0]
    return mu_hat*dens_fondo + lam_disparo
i_train_end=int(n*0.6); i_val_end=int(n*0.8)
idx_val = np.arange(i_train_end, i_val_end)
def mean_loglik(idx, fn):
    return np.mean([np.log(max(fn(i),1e-300)) for i in idx])
grid_scale=[0.1,0.15,0.2,0.25]
grid_smin=[16,18,20,22]
res={"wc":[],"st":[]}
for scale in grid_scale:
    for smin in grid_smin:
        res["wc"].append((scale,smin, mean_loglik(idx_val, lambda i,s=scale,m=smin: lambda_v2(i,sigma_wc,s,m))))
        res["st"].append((scale,smin, mean_loglik(idx_val, lambda i,s=scale,m=smin: lambda_v2(i,sigma_st,s,m))))
best_wc=max(res["wc"],key=lambda r:r[2]); best_st=max(res["st"],key=lambda r:r[2])
print("Mejor WC:", best_wc); print("Mejor ST:", best_st)
json.dump({"wc":res["wc"],"st":res["st"],"best_wc":best_wc,"best_st":best_st}, open("grid_results3.json","w"), indent=2)
