import pandas as pd
from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QPushButton,
    QTableWidget, QTableWidgetItem, QHBoxLayout, QLineEdit, QStyledItemDelegate,
    QFileDialog, QMessageBox, QApplication, QMenu, QCheckBox, QComboBox, QLabel
)
from PyQt5.QtGui import QRegExpValidator
from PyQt5.QtCore import QRegExp, Qt
import sys 

class NumericItemDelegate(QStyledItemDelegate):
    """
    Clase delegada para asegurar que solo se ingresan numeros
    en las celdas de la tabla.
    """

    def __init__(self, table):
        super().__init__(table)
        self.table= table
        # Validador para números flotantes (incluyendo notación científica y comas/puntos)
        self.validator = QRegExpValidator(QRegExp(r"^-?\d*([.,]\d+)?([eE][-+]?\d+)?$")) 

    def createEditor(self, parent, option, index):
        editor = QLineEdit(parent)
        editor.setValidator(self.validator)
        return editor
    
    def setEditorData(self, editor, index):
        text = self.table.model().data(index)
        if text is None:
            text = ""
        editor.setText(str(text))

    def setModelData(self, editor, model, index):
        # Reemplaza comas por puntos antes de guardar
        text = editor.text().replace(",", ".")
        model.setData(index,text)


# ----------------------------------------------------------------------
# CLASE: DIÁLOGO PARA SELECCIÓN DE COLUMNAS (X, Y, Y')
# ----------------------------------------------------------------------
class ColumnSelectionDialog(QDialog):
    def __init__(self, column_names, allow_y_prime=True, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Seleccionar Columnas")
        self.column_names = column_names
        self.allow_y_prime = allow_y_prime 
        self.selected_x = None
        self.selected_y = None
        self.selected_y_prime = None
        
        layout = QVBoxLayout()
        
        # X Selector
        layout.addWidget(QLabel("Columna para X:"))
        self.combo_x = QComboBox()
        self.combo_x.addItems(self.column_names)
        layout.addWidget(self.combo_x)
        
        # Y Selector
        layout.addWidget(QLabel("Columna para Y:"))
        self.combo_y = QComboBox()
        self.combo_y.addItems(self.column_names)
        layout.addWidget(self.combo_y)
        
        # Y' Selector (Conditional Display)
        if self.allow_y_prime:
            layout.addWidget(QLabel("Columna para Y' (Opcional):"))
            self.combo_y_prime = QComboBox()
            # Add an empty option for "None"
            y_prime_options = ["(Ninguna)"] + self.column_names
            self.combo_y_prime.addItems(y_prime_options)
            layout.addWidget(self.combo_y_prime)
        else:
            self.combo_y_prime = None # Inicializa a None si no se usa

        # Set sensible defaults (X=1st, Y=2nd)
        if len(self.column_names) >= 2:
            self.combo_x.setCurrentIndex(0)
            self.combo_y.setCurrentIndex(1)
        
        # Buttons
        buttons_layout = QHBoxLayout()
        ok_button = QPushButton("Aceptar")
        cancel_button = QPushButton("Cancelar")
        buttons_layout.addWidget(ok_button)
        buttons_layout.addWidget(cancel_button)
        layout.addLayout(buttons_layout)
        
        ok_button.clicked.connect(self.accept_selection)
        cancel_button.clicked.connect(self.reject)
        
        self.setLayout(layout)

    def accept_selection(self):
        """Valida que las columnas X e Y sean diferentes y guarda la selección."""
        self.selected_x = self.combo_x.currentText()
        self.selected_y = self.combo_y.currentText()
        
        # Manejo de la selección de Y' basado en la bandera
        if self.allow_y_prime and self.combo_y_prime: 
            y_prime_selection = self.combo_y_prime.currentText()
            self.selected_y_prime = y_prime_selection if y_prime_selection != "(Ninguna)" else None
        else:
            self.selected_y_prime = None
        
        # 1. Validación X != Y
        if self.selected_x == self.selected_y:
            QMessageBox.warning(self, "Error de Selección", "Las columnas X y Y no pueden ser la misma.")
            return

        # 2. Validación Y' != X, Y (si se seleccionó Y')
        if self.selected_y_prime:
            if self.selected_y_prime == self.selected_x or self.selected_y_prime == self.selected_y:
                 QMessageBox.warning(self, "Error de Selección", "La columna Y' no puede ser igual a X o Y.")
                 return
            
        self.accept()

    def get_selection(self):
        return self.selected_x, self.selected_y, self.selected_y_prime

# ----------------------------------------------------------------------
# CLASE EXISTENTE: DataEntryDialog 
# ----------------------------------------------------------------------
class DataEntryDialog(QDialog):
    def __init__(self, parent=None, initial_df=None):
        super().__init__(parent)
        self.setWindowTitle("Fill Data Table")
        self.resize(500, 300) 

        layout = QVBoxLayout()
        
        controls_layout = QHBoxLayout()
        self.extra_column_checkbox = QCheckBox("Añadir columna Y'")
        controls_layout.addWidget(self.extra_column_checkbox)
        controls_layout.addStretch() 
        layout.addLayout(controls_layout)

        self.table = QTableWidget(1, 2)
        layout.addWidget(self.table)
        
        self.numeric_delegate = NumericItemDelegate(self.table)
        self.setup_table_columns(has_y_prime=False) 

        buttons_layout = QHBoxLayout()
        self.save_button = QPushButton("Guardar")
        self.clear_button = QPushButton("Limpiar")
        self.close_button = QPushButton("Cerrar")

        buttons_layout.addWidget(self.save_button)
        buttons_layout.addWidget(self.clear_button)
        buttons_layout.addWidget(self.close_button)
        layout.addLayout(buttons_layout)

        self.setLayout(layout)

        self.table.itemChanged.connect(self.check_and_add_row)
        self.save_button.clicked.connect(self.save_data_and_close) 
        self.clear_button.clicked.connect(self.clear_table) 
        self.close_button.clicked.connect(self.reject) 
        
        self.extra_column_checkbox.stateChanged.connect(self.toggle_y_prime_column)
        
        self.table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self.show_context_menu)


        self.data_frame = pd.DataFrame(columns=["X", "Y"]) 

        if initial_df is not None: 
            self.load_dataframe(initial_df) 
            
    def setup_table_columns(self, has_y_prime=False):
        column_labels = ["X", "Y"]
        column_count = 2
        
        if has_y_prime:
            column_labels.append("Y'")
            column_count = 3
            
        self.table.setColumnCount(column_count)
        self.table.setHorizontalHeaderLabels(column_labels)
        
        self.table.setItemDelegateForColumn(0, self.numeric_delegate)
        self.table.setItemDelegateForColumn(1, self.numeric_delegate)
        if has_y_prime:
            self.table.setItemDelegateForColumn(2, self.numeric_delegate)
        
        self.column_names = column_labels 
        
    def toggle_y_prime_column(self, state):
        is_checked = state == Qt.Checked
        
        current_data = self._get_current_table_data()
        
        self.setup_table_columns(has_y_prime=is_checked)
        
        self.table.blockSignals(True) 
        self._set_table_data(current_data, is_checked)
        self.table.blockSignals(False) 
        
        if self.table.rowCount() == 0:
            self.table.insertRow(0)
            
    def _get_current_table_data(self):
        data = []
        num_cols = self.table.columnCount()
        
        for row in range(self.table.rowCount()):
            row_data = []
            for col in range(num_cols):
                item = self.table.item(row, col)
                val = item.text() if item and item.text() else ""
                row_data.append(val)
            data.append(row_data)
        return data

    def _set_table_data(self, data, has_y_prime):
        self.table.clearContents() 
        
        new_row_count = len(data) if any(row[0] or row[1] for row in data) else 1
        self.table.setRowCount(new_row_count)
        
        for row_index, row_data in enumerate(data):
            num_data_cols = len(row_data)
            num_current_cols = self.table.columnCount()
            
            cols_to_restore = min(num_data_cols, num_current_cols)
            
            for col_index in range(cols_to_restore):
                val = row_data[col_index]
                if val:
                    item = QTableWidgetItem(val)
                    self.table.setItem(row_index, col_index, item)

    def load_dataframe(self, df):
        has_y_prime_in_df = 'Y\'' in df.columns
        
        if has_y_prime_in_df:
            self.extra_column_checkbox.setChecked(True) 
        else:
            self.setup_table_columns(has_y_prime=False)
            self.extra_column_checkbox.setChecked(False) 
            
        current_cols = self.column_names
        
        for col in current_cols:
            if col not in df.columns:
                df[col] = None 
                
        df = df[current_cols]
        
        self.table.setRowCount(len(df) + 1)
        
        for row_index, row_data in df.iterrows():
            for col_index, col_name in enumerate(current_cols):
                value = row_data[col_name]
                if pd.notna(value) and str(value).strip():
                    item = QTableWidgetItem(str(value))
                    self.table.setItem(row_index, col_index, item)
                
    def check_and_add_row(self, item):
        current_row = item.row()
        try:
            float(item.text().replace(",", "."))
        except ValueError:
            pass

        if current_row == self.table.rowCount() - 1:
            all_filled = all(
                self.table.item(current_row, col) and self.table.item(current_row, col).text()
                for col in range(self.table.columnCount())
            )
            if all_filled:
                self.table.insertRow(self.table.rowCount())

    def save_data_and_close(self):
        data = []
        column_names = self.column_names
        num_columns = len(column_names)
        
        for row in range(self.table.rowCount()):
            row_data = []
            is_valid_row = True
            
            for column in range(num_columns):
                item = self.table.item(row, column)
                value = None

                if item and item.text():
                    try:
                        value = float(item.text().replace(",", "."))
                    except ValueError:
                        value = None 
                
                row_data.append(value)
                
                if column_names[column] in ["X", "Y"] and (value is None or pd.isna(value)):
                    is_valid_row = False
            
            if is_valid_row:
                 data.append(row_data)

        self.data_frame = pd.DataFrame(data, columns=column_names)
        self.accept()

    def clear_table(self):
        self.table.clearContents() 
        self.table.setRowCount(1)  
        self.data_frame = pd.DataFrame(columns=self.column_names)
        
    def show_context_menu(self, pos):
        menu = QMenu()
        insert_action = menu.addAction("Insertar fila arriba")
        delete_action = menu.addAction("Eliminar fila")
        
        action = menu.exec_(self.table.mapToGlobal(pos))
        
        current_row = self.table.currentRow()
        
        if action == insert_action:
            insert_index = max(0, current_row)
            self.insert_row(insert_index)

        elif action == delete_action:
            if current_row >= 0:
                self.delete_row(current_row)

    def insert_row(self, row_index):
        self.table.insertRow(row_index)
        self.table.setCurrentCell(row_index, 0)

    def delete_row(self, row_index):
        if self.table.rowCount() == 1:
            is_empty = all(
                not self.table.item(0, col) or not self.table.item(0, col).text()
                for col in range(self.table.columnCount())
            )
            if not is_empty:
                QMessageBox.warning(self, "Advertencia", "No se puede eliminar la última fila con datos. Use 'Clear' para vaciar.")
                return

        self.table.removeRow(row_index)

        if self.table.rowCount() == 0:
            self.table.insertRow(0)

