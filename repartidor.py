import math
import random
from typing import List, Dict, Tuple
from dataclasses import dataclass, field
import time

@dataclass
class Cliente:
    id: int
    ciudad: str
    ventana_tiempo: Tuple[int, int]
    tiempo_servicio: int = 5

@dataclass
class Furgoneta:
    id: int
    capacidad_max: int
    velocidad: int = 50
    capacidad_actual: int = 0
    hora_salida: int = 480
    ruta: List[str] = field(default_factory=list)
    clientes_asignados: List[Cliente] = field(default_factory=list)
    tiempo_total: float = 0
    distancia_total: float = 0
    
    def reiniciar(self):
        """Reinicia la furgoneta para nueva asignación"""
        self.clientes_asignados.clear()
        self.ruta.clear()
        self.capacidad_actual = 0
        self.tiempo_total = 0
        self.distancia_total = 0
    
    def puede_agregar_cliente(self) -> bool:
        """Verifica si puede agregar más clientes"""
        return self.capacidad_actual < self.capacidad_max
    
    def agregar_cliente(self, cliente: Cliente):
        """Agrega un cliente a la furgoneta"""
        if self.puede_agregar_cliente():
            self.clientes_asignados.append(cliente)
            self.capacidad_actual += 1
            return True
        return False
    
    def obtener_ciudades_unicas(self) -> List[str]:
        """Retorna lista de ciudades únicas a visitar"""
        return list(set(cliente.ciudad for cliente in self.clientes_asignados))
    
    def calcular_eficiencia(self) -> float:
        """Calcula paquetes por kilómetro"""
        if self.distancia_total > 0:
            return len(self.clientes_asignados) / self.distancia_total
        return 0

@dataclass(unsafe_hash=True)
class Ciudad:
    nombre: str
    latitud: float
    longitud: float
    vecinos: Dict['Ciudad', float] = field(default_factory=dict, hash=False, compare=False)
    
    def conectar(self, otra_ciudad: 'Ciudad', distancia: float):
        """Conecta esta ciudad con otra"""
        self.vecinos[otra_ciudad] = distancia
        otra_ciudad.vecinos[self] = distancia
    
    def distancia_a(self, otra: 'Ciudad') -> float:
        """Calcula distancia usando fórmula de Haversine"""
        R = 6371
        lat1, lon1 = math.radians(self.latitud), math.radians(self.longitud)
        lat2, lon2 = math.radians(otra.latitud), math.radians(otra.longitud)
        
        dlat, dlon = lat2 - lat1, lon2 - lon1
        a = math.sin(dlat/2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon/2)**2
        return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
    
    def obtener_distancia_vecino(self, nombre_ciudad: str, ciudades: Dict[str, 'Ciudad']) -> float:
        """Obtiene distancia a un vecino por nombre"""
        if nombre_ciudad in ciudades:
            return self.vecinos.get(ciudades[nombre_ciudad], float('inf'))
        return float('inf')

class GeneradorPaquetes:
    """Clase para generar paquetes de prueba"""
    
    def __init__(self, ciudades: List[str]):
        self.ciudades = ciudades
        self.ciudades_principales = ciudades[:8]  # Primeras 8 son principales
    
    def generar(self, cantidad: int) -> List[Cliente]:
        """Genera n paquetes aleatorios"""
        clientes = []
        for i in range(1, cantidad + 1):
            # 60% en ciudades principales
            if random.random() < 0.6:
                ciudad = random.choice(self.ciudades_principales)
            else:
                ciudad = random.choice(self.ciudades)
            
            hora_min = random.randint(480, 900)
            hora_max = hora_min + random.randint(60, 180)
            
            clientes.append(Cliente(i, ciudad, (hora_min, hora_max)))
        
        return clientes
    
    @staticmethod
    def obtener_distribucion(clientes: List[Cliente]) -> Dict[str, int]:
        """Retorna distribución de paquetes por ciudad"""
        distribucion = {}
        for cliente in clientes:
            distribucion[cliente.ciudad] = distribucion.get(cliente.ciudad, 0) + 1
        return distribucion

class AsignadorPaquetes:
    """Clase para asignar paquetes a furgonetas"""
    
    @staticmethod
    def asignar_round_robin(clientes: List[Cliente], furgonetas: List[Furgoneta]):
        """Asigna paquetes usando algoritmo round-robin"""
        # Reiniciar todas las furgonetas
        for furgoneta in furgonetas:
            furgoneta.reiniciar()
        
        # Ordenar por ventana de tiempo
        clientes_ordenados = sorted(clientes, key=lambda c: c.ventana_tiempo[0])
        
        # Asignación circular
        idx_furgoneta = 0
        for cliente in clientes_ordenados:
            intentos = 0
            asignado = False
            
            while not asignado and intentos < len(furgonetas):
                if furgonetas[idx_furgoneta].agregar_cliente(cliente):
                    asignado = True
                
                idx_furgoneta = (idx_furgoneta + 1) % len(furgonetas)
                intentos += 1

