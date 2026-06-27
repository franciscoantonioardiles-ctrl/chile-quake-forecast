# ============================================================
# Kernel espacial dependiente de magnitud (Wells & Coppersmith, 1994)
# Pegar DESPUES de la celda "Paso 7 - KDE espacial" y reemplazar
# la funcion lambda_spatiotemporal existente por esta version.
# ============================================================
import numpy as np

# --- Wells & Coppersmith (1994), Tabla 2A, log(RLD) = a + b*M, reverse-slip ---
# RLD = longitud subsuperficial de ruptura (km). Dataset original excluye sismos
# de subduccion (es continental); se usa aqui como aproximacion estandar.
WC_A, WC_B = -2.42, 0.58

def rupture_length_km(M):
    """Longitud de ruptura (km) en funcion de Mw, Wells & Coppersmith 1994 (reverse)."""
    return 10 ** (WC_A + WC_B * np.asarray(M))

def kernel_sigma_km(M, scale=0.5):
    """Escala (sigma) del kernel espacial de disparo = scale * L(M)."""
    return scale * rupture_length_km(M)

def lambda_spatiotemporal_v2(t_eval, x_eval, y_eval, t_hist, x_hist, y_hist, m_hist):
    """
    Intensidad espacio-temporal ETAS completa:
      lambda(t,x,y) = mu * f_fondo(x,y)
                      + k*theta * sum_i [ exp(-theta*(t-t_i)) * g(x-x_i, y-y_i; M_i) ]
    donde g es un kernel gaussiano 2D normalizado cuyo sigma escala con la
    magnitud del evento disparador M_i via Wells & Coppersmith (rupture length).

    t_hist, x_hist, y_hist, m_hist: historial de eventos pasados (t_eval excluido).
    """
    mask = t_hist < t_eval
    dt = t_eval - t_hist[mask]
    dx = x_eval - x_hist[mask]
    dy = y_eval - y_hist[mask]
    M_i = m_hist[mask]

    sigma_i = kernel_sigma_km(M_i)                      # km, depende de M_i
    r2 = dx**2 + dy**2
    g_espacial = np.exp(-r2 / (2 * sigma_i**2)) / (2 * np.pi * sigma_i**2)

    lam_disparo = k_hat * decay_hat * np.sum(np.exp(-decay_hat * dt) * g_espacial)

    punto = np.array([[x_eval, y_eval]])
    dens_fondo = np.exp(kde.score_samples(punto))[0]
    lam_fondo = mu_hat * dens_fondo

    return lam_fondo + lam_disparo


# --- Comparacion: kernel fijo (bandwidth=30km, version anterior) vs M-dependiente ---
m_hist_arr = df_model["Mw_est"].values
t_ultimo = df_model["t_days"].max()

ejemplos = [
    ("Maule (~-35 lat)", -35.0, -72.0),
    ("Valparaiso (~-33 lat)", -33.0, -71.6),
    ("Coquimbo (~-30 lat)", -30.0, -71.3),
]

print("Comparacion lambda(t,x,y) en t=ultimo dia observado:\n")
print(f"{'Punto':<28}{'Kernel fijo (30km)':>20}{'Kernel M-dependiente':>24}")
for nombre, lat_p, lon_p in ejemplos:
    x_p = (lon_p - lon0) * km_per_deg_lon
    y_p = (lat_p - lat0) * km_per_deg_lat
    val_fijo = lambda_spatiotemporal(t_ultimo, x_p, y_p, t_days,
                                      df_model["x_km"].values, df_model["y_km"].values)
    val_mdep = lambda_spatiotemporal_v2(t_ultimo, x_p, y_p, t_days,
                                         df_model["x_km"].values, df_model["y_km"].values,
                                         m_hist_arr)
    print(f"{nombre:<28}{val_fijo:>20.6e}{val_mdep:>24.6e}")

# Ejemplo de referencia: longitud de ruptura y sigma para distintas magnitudes
print("\nLongitud de ruptura y sigma del kernel por magnitud (Wells & Coppersmith, reverse):")
for M in [5.0, 6.0, 7.0, 8.0, 8.8]:
    L = rupture_length_km(M)
    s = kernel_sigma_km(M)
    print(f"  M={M:.1f} -> L={L:7.1f} km, sigma={s:7.1f} km")
