import sys
import pandas as pd
import os
import numpy as np
import sympy as sym
from io import BytesIO
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QMessageBox, QVBoxLayout, QLabel, QWidget, 
    QSizePolicy, QDialog, QTableWidget, QTableWidgetItem, QPushButton, QFileDialog, QHBoxLayout,
    QComboBox, QTableView # Añadidos para compatibilidad, aunque DataTableWindow usa QTableWidget
)
from PyQt5.QtCore import Qt, QSize
from PyQt5.QtGui import QPixmap, QIcon, QStandardItemModel, QStandardItem
from PyQt5 import uic
import matplotlib.pyplot as plt
import matplotlib
matplotlib.use('Qt5Agg')
from matplotlib.backends.backend_qtagg import FigureCanvas
from matplotlib.backends.backend_qtagg import NavigationToolbar2QT as NavigationToolbar
from matplotlib.figure import Figure
from scipy.interpolate import CubicSpline

# Asegúrate de que estos módulos existen
from Tablas import create_table_function, import_table_function
from Interpoladores import (
    diferencias_divididas, generar_polinomio_newton, obtener_funcion_numerica, 
    generar_tabla_newton, calcular_polinomio_lagrange, generar_tabla_lagrange, 
    calcular_spline_cubico_natural,
    div_difference_hermite, generar_polinomio_hermite, evaluar_hermite, obtener_tabla_hermite_pandas
)

# IMPORTANTE: Se asume que tu archivo de clase se llama 'metodos_integracion.py'
from Integradores import Integradores 
from Diferencias import Diferencia_Numerica

# Constante de la aplicación
Acerca_de_index = 4 

class ScientificApp(QMainWindow):
    
    # ----------------------------------------------------
    ## I. Inicialización de la Aplicación (Setup Principal)
    # ----------------------------------------------------
    
    def __init__(self):
        super().__init__()
        uic.loadUi("GUI.ui", self)

        try:
            self.setWindowIcon(QIcon("Icono.png"))
        except Exception as e:
            print(f"Error al cargar el icono: {e}")

        icon_path = ""
        
        # --- Índices de Pestañas ---
        # 0: Datos, 1: Interpolacion, 2: Integracion Numérica, 4: Acerca de
        self.INTERPOLACION_INDEX = 1
        self.INTEGRACION_INDEX = 2 
        self.DIFERENCIAS_INDEX = 3
        
        # DataFrames de la aplicación (almacenamiento de datos y resultados auxiliares)
        self.df_datos = pd.DataFrame(columns=["X", "Y"])
        self.df_newton_dd = pd.DataFrame()
        self.df_lagrange_Li = pd.DataFrame()
        self.df_spline_coef = pd.DataFrame()
        self.df_hermite_dd = pd.DataFrame()
        self.df_integracion_aux = pd.DataFrame() 
        self.df_diferencias_aux = pd.DataFrame()

        # Configuración inicial
        self.setup_connections()
        self.setup_matplotlib_widget()
        self.setup_tabs() 
        self.setup_about_tab() 

        # Iniciar en la pestaña "Acerca de"
        self.tabWidget.setCurrentIndex(Acerca_de_index)
        
    def setup_connections(self):
        """Conexión de los botones a sus handlers."""
        self.Crear.clicked.connect(self.handle_create_table)
        self.Importar.clicked.connect(self.handle_import_table)
        self.Editar.clicked.connect(self.handle_edit_table)
        self.Limpiar.clicked.connect(self.clear_dataframe)
        self.Info.clicked.connect(self.abrir_manual_usuario)
        
        # Conexiones de Interpolación
        self.Procesar.clicked.connect(self.process_interpolation)
        self.TT.clicked.connect(self.handle_show_results_table) # Conexión para mostrar tablas auxiliares
        
        # Conexiones de Integración Numérica
        self.Procesar_2.clicked.connect(self.process_integration) # Conexión para procesar integración

        # Conexion de Diferencias
        self.Procesar_3.clicked.connect(self.process_diferencias) # Conexión para procesar diferencias
        
        # Manejo de cambio de pestaña (para activar/desactivar TT)
        self.tabWidget.currentChanged.connect(self.handle_tab_change)

    def handle_tab_change(self, index):
        """Maneja el cambio de pestaña para activar/desactivar el botón TT."""
        is_interpolation_tab = (index == self.INTERPOLACION_INDEX)
        is_integration_tab = (index == self.INTEGRACION_INDEX)
        is_diferencias_tab = (index == self.DIFERENCIAS_INDEX)
    
        self.TT.setEnabled(
            is_interpolation_tab or 
            (
                is_integration_tab and 
                not self.df_integracion_aux.empty and 
                hasattr(self, 'metodo_actual_integracion') and 
                "Romberg" in self.metodo_actual_integracion
            ) or
            (is_diferencias_tab and not self.df_diferencias_aux.empty) 
        )
    
    # Limpiar resultados al cambiar a pestañas que no son de cálculo (opcional)
        if index != self.INTERPOLACION_INDEX and index != self.INTEGRACION_INDEX and index != self.DIFERENCIAS_INDEX:
            self.clear_results()
            self.clear_interpolation_results()
            self.clear_integration_results()
            self.clear_diferencias_results()

        icon_path = "!.png"

        ICON_SIZE = QSize(24, 24)

        if os.path.exists(icon_path):
            self.Info.setIcon(QIcon(icon_path))
            self.Info.setIconSize(ICON_SIZE) 
            self.Info.setText("")

        else:
            # Si el ícono no se encuentra, al menos asegurar que el texto sea claro
            self.Info.setText("Info !") 
            QMessageBox.warning(None, "Icono no encontrado", f"El archivo de icono '{icon_path}' no se encontró.")


    def setup_tabs(self):
        """Deshabilita todas las pestañas excepto 'Tabla' (0) y 'Acerca de' (4) al inicio."""
        for i in range(self.tabWidget.count()):
            is_enabled = (i == 0) or (i == Acerca_de_index)
            self.tabWidget.setTabEnabled(i, is_enabled) 

    def enable_all_tabs(self):
        """Habilita todas las pestañas (se llama después de cargar datos)."""
        for i in range(self.tabWidget.count()):
            self.tabWidget.setTabEnabled(i, True)
            
    def setup_about_tab(self):
        """Configura la imagen de logo en la pestaña Acerca de (label_logoutp)."""
        pixmap = QPixmap("Logo_UTP.png")
        if pixmap.isNull():
            print("Error: No se pudo cargar la imagen 'Logo_UTP.png'.")
            return
            
        target_size = QSize(300, 300)
        scaled_pixmap = pixmap.scaled(
            target_size,
            Qt.KeepAspectRatio,
            Qt.SmoothTransformation
        )
    
        self.label_logoutp.setPixmap(scaled_pixmap)
        self.label_logoutp.adjustSize()
        self.label_logoutp.setAlignment(Qt.AlignCenter)

        IMAGE_GI_PATH = "gseea.png" 
    
        pixmap_gi = QPixmap(IMAGE_GI_PATH)
    
        if pixmap_gi.isNull():
            print(f"Error: No se pudo cargar la imagen '{IMAGE_GI_PATH}'.")
            return
        
        # Puedes usar un tamaño diferente si lo necesitas, o el mismo que el logo UTP
        target_size_gi = QSize(300, 300) 
    
        scaled_pixmap_gi = pixmap_gi.scaled(
            target_size_gi,
            Qt.KeepAspectRatio,
            Qt.SmoothTransformation
        )
    
        # Asignar la imagen a la etiqueta self.GI
        self.GI.setPixmap(scaled_pixmap_gi)
        self.GI.adjustSize()
        self.GI.setAlignment(Qt.AlignCenter)
        
    def show_about(self):
        """Muestra la pestaña 'Acerca de'."""
        self.tabWidget.setCurrentIndex(Acerca_de_index)