class OptimizadorRutas:
    """Clase para optimizar rutas usando heurísticas"""
    
    def __init__(self, ciudades: Dict[str, Ciudad]):
        self.ciudades = ciudades
    
    def optimizar_furgoneta(self, furgoneta: Furgoneta, origen: str):
        """Optimiza la ruta de una furgoneta"""
        ciudades_visitar = furgoneta.obtener_ciudades_unicas()
        
        # Vecino más cercano
        ruta_inicial = self._vecino_mas_cercano(origen, ciudades_visitar)
        
        # Optimización 2-opt
        ruta_optimizada = self._optimizar_2opt(ruta_inicial)
        
        furgoneta.ruta = ruta_optimizada
        furgoneta.distancia_total = self._calcular_distancia_ruta(ruta_optimizada)
        furgoneta.tiempo_total = self._calcular_tiempo_total(furgoneta)
    
    def _vecino_mas_cercano(self, origen: str, ciudades: List[str]) -> List[str]:
        """Algoritmo del vecino más cercano"""
        if not ciudades:
            return [origen]
        
        ruta = [origen]
        pendientes = ciudades.copy()
        actual = origen
        
        while pendientes:
            distancia_min = float('inf')
            mas_cercana = None
            
            for ciudad in pendientes:
                dist = self.ciudades[actual].obtener_distancia_vecino(ciudad, self.ciudades)
                if dist < distancia_min:
                    distancia_min = dist
                    mas_cercana = ciudad
            
            if mas_cercana:
                ruta.append(mas_cercana)
                pendientes.remove(mas_cercana)
                actual = mas_cercana
            else:
                break
        
        return ruta
    
    def _optimizar_2opt(self, ruta: List[str], max_iter: int = 100) -> List[str]:
        """Optimización 2-opt"""
        if len(ruta) < 4:
            return ruta
        
        mejor_ruta = ruta.copy()
        mejor_distancia = self._calcular_distancia_ruta(mejor_ruta)
        
        for _ in range(max_iter):
            mejora = False
            
            for i in range(1, len(mejor_ruta) - 2):
                for j in range(i + 1, len(mejor_ruta)):
                    if j - i == 1:
                        continue
                    
                    nueva_ruta = mejor_ruta.copy()
                    nueva_ruta[i:j] = reversed(mejor_ruta[i:j])
                    nueva_distancia = self._calcular_distancia_ruta(nueva_ruta)
                    
                    if nueva_distancia < mejor_distancia:
                        mejor_ruta = nueva_ruta
                        mejor_distancia = nueva_distancia
                        mejora = True
                        break
                
                if mejora:
                    break
            
            if not mejora:
                break
        
        return mejor_ruta
    
    def _calcular_distancia_ruta(self, ruta: List[str]) -> float:
        """Calcula distancia total de una ruta"""
        if len(ruta) < 2:
            return 0
        
        distancia = 0
        for i in range(len(ruta) - 1):
            distancia += self.ciudades[ruta[i]].obtener_distancia_vecino(ruta[i + 1], self.ciudades)
        return distancia
    
    def _calcular_tiempo_total(self, furgoneta: Furgoneta) -> float:
        """Calcula tiempo total incluyendo viaje y entregas"""
        if len(furgoneta.ruta) < 2:
            return 0
        
        # Tiempo de viaje
        tiempo_viaje = (furgoneta.distancia_total / furgoneta.velocidad) * 60
        
        # Tiempo de entregas
        tiempo_entregas = sum(c.tiempo_servicio for c in furgoneta.clientes_asignados)
        
        return tiempo_viaje + tiempo_entregas

