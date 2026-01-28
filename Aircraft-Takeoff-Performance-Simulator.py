 import numpy as np
import matplotlib.pyplot as plt
import ipywidgets as widgets
from IPython.display import display, clear_output

# -------------------------------
# CORE SIMULATION ENGINE
# -------------------------------
def get_takeoff_dist(empty_m, pilot_pax, fuel_gal, cargo, pwr, S, span, cl_max, cd0, k, alt, r_len):
    g, rho0 = 9.81, 1.225
    rho = rho0 * ((288.15 - 0.0065 * alt) / 288.15) ** 4.256
    total_m = empty_m + pilot_pax + (fuel_gal * 2.72) + cargo
    W = total_m * g
    v_to = 1.2 * np.sqrt((2 * W) / (rho * S * cl_max))
    
    t, x, v, dt = 0, 0, 0.1, 0.1
    while v < v_to and x < 5000:
        phi = ((16 * 1.5 / span)**2) / (1 + (16 * 1.5 / span)**2)
        eta = max(0.25, 0.82 - 0.0001 * (v - 65)**2)
        Thrust = (pwr * 745.7 * eta) / max(v, 5)
        q = 0.5 * rho * v**2
        Drag = q * S * (cd0 + (k * phi) * (cl_max * 0.7)**2)
        Lift = q * S * (cl_max * 0.7)
        accel = (Thrust - Drag - 0.03 * max(0, W - Lift)) / total_m
        v += accel * dt
        x += v * dt
        if t > 60: break # Safety timeout
        t += dt
    return x

# -------------------------------
# MAIN GUI AND ANALYSIS
# -------------------------------
def run_pro_v4(empty_m, pilot_pax, fuel_gal, cargo, pwr, S, span, cl_max, cd0, k, alt, r_len):
    # Calculate baseline
    dist = get_takeoff_dist(empty_m, pilot_pax, fuel_gal, cargo, pwr, S, span, cl_max, cd0, k, alt, r_len)
    
    # Weight & Balance
    total_m = empty_m + pilot_pax + (fuel_gal * 2.72) + cargo
    cg = ((empty_m * 1.02) + (pilot_pax * 0.94) + (fuel_gal * 2.72 * 1.22) + (cargo * 2.41)) / total_m
    
    # Visualization
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 5))
    
    # Plot 1: CG Envelope
    ax1.plot([0.89, 0.89, 1.19, 1.19, 0.89], [600, 1157, 1157, 600, 600], 'b-', label='C172 Envelope')
    ax1.scatter([cg], [total_m], color='green' if (0.89 < cg < 1.19 and total_m < 1157) else 'red', s=100)
    ax1.set_title("Safety: Weight & Balance"); ax1.set_xlabel("CG (m)"); ax1.set_ylabel("Mass (kg)")
    
    # Plot 2: Runway
    ax2.barh(["Takeoff Distance", "Runway Available"], [dist, r_len], color=['orange', 'lightgray'])
    ax2.set_title("Runway Required vs Available")
    ax2.set_xlabel("Distance (m)")
    
    plt.tight_layout(); plt.show()
    print(f"Current Takeoff Distance: {dist:.1f} m")

# -------------------------------
# SENSITIVITY (TORNADO) ANALYSIS
# -------------------------------
def perform_sensitivity(b):
    with out_sens:
        clear_output(wait=True)
        print("Running Sensitivity Analysis (Trade Study)...")
        
        # Define baseline and parameters to test
        base_vals = {
            "Mass": w_e.value + w_p.value + (w_f.value * 2.72) + w_c.value,
            "Altitude": env_a.value,
            "Power": a_p.value,
            "CL_max": c_l.value,
            "CD0": c_d.value
        }
        
        results = {}
        for key in base_vals:
            # Shift each value by 10%
            orig = base_vals[key]
            # Create temporary variables for simulation
            test_vars = [w_e.value, w_p.value, w_f.value, w_c.value, a_p.value, a_s.value, a_b.value, c_l.value, c_d.value, c_k.value, env_a.value, env_r.value]
            
            # Map keys to index for testing
            idx_map = {"Mass": 1, "Power": 4, "CL_max": 7, "CD0": 8, "Altitude": 10}
            test_vars[idx_map[key]] *= 1.1 # 10% Increase
            
            new_dist = get_takeoff_dist(*test_vars)
            base_dist = get_takeoff_dist(w_e.value, w_p.value, w_f.value, w_c.value, a_p.value, a_s.value, a_b.value, c_l.value, c_d.value, c_k.value, env_a.value, env_r.value)
            
            results[key] = new_dist - base_dist

        # Plot Tornado Chart
        
        plt.figure(figsize=(8, 4))
        sorted_keys = sorted(results, key=lambda k: abs(results[k]))
        plt.barh(sorted_keys, [results[k] for k in sorted_keys], color='skyblue')
        plt.axvline(0, color='black', lw=1)
        plt.title("Impact on Takeoff Distance (per 10% increase in factor)")
        plt.xlabel("Change in Distance (m)")
        plt.show()
        
        best_factor = sorted_keys[-1]
        print(f"CONCLUSION: '{best_factor}' has the biggest impact on your performance.")

# -------------------------------
# GUI
# -------------------------------
s = {'description_width': '130px'}
w_e = widgets.IntSlider(value=750, min=500, max=1000, description="Empty Mass", style=s)
w_p = widgets.IntSlider(value=170, min=0, max=400, description="Pilot/Pax", style=s)
w_f = widgets.IntSlider(value=35, min=0, max=53, description="Fuel (Gal)", style=s)
w_c = widgets.IntSlider(value=20, min=0, max=100, description="Cargo", style=s)
a_p = widgets.IntSlider(value=180, min=100, max=300, description="Engine HP", style=s)
a_s = widgets.FloatSlider(value=16.2, min=10, max=25, description="Wing Area", style=s)
a_b = widgets.FloatSlider(value=11.0, min=8, max=15, description="Wingspan", style=s)
c_l = widgets.FloatSlider(value=1.5, min=1.0, max=2.5, description="CL_max", style=s)
c_d = widgets.FloatSlider(value=0.032, min=0.01, max=0.08, step=0.001, description="CD0", style=s)
c_k = widgets.FloatSlider(value=0.045, min=0.02, max=0.1, step=0.005, description="k", style=s)
env_a = widgets.IntSlider(value=0, min=0, max=4000, description="Altitude", style=s)
env_r = widgets.IntSlider(value=800, min=300, max=2000, description="Runway", style=s)

ui = widgets.HBox([widgets.VBox([w_e, w_p, w_f, w_c]), widgets.VBox([a_p, a_s, a_b, c_l]), widgets.VBox([c_d, c_k, env_a, env_r])])
btn = widgets.Button(description="Run Sensitivity Analysis", button_style='info')
btn.on_click(perform_sensitivity)

out = widgets.Output(); out_sens = widgets.Output()

def update(change):
    with out:
        clear_output(wait=True)
        run_pro_v4(w_e.value, w_p.value, w_f.value, w_c.value, a_p.value, a_s.value, a_b.value, c_l.value, c_d.value, c_k.value, env_a.value, env_r.value)

for w in [w_e, w_p, w_f, w_c, a_p, a_s, a_b, c_l, c_d, c_k, env_a, env_r]: w.observe(update, 'value')
display(ui, btn, out, out_sens); update(None)

