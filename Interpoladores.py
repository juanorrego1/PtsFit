import numpy as np
import sympy as sym
import pandas as pd
from scipy.interpolate import CubicSpline
from sympy import symbols, expand, pretty

# Símbolo global para la construcción de polinomios
var = sym.Symbol("x")

# ====================================================
## I. FUNCIONES DE UTILIDAD (Helper para GUI y Cálculo)
# ====================================================

def obtener_funcion_numerica(polinomio_simbolico):
    """Convierte un polinomio simbólico de SymPy en una función numérica (lambda/callable)"""
    return sym.lambdify(var, polinomio_simbolico, 'numpy')

# ====================================================
## II. MÉTODO DE NEWTON
# ====================================================

# -- CÁLCULO CORE --

def diferencias_divididas(x_data, y_data):
    """
    Calcula la tabla de diferencias divididas y extrae los coeficientes.
    Devuelve: (coeficientes_newton, tabla_completa_numpy)
    """
    n = len(x_data)
    tabla = np.zeros((n, n), dtype=float)
    tabla[:, 0] = y_data

    for j in range(1, n):
        for i in range(n - j):
            try:
                # Fórmula de Diferencia Dividida
                numerador = tabla[i + 1][j - 1] - tabla[i][j - 1]
                denominador = x_data[i + j] - x_data[i]
                
                if abs(denominador) < 1e-15:
                    raise ZeroDivisionError

                tabla[i][j] = numerador / denominador
                
            except ZeroDivisionError:
                raise ValueError("Se encontraron valores de X repetidos, la interpolación no es posible.")
    
    # Los coeficientes son la primera fila de la tabla
    coeficientes = tabla[0, :].tolist()
    return coeficientes, tabla

# -- INTERFAZ GUI/DATAFRAMES --

def generar_polinomio_newton(x_data, coeficientes):
    """Construye el polinomio simbólico de Newton a partir de los coeficientes."""
    polinomio = coeficientes[0]
    n = len(x_data)
    
    for i in range(1, n):
        termino = coeficientes[i]
        for j in range(i):
            termino *= (var - x_data[j])
        polinomio += termino
        
    return sym.simplify(sym.expand(polinomio))

def generar_tabla_newton(x_data, tabla_dd):
    """Genera el DataFrame de diferencias divididas para el GUI."""
    n = len(x_data)
    
    # 1. Definir los nombres de las columnas: Y, DD1, DD2, ...
    columnas_dd = ["Y"] + [f"DD{i}" for i in range(1, n)]
    
    # 2. Crear el DataFrame
    df_dd = pd.DataFrame(tabla_dd, columns=columnas_dd)
    
    # 3. Insertar la columna X al inicio
    df_dd.insert(0, "X", x_data)
    
    return df_dd

# ====================================================
## III. MÉTODO DE LAGRANGE
# ====================================================

# -- CÁLCULO CORE / POLINOMIO --

def calcular_polinomio_lagrange(x_data, y_data):
    """Calcula y devuelve el polinomio simbólico de Lagrange P(x)."""
    n = len(x_data)
    polinomio = 0

    for i in range(n):
        Li = 1
        for j in range(n):
            if i != j:
                # Polinomios base de Lagrange Li(x)
                denominador = x_data[i] - x_data[j]
                if abs(denominador) < 1e-15:
                     raise ValueError("Valores de X repetidos en Lagrange.")
                Li *= (var - x_data[j]) / denominador
                
        polinomio += y_data[i] * Li

    return sym.simplify(sym.expand(polinomio))

# -- INTERFAZ GUI/DATAFRAMES --

def generar_tabla_lagrange(x_data, y_data, x_val):
    """
    Calcula y devuelve un DataFrame con el desglose numérico de 
    los polinomios base Li(x) y su contribución en el punto x_val.
    """
    n = len(x_data)
    resultados = []

    for i in range(n):
        L_i_x = 1
        for j in range(n):
            if i != j:
                L_i_x *= (var - x_data[j]) / (x_data[i] - x_data[j])
        
        # Convierte el polinomio base a una función numérica
        f_L_i_numerica = sym.lambdify(var, L_i_x, "numpy")
        
        # Evalúa el polinomio base en el punto x_val
        L_i_x_val = f_L_i_numerica(x_val)
        
        # Calcula el término total (y_i * L_i(x_val))
        termino_total = L_i_x_val * y_data[i]
        
        resultados.append({
            'i': i,
            'X_i': x_data[i],
            'Y_i': y_data[i],
            f'L_i({x_val:.6f})': L_i_x_val,
            f'Y_i * L_i({x_val:.6f})': termino_total
        })
        
    df_desglose = pd.DataFrame(resultados).round(10)
    
    # Devolver con 'i' como columna para mejor visualización
    return df_desglose