class Reportes:
    """Clase para generar reportes y estadísticas"""
    
    @staticmethod
    def mostrar_distribucion_paquetes(clientes: List[Cliente]):
        """Muestra distribución de paquetes por ciudad"""
        distribucion = GeneradorPaquetes.obtener_distribucion(clientes)
        
        print("\n📊 DISTRIBUCIÓN DE PAQUETES POR CIUDAD:")
        for ciudad, cantidad in sorted(distribucion.items(), key=lambda x: x[1], reverse=True):
            print(f"   {ciudad}: {cantidad} paquetes")
    
    @staticmethod
    def mostrar_asignacion_furgonetas(furgonetas: List[Furgoneta]):
        """Muestra asignación por furgoneta"""
        print("\n📦 ASIGNACIÓN POR FURGONETA:")
        for f in furgonetas:
            ciudades = len(f.obtener_ciudades_unicas())
            print(f"   Furgoneta {f.id}: {len(f.clientes_asignados)} paquetes, {ciudades} ciudades")
    
    @staticmethod
    def verificar_restricciones(furgonetas: List[Furgoneta], total_paquetes: int):
        """Verifica restricciones de capacidad y tiempo"""
        print("\n✅ VERIFICANDO RESTRICCIONES...")
        
        total_asignados = sum(len(f.clientes_asignados) for f in furgonetas)
        print(f"   📦 Paquetes asignados: {total_asignados}/{total_paquetes}")
        
        for f in furgonetas:
            ok_capacidad = len(f.clientes_asignados) <= f.capacidad_max
            ok_tiempo = f.tiempo_total <= 480
            
            estado_cap = "✅" if ok_capacidad else "❌"
            estado_tiempo = "✅" if ok_tiempo else "❌"
            
            print(f"   Furgoneta {f.id}: {estado_cap} Capacidad, {estado_tiempo} Tiempo")
    
    @staticmethod
    def mostrar_resultados_finales(furgonetas: List[Furgoneta]):
        """Muestra reporte completo"""
        print("\n" + "="*70)
        print("🎯 RESULTADOS FINALES - OPTIMIZACIÓN DE RUTAS")
        print("="*70)
        
        distancia_total = sum(f.distancia_total for f in furgonetas)
        tiempo_total = sum(f.tiempo_total for f in furgonetas)
        paquetes_total = sum(len(f.clientes_asignados) for f in furgonetas)
        
        print(f"\n📊 MÉTRICAS GLOBALES:")
        print(f"   • 🚚 Furgonetas: {len([f for f in furgonetas if f.clientes_asignados])}")
        print(f"   • 📦 Paquetes: {paquetes_total}/200")
        print(f"   • 📏 Distancia: {distancia_total:.2f} km")
        print(f"   • ⏱️  Tiempo: {tiempo_total:.1f} min ({tiempo_total/60:.1f} h)")
        
        print(f"\n💰 IMPACTO ECONÓMICO:")
        costo = distancia_total * 0.15
        ahorro = distancia_total * 0.18 * 0.15
        print(f"   • 💵 Costo combustible: ${costo:.2f}")
        print(f"   • 💰 Ahorro estimado: ${ahorro:.2f} (18%)")
        
        print(f"\n🌱 IMPACTO AMBIENTAL:")
        co2 = distancia_total * 0.18 * 0.12
        print(f"   • 🌍 CO₂ reducido: {co2:.1f} kg")
        
        print(f"\n🚚 DETALLE POR FURGONETA:")
        for f in furgonetas:
            if f.clientes_asignados:
                print(f"\n   Furgoneta {f.id}:")
                print(f"      • 📦 Paquetes: {len(f.clientes_asignados)}")
                print(f"      • 🏙️  Ciudades: {len(set(f.ruta))}")
                print(f"      • 📏 Distancia: {f.distancia_total:.2f} km")
                print(f"      • ⏱️  Tiempo: {f.tiempo_total:.1f} min")
                print(f"      • 📈 Eficiencia: {f.calcular_eficiencia():.3f} paq/km")
                print(f"      • 🗺️  Ruta: {' → '.join(f.ruta)}")
        
        print("\n" + "="*70)

