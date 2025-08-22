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

class STEPAnalyzer:
    def __init__(self, file_path: str):
        self.file_path = Path(file_path)
        self.logger = logging.getLogger(__name__)
        self.materials_map = self._parse_step_materials()
    
    def _parse_step_materials(self) -> Dict[str, str]:
        """
        Parse material definitions from STEP file
        Returns a dictionary mapping component IDs to materials
        """
        materials = {}
        try:
            with open(self.file_path, 'r') as f:
                content = f.read()
                
            # Find material descriptions
            material_pattern = r"#\d+=DESCRIPTIVE_REPRESENTATION_ITEM\('([^']+)','([^']+)'\);"
            
            # Extract material descriptions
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
        El modelo está en metros, con factor de conversión 0.0254 (1 pulgada)
        """
        if not mesh.is_watertight:
            self.logger.warning(f"Malla no es watertight - el volumen podría ser inexacto")
            
        mesh.fix_normals()
        
        # Obtener el volumen base
        volume = abs(mesh.volume)
        
        # El volumen viene en metros cúbicos
        # Convertir a pulgadas cúbicas (factor de conversión al cubo)
        inch_conversion = (1/0.0254) ** 3
        volume = volume * inch_conversion
        
        return float(volume)

    def _clean_component_name(self, name: str) -> str:
        """Limpia el nombre del componente eliminando sufijos duplicados"""
        # Eliminar el sufijo _Default<As Machined>
        name = re.sub(r'_Default<As Machined>(?:_\d+)?$', '', name)
        # Eliminar sufijos numéricos (_1, _2, etc.)
        name = re.sub(r'_\d+$', '', name)
        return name

    def analyze_components(self) -> List[Component]:
        """Analiza los componentes del archivo STEP y retorna sus propiedades."""
        try:
            scene = trimesh.load(str(self.file_path))
            components_dict = {}  # Usar diccionario para agrupar componentes similares
            
            if isinstance(scene, trimesh.Scene):
                for name, geometry in scene.geometry.items():
                    if isinstance(geometry, trimesh.Trimesh) and not geometry.is_empty:
                        clean_name = self._clean_component_name(name)
                        volume = self.calculate_volume(geometry)
                        
                        if clean_name in components_dict:
                            # Sumar el volumen si el componente ya existe
                            components_dict[clean_name].volume += volume
                        else:
                            # Crear nuevo componente
                            component = Component(
                                name=clean_name,
                                volume=volume,
                                material='Steel' if 'Steel' in self.materials_map else None,
                                vertices=len(geometry.vertices),
                                faces=len(geometry.faces)
                            )
                            components_dict[clean_name] = component
            
            elif isinstance(scene, trimesh.Trimesh) and not scene.is_empty:
                clean_name = self._clean_component_name(self.file_path.stem)
                volume = self.calculate_volume(scene)
                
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

def convert_volume_to_appropriate_unit(volume: float) -> Tuple[float, str]:
    """Convierte el volumen a la unidad más apropiada."""
    # Como ahora el volumen ya viene en cm³, ajustamos las conversiones
    if volume >= 1e6:
        return volume / 1e6, "m³"
    elif volume >= 1e3:
        return volume / 1e3, "dm³"
    else:
        return volume, "cm³"

def main():
    logging.basicConfig(level=logging.INFO)
    logger = logging.getLogger(__name__)
    
    #file_path = "F://aethersoft//quote//quote//experiments//data//WN634A-PINTADOv1.step"
    file_path = "F://aethersoft//quote//quote//experiments//data//Final Assembly.STEP"

    try:
        analyzer = STEPAnalyzer(file_path)
        components = analyzer.analyze_components()
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        csv_path = f"step_analysis_{timestamp}.csv"
        
        with open(csv_path, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.writer(csvfile)
            writer.writerow([
                'Component', 'Volume', 'Unit', 'Material', 
                'Vertices', 'Faces'
            ])
            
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
        
        print("\nResultados del análisis:")
        print("-" * 50)
        
        for component in components:
            volume, unit = convert_volume_to_appropriate_unit(component.volume)
            print(f"\nComponente: {component.name}")
            print(f"Volumen: {volume:.6f} {unit}")
            print(f"Material: {component.material if component.material else 'No especificado'}")
            print(f"Vértices: {component.vertices}")
            print(f"Caras: {component.faces}")
            
    except Exception as e:
        logger.error(f"Error en la ejecución: {str(e)}")
        return 1
    
    return 0

if __name__ == "__main__":
    exit(main())