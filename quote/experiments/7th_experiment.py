import csv
from datetime import datetime

import trimesh
import numpy as np
from pathlib import Path
import logging
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass

@dataclass
class Component:
    name: str
    volume: float
    material: Optional[str]
    vertices: int
    faces: int

class STEPAnalyzer:
    def __init__(self, file_path: str):
        self.file_path = Path(file_path)
        self.logger = logging.getLogger(__name__)
    
    def calculate_volume(self, mesh: trimesh.Trimesh) -> float:
        """
        Calcula el volumen de una malla usando el método de signed volumes.
        """
        if not mesh.is_watertight:
            self.logger.warning(f"Malla no es watertight - el volumen podría ser inexacto")
            
        # Asegurar que la malla esté cerrada
        mesh.fix_normals()
        
        # Calcular volumen usando el método de tetraedros firmados
        # Para cada cara, creamos un tetraedro con el origen
        faces = mesh.triangles
        origins = np.zeros_like(faces[:, 0])
        
        # Calcular volúmenes de tetraedros
        tetrahedra = np.concatenate((
            origins[:, np.newaxis, :],
            faces
        ), axis=1)
        
        volumes = np.abs(trimesh.triangles.mass_properties(
            triangles=faces,
            skip_inertia=True
        )['volume'])
        
        return float(volumes)

    def analyze_components(self) -> List[Component]:
        """Analiza los componentes del archivo STEP y retorna sus propiedades."""
        try:
            # Cargar la escena desde el archivo STEP
            scene = trimesh.load(str(self.file_path))
            
            components = []
            
            # Si es una escena con múltiples geometrías
            if isinstance(scene, trimesh.Scene):
                for name, geometry in scene.geometry.items():
                    if isinstance(geometry, trimesh.Trimesh):
                        # Verificar si la malla es válida
                        if not geometry.is_empty:
                            volume = self.calculate_volume(geometry)
                            
                            component = Component(
                                name=name,
                                volume=volume,
                                material=geometry.metadata.get('material', None),
                                vertices=len(geometry.vertices),
                                faces=len(geometry.faces)
                            )
                            components.append(component)
                        else:
                            self.logger.warning(f"Componente {name} está vacío")
            
            # Si es una única malla
            elif isinstance(scene, trimesh.Trimesh):
                if not scene.is_empty:
                    volume = self.calculate_volume(scene)
                    
                    component = Component(
                        name=self.file_path.stem,
                        volume=volume,
                        material=scene.metadata.get('material', None),
                        vertices=len(scene.vertices),
                        faces=len(scene.faces)
                    )
                    components.append(component)
                
            return components
            
        except Exception as e:
            self.logger.error(f"Error al analizar el archivo STEP: {str(e)}")
            raise

def convert_volume_to_appropriate_unit(volume: float) -> Tuple[float, str]:
    """Convierte el volumen a la unidad más apropiada."""
    if volume >= 1e9:
        return volume / 1e9, "m³"
    elif volume >= 1e6:
        return volume / 1e6, "dm³"
    elif volume >= 1e3:
        return volume / 1e3, "cm³"
    else:
        return volume, "mm³"

def main():
    logging.basicConfig(level=logging.INFO)
    logger = logging.getLogger(__name__)
    
    file_path = "F://aethersoft//quote//quote//experiments//data//Compartment Assembly.STEP"
    file_path = "F://aethersoft//quote//quote//experiments//data//WN634A-PINTADOv1.step"
    
    try:
        analyzer = STEPAnalyzer(file_path)
        components = analyzer.analyze_components()
        
        # Generate CSV filename with timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        csv_path = f"step_analysis_{timestamp}.csv"
        
        # Write results to CSV
        with open(csv_path, 'w', newline='') as csvfile:
            writer = csv.writer(csvfile)
            writer.writerow(['Component', 'Volume', 'Unit', 'Material', 'Vertices', 'Faces'])
            
            for component in components:
                volume, unit = convert_volume_to_appropriate_unit(component.volume)
                writer.writerow([
                    component.name,
                    f"{volume:.6f}",
                    unit,
                    component.material if component.material else 'Not specified',
                    component.vertices,
                    component.faces
                ])
        
        logger.info(f"Results saved to {csv_path}")
        
    except Exception as e:
        logger.error(f"Error in execution: {str(e)}")
        return 1
    
    return 0

if __name__ == "__main__":
    exit(main())