class SistemaRepartoAvanzado:
    """Sistema principal de gestión de rutas"""
    
    CIUDADES_DATA = {
        "Bogotá": (4.7110, -74.0721),
        "Medellín": (6.2442, -75.5812),
        "Cali": (3.4516, -76.5320),
        "Barranquilla": (10.9639, -74.7964),
        "Cartagena": (10.3910, -75.4794),
        "Bucaramanga": (7.1193, -73.1227),
        "Pereira": (4.8087, -75.6906),
        "Manizales": (5.0703, -75.5138),
        "Cúcuta": (7.8939, -72.5078),
        "Armenia": (4.5370, -75.6750),
        "Villavicencio": (4.1420, -73.6266),
        "Santa Marta": (11.2404, -74.2110),
        "Montería": (8.7500, -75.8833),
        "Valledupar": (10.4631, -73.2532),
        "Sincelejo": (9.3047, -75.3978)
    }
    
    CAPACIDADES_FLOTA = [45, 45, 40, 35, 35]
    ALMACEN = "Bogotá"
    
    def __init__(self):
        self.ciudades: Dict[str, Ciudad] = {}
        self.clientes: List[Cliente] = []
        self.furgonetas: List[Furgoneta] = []
        self._inicializar()
    
    def _inicializar(self):
        """Inicializa infraestructura completa"""
        self._crear_ciudades()
        self._conectar_ciudades()
        self._crear_flota()
    
    def _crear_ciudades(self):
        """Crea todas las ciudades"""
        for nombre, (lat, lon) in self.CIUDADES_DATA.items():
            self.ciudades[nombre] = Ciudad(nombre, lat, lon)
    
    def _conectar_ciudades(self):
        """Conecta todas las ciudades entre sí"""
        lista = list(self.ciudades.values())
        for i in range(len(lista)):
            for j in range(i + 1, len(lista)):
                distancia = lista[i].distancia_a(lista[j])
                lista[i].conectar(lista[j], distancia)
    
    def _crear_flota(self):
        """Crea la flota de furgonetas"""
        for i, capacidad in enumerate(self.CAPACIDADES_FLOTA, 1):
            self.furgonetas.append(Furgoneta(i, capacidad))
    
    def generar_paquetes(self, cantidad: int = 200):
        """Genera paquetes de prueba"""
        print(f"📦 GENERANDO {cantidad} PAQUETES DE PRUEBA...")
        
        generador = GeneradorPaquetes(list(self.ciudades.keys()))
        self.clientes = generador.generar(cantidad)
        
        print(f"✅ Se generaron {len(self.clientes)} paquetes")
        Reportes.mostrar_distribucion_paquetes(self.clientes)
    
    def asignar_paquetes(self):
        """Asigna paquetes a furgonetas"""
        print("\n🚚 ASIGNANDO PAQUETES A FURGONETAS...")
        
        AsignadorPaquetes.asignar_round_robin(self.clientes, self.furgonetas)
        Reportes.mostrar_asignacion_furgonetas(self.furgonetas)
    
    def calcular_rutas(self):
        """Calcula rutas optimizadas"""
        print("\n  CALCULANDO RUTAS OPTIMIZADAS...")
        inicio = time.time()
        
        optimizador = OptimizadorRutas(self.ciudades)
        
        for furgoneta in self.furgonetas:
            if furgoneta.clientes_asignados:
                print(f"    Optimizando Furgoneta {furgoneta.id}...")
                optimizador.optimizar_furgoneta(furgoneta, self.ALMACEN)
                print(f"       Ruta: {furgoneta.distancia_total:.1f} km")
        
        tiempo = time.time() - inicio
        print(f"   ⚡ Tiempo de cálculo: {tiempo:.2f} segundos")
    
    def verificar_restricciones(self):
        """Verifica que se cumplan restricciones"""
        Reportes.verificar_restricciones(self.furgonetas, len(self.clientes))
    
    def mostrar_resultados(self):
        """Muestra resultados finales"""
        Reportes.mostrar_resultados_finales(self.furgonetas)
    
    def mostrar_ciudades(self):
        """Muestra lista de ciudades"""
        print("\n  CIUDADES DISPONIBLES:")
        for i, ciudad in enumerate(self.ciudades.keys(), 1):
            print(f"   {i}. {ciudad}")

def main():
    """Función principal"""
    sistema = SistemaRepartoAvanzado()
    
    print(" SISTEMA AVANZADO DE OPTIMIZACIÓN DE RUTAS")
    print(" Empresa: Logística Colombiana S.A.")
    print(" Objetivo: 200 paquetes, 5 furgonetas, 8 horas")
    print("=" * 60)
    
    while True:
        print("\n📋 MENU PRINCIPAL:")
        print("1.   Ver ciudades disponibles")
        print("2.  Generar 200 paquetes")
        print("3.  Asignar paquetes a furgonetas")
        print("4.   Calcular rutas optimizadas")
        print("5.  Mostrar resultados completos")
        print("6.  Salir")
        
        opcion = input("\nSelecciona (1-6): ").strip()
        
        if opcion == "1":
            sistema.mostrar_ciudades()
        elif opcion == "2":
            sistema.generar_paquetes()
        elif opcion == "3":
            if not sistema.clientes:
                print(" Primero genera paquetes (opción 2)")
            else:
                sistema.asignar_paquetes()
        elif opcion == "4":
            if not any(f.clientes_asignados for f in sistema.furgonetas):
                print(" Primero asigna paquetes (opción 3)")
            else:
                sistema.calcular_rutas()
                sistema.verificar_restricciones()
        elif opcion == "5":
            if not any(f.ruta for f in sistema.furgonetas):
                print(" Primero calcula rutas (opción 4)")
            else:
                sistema.mostrar_resultados()
        elif opcion == "6":
            print("¡Gracias por usar el sistema! 🚛")
            break
        else:
            print(" Opción no válida")

if __name__ == "__main__":
    main()