# ----------------------------------------------------------------------
# FUNCIONES EXPORTADAS (Intermediarios para Programa.py)
# ----------------------------------------------------------------------

def create_table_function(parent_window, initial_df=None):
    """Llama al dialogo de creacion de tabla y retorna el DataFrame."""
    dialog = DataEntryDialog(parent_window, initial_df=initial_df)
    
    if dialog.exec_() == QDialog.Accepted:
        df_result = dialog.data_frame
        
        # Convertir a numérico X e Y (para limpieza de NaNs)
        df_result['X'] = pd.to_numeric(df_result['X'], errors='coerce')
        df_result['Y'] = pd.to_numeric(df_result['Y'], errors='coerce')
        
        # Eliminar filas donde X o Y sean NaN (asegura la validez de los pares primarios)
        df_result = df_result.dropna(subset=['X', 'Y'], how='any') 
        
        # Si existe Y', convertirla a numérico (puede seguir conteniendo NaN si la celda estaba vacía)
        if 'Y\'' in df_result.columns:
            df_result['Y\''] = pd.to_numeric(df_result['Y\''], errors='coerce')
            
        return df_result
        
    return pd.DataFrame(columns=["X", "Y"]) 

def import_table_function(parent_window):
    """
    Abre un dialogo de archivo, lee el archivo, y pide al usuario que seleccione
    las columnas a usar (X, Y, Y') antes de abrir el dialogo de edicion.
    """
    file_name, _ = QFileDialog.getOpenFileName(
        parent_window,
        "Seleccionar Archivo de Datos",
        "",
        "Archivos de Excel(*.xlsx *.xls);;Archivo CSV(*.csv);;Todos los archivos(*)"
    ) 

    if file_name:
        try:
            if file_name.lower().endswith((".xlsx", ".xls")):
                df_imported = pd.read_excel(file_name)
            elif file_name.lower().endswith(".csv"):
                df_imported = pd.read_csv(file_name)
            else:
                QMessageBox.critical(parent_window, "Error de Formato", "Formato de archivo no soportado. Usa .xlsx, .xls o .csv.")
                return pd.DataFrame(columns=["X", "Y"])
            
            # ------------------------------------------------------------------
            # CORRECCIÓN: Selección de MODO con botones personalizados
            # ------------------------------------------------------------------
            msg_box = QMessageBox(parent_window)
            msg_box.setWindowTitle("Seleccionar Modo de Importación")
            msg_box.setText("¿Desea importar 2 columnas (X, Y) o 3 columnas (X, Y, Y')?")
            
            # Definir botones personalizados
            btn_2_cols = msg_box.addButton("2 Columnas (X, Y)", QMessageBox.ButtonRole.YesRole)
            btn_3_cols = msg_box.addButton("3 Columnas (X, Y, Y')", QMessageBox.ButtonRole.NoRole)
            btn_cancel = msg_box.addButton("Cancelar", QMessageBox.ButtonRole.RejectRole)
            
            msg_box.exec_()
            
            # Obtener el botón que fue presionado
            clicked_button = msg_box.clickedButton()
            
            if clicked_button == btn_cancel:
                return pd.DataFrame(columns=["X", "Y"])
            
            # Bandera para determinar si se permite la selección de Y'
            allow_y_prime = (clicked_button == btn_3_cols)
            
            # ------------------------------------------------------------------
            # Selección de Columnas (X, Y, Y')
            # ------------------------------------------------------------------
            all_cols = df_imported.columns.astype(str).tolist()

            if len(all_cols) < 2:
                QMessageBox.critical(parent_window, "Error de Datos", "El archivo debe contener al menos dos columnas.")
                return pd.DataFrame(columns=["X", "Y"])

            # 1. Mostrar diálogo de selección de columnas (pasando el modo)
            col_dialog = ColumnSelectionDialog(all_cols, allow_y_prime=allow_y_prime, parent=parent_window)
            if col_dialog.exec_() != QDialog.Accepted:
                return pd.DataFrame(columns=["X", "Y"]) # Usuario canceló la selección

            x_col_name, y_col_name, y_prime_col_name = col_dialog.get_selection()

            # 2. Crear el mapa de columnas y la lista final
            column_map = {
                x_col_name: 'X', 
                y_col_name: 'Y'
            }
            df_final_cols = ["X", "Y"]
            
            cols_to_use = [x_col_name, y_col_name]

            if y_prime_col_name:
                column_map[y_prime_col_name] = 'Y\''
                df_final_cols.append("Y'")
                cols_to_use.append(y_prime_col_name)

            # 3. Limpieza y Renombrado del DataFrame
            df_final = df_imported.loc[:, cols_to_use].rename(columns=column_map)
            
            # Aplicar conversión numérica a todas las columnas usadas
            df_final = df_final[df_final_cols].apply(pd.to_numeric, errors="coerce")
            
            # Eliminar filas que no tengan X o Y
            df_final = df_final.dropna(subset=['X', 'Y'], how="any") 
            
            QMessageBox.information(
                parent_window,
                "Importación Exitosa",
                f"Datos importados. Abriendo editor para revisión.\nColumnas seleccionadas: {x_col_name} (X), {y_col_name} (Y), {y_prime_col_name if y_prime_col_name else 'Ninguna'} (Y')."
            )
            
            # 4. Abrir el diálogo de edición con los datos importados
            dialog = DataEntryDialog(parent_window, initial_df=df_final)
            
            if dialog.exec_() == QDialog.Accepted:
                return dialog.data_frame 
            
            return pd.DataFrame(columns=["X", "Y"])

        except ImportError:
            QMessageBox.critical(parent_window, "Error de Librería", "Necesitas instalar 'openpyxl' (para Excel).\nEjecuta: pip install openpyxl")
        except Exception as e:
            QMessageBox.critical(
                parent_window,
                "Error de Importación",
                f"No se pudo leer el archivo. Error: {type(e).__name__}: {e}"
            )

    return pd.DataFrame(columns=["X", "Y"])

