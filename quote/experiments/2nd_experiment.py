import trimesh
import numpy as np
from pathlib import Path
from typing import Dict, Tuple

def analyze_mesh(file_path: Path) -> Tuple[Dict[str, float], float]:
    """
    Analiza un archivo 3D y calcula volúmenes por material.
    
    Args:
        file_path: Ruta al archivo
        
    Returns:
        Tuple con diccionario de volúmenes por material y volumen total
    """
    mesh = trimesh.load(file_path)
    volumes_by_material = {}
    total_volume = 0.0

    if isinstance(mesh, trimesh.Scene):
        for name, geometry in mesh.geometry.items():
            if hasattr(geometry, 'volume'):
                material = getattr(geometry, 'material', 'unknown')
                volume = float(geometry.volume)
                volumes_by_material[material] = volumes_by_material.get(material, 0) + volume
                total_volume += volume
    else:
        volume = float(mesh.volume)
        volumes_by_material['unknown'] = volume
        total_volume = volume

    return volumes_by_material, total_volume

def main():
    file_path = "F://aethersoft//quote//quote//experiments//data//Compartment Assembly.STEP"
    
    volumes, total = analyze_mesh(file_path)
    
    print("\nVolúmenes por material:")
    for material, volume in volumes.items():
        print(f"{material}: {volume:.2f} unidades cúbicas")
    print(f"\nVolumen total: {total:.2f} unidades cúbicas")

if __name__ == "__main__":
    main()