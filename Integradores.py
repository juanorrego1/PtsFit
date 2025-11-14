import sympy as sym
import numpy as np
import pandas as pd 
from scipy.interpolate import CubicSpline

class Integradores:
    def __init__(self, x, y):
        """
        Inicializa la clase con una variable independiente y opcionalmente una función objetivo.
        """
        self.x = x # Valores de x
        self.y = y # Valores de y

    def riemann_derecha(self):
        """
        Calcula la integral de una función de forma aproximada usando la regla del Riemann por la derecha.
        
        Returns:
            tuple: (Valor final, Fórmula con sustitución, DataFrame auxiliar).
        """
        if len(self.x) < 2:
            raise ValueError("Se requieren al menos dos puntos para el cálculo de Riemann.")
            
        delta = self.x[1] - self.x[0]
        y_values_sumados = self.y[1:] 
        
        suma_y_str = " + ".join([f"{val:.6f}" for val in y_values_sumados])
        formula_str = f"I \\approx {delta:.6f} \\cdot ({suma_y_str})"
        
        # DataFrame auxiliar
        indices = np.arange(1, len(self.x))
        df_aux = pd.DataFrame({
            'Punto (i)': indices, 
            'Valor f(xi)': np.round(y_values_sumados, 6), 
            'Tipo de Punto': 'Derecho (xi)'
        })
        
        return delta * sum(y_values_sumados), formula_str, df_aux

    def riemann_izquierda(self):
        """
        Calcula la integral de una función de forma aproximada usando la regla del Riemann por la izquierda.
        
        Returns:
            tuple: (Valor final, Fórmula con sustitución, DataFrame auxiliar).
        """
        if len(self.x) < 2:
            raise ValueError("Se requieren al menos dos puntos para el cálculo de Riemann.")
            
        delta = self.x[1] - self.x[0]
        y_values_sumados = self.y[:-1]
        
        suma_y_str = " + ".join([f"{val:.6f}" for val in y_values_sumados])
        formula_str = f"I \\approx {delta:.6f} \\cdot ({suma_y_str})"
        
        # DataFrame auxiliar
        indices = np.arange(0, len(self.x) - 1)
        df_aux = pd.DataFrame({
            'Punto (i)': indices, 
            'Valor f(xi)': np.round(y_values_sumados, 6), 
            'Tipo de Punto': 'Izquierdo (xi)'
        })
        
        return delta * sum(y_values_sumados), formula_str, df_aux

    def riemann_centrado(self):
        """
        Calcula la integral de una función de forma aproximada usando la regla del Riemann centrado.
        
        Returns:
            tuple: (Valor final, Fórmula con sustitución, DataFrame auxiliar).
        """
        if len(self.x) < 2:
            raise ValueError("Se requieren al menos dos puntos para el cálculo de Riemann.")

        delta = self.x[1] - self.x[0]
        
        promedio_y_values = list()
        for i in range(1, len(self.y)):
            term = (self.y[i] + self.y[i-1])/2
            promedio_y_values.append(term)
        
        fhi_str = " + ".join([f"{val:.6f}" for val in promedio_y_values])
        formula_str = f"I \\approx {delta:.6f} \\cdot ({fhi_str})"
        
        # DataFrame auxiliar
        indices = np.arange(1, len(self.x))
        df_aux = pd.DataFrame({
            'Subintervalo': [f"[{i-1}, {i}]" for i in indices], 
            'Promedio f(xi)': np.round(promedio_y_values, 6)
        })
        
        return delta*sum(promedio_y_values), formula_str, df_aux
        
    def regla_trapecio(self):
        """
        Aplica la Regla del trapecio compuesta.
        
        Returns:
            tuple: (Valor final, Fórmula con sustitución, DataFrame auxiliar).
        """
        N = len(self.x)
        if N < 2:
            raise ValueError("Se requieren al menos dos puntos para la Regla del Trapecio.")
            
        delta = self.x[1] - self.x[0]
        
        y_values_intermedios = self.y[1:N-1]
        
        cum_intermedios = sum(y_values_intermedios)
        terminos_sumados = self.y[0] + 2 * cum_intermedios + self.y[N-1]
        resultado = (delta/2) * terminos_sumados
        
        # Construcción de la fórmula con valores
        intermedios_list_str = [f"{val:.6f}" for val in y_values_intermedios]
        intermedios_str = " + ".join(intermedios_list_str) if intermedios_list_str else "..."

        formula_str = (
            f"I \\approx \\frac{{{delta:.6f}}}{{2}} \\cdot \\left[ {self.y[0]:.6f} + 2\\cdot({intermedios_str}) + {self.y[N-1]:.6f} \\right]"
        )
        
        # DataFrame auxiliar
        indices = np.arange(1, N - 1)
        df_aux = pd.DataFrame({
            'Punto (i)': indices, 
            'Valor f(xi)': np.round(y_values_intermedios, 6), 
            'Multiplicador': 2
        })
        
        return resultado, formula_str, df_aux
    
    def regla_simpson(self):
        """
        Aplica la Regla de Simpson compuesta.
        
        Returns:
            tuple: (Valor final, Fórmula con sustitución, DataFrame auxiliar).
        """
        N = len(self.x)
        if N % 2 == 0: 
            raise ValueError("La Regla de Simpson requiere un número IMPAR de puntos.")
        if N < 3:
            raise ValueError("Se requieren al menos tres puntos para la Regla de Simpson.")

        delta = self.x[1] - self.x[0]
        
        y_pairs = list()    
        y_impairs = list()  
        indices_pairs = list()
        indices_impairs = list()
        
        for i in range(1, N-1):
            if i%2 == 0: # Par (índices 2, 4, ...)
                y_pairs.append(self.y[i])
                indices_pairs.append(i)
            else: # Impar (índices 1, 3, ...)
                y_impairs.append(self.y[i])
                indices_impairs.append(i)

        sum_pair = sum(y_pairs)
        sum_impair = sum(y_impairs)
        terminos_sumados = self.y[0] + 2 * sum_pair + 4 * sum_impair + self.y[-1]
        resultado = (delta/3) * terminos_sumados

        # Construcción de la fórmula con valores
        impair_str = " + ".join([f"{val:.6f}" for val in y_impairs]) if y_impairs else "..."
        pair_str = " + ".join([f"{val:.6f}" for val in y_pairs]) if y_pairs else "..."
        
        formula_str = (
            f"I \\approx \\frac{{{delta:.6f}}}{{3}} \\cdot \\left[ {self.y[0]:.6f} + 4\\cdot({impair_str}) + 2\\cdot({pair_str}) + {self.y[N-1]:.6f} \\right]"
        )
        
        # DataFrame auxiliar: Combinamos las dos listas en un único DataFrame ordenado
        data_impairs = [{'Punto (i)': i, 'Valor f(xi)': y, 'Multiplicador': 4} for i, y in zip(indices_impairs, y_impairs)]
        data_pairs = [{'Punto (i)': i, 'Valor f(xi)': y, 'Multiplicador': 2} for i, y in zip(indices_pairs, y_pairs)]
        
        df_aux = pd.DataFrame(data_impairs + data_pairs).sort_values(by='Punto (i)').reset_index(drop=True)
        df_aux['Valor f(xi)'] = np.round(df_aux['Valor f(xi)'], 6)

        return resultado, formula_str, df_aux
    
    def romberg_integral(self, n_max_refinements=6):
        """
        Calcula la integral usando Romberg.
        Genera R_i,0 con Spline Cúbico + Trapecio y llama a metodo_romberg.
        
        n_max_refinements: Número de filas/columnas de la matriz Romberg a calcular.
        """
        if len(self.x) < 2:
            raise ValueError("Se requieren al menos dos puntos para el cálculo de Romberg.")
            
        a = self.x[0]
        b = self.x[-1]
        Trap_ij = []
        
        # 1. Crear la función interpolada (Spline Cúbico)
        # Esto permite evaluar f(x) en cualquier punto entre [a, b]
        spline = CubicSpline(self.x, self.y)
        f_interpolada = lambda x: spline(x)
        
        # 2. Generar la primera columna (R_i,0) usando el Trapecio Compuesto
        for i in range(n_max_refinements):
            # n_intervals = 1, 2, 4, 8, 16, 32...
            n_intervals = 2**i 
            
            # Generar los puntos para la Regla del Trapecio compuesta
            x_i = np.linspace(a, b, n_intervals + 1)
            y_i = f_interpolada(x_i)
            
            # Aplicar la regla del Trapecio compuesta (integral de y_i vs x_i)
            T_i0 = np.trapz(y_i, x_i) 
            Trap_ij.append(T_i0)
            
        # 3. Llamar a la función de extrapolación existente
        valor_final, df_romberg, formula_str = self.metodo_romberg(Trap_ij)
        
        # 4. Ajuste final para el retorno esperado (valor, formula_str, df_aux)
        return valor_final, formula_str, df_romberg

    def metodo_romberg(self, Trap_ij):
        """
        Implementa el método de Romberg.
        
        return: 
            tuple: (Valor aproximado, DataFrame de Romberg, Fórmula de extrapolación).
        """
        # Convierte la lista de aproximaciones iniciales a un array de NumPy
        Trap_ij = np.array(Trap_ij) 
        n = len(Trap_ij)
        
        if n < 1:
            df_romberg = pd.DataFrame(columns=['R_i,j'])
            return 0.0, df_romberg, r"R_{i, j} = R_{i, j-1} + \frac{R_{i, j-1} - R_{i-1, j-1}}{4^j - 1}"

        # Inicializa la matriz R de Romberg
        R = np.zeros((n, n))
        # La primera columna es la lista de aproximaciones del Trapecio (R_i,0)
        R[:, 0] = Trap_ij 

        # Iteraciones de Extrapolación de Richardson
        for j in range(n - 1):  # Recorre las columnas de extrapolación
            for i in range(j, n - 1): # Construye las filas (R[i+1, j+1])
                # Fórmula de Extrapolación
                R[i+1, j+1] = R[i+1, j] + (R[i+1, j] - R[i, j]) / (4**(j+1) - 1)

        formula_str = r"R_{i, j} = R_{i, j-1} + \frac{R_{i, j-1} - R_{i-1, j-1}}{4^j - 1}"
        
        # DataFrame auxiliar: Matriz de Romberg para visualización
        cols = [f'R_i,{j}' for j in range(n)]
        df_romberg = pd.DataFrame(R, columns=cols)
        df_romberg.index = [f'k={i}' for i in range(n)]

        # Devuelve el valor más preciso (esquina inferior derecha de la matriz)
        return R[n - 1, n - 1], df_romberg.round(10), formula_str


