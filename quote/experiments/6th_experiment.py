import csv
import trimesh
import re
from pathlib import Path
import logging
from typing import Dict, List, Optional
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
        self.material_map = {}
        self.component_material_map = {}

    def extract_materials(self) -> None:
        """Extrae los materiales y los vincula a los componentes del archivo STEP."""
        try:
            with open(self.file_path, 'r') as file:
                content = file.read()

            # Buscar materiales (FILL_AREA_STYLE)
            material_matches = re.findall(r"#(\d+)=FILL_AREA_STYLE\('([^']+)'", content)
            for match in material_matches:
                id_, material_name = match
                self.material_map[id_] = material_name

            # Buscar asociaciones entre componentes y materiales
            component_matches = re.findall(r"#(\d+)=SURFACE_STYLE_FILL_AREA\(#(\d+)\)", content)
            for match in component_matches:
                component_id, material_id = match
                if material_id in self.material_map:
                    self.component_material_map[component_id] = self.material_map[material_id]

            self.logger.info("Materiales y asociaciones extraídos exitosamente:")
            for comp_id, material in self.component_material_map.items():
                self.logger.info(f"  - Componente ID: {comp_id}, Material: {material}")

        except Exception as e:
            self.logger.error(f"Error al extraer materiales: {e}")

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
                        if not geometry.is_empty:
                            volume = geometry.volume if geometry.is_watertight else 0
                            material = self._get_associated_material(name)
                            component = Component(
                                name=name,
                                volume=volume,
                                material=material,
                                vertices=len(geometry.vertices),
                                faces=len(geometry.faces)
                            )
                            components.append(component)
                        else:
                            self.logger.warning(f"Componente {name} está vacío")
            
            # Si es una única malla
            elif isinstance(scene, trimesh.Trimesh):
                if not scene.is_empty:
                    volume = scene.volume if scene.is_watertight else 0
                    material = self._get_associated_material(self.file_path.stem)
                    component = Component(
                        name=self.file_path.stem,
                        volume=volume,
                        material=material,
                        vertices=len(scene.vertices),
                        faces=len(scene.faces)
                    )
                    components.append(component)
                
            return components
            
        except Exception as e:
            self.logger.error(f"Error al analizar el archivo STEP: {str(e)}")
            raise

    def _get_associated_material(self, component_name: str) -> Optional[str]:
        """Obtiene el material asociado a un componente, si existe."""
        for comp_id, material in self.component_material_map.items():
            if comp_id in component_name:  # Verificar si el ID está en el nombre
                return material
        return None

    def save_to_csv(self, components: List[Component], output_path: str):
        """Guarda los datos de los componentes en un archivo CSV."""
        try:
            with open(output_path, mode='w', newline='', encoding='utf-8') as csv_file:
                writer = csv.writer(csv_file)
                # Escribir encabezados
                writer.writerow(['Name', 'Volume', 'Material', 'Vertices', 'Faces'])
                
                # Escribir datos de componentes
                for component in components:
                    writer.writerow([
                        component.name,
                        component.volume,
                        component.material or "No especificado",
                        component.vertices,
                        component.faces
                    ])
            self.logger.info(f"Datos guardados en {output_path}")
        except Exception as e:
            self.logger.error(f"Error al guardar datos en CSV: {str(e)}")

def main():
    # Configurar logging
    logging.basicConfig(level=logging.INFO)
    logger = logging.getLogger(__name__)
    
    # Path del archivo STEP
    file_path = "F://aethersoft//quote//quote//experiments//data//WN634A-PINTADOv1.step"

    output_csv = "analysis_results6.csv"

    try:
        # Crear instancia del analizador
        analyzer = STEPAnalyzer(file_path)
        
        # Extraer materiales del archivo STEP
        analyzer.extract_materials()
        
        # Analizar componentes
        components = analyzer.analyze_components()
        
        # Guardar resultados en CSV
        analyzer.save_to_csv(components, output_csv)
        print(f"\nDatos guardados en {output_csv}")
            
    except Exception as e:
        logger.error(f"Error en la ejecución: {str(e)}")
        return 1
    
    return 0

if __name__ == "__main__":
    exit(main())
