import csv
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
    file_path = "F://aethersoft//quote//quote//experiments//data//Compartment Assembly.STEP"
    output_csv = "analysis_results.csv"

    try:
        # Crear instancia del analizador
        analyzer = STEPAnalyzer(file_path)
        
        # Analizar componentes
        components = analyzer.analyze_components()
        
        # Imprimir resultados
        print("\nResultados del análisis:")
        print("-" * 50)
        
        for component in components:
            volume, unit = convert_volume_to_appropriate_unit(component.volume)
            print(f"\nComponente: {component.name}")
            print(f"Volumen: {volume:.6f} {unit}")
            print(f"Material: {component.material if component.material else 'No especificado'}")
            print(f"Vértices: {component.vertices}")
            print(f"Caras: {component.faces}")
        
        # Guardar resultados en CSV
        analyzer.save_to_csv(components, output_csv)
        print(f"\nDatos guardados en {output_csv}")
            
    except Exception as e:
        logger.error(f"Error en la ejecución: {str(e)}")
        return 1
    
    return 0

if __name__ == "__main__":
    exit(main())
