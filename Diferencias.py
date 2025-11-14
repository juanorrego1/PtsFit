import numpy as np
import sympy as sym
import pandas as pd
# Importación conflictiva eliminada
import matplotlib.pyplot as plt

class Diferencia_Numerica:
    def __init__(self, x, y, funcion_real=None):
        """
        Inicializa la clase con los valores de x, y.
        """
        self.x = np.array(x)
        self.y = np.array(y)
        
        if len(self.x) < 2:
            raise ValueError("Se requieren al menos dos puntos para el cálculo.")
            
        self.h = self.x[1] - self.x[0]
        self.funcion_real = funcion_real

    def adelante(self):
        """
        Calcula la derivada hacia adelante.
        """
        derivada_y = (self.y[1:] - self.y[:-1]) / self.h
        
        # 2. FÓRMULA GENERAL Y VALORES
        # *** FÓRMULA FINAL: CADENA CRUDA (r"...") ***
        formula_str = r"f'_i \approx \frac{f_{i+1} - f_i}{h}"
        
        # 3. DATAFRAME AUXILIAR (Se mantiene)
        df_aux = pd.DataFrame({
            'x_i': np.round(self.x[:-1], 6),
            'x_i+1': np.round(self.x[1:], 6),
            'f(x_i)': np.round(self.y[:-1], 6),
            'f(x_i+1)': np.round(self.y[1:], 6),
            'Derivada f\'(x_i)': np.round(derivada_y, 8)
        })
        
        return derivada_y, formula_str, df_aux

    def atras(self):
        """
        Calcula la derivada hacia atrás.
        """
        derivada_y = (self.y[1:] - self.y[:-1]) / self.h 
        
        # 2. FÓRMULA GENERAL Y VALORES
        # *** FÓRMULA FINAL: CADENA CRUDA (r"...") ***
        formula_str = r"f'_i \approx \frac{f_i - f_{i-1}}{h}"

        # 3. DATAFRAME AUXILIAR (Se mantiene)
        df_aux = pd.DataFrame({
            'x_i-1': np.round(self.x[:-1], 6),
            'x_i': np.round(self.x[1:], 6), 
            'f(x_i-1)': np.round(self.y[:-1], 6),
            'f(x_i)': np.round(self.y[1:], 6),
            'Derivada f\'(x_i)': np.round(derivada_y, 8)
        })
        
        return derivada_y, formula_str, df_aux

    def centrado(self):
        """
        Calcula la derivada centrada.
        """
        derivada_y = (self.y[2:] - self.y[:-2]) / (2 * self.h)
        
        # 2. FÓRMULA GENERAL Y VALORES
        # *** FÓRMULA FINAL: CADENA CRUDA (r"...") ***
        formula_str = r"f'_i \approx \frac{f_{i+1} - f_{i-1}}{2h}"

        # 3. DATAFRAME AUXILIAR (Se mantiene)
        df_aux = pd.DataFrame({
            'x_i-1': np.round(self.x[:-2], 6),
            'x_i': np.round(self.x[1:-1], 6), 
            'x_i+1': np.round(self.x[2:], 6),
            'f(x_i-1)': np.round(self.y[:-2], 6),
            'f(x_i+1)': np.round(self.y[2:], 6),
            'Derivada f\'(x_i)': np.round(derivada_y, 8)
        })
        
        return derivada_y, formula_str, df_aux
    
if __name__ == "__main__":
    # CÓDIGO DE PRUEBA
    x = np.linspace(0, 2 * np.pi, 10) 
    y = np.cos(x)
    
    diferencia = Diferencia_Numerica(x, y)

    derivada_ad, formula_ad, df_ad = diferencia.adelante()
    print(f"Fórmula adelante: {formula_ad}")

    derivada_at, formula_at, df_at = diferencia.atras()
    print(f"Fórmula atrás: {formula_at}")

    derivada_ce, formula_ce, df_ce = diferencia.centrado()
    print(f"Fórmula centrada: {formula_ce}")