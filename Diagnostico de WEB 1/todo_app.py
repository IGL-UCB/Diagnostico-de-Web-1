import streamlit as st
import sqlite3
import pandas as pd
from datetime import datetime

# --- 1. CONFIGURACIÓN DEL BACKEND (Base de Datos) ---
def init_db():
    conn = sqlite3.connect('tareas.db', check_same_thread=False)
    c = conn.cursor()
    # Tabla de Usuarios
    c.execute('''CREATE TABLE IF NOT EXISTS users 
                 (username TEXT PRIMARY KEY, password TEXT)''')
    # Tabla de Tareas
    c.execute('''CREATE TABLE IF NOT EXISTS tasks 
                 (id INTEGER PRIMARY KEY AUTOINCREMENT, 
                  username TEXT, 
                  task TEXT, 
                  status TEXT, 
                  created_at TIMESTAMP)''')
    conn.commit()
    return conn

conn = init_db()

# Funciones de Lógica
def login_user(username, password):
    c = conn.cursor()
    c.execute('SELECT * FROM users WHERE username = ? AND password = ?', (username, password))
    return c.fetchone()

def register_user(username, password):
    c = conn.cursor()
    try:
        c.execute('INSERT INTO users (username, password) VALUES (?, ?)', (username, password))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False

def add_task(username, task):
    c = conn.cursor()
    c.execute('INSERT INTO tasks (username, task, status, created_at) VALUES (?, ?, ?, ?)', 
              (username, task, 'Pendiente', datetime.now()))
    conn.commit()

def get_tasks(username, status='Pendiente'):
    c = conn.cursor()
    c.execute('SELECT id, task, created_at FROM tasks WHERE username = ? AND status = ?', (username, status))
    return c.fetchall()

def complete_task(task_id):
    c = conn.cursor()
    c.execute('UPDATE tasks SET status = ? WHERE id = ?', ('Completada', task_id))
    conn.commit()

def delete_task(task_id):
    c = conn.cursor()
    c.execute('DELETE FROM tasks WHERE id = ?', (task_id,))
    conn.commit()

# --- 2. FRONTEND (Interfaz Gráfica con Streamlit) ---
st.set_page_config(page_title="Mi To-Do App", page_icon="✅")

# Gestión de Sesión
if 'logged_in' not in st.session_state:
    st.session_state.logged_in = False
    st.session_state.username = ''

def main():
    if not st.session_state.logged_in:
        menu_login()
    else:
        app_principal()

def menu_login():
    st.title("🔐 To-Do App - Acceso")
    choice = st.sidebar.selectbox("Menu", ["Login", "Registrarse"])

    if choice == "Login":
        username = st.text_input("Usuario")
        password = st.text_input("Contraseña", type='password')
        if st.button("Entrar"):
            user = login_user(username, password)
            if user:
                st.session_state.logged_in = True
                st.session_state.username = username
                st.rerun()
            else:
                st.error("Usuario o contraseña incorrectos")

    elif choice == "Registrarse":
        st.subheader("Crear nueva cuenta")
        new_user = st.text_input("Nuevo Usuario")
        new_password = st.text_input("Nueva Contraseña", type='password')
        if st.button("Crear Cuenta"):
            if register_user(new_user, new_password):
                st.success("Cuenta creada. Ve al menú de Login para entrar.")
            else:
                st.error("El usuario ya existe.")

def app_principal():
    st.sidebar.title(f"Hola, {st.session_state.username} 👋")
    if st.sidebar.button("Cerrar Sesión"):
        st.session_state.logged_in = False
        st.rerun()

    st.title("📝 Mis Tareas")

    # Formulario para agregar tarea
    with st.form("nueva_tarea"):
        col1, col2 = st.columns([3, 1])
        with col1:
            tarea_txt = st.text_input("Nueva tarea...")
        with col2:
            submitted = st.form_submit_button("➕ Agregar")
        
        if submitted and tarea_txt:
            add_task(st.session_state.username, tarea_txt)
            st.success("Tarea agregada")
            st.rerun()

    # Pestañas: Pendientes vs Historial
    tab1, tab2 = st.tabs(["🚀 Pendientes", "📜 Historial Completo"])

    with tab1:
        tasks = get_tasks(st.session_state.username, 'Pendiente')
        if not tasks:
            st.info("No tienes tareas pendientes. ¡Bien hecho!")
        
        for task in tasks:
            # Layout de cada tarea
            col_a, col_b, col_c = st.columns([0.7, 0.15, 0.15])
            with col_a:
                st.write(f"**{task[1]}**")
                st.caption(f"Creada: {task[2]}")
            with col_b:
                if st.button("✅", key=f"done_{task[0]}"):
                    complete_task(task[0])
                    st.rerun()
            with col_c:
                if st.button("🗑️", key=f"del_{task[0]}"):
                    delete_task(task[0])
                    st.rerun()
            st.divider()

    with tab2:
        st.subheader("Historial de tareas finalizadas")
        completed = get_tasks(st.session_state.username, 'Completada')
        if completed:
            df = pd.DataFrame(completed, columns=["ID", "Tarea", "Fecha"])
            st.dataframe(df[["Tarea", "Fecha"]], use_container_width=True)
        else:
            st.write("Aún no has completado ninguna tarea.")

if __name__ == '__main__':
    main()