# ----------------------------------------------------
## II. Utilidades Gráficas (Plotting y LaTeX)
# ----------------------------------------------------
    
    def setup_matplotlib_widget(self):
        """
        Configura el QWidget 'Grafica' para contener el lienzo de Matplotlib
        y su barra de navegación.
        """
        self.figure = Figure(figsize= (5, 4), dpi=100)
        self.canvas = FigureCanvas(self.figure)
        self.toolbar = NavigationToolbar(self.canvas, self.Grafica)

        layout = QVBoxLayout(self.Grafica)
        layout.addWidget(self.toolbar)
        layout.addWidget(self.canvas)

        self.ax = self.figure.add_subplot(111)
        self.ax.grid(True)
        self.canvas.draw()
        self.Grafica.setLayout(layout)

    def clear_results(self):
        """Limpia el área de gráfico."""
        try:
            self.ax.clear()
            self.ax.grid(True)
            self.canvas.draw()
        except AttributeError:
            pass

    def plot_interpolation(self, x_data, y_data, f_interpolador, x_eval=None, y_eval=None, titulo ="Grafico de Interpolacion"):
        """Dibuja el polinomio y los puntos en el canvas de Matplotlib"""
        ax = self.ax

        x_min, x_max = min(x_data), max(x_data)
        x_range = x_max - x_min
        x_plot = np.linspace(x_min - x_range*0.1, x_max + x_range*0.1, 500)

        y_plot = [f_interpolador(x) for x in x_plot]

        ax.clear()
        ax.grid(True)
        ax.plot(x_data, y_data, "o", label= "Datos dados", markersize=7)
        ax.plot(x_plot, y_plot, "-", label= "Polinomio Interpolador", linewidth=2)

        if x_eval is not None and y_eval is not None:
            ax.plot(x_eval, y_eval, "X", color="red", markersize=12, label=f"Punto Evaluado({x_eval},{y_eval:.4f})")
            ax.axvline(x=x_eval, color="r", linestyle="--", linewidth=0.5)
            ax.axhline(y=y_eval, color="r", linestyle="--", linewidth=0.5)

        ax.set_title(titulo)
        ax.legend()
        self.canvas.draw()

    def plot_integration(self, x_data, y_data, method_type, titulo="Gráfico de Integración Numérica"):
        """
        Dibuja el gráfico de la función discreta y la aproximación (Riemann, Trapecio, Simpson, Romberg),
        incluyendo rectángulos de división de fondo para visualizar los subintervalos.
        """
        ax = self.ax
        ax.clear()
        ax.grid(True)
    
        n = len(x_data)
    
        # 1. Graficar la función original (unión de puntos)
        ax.plot(x_data, y_data, "o", label="Puntos de Datos", markersize=7, color='black', zorder=5)
        ax.plot(x_data, y_data, "--", label="Función Discreta", color='darkgray', alpha=1.0, linewidth=1.5, zorder=6)

        # Determinar altura máxima para las líneas de división (si y_data son positivos)
        max_y = max(y_data) if y_data and max(y_data) > 0 else 1.0 

        # 2. Iterar sobre los intervalos para dibujar las geometrías y los divisores
        for i in range(n - 1):
            x_i, y_i = x_data[i], y_data[i]
            x_i_plus_1, y_i_plus_1 = x_data[i+1], y_data[i+1]
        
            # --- RECTÁNGULOS DE DIVISIÓN (FONDO) ---
        
            # Lados verticales del intervalo
            ax.plot([x_i, x_i], [0, max_y], color='red', linestyle=':', linewidth=1,alpha=1.0, zorder=1)
        
            # El último rectángulo (x_{i+1}) cierra el eje Y si es necesario
            if i == n - 2:
                ax.plot([x_i_plus_1, x_i_plus_1], [0, max_y], color='lightgray', linestyle=':', linewidth=1, zorder=1)
            # ---------------------------------------------


            # --- RIEMANN IZQUIERDA ---
            if "izquierda" in method_type:
                height = y_i
            
                # Dibujar rectángulo (Área sombreada)
                ax.fill_between([x_i, x_i_plus_1], 0, height, facecolor='lightsalmon', alpha=0.6, zorder=2)
             # Dibujar bordes (rectángulo completo)
                rect_x = [x_i, x_i_plus_1, x_i_plus_1, x_i, x_i]
                rect_y = [0, 0, height, height, 0]
                ax.plot(rect_x, rect_y, color='orangered', linewidth=1.5, zorder=3)
                # Resaltar punto que define la altura
                ax.plot(x_i, y_i, 'o', color='orangered', markersize=8, zorder=4)
                if i == 0: ax.plot([], [], color='orangered', alpha=0.6, linewidth=10, label="Riemann Izquierda (Rectángulos)")

            # --- RIEMANN DERECHA ---
            elif "derecha" in method_type:
                height = y_i_plus_1
            
                # Dibujar rectángulo (Área sombreada)
                ax.fill_between([x_i, x_i_plus_1], 0, height, facecolor='lightgreen', alpha=0.6, zorder=2)
                # Dibujar bordes
                rect_x = [x_i, x_i_plus_1, x_i_plus_1, x_i, x_i]
                rect_y = [0, 0, height, height, 0]
                ax.plot(rect_x, rect_y, color='darkgreen', linewidth=1.5, zorder=3)
                # Resaltar punto que define la altura
                ax.plot(x_i_plus_1, y_i_plus_1, 'o', color='darkgreen', markersize=8, zorder=4)
                if i == 0: ax.plot([], [], color='darkgreen', alpha=0.6, linewidth=10, label="Riemann Derecha (Rectángulos)")

            # --- RIEMANN CENTRO ---
            elif "centro" in method_type:
                mid_x = (x_i + x_i_plus_1) / 2
                # Asumimos interpolación lineal para el punto medio
                mid_y = (y_i + y_i_plus_1) / 2 
                height = mid_y
            
                # Dibujar rectángulo (Área sombreada)
                ax.fill_between([x_i, x_i_plus_1], 0, height, facecolor='lightblue', alpha=0.6, zorder=2)
                # Dibujar bordes
                rect_x = [x_i, x_i_plus_1, x_i_plus_1, x_i, x_i]
                rect_y = [0, 0, height, height, 0]
                ax.plot(rect_x, rect_y, color='darkblue', linewidth=1.5, zorder=3)
                # Resaltar punto que define la altura (punto medio estimado)
                ax.plot(mid_x, mid_y, 'v', color='darkblue', markersize=8, zorder=4)
                if i == 0: ax.plot([], [], color='darkblue', alpha=0.6, linewidth=10, label="Riemann Centro (Rectángulos)")
        
            # --- REGLA DEL TRAPECIO ---
            elif "trapecio" in method_type:
            
                fill_color = 'wheat'
                edge_color = 'saddlebrown'
            
                # Coordenadas del trapecio en este intervalo [x_i, x_{i+1}]
                x_trap = [x_i, x_i_plus_1, x_i_plus_1, x_i]
                y_trap = [y_i, y_i_plus_1, 0, 0] 
            
                # 1. Dibujar el área sombreada del trapecio como un polígono cerrado (Polygon)
                ax.fill(x_trap, y_trap, 
                        facecolor=fill_color, 
                        alpha=0.6, 
                        edgecolor=edge_color, 
                        linewidth=1.5,
                        zorder=3) # Zorder 3: Encima de las divisiones de fondo
                    
                # 2. Resaltar la línea SECANTE (lado superior del trapecio)
                ax.plot([x_i, x_i_plus_1], [y_i, y_i_plus_1], 
                        color='darkgreen', 
                        linewidth=2.5, 
                        linestyle='-', 
                        zorder=4)
            
                # 3. Marcar los puntos usados
                ax.plot([x_i, x_i_plus_1], [y_i, y_i_plus_1], 
                        'o', color='darkgreen', markersize=7, zorder=5)
            
                if i == 0: 
                    ax.plot([], [], color=edge_color, alpha=0.6, linewidth=10, label="Regla del Trapecio (Aproximación)")


        # --- MÉTODO DE ROMBERG (Área Total Interpolada) ---
        if "Romberg" in method_type:
            try:
                # 1. Generar puntos para la curva interpolada suave
                x_plot = np.linspace(x_data[0], x_data[-1], 500)
                cs = CubicSpline(x_data, y_data, bc_type='natural')
                y_plot = cs(x_plot)

                # 2. Graficar el área sombreada usando la curva interpolada
                ax.fill_between(x_plot, 0, y_plot, color='purple', alpha=0.3, zorder=5) 
            
                # 3. Graficar la curva ajustada para resaltarla
                ax.plot(x_plot, y_plot, '-', label="Curva Interpolada (Base Romberg)", 
                                linewidth=2, color='indigo', alpha=0.8, zorder=7)
            
            # 4. Leyenda
                ax.plot([], [], color='purple', alpha=0.5, linewidth=10, label="Método de Romberg (Área Interpolada)")
            
            except Exception as e:
                QMessageBox.warning(self, "Error de Plotting", f"No se pudo plotear Romberg: {e}. Se mostrará solo la función discreta.")


        # --- REGLA DE SIMPSON (Área Total Interpolada) ---
        if "Simpson" in method_type:
            # Simpson requiere al menos 3 puntos (2 segmentos) y un número PAR de segmentos
            n_puntos = len(x_data)
            if n_puntos >= 3 and (n_puntos - 1) % 2 == 0:
                try:
                    # 1. Ajustar la curva de aproximación (Simulación parabólica)
                    x_plot = np.linspace(x_data[0], x_data[-1], 500)
                    cs = CubicSpline(x_data, y_data, bc_type='natural')
                    y_plot = cs(x_plot)

                    # 2. Graficar el área sombreada (Relleno)
                    ax.fill_between(x_plot, 0, y_plot, color='skyblue', alpha=0.4, zorder=5) 
                
                    # 3. Graficar la curva ajustada (Línea de aproximación)
                    ax.plot(x_plot, y_plot, '-', label="Parábolas (Simulación Simpson)", 
                                    linewidth=3, color='indigo', alpha=0.8, zorder=7) 

                    # 4. Resaltar los puntos clave de la segmentación (cada 2 segmentos)
                    for i in range(0, n_puntos, 2):
                        ax.plot(x_data[i], y_data[i], 's', color='indigo', markersize=8, zorder=8)
                    
                    # 5. Leyenda
                    ax.plot([], [], color='indigo', alpha=0.5, linewidth=10, label="Regla de Simpson (Área Parabólica)")
                
                except Exception as e:
                    QMessageBox.warning(self, "Error de Plotting", f"No se pudo plotear Simpson: {e}. Se mostrará solo la función.")
        
            else:
                QMessageBox.warning(self, "Datos Insuficientes", "La Regla de Simpson requiere un número par de subintervalos (número impar de puntos).")

        ax.set_title(titulo)
        ax.legend()
        self.canvas.draw()

    def plot_diferencias(self, x_data, y_data, metodo_seleccionado, derivada_values):
        """
        Grafica ÚNICAMENTE el método de Diferenciación Numérica seleccionado.
        (Usa self.ax, consistente con plot_interpolation).
        """

        # 1. Referenciar los ejes del canvas
        if not hasattr(self, 'ax') or self.ax is None:
            QMessageBox.critical(self, "Error de Gráfico", "El objeto Matplotlib 'self.ax' no está inicializado.")
            return
            
        ax = self.ax
        ax.clear() # Limpiar los ejes
        
        # 2. Obtener los ejes X correctos basados en el método seleccionado
        if "hacia adelante" in metodo_seleccionado.lower():
            x_plot = x_data[:-1]
            label = "Diferencia Adelante"
            color = 'blue'
        elif "hacia atras" in metodo_seleccionado.lower():
            x_plot = x_data[1:]
            label = "Diferencia Atrás"
            color = 'orange'
        elif "centrada" in metodo_seleccionado.lower():
            x_plot = x_data[1:-1]
            label = "Diferencia Centrada"
            color = 'green'
        else:
            QMessageBox.warning(self, "Gráfico", "Método de diferenciación no reconocido para graficar.")
            self.canvas.draw()
            return

        try:
            # 3. Graficar el método seleccionado
            ax.plot( 
                x_plot, 
                derivada_values, 
                label=label, 
                linestyle='-', 
                color=color, 
                linewidth=3
            )

            # 4. Intentar graficar la Derivada Real (solo para referencia)
            diferenciador = Diferencia_Numerica(x_data, y_data) # Instanciar solo para acceder a funcion_real
            if diferenciador.funcion_real:
                x_eval = np.linspace(x_data.min(), x_data.max(), 100)
                # Obtener la expresión de la derivada simbólica
                derivada_real_expr = sym.diff(diferenciador.funcion_real, sym.Symbol('x'))
                # Evaluar numéricamente
                derivada_real = sym.lambdify(sym.Symbol('x'), derivada_real_expr, 'numpy')(x_eval)
                ax.plot(x_eval, derivada_real, label="Derivada Real", linestyle="--", color="red", linewidth=1.0)
            
            # 5. Configuración final
            ax.set_title(f"Resultado: {label}")
            ax.set_xlabel("Eje X")
            ax.set_ylabel("Derivada f'(x)")
            ax.legend()
            ax.grid(True, linestyle=':', alpha=0.6)
            self.canvas.draw() 
            
        except Exception as e:
            QMessageBox.critical(self, "Error de Ploteo", f"No se pudo generar la gráfica: {e}")
        
    def render_latex_to_label(self, formula_expr, label_widget):
        """Convierte una expresión simbólica o string LaTeX a una imagen y la muestra en label_widget."""
        current_backend = matplotlib.get_backend()
        matplotlib.use('Agg')
        
        if isinstance(formula_expr, str):
            latex_expr = formula_expr 
        else:
            try:
                latex_expr=sym.latex(formula_expr) 
            except Exception:
                latex_expr = str(formula_expr) 

        try:
            fig = plt.figure(figsize=(12, 1.5))
            ax = fig.add_subplot(111)
            ax.axis("off")

            ax.text(
                0.5,0.5,
                f"${latex_expr}$",
                fontsize=20,
                ha= "center", va="center",
                transform=ax.transAxes
            )

            buf= BytesIO()
            plt.savefig(buf, format="png", bbox_inches="tight", transparent=True)
            plt.close(fig)

            pixmap = QPixmap()
            pixmap.loadFromData(buf.getvalue(), "png")

            # Usa el argumento label_widget
            label_widget.setPixmap(pixmap) 
            label_widget.setAlignment(Qt.AlignCenter)

        except Exception as e:
            QMessageBox.critical(self, "Error de Renderizado", f"No se pudo renderizar la ecuación: {e}")

        finally:
            matplotlib.use(current_backend)

