# app.py
import os
import pandas as pd
from flask import Flask, render_template, request
from scipy import stats
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'uploads'
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

def procesar_caso(df, caso):
    # Normalizar nombres de columnas para búsqueda flexible (minúsculas y sin espacios extra)
    df.columns = df.columns.str.strip()
    columnas_limpias = [str(col).lower() for col in df.columns]

    if caso == 'A':
        # Validar columnas para Caso A
        if 'campus' not in columnas_limpias or 'materiales digitales' not in columnas_limpias:
            raise ValueError(f"El archivo no contiene las columnas 'Campus' o 'Materiales digitales'. Columnas encontradas: {list(df.columns)}")
        
        # Obtener los nombres exactos de las columnas (por si tienen mayúsculas diferentes)
        col_campus = df.columns[columnas_limpias.index('campus')]
        col_digitales = df.columns[columnas_limpias.index('materiales digitales')]

        # Filtrar grupos
        grupo1 = df[df[col_campus] == 1][col_digitales].dropna()
        grupo2 = df[df[col_campus] != 1][col_digitales].dropna()
        nombre_g1 = "Campus Ingenierías"
        nombre_g2 = "Otros Campus"
        variable = "Materiales digitales"

    elif caso == 'B':
        # Validar columnas para Caso B (buscando con y sin acento)
        col_edad = next((df.columns[i] for i, c in enumerate(columnas_limpias) if c == 'edad'), None)
        col_fisicos = next((df.columns[i] for i, c in enumerate(columnas_limpias) if c in ['materiales fisicos', 'materiales físicos']), None)

        if not col_edad or not col_fisicos:
            raise ValueError(f"El archivo no contiene las columnas 'Edad' o 'Materiales físicos'. Columnas encontradas: {list(df.columns)}")

        # Filtrar grupos
        grupo1 = df[df[col_edad] > 20][col_fisicos].dropna()
        grupo2 = df[df[col_edad] <= 20][col_fisicos].dropna()
        nombre_g1 = "Mayores de 20 años"
        nombre_g2 = "20 años o menos"
        variable = "Materiales físicos"
    else:
        raise ValueError("Caso no válido.")

    # Prueba t de Student para muestras independientes (una cola)
    # equal_var=False asume varianzas diferentes (Welch's t-test)
    t_stat, p_valor_dos_colas = stats.ttest_ind(grupo1, grupo2, equal_var=False)
    
    # Ajustar el valor p para prueba de una cola (cola derecha)
    if t_stat > 0:
        p_valor = p_valor_dos_colas / 2
    else:
        p_valor = 1 - (p_valor_dos_colas / 2)

    alpha = 0.05
    decision = "Rechazar H0" if p_valor < alpha else "No rechazar H0"
    
    resultados = {
        'caso': caso,
        'variable': variable,
        'nombre_g1': nombre_g1,
        'nombre_g2': nombre_g2,
        'media1': round(grupo1.mean(), 4),
        'media2': round(grupo2.mean(), 4),
        'n1': len(grupo1),
        'n2': len(grupo2),
        't_stat': round(t_stat, 4),
        'p_valor': round(p_valor, 6),
        'alpha': alpha,
        'decision': decision
    }
    return resultados

@app.route('/', methods=['GET', 'POST'])
def index():
    if request.method == 'POST':
        if 'file' not in request.files:
            return "No se subió ningún archivo", 400
        file = request.files['file']
        if file.filename == '':
            return "No se seleccionó ningún archivo", 400
        
        caso = request.form.get('caso')
        
        if file and caso:
            filename = secure_filename(file.filename)
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)
            
            try:
                # Leer el Excel: header=1 significa que la fila 2 es el encabezado (índice 1)
                df = pd.read_excel(filepath, sheet_name='Base original', header=1)
                resultados = procesar_caso(df, caso)
                return render_template('resultado.html', res=resultados)
            except ValueError as ve:
                return f"Error de validación: {str(ve)}", 400
            except Exception as e:
                return f"Error al procesar el archivo: {str(e)}", 500

    return render_template('index.html')

if __name__ == '__main__':
    app.run(debug=True)