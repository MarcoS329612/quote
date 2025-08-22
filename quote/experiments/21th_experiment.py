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
    quantity: int = 1  # Default quantity is 1

class STEPAnalyzer:
    def __init__(self, file_path: str):
        self.file_path = Path(file_path)
        self.logger = logging.getLogger(__name__)
        self.materials_map = self._parse_step_materials()
    
    def _parse_step_materials(self) -> Dict[str, str]:
        materials = {}
        try:
            with open(self.file_path, 'r') as f:
                content = f.read()
            material_pattern = r"#\d+=DESCRIPTIVE_REPRESENTATION_ITEM\('([^']+)','([^']+)'\);"
            material_matches = re.finditer(material_pattern, content)
            for match in material_matches:
                if match.group(1) == 'Steel':
                    materials[match.group(1)] = 'Steel'
            return materials
        except Exception as e:
            self.logger.error(f"Error parsing materials from STEP file: {str(e)}")
            return {}

    def calculate_volume(self, mesh: trimesh.Trimesh) -> float:
        """
        Calcula el volumen de una malla.
        El modelo está en pulgadas, necesitamos el volumen en pulgadas cúbicas
        """
        if not mesh.is_watertight:
            self.logger.warning(f"Malla no es watertight - el volumen podría ser inexacto")
            
        mesh.fix_normals()
        
        # El volumen viene en metros cúbicos, convertir a pulgadas cúbicas
        volume = abs(mesh.volume)
        inch_conversion = (1/0.0254)**3  # metros cúbicos a pulgadas cúbicas
        volume = volume * inch_conversion
        
        # Redondear a 7 decimales para mantener la precisión deseada
        return round(volume, 7)

    def _clean_component_name(self, name: str) -> str:
        """Mantiene el sufijo _Default<As Machined> pero elimina duplicados"""
        # Eliminar sufijos numéricos duplicados pero mantener _Default<As Machined>
        if '_Default<As Machined>' in name:
            base_name = name.split('_Default<As Machined>')[0]
            return f"{base_name}_Default<As Machined>"
        return name

    def analyze_components(self) -> List[Component]:
        try:
            scene = trimesh.load(str(self.file_path))
            components_dict = {}  # Dictionary to track unique components
            
            if isinstance(scene, trimesh.Scene):
                for name, geometry in scene.geometry.items():
                    if isinstance(geometry, trimesh.Trimesh) and not geometry.is_empty:
                        volume = self.calculate_volume(geometry)
                        clean_name = self._clean_component_name(name)
                        
                        # If component exists, increment quantity
                        if clean_name in components_dict:
                            components_dict[clean_name].quantity += 1
                        else:
                            # Create new component
                            component = Component(
                                name=clean_name,
                                volume=volume,
                                material='Steel' if 'Steel' in self.materials_map else None,
                                vertices=len(geometry.vertices),
                                faces=len(geometry.faces)
                            )
                            components_dict[clean_name] = component
            
            elif isinstance(scene, trimesh.Trimesh) and not scene.is_empty:
                volume = self.calculate_volume(scene)
                clean_name = self._clean_component_name(self.file_path.stem)
                
                component = Component(
                    name=clean_name,
                    volume=volume,
                    material='Steel' if 'Steel' in self.materials_map else None,
                    vertices=len(scene.vertices),
                    faces=len(scene.faces)
                )
                components_dict[clean_name] = component
            
            return list(components_dict.values())
            
        except Exception as e:
            self.logger.error(f"Error al analizar el archivo STEP: {str(e)}")
            raise

def main():
    logging.basicConfig(level=logging.INFO)
    logger = logging.getLogger(__name__)
    
    # Actualizar con la ruta correcta
    file_path = "F://aethersoft//quote//quote//experiments//data//Final Assembly.STEP"
    
    try:
        analyzer = STEPAnalyzer(file_path)
        components = analyzer.analyze_components()
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        csv_path = f"step_analysis_{timestamp}.csv"
        
        with open(csv_path, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.writer(csvfile)
            writer.writerow(['Component', 'Volume (in³)', 'Material', 'Vertices', 'Faces', 'Quantity'])
            
            for component in components:
                writer.writerow([
                    component.name,
                    f"{component.volume:.7f}",
                    component.material if component.material else 'Not specified',
                    component.vertices,
                    component.faces,
                    component.quantity
                ])
        
        logger.info(f"Results saved to {csv_path}")
        
        print("\nResultados del análisis:")
        print("-" * 50)
        
        for component in components:
            print(f"\nComponente: {component.name}")
            print(f"Volumen: {component.volume:.7f} in³")
            print(f"Material: {component.material if component.material else 'No especificado'}")
            print(f"Vértices: {component.vertices}")
            print(f"Caras: {component.faces}")
            print(f"Cantidad: {component.quantity}")
            
    except Exception as e:
        logger.error(f"Error en la ejecución: {str(e)}")
        return 1
    
    return 0

if __name__ == "__main__":
    exit(main())