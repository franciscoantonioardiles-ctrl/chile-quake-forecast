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
def sigma_wc(M,scale,smin): return np.maximum(scale*10**(WC_A+WC_B*np.asarray(M)), smin)
def sigma_st(M,scale,smin): return np.maximum(scale*np.sqrt(10**(ST_A+ST_B*np.asarray(M))), smin)
def lambda_fixed(i):
    te,xe,ye=t_days[i],x_km[i],y_km[i]
    dt=te-t_days[:i]
    lam_t = mu_hat + k_hat*decay_hat*np.sum(np.exp(-decay_hat*dt))
    dens = np.exp(kde.score_samples(np.array([[xe,ye]])))[0]
    return lam_t*dens
def lambda_v2(i, sigma_fn, scale, smin):
    te,xe,ye = t_days[i], x_km[i], y_km[i]
    dt = te - t_days[:i]; dx = xe-x_km[:i]; dy = ye-y_km[:i]
    sigma_i = sigma_fn(m_hist[:i], scale, smin)
    g = np.exp(-(dx**2+dy**2)/(2*sigma_i**2))/(2*np.pi*sigma_i**2)
    lam_disparo = k_hat*decay_hat*np.sum(np.exp(-decay_hat*dt)*g)
    dens_fondo = np.exp(kde.score_samples(np.array([[xe,ye]])))[0]
    return mu_hat*dens_fondo + lam_disparo

i_val_end = int(n*0.8)
idx_test = np.arange(i_val_end, n)

ll_fixed = np.array([np.log(max(lambda_fixed(i),1e-300)) for i in idx_test])
ll_wc    = np.array([np.log(max(lambda_v2(i,sigma_wc,0.2,20),1e-300)) for i in idx_test])
ll_st    = np.array([np.log(max(lambda_v2(i,sigma_st,0.25,20),1e-300)) for i in idx_test])

print("=== TEST FINAL (n=%d, sin tocar antes) ===" % len(idx_test))
print("Fijo (KDE 30km):              %.4f" % ll_fixed.mean())
print("W&C  scale=0.2 smin=20km:     %.4f  (delta=%.4f)" % (ll_wc.mean(), ll_wc.mean()-ll_fixed.mean()))
print("Strasser scale=0.25 smin=20km:%.4f  (delta=%.4f)" % (ll_st.mean(), ll_st.mean()-ll_fixed.mean()))

# --- declustering simple: marcar evento de test como "replica" si hay un evento previo
# de mayor magnitud (Mw_est) dentro de 50km y 30 dias ---
is_aftershock = np.zeros(len(idx_test), dtype=bool)
for j,i in enumerate(idx_test):
    dt = t_days[i] - t_days[:i]
    mask = (dt>0)&(dt<=30)
    if not mask.any(): continue
    dx = x_km[i]-x_km[:i][mask]; dy = y_km[i]-y_km[:i][mask]
    dist = np.sqrt(dx**2+dy**2)
    near = dist<=50
    if near.any() and (m_hist[:i][mask][near].max() >= m_hist[i]-0.5):
        is_aftershock[j]=True

n_after = is_aftershock.sum()
print("\nEventos tipo 'replica' (ventana 50km/30dias, M_disparador>=M-0.5): %d de %d (%.1f%%)" % (n_after, len(idx_test), 100*n_after/len(idx_test)))
for name, ll in [("Fijo",ll_fixed), ("W&C",ll_wc), ("Strasser",ll_st)]:
    print("  %-10s replicas: %.4f   mainshocks/independientes: %.4f" % (name, ll[is_aftershock].mean(), ll[~is_aftershock].mean()))

json.dump({
  "n_test": int(len(idx_test)),
  "ll_fixed_mean": float(ll_fixed.mean()),
  "ll_wc_mean": float(ll_wc.mean()),
  "ll_st_mean": float(ll_st.mean()),
  "n_aftershock": int(n_after),
  "ll_fixed_after": float(ll_fixed[is_aftershock].mean()), "ll_fixed_main": float(ll_fixed[~is_aftershock].mean()),
  "ll_wc_after": float(ll_wc[is_aftershock].mean()), "ll_wc_main": float(ll_wc[~is_aftershock].mean()),
  "ll_st_after": float(ll_st[is_aftershock].mean()), "ll_st_main": float(ll_st[~is_aftershock].mean()),
}, open("final_test_results.json","w"), indent=2)
