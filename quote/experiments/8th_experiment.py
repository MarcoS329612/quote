import trimesh
import numpy as np
from pathlib import Path
import logging
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
import csv
from datetime import datetime
import re

@dataclass
class Component:
    name: str
    volume: float
    material: Optional[str]
    vertices: int
    faces: int
    color: Optional[Tuple[float, float, float]] = None

class STEPAnalyzer:
    def __init__(self, file_path: str):
        self.file_path = Path(file_path)
        self.logger = logging.getLogger(__name__)
        self.materials_map = self._parse_step_materials()
    
    def _parse_step_materials(self) -> Dict[str, Tuple[str, Tuple[float, float, float]]]:
        """
        Parse material definitions from STEP file
        Returns a dictionary mapping style IDs to (material_name, rgb_color)
        """
        materials = {}
        try:
            with open(self.file_path, 'r') as f:
                content = f.read()
                
            # Find material style definitions
            style_pattern = r"#(\d+)=FILL_AREA_STYLE\('([^']+)',\(#(\d+)\)\);"
            color_pattern = r"#(\d+)=COLOUR_RGB\('([^']+)',([0-9.]+),([0-9.]+),([0-9.]+)\);"
            
            # Extract styles and their corresponding colors
            styles = {m.group(1): (m.group(2), m.group(3)) 
                     for m in re.finditer(style_pattern, content)}
            
            colors = {m.group(1): (m.group(2), (float(m.group(3)), float(m.group(4)), float(m.group(5))))
                     for m in re.finditer(color_pattern, content)}
            
            # Map styles to their colors
            for style_id, (material_name, color_id) in styles.items():
                if color_id in colors:
                    materials[style_id] = (material_name, colors[color_id][1])
            
            self.logger.info(f"Found {len(materials)} material definitions")
            return materials
            
        except Exception as e:
            self.logger.error(f"Error parsing materials from STEP file: {str(e)}")
            return {}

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
            scene = trimesh.load(str(self.file_path))
            components = []
            
            if isinstance(scene, trimesh.Scene):
                for name, geometry in scene.geometry.items():
                    if isinstance(geometry, trimesh.Trimesh) and not geometry.is_empty:
                        volume = self.calculate_volume(geometry)
                        
                        # Try to get material from metadata or visual properties
                        material = None
                        color = None
                        
                        if hasattr(geometry, 'visual') and hasattr(geometry.visual, 'material'):
                            material_data = geometry.visual.material
                            if hasattr(material_data, 'name'):
                                material = material_data.name
                            if hasattr(material_data, 'ambient'):
                                color = tuple(material_data.ambient[:3])
                        
                        component = Component(
                            name=name,
                            volume=volume,
                            material=material,
                            vertices=len(geometry.vertices),
                            faces=len(geometry.faces),
                            color=color
                        )
                        components.append(component)
            
            elif isinstance(scene, trimesh.Trimesh) and not scene.is_empty:
                volume = self.calculate_volume(scene)
                material = None
                color = None
                
                if hasattr(scene, 'visual') and hasattr(scene.visual, 'material'):
                    material_data = scene.visual.material
                    if hasattr(material_data, 'name'):
                        material = material_data.name
                    if hasattr(material_data, 'ambient'):
                        color = tuple(material_data.ambient[:3])
                
                component = Component(
                    name=self.file_path.stem,
                    volume=volume,
                    material=material,
                    vertices=len(scene.vertices),
                    faces=len(scene.faces),
                    color=color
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
    # Configurar logging
    logging.basicConfig(level=logging.INFO)
    logger = logging.getLogger(__name__)
    
    # Path del archivo STEP
    file_path = "F://aethersoft//quote//quote//experiments//data//WN634A-PINTADOv1.step"
    
    try:
        # Crear instancia del analizador
        analyzer = STEPAnalyzer(file_path)
        
        # Analizar componentes
        components = analyzer.analyze_components()
        
        # Generate CSV filename with timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        csv_path = f"step_analysis_{timestamp}.csv"
        
        # Write results to CSV
        with open(csv_path, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.writer(csvfile)
            writer.writerow([
                'Component', 'Volume', 'Unit', 'Material', 
                'Color_R', 'Color_G', 'Color_B',
                'Vertices', 'Faces'
            ])
            
            for component in components:
                volume, unit = convert_volume_to_appropriate_unit(component.volume)
                color_r, color_g, color_b = component.color if component.color else (None, None, None)
                
                writer.writerow([
                    component.name,
                    f"{volume:.6f}",
                    unit,
                    component.material if component.material else 'Not specified',
                    color_r, color_g, color_b,
                    component.vertices,
                    component.faces
                ])
        
        logger.info(f"Results saved to {csv_path}")
        
        # Print results to console as well
        print("\nResultados del análisis:")
        print("-" * 50)
        
        for component in components:
            volume, unit = convert_volume_to_appropriate_unit(component.volume)
            print(f"\nComponente: {component.name}")
            print(f"Volumen: {volume:.6f} {unit}")
            print(f"Material: {component.material if component.material else 'No especificado'}")
            if component.color:
                print(f"Color RGB: {component.color}")
            print(f"Vértices: {component.vertices}")
            print(f"Caras: {component.faces}")
            
    except Exception as e:
        logger.error(f"Error en la ejecución: {str(e)}")
        return 1
    
    return 0

if __name__ == "__main__":
    exit(main())