# ----------------------------------------------------
## III. Gestión de Datos de Entrada (Tabla Principal)
# ----------------------------------------------------

    def clear_dataframe(self):
        """Limpiar el DataFrame princiapl, reinicia los resultados"""
        self.df_datos = pd.DataFrame(columns=["X", "Y"])
        # Limpieza de DataFrames auxiliares
        self.df_newton_dd = pd.DataFrame()
        self.df_lagrange_Li = pd.DataFrame()
        self.df_spline_coef = pd.DataFrame()
        self.df_hermite_dd = pd.DataFrame()
        self.df_integracion_aux = pd.DataFrame()
        self.df_diferencias_aux = pd.DataFrame()
        

        self.clear_results()
        self.clear_interpolation_results()
        self.clear_integration_results()
        self.clear_diferencias_results()

        self.display_dataframe()

        QMessageBox.information(self, "Limpieza completada", "El DataFrame de datos y resultados han sido borrados.")

    def clear_interpolation_results(self):
        """Limpia los resultados de la pestaña de Interpolación."""
        self.Polinomio.setPixmap(QPixmap())
        self.Polinomio.setText("Fórmula / Suma Ponderada (Polinomio)")
        self.Resultado.setText("Resultado ≈ ...")

    def clear_integration_results(self):
        """Limpia los resultados (fórmula y valor) de la pestaña de Integración."""
        
        # Limpia el valor (Resultado_2)
        if hasattr(self, 'Resultado_2'):
            self.Resultado_2.setText("")
        
        # Limpia la fórmula LaTeX (Polinomio)
        if hasattr(self, 'Polinomio'):
            self.Polinomio.setPixmap(QPixmap())
            self.Polinomio.setText("") 
        
        # Limpia el DataFrame auxiliar de resultados
        self.df_integracion_aux = pd.DataFrame()

    def clear_diferencias_results(self):
        """Limpia los resultados de la pestaña de Diferencias Numéricas."""
        from PyQt5.QtGui import QPixmap
        
        # Limpieza explícita del QLabel para eliminar cualquier imagen previa (QPixmap)
        self.Polinomio.setPixmap(QPixmap())
        
        self.Polinomio.setText("Fórmula aquí (LaTeX)")
        self.Resultado.setText("Resultado:")
        self.df_diferencias_aux = pd.DataFrame()
    
    def get_data_from_dataframe(self):
        """Extrae los datos X e Y del DataFrame principal, incluyendo Y' si existe."""
        if self.df_datos.empty:
            QMessageBox.warning(self, "Error de Datos", "Por favor, cargue una tabla de datos (X, Y).")
            return None, None, None
        
        try:
            x_data = self.df_datos['X'].astype(float).to_numpy().tolist()
            y_data = self.df_datos['Y'].astype(float).to_numpy().tolist()
            # La columna Y' (derivadas) es opcional para Hermite
            y_prime_data = self.df_datos['Y\''].astype(float).to_numpy().tolist() if 'Y\'' in self.df_datos.columns else None
            return x_data, y_data, y_prime_data 
        
        except ValueError as e:
            QMessageBox.critical(self, "Error de Conversión", f"Los datos no son números válidos en la columna: {e}")
            return None, None, None
            
    def handle_create_table(self):
        """Maneja el evento de creación de nueva tabla."""
        new_df = create_table_function(self)
        if not new_df.empty:
            self.df_datos = new_df
            self.display_dataframe()
        elif self.df_datos.empty:
            self.display_dataframe()

    def handle_import_table(self):
        """Maneja el evento de importación de tabla desde archivo."""
        imported_df = import_table_function(self)
        if not imported_df.empty:
            self.df_datos = imported_df
            self.display_dataframe()
        elif self.df_datos.empty: 
            self.display_dataframe()

    def handle_edit_table(self):
        """Maneja el evento de edición de tabla."""
        if self.df_datos.empty:
            QMessageBox.warning(self, "Advertencia", "No hay datos para editar.")
            return
        
        new_df= create_table_function(self, initial_df=self.df_datos)
        if not new_df.empty:
            self.df_datos = new_df
            self.display_dataframe()

    def display_dataframe(self):
        """Muestra el DataFrame actual como una tabla HTML en Tabla_Contenedor."""
        
        # 1. Limpiar el contenido anterior
        if self.Tabla_Contenedor.layout():
            while self.Tabla_Contenedor.layout().count():
                child = self.Tabla_Contenedor.layout().takeAt(0)
                if child.widget():
                    child.widget().deleteLater()
        else:
            self.Tabla_Contenedor.setLayout(QVBoxLayout())

        if not self.df_datos.empty:
            df_display = self.df_datos.sort_values(by='X')
            
            # Formatear el DataFrame como tabla HTML
            html_table = f"""
            <style>
                table {{width: 100%; border-collapse: collapse; font-size: 15px;}}
                th, td {{border: 1px solid black; padding: 25px; text-align: center; min-width: 150px;}}
                th {{background-color: #f2f2f2;}}
            </style>
            {df_display.to_html(index=False, classes='table table-striped', justify='center', float_format='%.6f')}
            """
            
            # 2. Crear y configurar QLabel para la tabla
            tabla_label = QLabel()
            tabla_label.setText(html_table)
            tabla_label.setAlignment(Qt.AlignCenter | Qt.AlignTop)
            tabla_label.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
            
            # 3. Añadir el QLabel al layout
            self.Tabla_Contenedor.layout().addWidget(tabla_label)
            
            self.enable_all_tabs()
            self.tabWidget.setCurrentIndex(0) # Mueve a la pestaña de Datos

            try:
                max_x = df_display['X'].astype(float).max()
                min_x = df_display['X'].astype(float).min()

                self.Punto.setMaximum(max_x)
                self.Punto.setMinimum(min_x)
            

            except Exception as e:
                print(f"Advertencia: No se pudo establecer el rango de evaluacion {e}")


        else:
            # Si no hay datos, mostrar un mensaje de error
            error_label = QLabel("No hay datos cargados (DataFrame vacío).\nUse 'Crear' o 'Importar'.")
            error_label.setAlignment(Qt.AlignCenter)
            error_label.setStyleSheet("QLabel {color: red; padding: 20px;}")
            
            self.Tabla_Contenedor.layout().addWidget(error_label)
            
            self.setup_tabs() 
            self.tabWidget.setCurrentIndex(Acerca_de_index)

            self.Punto.setMaximum(9999.0)
            self.Punto.setMinimum(-9999.0)


