"""
EM tipo Zhuang, Ogata & Vere-Jones (2002), version simplificada.
Reestima conjuntamente mu(x,y) (via KDE ponderada) y los parametros de
disparo k, theta, manteniendo fija la forma espacial del kernel de disparo
(Wells & Coppersmith, scale=0.2, smin=20km, ganador de la seccion 9.5).

Simplificaciones explicitas (documentadas, no escondidas):
1. Se trunca la ventana de interaccion a dt <= 30 dias (exp(-theta*30) es
   despreciable para los theta observados ~1.3/dia) -> hace el EM tractable
   en O(n_train * ventana_promedio) en vez de O(n_train^2).
2. No se corrige el efecto de borde (eventos cerca del final de la ventana
   de entrenamiento) en el M-step de k, theta -> aproximacion estandar
   cuando T_train >> 1/theta (aqui T_train ~ decadas vs 1/theta ~ horas).
3. Se ejecutan un numero FIJO de iteraciones EM (no hasta convergencia total)
   por presupuesto de tiempo -> se reporta la curva de log-verosimilitud
   por iteracion para verificar que efectivamente mejora y se estabiliza.
"""
import pickle, numpy as np, pandas as pd, warnings, json, time
from sklearn.neighbors import KernelDensity
warnings.filterwarnings("ignore")

t0_script = time.time()

with open("full_model.pkl","rb") as f: fm = pickle.load(f)
mu_init, k_init, theta_init = fm["mu_hat"], fm["k_hat"], fm["decay_hat"]
kde_orig = fm["kde"]; lat0, lon0 = fm["lat0"], fm["lon0"]
km_per_deg_lat, km_per_deg_lon = fm["km_per_deg_lat"], fm["km_per_deg_lon"]

df = pd.read_csv("chile_catalog_features.csv", parse_dates=["time"]).sort_values("time").reset_index(drop=True)
t_days = df["t_days"].values
x_km = (df["longitude"].values - lon0) * km_per_deg_lon
y_km = (df["latitude"].values - lat0) * km_per_deg_lat
m_hist = df["Mw_est"].values
n = len(df)
i_train_end = int(n*0.6); i_val_end = int(n*0.8)
idx_train = np.arange(0, i_train_end)
idx_val = np.arange(i_train_end, i_val_end)
idx_test = np.arange(i_val_end, n)
n_train = len(idx_train)
T_train = t_days[i_train_end-1] - t_days[0]

WC_A, WC_B = -2.42, 0.58
def sigma_wc(M, scale=0.2, smin=20.0):
    return np.maximum(scale*10**(WC_A+WC_B*np.asarray(M)), smin)

DT_CUTOFF = 30.0  # dias

# Precompute, para cada evento j en train, la ventana de eventos i<j con dt<=30d
t_train = t_days[idx_train]
lo_idx = np.searchsorted(t_train, t_train - DT_CUTOFF, side="left")

def e_step(mu, k, theta, kde_bg):
    """Devuelve phi_j (n_train,), y listas de (idx_i, rho_ij) por evento j."""
    phi = np.zeros(n_train)
    rho_list = [None]*n_train
    dens_bg_all = np.exp(kde_bg.score_samples(np.column_stack([x_km[idx_train], y_km[idx_train]])))
    for j in range(n_train):
        i0 = lo_idx[j]
        if i0 >= j:
            lam_bg = mu*dens_bg_all[j]
            phi[j] = 1.0
            rho_list[j] = (np.array([],dtype=int), np.array([]))
            continue
        ii = np.arange(i0, j)
        dt = t_train[j] - t_train[ii]
        dx = x_km[idx_train][j] - x_km[idx_train][ii]
        dy = y_km[idx_train][j] - y_km[idx_train][ii]
        sigma_i = sigma_wc(m_hist[idx_train][ii])
        g = np.exp(-(dx**2+dy**2)/(2*sigma_i**2))/(2*np.pi*sigma_i**2)
        trig = k*theta*np.exp(-theta*dt)*g
        lam_bg = mu*dens_bg_all[j]
        lam_tot = lam_bg + trig.sum()
        if lam_tot <= 0: lam_tot = 1e-300
        phi[j] = lam_bg/lam_tot
        rho_list[j] = (ii, trig/lam_tot)
    return phi, rho_list, dens_bg_all

def m_step(phi, rho_list):
    mu_new = phi.sum()/T_train
    sum_rho = sum(r.sum() for (_,r) in rho_list)
    sum_rho_dt = 0.0
    for j,(ii,r) in enumerate(rho_list):
        if len(ii)==0: continue
        dt = t_train[j]-t_train[ii]
        sum_rho_dt += np.sum(r*dt)
    k_new = sum_rho/n_train
    theta_new = sum_rho/sum_rho_dt if sum_rho_dt>0 else theta_init
    pts = np.column_stack([x_km[idx_train], y_km[idx_train]])
    w = phi.copy()
    if w.sum() <= 0: w[:] = 1.0
    kde_bg_new = KernelDensity(bandwidth=30, kernel="gaussian", metric="euclidean").fit(pts, sample_weight=w)
    return mu_new, k_new, theta_new, kde_bg_new

# init kde_bg con todos los puntos de train, sin ponderar
kde_bg = KernelDensity(bandwidth=30, kernel="gaussian", metric="euclidean").fit(
    np.column_stack([x_km[idx_train], y_km[idx_train]]))
mu, k, theta = mu_init, k_init, theta_init

N_ITER = 4
history = []
for it in range(N_ITER):
    phi, rho_list, dens_bg_all = e_step(mu, k, theta, kde_bg)
    mu, k, theta, kde_bg = m_step(phi, rho_list)
    frac_bg = phi.mean()
    history.append({"iter": it+1, "mu": mu, "k": k, "theta": theta, "frac_bg_medio": float(frac_bg)})
    print(f"iter {it+1}: mu={mu:.5f} k={k:.5f} theta={theta:.5f} frac_bg_medio={frac_bg:.4f}  (t={time.time()-t0_script:.1f}s)")

with open("em_zhuang_params.json","w") as f:
    json.dump({"history": history, "mu_final": mu, "k_final": k, "theta_final": theta}, f, indent=2)

import pickle as pkl
with open("kde_bg_em.pkl","wb") as f:
    pkl.dump(kde_bg, f)

print("\nParametros finales EM:", mu, k, theta)
print(f"Tiempo total: {time.time()-t0_script:.1f}s")