if __name__ == "__main__":
    # --- Configuración de la prueba ---
    b = 1
    a = 0 
    n = 4 # 5 puntos
    delta = (b-a)/n

    x = np.arange(start= a, stop= b + 0.001, step=delta)
    y = x**4
    ej1 = Integradores(x, y)
    
    print("\n" + "="*50)
    print("      VERIFICACIÓN DE MÉTODOS DE INTEGRACIÓN")
    print("="*50)
    print(f"Datos: x={np.round(x, 4)}, y=f(x)={np.round(y, 6)}")
    
    # --- Prueba Riemann Derecha ---
    int_rd, formula_rd, df_rd = ej1.riemann_derecha()
    print("\n--- Riemann Derecha ---")
    print(f"Valor Final: {int_rd:.8f}")
    print(f"Fórmula (LaTeX): {formula_rd}")
    print("Tabla Auxiliar (DataFrame):\n", df_rd)

    # --- Prueba Riemann Izquierda ---
    int_ri, formula_ri, df_ri = ej1.riemann_izquierda()
    print("\n--- Riemann Izquierda ---")
    print(f"Valor Final: {int_ri:.8f}")
    print(f"Fórmula (LaTeX): {formula_ri}")
    print("Tabla Auxiliar (DataFrame):\n", df_ri)
    
    # --- Prueba Riemann Centrado ---
    int_rc, formula_rc, df_rc = ej1.riemann_centrado()
    print("\n--- Riemann Centrado ---")
    print(f"Valor Final: {int_rc:.8f}")
    print(f"Fórmula (LaTeX): {formula_rc}")
    print("Tabla Auxiliar (DataFrame):\n", df_rc)

    # --- Prueba Regla del Trapecio ---
    int_trap, formula_trap, df_trap = ej1.regla_trapecio()
    print("\n--- Regla del Trapecio ---")
    print(f"Valor Final: {int_trap:.8f}")
    print(f"Fórmula (LaTeX): {formula_trap}")
    print("Tabla Auxiliar (DataFrame):\n", df_trap)

    # --- Prueba Regla de Simpson ---
    int_simpson, formula_simpson, df_simpson = ej1.regla_simpson()
    print("\n--- Regla de Simpson ---")
    print(f"Valor Final: {int_simpson:.8f}")
    print(f"Fórmula (LaTeX): {formula_simpson}")
    print("Tabla Auxiliar (DataFrame):\n", df_simpson)
    
    # --- Prueba Método de Romberg ---
    # Asume que estos son los resultados de la Regla del Trapecio para diferentes N
    Rij = [0.5, 0.28125, 0.23662, 0.22071] 
    int_romberg, df_romberg, formula_romberg = ej1.metodo_romberg(Rij)
    print("\n--- Método de Romberg ---")
    print(f"Valor Final: {int_romberg:.10f}")
    print(f"Fórmula (LaTeX): {formula_romberg}")
    print("Tabla Auxiliar (Matriz de Romberg):\n", df_romberg)
    print("="*50)