# ----------------------------------------------------
## IV. Lógica de Interpolación (Métodos Numéricos)
# ----------------------------------------------------
    
    def process_interpolation(self):
        """Función principal que se ejecuta al presionar "Procesar"."""
        x_data, y_data, y_prime_data = self.get_data_from_dataframe()
        if x_data is None:
            return
        
        metodo_seleccionado = self.Selector.currentText()
        punto_a_evaluar = self.Punto.value()

        self.clear_results()
        self.clear_interpolation_results() # Limpia resultados de Interpolación

        try:
            # Resetear DataFrames de resultados auxiliares
            self.df_newton_dd = pd.DataFrame()
            self.df_lagrange_Li = pd.DataFrame()
            self.df_spline_coef = pd.DataFrame()
            self.df_hermite_dd = pd.DataFrame()
            self.df_integracion_aux = pd.DataFrame() # Asegura que esté limpio

            if metodo_seleccionado == "Interpolacion de Newton":
                self.run_newton_interpolation(x_data, y_data, punto_a_evaluar)
            elif metodo_seleccionado == "Interpolacion de Lagrange":
                self.run_lagrange_interpolation(x_data, y_data, punto_a_evaluar)
            elif metodo_seleccionado == "Trazadores cubicos naturales":
                self.run_spline_interpolation(x_data, y_data, punto_a_evaluar)
            elif metodo_seleccionado == "Interpolacion de Hermite":
                self.run_hermite_interpolation(x_data, y_data, y_prime_data, punto_a_evaluar)
        
            else:
                QMessageBox.warning(self, "Método No Activo", f"El método '{metodo_seleccionado}' aún no está activo.")

        except Exception as e:
            QMessageBox.critical(self, "Error de Cálculo", f"Ocurrió un error en el método de cálculo: {e}")

    def run_newton_interpolation(self, x_data, y_data, x_eval):
        """Ejecuta la lógica de Newton."""
        coeficientes, tabla_dd = diferencias_divididas(x_data, y_data)
        polinomio_simbolico = generar_polinomio_newton(x_data, coeficientes)
        f_numerica = obtener_funcion_numerica(polinomio_simbolico)
        y_eval = f_numerica(x_eval)

        self.df_newton_dd = generar_tabla_newton(x_data, tabla_dd)
        self.render_latex_to_label(polinomio_simbolico, self.Polinomio) # Se pasa self.Polinomio
        resultado_texto = f"P({x_eval}) ≈ {y_eval:.6f}"
        self.Resultado.setText(f'<span style="font-size:18pt; color:#00557f; font-weight:bold;">{resultado_texto}</span>')
        self.plot_interpolation(x_data, y_data, f_numerica, x_eval, y_eval, f"Newton - P({x_eval})≈{y_eval:.4f}")

    def run_lagrange_interpolation(self, x_data, y_data, x_eval):
        """Ejecuta la lógica de Lagrange."""
        polinomio_simbolico = calcular_polinomio_lagrange(x_data, y_data)
        f_numerica= obtener_funcion_numerica(polinomio_simbolico)
        y_eval = f_numerica(x_eval)

        self.df_lagrange_Li = generar_tabla_lagrange(x_data, y_data, x_eval)

        self.render_latex_to_label(polinomio_simbolico, self.Polinomio) # Se pasa self.Polinomio
        resultado_texto = f"P({x_eval}) ≈ {y_eval:.6f}"
        self.Resultado.setText(f'<span style="font-size:18pt; color:#00557f; font-weight:bold;">{resultado_texto}</span>')
        self.plot_interpolation(x_data, y_data, f_numerica, x_eval, y_eval, f"Lagrange - P({x_eval})≈{y_eval:.4f}")

    def run_hermite_interpolation(self, x_data, y_data, y_prime_data, x_eval):
        """Ejecuta la lógica de Hermite."""
        if y_prime_data is None:
            QMessageBox.warning(self, "Error de Datos", "El método de Hermite requiere la columna Y' (Derivadas)")
            return
        
        valid_indices = [i for i, val in enumerate(y_prime_data) if pd.notna(val)]
        if len(valid_indices) < 2:
            QMessageBox.critical(self, "Error de Hermite", "Se necesitan al menos 2 puntos con valores válidos en X, Y y Y'")
            return
        
        x_h = [x_data[i] for i in valid_indices]
        y_h = [y_data[i] for i in valid_indices]
        yp_h = [y_prime_data[i] for i in valid_indices]

        try:
            coeficientes, Z, Q = div_difference_hermite(x_h, y_h, yp_h)
        except ValueError as e:
            QMessageBox.critical(self, "Error de Hermite", str(e))
            return
        
        polinomio_simbolico = generar_polinomio_hermite(coeficientes, Z)
        y_eval = evaluar_hermite(x_eval, coeficientes, Z)

        self.df_hermite_dd = obtener_tabla_hermite_pandas(Z, Q)

        self.Polinomio.setPixmap(QPixmap())
        self.render_latex_to_label(polinomio_simbolico, self.Polinomio) # Se pasa self.Polinomio
        resultado_texto = f"H({x_eval}) ≈ {y_eval:.6f}"
        self.Resultado.setText(f'<span style="font-size:18pt; color:#00557f; font-weight:bold;">{resultado_texto}</span>')

        f_numerica = obtener_funcion_numerica(polinomio_simbolico)
        self.plot_interpolation(x_h, y_h, f_numerica, x_eval, y_eval, f"Hermite - H({x_eval})≈{y_eval:.4f}")

    def run_spline_interpolation(self, x_data, y_data, x_eval):
        """Ejecuta la lógica del Spline Cúbico Natural."""
        f_spline_numerica, df_coeficientes = calcular_spline_cubico_natural(x_data, y_data)
        y_eval = f_spline_numerica(x_eval)

        self.df_spline_coef = df_coeficientes

        self.Polinomio.setText(
            '<span style="font-size:18pt; color:gray; font-weight:bold;">'
            'S(x) es una función a trozos (Ver Coeficientes en el botón TT)'
            '</span>'
        )

        self.Polinomio.setAlignment(Qt.AlignCenter)

        resultado_texto = f"S({x_eval}) ≈ {y_eval:.6f}"
        self.Resultado.setText(f'<span style="font-size:18pt; color:#00557f; font-weight:bold;">{resultado_texto}</span>')
        self.plot_interpolation(x_data, y_data, f_spline_numerica, x_eval, y_eval, f"Spline Cubico Natural - S({x_eval}) ≈ {y_eval:.4f}")