# ====================================================
## IV. MÉTODO DE HERMITE
# ====================================================

# -- CÁLCULO CORE --

def div_difference_hermite(x_data, y_data, y_prime_data):
    """
    Calcula la tabla de diferencias divididas de Hermite y extrae los coeficientes.
    Devuelve: (coeficientes_hermite, Z_ampliado, Q_tabla_numpy)
    """
    x_data = np.asarray(x_data, dtype=float)
    y_data = np.asarray(y_data, dtype=float)
    y_prime_data = np.asarray(y_prime_data, dtype=float)
    
    if len(x_data) != len(y_data) or len(x_data) != len(y_prime_data):
        raise ValueError("x_data, y_data y y_prime_data deben tener la misma longitud.")
        
    n = len(x_data)
    m = 2 * n
    Z = np.zeros(m) # Nodos duplicados
    Q = np.zeros((m, m)) # Tabla de DD de Hermite
    
    # Inicialización de Z y la primera columna de Q (Q[:, 0])
    for i in range(n):
        Z[2*i]      = x_data[i]
        Z[2*i + 1]  = x_data[i]
        Q[2*i, 0]       = y_data[i]
        Q[2*i + 1, 0]   = y_data[i]
        
    # Cálculo de la segunda columna de Q (Q[:, 1]) - Usando derivadas o DD estándar
    for i in range(m - 1):
        if Z[i+1] == Z[i]:
            # Puntos iguales, usamos la derivada f'(x_i) = Q[i, 1]
            idx = i // 2
            Q[i, 1] = y_prime_data[idx]
        else:
            # Puntos diferentes, usamos la DD estándar
            denom = Z[i+1] - Z[i]
            Q[i, 1] = (Q[i+1, 0] - Q[i, 0]) / denom
            
    # Cálculo del resto de la tabla Q
    for j in range(2, m):
        for i in range(m - j):
            denom = Z[i + j] - Z[i]
            if abs(denom) < 1e-15:
                # Esto no debería ocurrir si los nodos X_i son distintos, pero es una seguridad
                raise ValueError(f"División por cero inesperada en Q[{i},{j}] (nodos muy cercanos/iguales).")
                
            Q[i, j] = (Q[i+1, j-1] - Q[i, j-1]) / denom
            
    coef = Q[0, :].tolist() # Coeficientes en la primera fila de Q
    return coef, Z, Q

def generar_polinomio_hermite(coeficientes, Z_ampliado, var=sym.Symbol('x')):
    """Construye el polinomio simbólico de Hermite H(x)."""
    polinomio = float(coeficientes[0])
    m = len(Z_ampliado)
    
    for i in range(1, m):
        termino = float(coeficientes[i])
        for j in range(i):
            termino *= (var - float(Z_ampliado[j]))
        polinomio += termino
        
    return sym.expand(polinomio)

def evaluar_hermite(x_val, coeficientes, Z):
    """Evalúa el polinomio de Hermite en x_val usando la forma de Newton (más estable)."""
    total = coeficientes[0]
    for i in range(1, len(coeficientes)):
        prod = 1.0
        for j in range(i):
            prod *= (x_val - Z[j])
        total += coeficientes[i] * prod
    return total

# -- INTERFAZ GUI/DATAFRAMES --

def obtener_tabla_hermite_pandas(Z, Q):
    """Construye y retorna un DataFrame con la tabla completa de Hermite."""
    m = Q.shape[0]
    cols = ['Z_i (Nodo Ampliado)'] + [f'Q{i}' for i in range(m)]
    data = []
    
    for i in range(m):
        # Aseguramos que solo las columnas calculadas de Q se añadan
        row_Q = Q[i, :].tolist() 
        row = [Z[i]] + row_Q
        data.append(row)
        
    # Recortar las columnas de Q que solo tienen ceros
    df = pd.DataFrame(data)
    # Renombrar las columnas
    df.columns = cols[:len(df.columns)]
    
    return df.round(10)


