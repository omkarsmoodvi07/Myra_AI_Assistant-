import matplotlib.pyplot as plt
import numpy as np
from mpl_toolkits.mplot3d import Axes3D

def render_3d_model(model_type="surface", title="Advanced 3D Projection", equation="np.sin(np.sqrt(X**2 + Y**2))", num_clusters="3", num_points="150"):
    """
    Generates a fully dynamic, interactive 3D data visualization window.
    Allows the user to rotate, zoom, and inspect data.
    """
    # Safely convert AI string inputs to integers
    try:
        n_clusters = int(num_clusters)
    except:
        n_clusters = 3
    try:
        n_points = int(num_points)
    except:
        n_points = 150

    fig = plt.figure(figsize=(10, 8))
    ax = fig.add_subplot(111, projection='3d')
    
    # Dark theme styling to match the Myra aesthetic
    fig.patch.set_facecolor('#0F0F1A')
    ax.set_facecolor('#0F0F1A')
    ax.xaxis.label.set_color('white')
    ax.yaxis.label.set_color('white')
    ax.zaxis.label.set_color('white')
    ax.tick_params(axis='x', colors='white')
    ax.tick_params(axis='y', colors='white')
    ax.tick_params(axis='z', colors='white')

    if model_type.lower() == "cluster":
        # Dynamic AI/ML 3D Data Clustering Simulation
        np.random.seed(np.random.randint(0, 1000))
        x = np.random.standard_normal(n_points)
        y = np.random.standard_normal(n_points)
        z = np.random.standard_normal(n_points)
        colors = np.random.randint(0, n_clusters, n_points)
        
        scatter = ax.scatter(x, y, z, c=colors, cmap='plasma', marker='o', s=50, alpha=0.8)
        ax.set_title(title, color='white', fontsize=14, pad=20)
        
    else:
        # Dynamic Mathematical Topological Surface
        X = np.arange(-5, 5, 0.25)
        Y = np.arange(-5, 5, 0.25)
        X, Y = np.meshgrid(X, Y)
        
        # Safely evaluate the dynamic mathematical equation provided by the AI
        try:
            safe_dict = {"np": np, "X": X, "Y": Y}
            Z = eval(equation, {"__builtins__": None}, safe_dict)
        except Exception as e:
            print(f"[3D Render Warning]: Equation parsing failed ({e}). Falling back to default topology.")
            R = np.sqrt(X**2 + Y**2)
            Z = np.sin(R)
        
        surf = ax.plot_surface(X, Y, Z, cmap='cool', linewidth=0.5, antialiased=True, edgecolors='k')
        ax.set_title(title, color='white', fontsize=14, pad=20)

    # Remove the ugly gray background panes
    ax.xaxis.set_pane_color((0.0, 0.0, 0.0, 0.0))
    ax.yaxis.set_pane_color((0.0, 0.0, 0.0, 0.0))
    ax.zaxis.set_pane_color((0.0, 0.0, 0.0, 0.0))

    # This opens the window and pauses Myra's background thread until you close the visualizer
    plt.show()
    
    return f"Successfully rendered the 3D {model_type} projection. The user has finished viewing it and closed the window."

if __name__ == "__main__":
    # Test the dynamic system directly
    render_3d_model("surface", "Dynamic Ripple Effect", "np.cos(X) * np.sin(Y)", 0, 0)