# ----------------------------------------------------
## V. Lógica de Integración Numérica
# ----------------------------------------------------

    def get_integration_data(self):
        """
        Extrae y valida los datos X e Y del DataFrame principal.
        
        Raises:
            Exception: Si no hay datos válidos.
        """
        x_data, y_data, _ = self.get_data_from_dataframe()
        
        if x_data is None:
            # get_data_from_dataframe ya muestra un error por conversión, 
            # pero levantamos una excepción genérica si no hay datos.
            raise Exception("No hay datos cargados (X, Y) o contienen errores. Se requieren al menos dos puntos.")
        
        return x_data, y_data

    def display_integration_results(self, valor_final, formula_latex, df_auxiliar):
        """Muestra la fórmula LaTeX, el valor final y guarda el DF auxiliar."""
        
        # Mostrar la fórmula
        self.render_latex_to_label(formula_latex, self.Polinomio) 
    
        # Mostrar el valor final
        if hasattr(self, 'Resultado_2'):
            resultado_texto = f"I ≈ {valor_final:.6f}"
            self.Resultado_2.setText(
                f'<span style="font-size:18pt; color:#00557f; font-weight:bold;">{resultado_texto}</span>'
            )
            
        # Guardar el DF auxiliar
        self.df_integracion_aux = df_auxiliar


    def process_integration(self):
        """
        Función principal que ejecuta el método de integración numérica seleccionado.
        """
        
        self.clear_integration_results()
        metodo_seleccionado = self.Selector_2.currentText()

        self.metodo_actual_integracion = metodo_seleccionado
        self.TT.setEnabled(False)

        
        try:
            # Obtener datos y preparar la clase Integradores
            x_data, y_data = self.get_integration_data()
            integrador = Integradores(x_data, y_data)
            
            valor_final = None
            df_auxiliar = pd.DataFrame()
            formula_str = ""

            # Ejecución de Métodos
            if "Riemman por izquierda" in metodo_seleccionado:
                valor_final, formula_str, df_auxiliar = integrador.riemann_izquierda()
            
            elif "Riemman por derecha" in metodo_seleccionado:
                valor_final, formula_str, df_auxiliar = integrador.riemann_derecha()
            
            elif "Riemman centro" in metodo_seleccionado:
                valor_final, formula_str, df_auxiliar = integrador.riemann_centrado()
                
            elif "Regla del trapecio" in metodo_seleccionado:
                valor_final, formula_str, df_auxiliar = integrador.regla_trapecio()
                
            elif "Regla de Simpson" in metodo_seleccionado:
                # Validación específica de Simpson: requiere número impar de puntos.
                if len(x_data) % 2 == 0:
                    QMessageBox.critical(self, "Error de Simpson", "La Regla de Simpson requiere un número IMPAR de puntos (par de intervalos) para intervalos uniformes.")
                    return
                valor_final, formula_str, df_auxiliar = integrador.regla_simpson()

            elif "Romberg" in metodo_seleccionado:
                valor_final, formula_str, df_auxiliar = integrador.romberg_integral(n_max_refinements=6)
            
            else:
                QMessageBox.warning(self, "Método No Válido", f"El método '{metodo_seleccionado}' no es reconocido.")
                return
                
            # Mostrar Resultados
            if valor_final is not None:
                if "Romberg" in metodo_seleccionado:
                    self.TT.setEnabled(True)
                
                self.display_integration_results(valor_final, formula_str, df_auxiliar)
                
                # 2. Plotear la visualización del método de integración
                self.plot_integration(x_data, y_data, metodo_seleccionado, titulo=f"Visualización de {metodo_seleccionado}")

        except Exception as e:
            # Manejo de errores
            error_msg = str(e)
            if "No hay datos cargados" in error_msg:
                 QMessageBox.critical(self, "Error de Datos", "Se requieren datos válidos (X, Y) en la tabla principal para realizar la integración.")
            else:
                QMessageBox.critical(self, "Error de Cálculo", f"Ocurrió un error al procesar el método '{metodo_seleccionado}': {e}")