# ====================================================
## V. SPLINE CÚBICO NATURAL (Implementación Manual)
# ====================================================

# -- CÁLCULO CORE / FUNCIÓN NUMÉRICA --

def calcular_spline_cubico_natural(x_data, y_data):
    """
    Calcula el Trazador Cubico Natural (condiciones S''(x0)=0 y S''(xn)=0).
    Devuelve: (f_spline_numerica (función a trozos), DataFrame de coeficientes)
    """
    n = len(x_data)
    if n < 3:
        raise ValueError("Para trazadores cubicos se necesitan al menos 3 puntos (n>2)")

    x_data = np.asarray(x_data, dtype=float)
    y_data = np.asarray(y_data, dtype=float)
    h = np.diff(x_data)

    # 1. Resolver para las segundas derivadas M_i
    
    # Construir el sistema tridiagonal A * M = R
    A = np.zeros((n, n))
    R = np.zeros(n)

    # Condición Natural: M_0 = 0 y M_{n-1} = 0
    A[0, 0] = 1
    A[n-1, n-1] = 1

    # Construcción de las ecuaciones intermedias (i= 1 a n-2)
    for i in range(1, n - 1):
        # Matriz A
        A[i, i-1] = h[i-1]
        A[i, i] = 2 * (h[i-1] + h[i])
        A[i, i+1] = h[i]

        # Vector R
        delta_y_i = (y_data[i+1] - y_data[i]) / h[i]
        delta_y_i_minus_1 = (y_data[i] - y_data[i-1]) / h[i-1]
        R[i] = 6 * (delta_y_i - delta_y_i_minus_1)

    # Resolver el sistema para M (segundas derivadas M_i)
    try:
        M = np.linalg.solve(A, R)
    except np.linalg.LinAlgError:
         raise ValueError("El sistema para Spline no tiene solución única (matriz singular).")


    # 2. Construir los polinomios S_i(x) y la tabla de coeficientes
    polinomios_numericos = []
    df_coeficientes_data = []
    
    for i in range(n - 1):
        # Coeficientes
        c_i = M[i] / 2
        a_i = y_data[i]
        d_i = (M[i+1] - M[i]) / (6 * h[i])
        b_i = (y_data[i+1] - y_data[i]) / h[i] - h[i] * (2*M[i] + M[i+1]) / 6 
        
        # Polinomio simbólico S_i(x)
        t = (var - x_data[i])
        S_i_x = a_i + b_i * t + c_i * t**2 + d_i * t**3

        # Función numérica para evaluación a trozos
        polinomios_numericos.append(sym.lambdify(var, S_i_x, 'numpy'))

        # Datos para el DataFrame
        df_coeficientes_data.append({
            "i": i,
            "Intervalo": f"[{x_data[i]:.4f}, {x_data[i+1]:.4f}]",
            'a_i': a_i,
            'b_i': b_i,
            'c_i': c_i,
            'd_i': d_i,
            "Ecuacion S_i(x)": sym.pretty(S_i_x, use_unicode=True) # Versión bonita del polinomio
        })

    df_coeficientes = pd.DataFrame(df_coeficientes_data)
    
    # 3. Función numérica final (a trozos)

    def f_spline_numerica(x):
        """Función que evalúa el Spline en un punto o array de puntos."""
        # Manejo de arrays/listas
        if isinstance(x, (list, np.ndarray)):
            return [f_spline_numerica(xi) for xi in x]
        
        # Evaluación en un punto
        for i in range(n - 1):
            # Usar una pequeña tolerancia para incluir el punto final del intervalo
            if x_data[i] <= x <= x_data[i+1] + 1e-9:
                return polinomios_numericos[i](x)
            
        # Extrapolación (opcional, usa el polinomio del extremo)
        if x < x_data[0]:
            return polinomios_numericos[0](x)
        elif x > x_data[n-1]:
            return polinomios_numericos[n-2](x)
            
        # Esto no debería ocurrir
        return np.nan

    return f_spline_numerica, df_coeficientes

# ====================================================
## VI. BLOQUE DE PRUEBA (Salidas por Consola)
# ====================================================

