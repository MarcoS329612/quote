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
        self.materials_map = {}
        self.conversion_factor = 39.37007874015748  # Factor exacto del STEP
        self.product_names = self._get_product_names()

    def _get_product_names(self) -> Dict[str, str]:
        """Extrae los nombres de productos del archivo STEP"""
        product_names = {}
        try:
            with open(self.file_path, 'r') as f:
                content = f.read()
                
            # Buscar definiciones de PRODUCT
            product_pattern = r"#\d+=\s*PRODUCT\s*\(\s*'([^']+)',\s*'[^']+'\s*,\s*'?([^',]*)'?\s*,\s*\(.*\)\s*\)\s*;"
            matches = re.finditer(product_pattern, content)
            
            for match in matches:
                product_name = match.group(1)
                # Eliminar sufijos comunes
                base_name = re.sub(r'_Default<As Machined>(?:_\d+)?$', '', product_name)
                base_name = re.sub(r'_\d+$', '', base_name)
                product_names[base_name] = product_name
                
            return product_names
                
        except Exception as e:
            self.logger.error(f"Error getting product names: {str(e)}")
            return {}

    def _parse_materials(self) -> Dict[str, str]:
        """Parse material definitions from STEP file"""
        materials = {}
        try:
            with open(self.file_path, 'r') as f:
                content = f.read()
                
            # Find material descriptions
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
        """
        if not mesh.is_watertight:
            self.logger.warning(f"Malla no es watertight - el volumen podría ser inexacto")
            
        mesh.fix_normals()
        
        # Obtener el volumen base
        volume = abs(mesh.volume)
        
        # El modelo está en metros, convertir a pulgadas cúbicas
        # 1 metro = 39.37007874015748 pulgadas (exactamente como en el STEP)
        volume = volume * (self.conversion_factor ** 3)
        
        return float(volume)

    def _clean_component_name(self, name: str) -> str:
        """Limpia el nombre del componente eliminando sufijos duplicados"""
        # Primero limpiamos el nombre de entrada
        clean_name = re.sub(r'_Default<As Machined>(?:_\d+)?$', '', name)
        clean_name = re.sub(r'_\d+$', '', clean_name)
        clean_name = re.sub(r'Comp-', '', clean_name)  # Eliminar prefijo Comp- si existe
        
        # Intentar encontrar el nombre base en nuestro mapeo de productos
        for base_name, product_name in self.product_names.items():
            if base_name.lower() in clean_name.lower() or clean_name.lower() in base_name.lower():
                return base_name
                
        return clean_name

    def analyze_components(self) -> List[Component]:
        try:
            scene = trimesh.load(str(self.file_path))
            components_dict = {}
            
            if isinstance(scene, trimesh.Scene):
                for name, geometry in scene.geometry.items():
                    if isinstance(geometry, trimesh.Trimesh) and not geometry.is_empty:
                        clean_name = self._clean_component_name(name)
                        volume = self.calculate_volume(geometry)
                        
                        if clean_name in components_dict:
                            components_dict[clean_name].volume += volume
                        else:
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
    """Los volúmenes ya están en pulgadas cúbicas"""
    return volume, "in³"

def main():
    logging.basicConfig(level=logging.INFO)
    logger = logging.getLogger(__name__)
    
    file_path = "F://aethersoft//quote//quote//experiments//data//Compartment Assembly.STEP"
    
    try:
        analyzer = STEPAnalyzer(file_path)
        components = analyzer.analyze_components()
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        csv_path = f"step_analysis_{timestamp}.csv"
        
        with open(csv_path, 'w', newline='', encoding='utf-8') as csvfile:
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
        logger.info("\nResultados del análisis:")
        logger.info("-" * 50)
        
        for component in components:
            volume, unit = convert_volume_to_appropriate_unit(component.volume)
            logger.info(f"\nComponente: {component.name}")
            logger.info(f"Volumen: {volume:.6f} {unit}")
            logger.info(f"Material: {component.material if component.material else 'No especificado'}")
            logger.info(f"Vértices: {component.vertices}")
            logger.info(f"Caras: {component.faces}")
            
    except Exception as e:
        logger.error(f"Error en la ejecución: {str(e)}")
        return 1
    
    return 0

if __name__ == "__main__":
    exit(main())