# ----------------------------------------------------
## VI. Diferencias Numericas
# ----------------------------------------------------

    def get_diferencias_data(self):
        """
        Extrae y valida los datos X e Y del DataFrame principal.
        
        Raises:
            Exception: Si no hay datos válidos o se requiere un número mínimo.
        """
        # (Se asume que self.df_datos es el DataFrame cargado en la tabla principal)
        if self.df_datos.empty or len(self.df_datos) < 2:
            raise Exception("No hay datos cargados o se requieren al menos dos puntos (X, Y).")
            
        x_data = self.df_datos["X"].to_numpy().astype(float)
        y_data = self.df_datos["Y"].to_numpy().astype(float)
        
        return x_data, y_data

    def display_diferencias_results(self, primer_resultado, formula_latex, df_auxiliar, metodo_seleccionado):
        """Muestra la fórmula LaTeX, el valor del primer punto y guarda el DF auxiliar."""
        
        self.render_latex_to_label(formula_latex, self.Polinomio) 
        
        if hasattr(self, 'Resultado_3'):
            # El resultado es la derivada del primer punto (x1)
            resultado_texto = f"f'(x_1) ≈ {primer_resultado:.6f}"
            self.Resultado_3.setText(
                f'<span style="font-size:18pt; color:#00557f; font-weight:bold;">{resultado_texto}</span>'
            )
            
        # 3. Guardar el DF auxiliar
        self.df_diferencias_aux = df_auxiliar
        
        # 4. Añadir el mensaje de la tabla auxiliar (TT) a la fórmula general
        instruccion_tt = (
            '<span style="font-size:18pt; color:gray; font-weight:bold;">'
            'Los valore de la derivada (y\') se encuentran en la tabla (Ver Valores en el botón TT)'
            '</span>'
        )
        self.Polinomio.setText(self.Polinomio.text() + instruccion_tt)
        
        
    def process_diferencias(self):
        """
        Función principal que ejecuta el método de Diferenciación Numérica seleccionado.
        """
        # Limpia resultados visuales y DataFrame auxiliar
        self.clear_results() 
        self.clear_diferencias_results() 

        metodo_seleccionado = self.Selector_3.currentText()
        
        try:
            # 1. Obtener datos y preparar la clase
            x_data, y_data = self.get_diferencias_data()
            
            # IMPORTANTE: Asegúrate de que 'Diferencia_Numerica' esté correctamente importada.
            from Diferencias import Diferencia_Numerica 
            diferenciador = Diferencia_Numerica(x_data, y_data) 
            
            derivada_values = None
            formula_str = ""
            df_auxiliar = pd.DataFrame()

            # 2. Ejecución de Métodos
            if "hacia adelante" in metodo_seleccionado.lower():
                derivada_values, formula_str, df_auxiliar = diferenciador.adelante() 
            elif "hacia atras" in metodo_seleccionado.lower():
                derivada_values, formula_str, df_auxiliar = diferenciador.atras() 
            elif "centrada" in metodo_seleccionado.lower():
                derivada_values, formula_str, df_auxiliar = diferenciador.centrado() 
            else:
                QMessageBox.warning(self, "Advertencia", "Seleccione un método de Diferenciación.")
                return
            
            # 3. Mostrar Resultados y Guardar Datos
            if derivada_values is not None and len(derivada_values) > 0:
                primer_resultado = derivada_values[0]
                
                # Usa la función auxiliar para visualización (HTML/Texto e instrucciones TT)
                self.display_diferencias_results(primer_resultado, formula_str, df_auxiliar, metodo_seleccionado)
                
                # 4. Habilitar el botón TT (Tabla de Resultados)
                self.TT.setEnabled(True)
                
                # 5. LLAMADA A LA FUNCIÓN DE GRAFICADO
                self.plot_diferencias(x_data, y_data, metodo_seleccionado, derivada_values) 
                
            else:
                 QMessageBox.warning(self, "Advertencia", "El método no generó resultados.")
            
        except Exception as e:
            # 6. Manejo de Errores
            error_msg = str(e)
            if "No hay datos cargados" in error_msg or "al menos dos puntos" in error_msg:
                 QMessageBox.critical(self, "Error de Datos", "Se requieren datos válidos (X, Y) en la tabla principal para realizar la diferenciación.")
            else:
                QMessageBox.critical(self, "Error de Cálculo", f"Ocurrió un error al procesar el método '{metodo_seleccionado}': {e}")
            self.clear_diferencias_results()