if __name__ == "__main__":
    
    def evaluar_polinomio_test(polinomio_simbolico, x_val):
        """Función auxiliar para el bloque de prueba."""
        f_numerica = sym.lambdify(var, polinomio_simbolico, "numpy")
        return f_numerica(x_val)

    print("===================================================")
    print("      INICIANDO EJECUCIÓN CON DATOS DEL COHETE")
    print("===================================================")

    t_data = [0.0, 10.0, 15.0, 22.0, 25.0]
    v_data = [0.0, 250.0, 350.0, 655.0, 890.0]
    t_eval = 18.0
    
    # --- Newton ---
    print("\n### 1. INTERPOLACIÓN DE NEWTON ###")
    coeficientes_newton, tabla_dd = diferencias_divididas(t_data, v_data)
    pol_newton = generar_polinomio_newton(t_data, coeficientes_newton)
    
    df_newton = generar_tabla_newton(t_data, tabla_dd)
    print("\n[Tabla de Diferencias Divididas (Newton)]")
    print(df_newton.round(6))
    
    prediccion_newton = evaluar_polinomio_test(pol_newton, t_eval)
    print(f"\nPolinomio simbólico P(t):\n{pol_newton}")
    print(f"\nPREDICCIÓN NEWTON en t={t_eval}: v({t_eval}) ≈ {prediccion_newton:.4f} m/s")
    print("-" * 50)

    # --- Lagrange ---
    print("\n### 2. INTERPOLACIÓN DE LAGRANGE ###")
    pol_lagrange = calcular_polinomio_lagrange(t_data, v_data)
    
    df_lagrange = generar_tabla_lagrange(t_data, v_data, t_eval)
    print("\n[Tabla de Desglose de Polinomios Base Li(x)]")
    print(df_lagrange)
    
    prediccion_lagrange = df_lagrange[f'Y_i * L_i({t_eval:.6f})'].sum()
    print(f"\nPolinomio simbólico P(t):\n{pol_lagrange}")
    print(f"PREDICCIÓN LAGRANGE en t={t_eval}: v({t_eval}) ≈ {prediccion_lagrange:.4f} m/s")
    print("-" * 50)

    # --- Spline cúbico natural ---
    print("\n### 3. TRAZADORES CÚBICOS NATURALES ###")
    try:
        f_spline, df_coeficientes = calcular_spline_cubico_natural(t_data, v_data)
        
        print("\n[Tabla de Coeficientes a_i, b_i, c_i, d_i]")
        print(df_coeficientes.drop(columns=["Ecuacion S_i(x)"]).round(6))

        print("\nPolinomios segmentados (Ecuación S_i(x)):")
        for index, row in df_coeficientes.iterrows():
            print(f"Segmento {row['Intervalo']}: S(x) = {row['Ecuacion S_i(x)']}")

        prediccion_spline = f_spline(t_eval)
        print(f"\nPREDICCIÓN SPLINE en t={t_eval}: v({t_eval}) ≈ {prediccion_spline:.4f} m/s")
        
    except ValueError as e:
        print(f"Error al calcular Spline: {e}")
    print("-" * 50)

    # --- Hermite ---
    print("\n### 4. INTERPOLACIÓN DE HERMITE (EJEMPLO F(1.5)) ###")
    x_hermite = [1.3, 1.6, 1.9]
    y_hermite = [0.620086, 0.455402, 0.288186]
    y_prime_hermite = [-0.522023, -0.569895, -0.581157]
    x_eval_hermite = 1.5
    
    try:
        coef, Z, Q = div_difference_hermite(x_hermite, y_hermite, y_prime_hermite)
        
        df_hermite = obtener_tabla_hermite_pandas(Z, Q)
        print("\n[Tabla completa de diferencias divididas de Hermite]")
        print(df_hermite)

        polinomio_hermite = generar_polinomio_hermite(coef, Z, var)
        resultado_numerico = evaluar_hermite(x_eval_hermite, coef, Z)
        
        print(f"\nPolinomio simbólico H(x):\n{polinomio_hermite}")
        print(f"\nPREDICCIÓN HERMITE en x={x_eval_hermite}: H({x_eval_hermite}) ≈ {resultado_numerico:.8f}")

    except ValueError as e:
        print(f"Error en Hermite: {e}")

    print("===================================================")