if __name__ == "__main__":
    
    print("Iniciando prueba de Tablas.py...")
    
    app = QApplication(sys.argv)
    
    choice = QMessageBox.question(
        None, 
        "Prueba del Módulo Tablas (X, Y, Y')", 
        "¿Qué funcionalidad desea probar?",
        QMessageBox.StandardButton.Open | QMessageBox.StandardButton.Save | QMessageBox.StandardButton.Cancel,
        QMessageBox.StandardButton.Save 
    )

    df_resultante = pd.DataFrame()
    test_name = ""

    if choice == QMessageBox.StandardButton.Save:
        test_name = "Creación de Tabla (con edición manual y Y')"
        QMessageBox.information(None, "Test: Crear", "Se abrirá el diálogo. Use el checkbox 'Y'', ingrese datos y presione 'Save'.")
        df_resultante = create_table_function(None)
        
    elif choice == QMessageBox.StandardButton.Open:
        test_name = "Importación y Edición de Tabla (soporte de selección de columnas)"
        QMessageBox.information(None, "Test: Importar y Editar", "Seleccione un archivo de datos. Después, elija el modo (2/3 columnas) y luego las columnas X, Y y (opcionalmente) Y' en el diálogo emergente.")
        df_resultante = import_table_function(None)
        
    
    if test_name:
        if not df_resultante.empty:
            print(f"\n--- TEST DE {test_name.upper()} EXITOSO ---\n")
            print(f"Columnas finales: {list(df_resultante.columns)}")
            print(f"Filas de datos válidos: {len(df_resultante)}")
            print("DataFrame Final Obtenido:\n")
            print(df_resultante)
            QMessageBox.information(None, "Resultado Exitoso", f"{test_name} completada. DataFrame impreso en consola.")
        else:
            print(f"\n--- TEST DE {test_name.upper()} FINALIZADO ---\n")
            print("El DataFrame está vacío (Cancelado, error o datos inválidos).")
            QMessageBox.information(None, "Resultado Vacío", f"{test_name} finalizada sin datos.")
    else:
         print("\n--- PRUEBA CANCELADA ---\n")

    sys.exit(0)