# ----------------------------------------------------
## VII. Visualización de Resultados Auxiliares (Tablas DD/Li/Spline/Integración)
# ----------------------------------------------------

    def handle_show_results_table(self):
        """Muestra la tabla auxiliar de resultados (DD, Li, Spline Coef, Integración Aux, Diferencias Aux)."""
        current_index = self.tabWidget.currentIndex()
        df_to_show = pd.DataFrame()
        title = ""

        # --- Interpolación (Índice 1) ---
        if current_index == 1:
            # Lógica para mostrar la tabla de Interpolación (Diferencias Divididas, Coeficientes Spline, etc.)
            
            # Prioridad 1: Newton (Diferencias Divididas)
            if not self.df_newton_dd.empty:
                df_to_show = self.df_newton_dd
                title = "Tabla de Diferencias Divididas de Newton"
            # Prioridad 2: Hermite (Diferencias Divididas con Y')
            elif not self.df_hermite_dd.empty:
                df_to_show = self.df_hermite_dd
                title = "Tabla de Diferencias Divididas de Hermite"
            # Prioridad 3: Spline Cúbico Natural (Coeficientes del Polinomio)
            elif not self.df_spline_coef.empty:
                df_to_show = self.df_spline_coef
                title = "Tabla de Coeficientes de Spline Cúbico Natural"
            
            if df_to_show.empty:
                QMessageBox.warning(self, "Advertencia", "No hay tabla de resultados auxiliar disponible para Interpolación.")
                return

        # --- Integración Numérica (Índice 2) ---
        elif current_index == self.INTEGRACION_INDEX:
            if not self.df_integracion_aux.empty:
                df_to_show = self.df_integracion_aux
                title = "Tabla de Desglose de Integración Numérica"
            else:
                QMessageBox.warning(self, "Advertencia", "No hay tabla de resultados auxiliar disponible para Integración.")
                return

        # --- Diferencias Numéricas (Índice 3) <<-- NUEVA LÓGICA
        elif current_index == self.DIFERENCIAS_INDEX:
            if not self.df_diferencias_aux.empty:
                df_to_show = self.df_diferencias_aux
                title = "Tabla de Cálculo de Diferenciación Numérica"
            else:
                QMessageBox.warning(self, "Advertencia", "No hay tabla de resultados auxiliar disponible para Diferencias Numéricas.")
                return
        
        # --- Lógica de Manejo de la Ventana de la Tabla (Común) ---
        if df_to_show.empty:
            QMessageBox.warning(self, "Advertencia", "La tabla de resultados auxiliar está vacía.")
            return

        # Se asume que DataTableWindow es la clase de diálogo para mostrar DataFrames
        dialog = DataTableWindow(
            df_data=df_to_show,
            title=title,
            parent=self
        )
        dialog.exec_()

    def abrir_manual_usuario(self):
        """
        Abre el manual de usuario
        """

        pdf_filename = "Manual de Usuario.pdf"

        if os.path.exists(pdf_filename):
            try:
                import subprocess
                subprocess.Popen([pdf_filename], shell=True)

            except Exception as e:
                QMessageBox.critical(self, "Error al abrir el manual", f"El archivo del manual de usuario '{pdf_filename}' no se encuentra en la carpeta del programa.")






