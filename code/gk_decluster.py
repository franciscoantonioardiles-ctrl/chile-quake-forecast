import pickle, numpy as np, pandas as pd, warnings, json, time
warnings.filterwarnings("ignore")

with open("full_model.pkl","rb") as f: fm = pickle.load(f)
mu_hat0, k_hat, decay_hat = fm["mu_hat"], fm["k_hat"], fm["decay_hat"]
lat0, lon0 = fm["lat0"], fm["lon0"]
km_per_deg_lat, km_per_deg_lon = fm["km_per_deg_lat"], fm["km_per_deg_lon"]

df = pd.read_csv("chile_catalog_features.csv", parse_dates=["time"]).sort_values("time").reset_index(drop=True)
t_days = df["t_days"].values
x_km = (df["longitude"].values - lon0) * km_per_deg_lon
y_km = (df["latitude"].values - lat0) * km_per_deg_lat
m_hist = df["Mw_est"].values
n = len(df)

i_train_end = int(n*0.6)
idx_train = np.arange(0, i_train_end)

# --- tabla verificada Gardner & Knopoff (1974), Table 2, via van Stiphout et al. 2012 (CORSSA) ---
gk_M = np.array([2.5,3.0,3.5,4.0,4.5,5.0,5.5,6.0,6.5,7.0,7.5,8.0])
gk_L = np.array([19.5,22.5,26,30,35,40,47,54,61,70,81,94.0])
gk_T = np.array([6,11.5,22,42,83,155,290,510,790,915,960,985])

def gk_window(M):
    M = np.clip(M, gk_M[0], gk_M[-1])
    L = np.interp(M, gk_M, gk_L)
    T = np.interp(M, gk_M, gk_T)
    return L, T

t_tr = t_days[idx_train]; x_tr = x_km[idx_train]; y_tr = y_km[idx_train]; m_tr = m_hist[idx_train]
N = len(idx_train)
order = np.argsort(-m_tr)  # de mayor a menor magnitud
removed = np.zeros(N, dtype=bool)

t0=time.time()
for k in order:
    if removed[k]:
        continue
    Lw, Tw = gk_window(m_tr[k])
    dt = np.abs(t_tr - t_tr[k])
    dx = x_tr - x_tr[k]; dy = y_tr - y_tr[k]
    dist = np.sqrt(dx**2+dy**2)
    mask = (dt <= Tw) & (dist <= Lw)
    mask[k] = False
    removed[mask] = True
print("Declustering G&K terminado en %.1fs" % (time.time()-t0))

n_independientes = (~removed).sum()
n_dependientes = removed.sum()
print("Eventos independientes (background): %d (%.1f%%)" % (n_independientes, 100*n_independientes/N))
print("Eventos dependientes (replicas/foreshocks): %d (%.1f%%)" % (n_dependientes, 100*n_dependientes/N))

idx_bg_train = idx_train[~removed]
np.save("idx_bg_train.npy", idx_bg_train)
json.dump({"n_train": int(N), "n_independientes": int(n_independientes), "n_dependientes": int(n_dependientes)},
          open("gk_decluster_summary.json","w"), indent=2)