class DataTableWindow(QDialog):
    # Clase auxiliar para mostrar DataFrames en una ventana emergente.
    def __init__(self, df_data, title="Tabla de Resultados", parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.df = df_data

        main_layout = QVBoxLayout(self)

        self.table_widget = QTableWidget()
        main_layout.addWidget(self.table_widget)

        self.load_data_into_table()

        button_layout = QHBoxLayout()

        save_button = QPushButton("Guardar Tabla (CSV/Excel)")
        save_button.clicked.connect(self.save_table)
        button_layout.addWidget(save_button)

        close_button = QPushButton("Cerrar")
        close_button.clicked.connect(self.accept)

        main_layout.addLayout(button_layout)
        main_layout.addWidget(close_button)


    def save_table(self):
        file_path, selected_filter= QFileDialog.getSaveFileName(
            self,
            "Guardar Tabla de Resultados",
            os.path.join(os.getcwd(), "resultados.xlsx"),
            "Archivos de Excel(*.xlsx);; Archivos CSV (*.csv)"
        )

        if file_path:
            try:
                # Asegurar extensión si no fue especificada por el filtro
                if selected_filter.endswith("*.csv") and not file_path.lower().endswith(".csv"):
                     file_path += ".csv"
                elif selected_filter.endswith("*.xlsx") and not file_path.lower().endswith(".xlsx"):
                     file_path += ".xlsx"
                     
                if file_path.lower().endswith(".csv"):
                    self.df.to_csv(file_path, index=False, sep=";", decimal=".")
                elif file_path.lower().endswith('.xlsx'):
                    self.df.to_excel(file_path, index=False)
                
                QMessageBox.information(self, "Éxito", f"Tabla guardada en: {file_path}")
                
            except Exception as e:
                QMessageBox.critical(self, "Error al Guardar", f"No se pudo guardar el archivo:\n{e}")

    def load_data_into_table(self):
        if self.df.empty:
            return
        
        rows, cols = self.df.shape
        self.table_widget.setRowCount(rows)
        self.table_widget.setColumnCount(cols)

        self.table_widget.setHorizontalHeaderLabels(self.df.columns.astype(str).tolist())

        for i in range(rows):
            for j in range(cols):
                value = self.df.iloc[i, j]

                try:
                    # Intenta formatear como float con 6 decimales si es posible
                    float(value)
                    text_item = QTableWidgetItem(f"{value:.6f}")
                except (ValueError,TypeError):
                    # Si no es un número, se mantiene como string
                    text_item = QTableWidgetItem(str(value))

                text_item.setTextAlignment(Qt.AlignCenter)
                self.table_widget.setItem(i, j, text_item)

        self.table_widget.resizeColumnsToContents()

# ----------------------------------------------------
##  Ejecución de la Aplicación
# ----------------------------------------------------

if __name__ == "__main__":
    app = QApplication(sys.argv)
    style_file_path = "Toolery.qss"
    if os.path.exists(style_file_path):
        try:
            with open(style_file_path, "r") as f:
                style_sheet = f.read()
            app.setStyleSheet(style_sheet)
            print(f"Estilo '{style_file_path}' cargado exitosamente.")
        except Exception as e:
            print(f"Error al cargar el archivo QSS: {e}")
    else:
        print(f"Advertencia: Archivo de estilo '{style_file_path}' no encontrado.")
        
    main_window = ScientificApp()
    main_window.show()
    sys.exit(app.exec_())