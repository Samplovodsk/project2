"""
Веб-приложение для управления базой данных студентов
Реализует CRUD операции через веб-интерфейс
"""

from flask import Flask, render_template, request, redirect, url_for, flash
import sqlite3
from contextlib import contextmanager

app = Flask(__name__)
app.secret_key = 'dev_secret_key_12345'

DATABASE = 'students.db'

@contextmanager
def get_db_connection():
    """Контекстный менеджер для безопасной работы с БД"""
    conn = None
    try:
        conn = sqlite3.connect(DATABASE)
        conn.row_factory = sqlite3.Row
        yield conn
        conn.commit()
    except sqlite3.Error as e:
        if conn:
            conn.rollback()
        raise e
    finally:
        if conn:
            conn.close()

def init_db():
    """Инициализация базы данных"""
    try:
        with get_db_connection() as conn:
            conn.execute('''
                CREATE TABLE IF NOT EXISTS students (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    age INTEGER NOT NULL,
                    course INTEGER NOT NULL,
                    specialty TEXT NOT NULL
                )
            ''')
        print("База данных успешно инициализирована")
    except sqlite3.Error as e:
        print(f"Ошибка инициализации БД: {e}")

@app.route('/')
def index():
    """Главная страница со списком студентов"""
    try:
        with get_db_connection() as conn:
            students = conn.execute('SELECT * FROM students ORDER BY id DESC').fetchall()
        return render_template('index.html', students=students)
    except sqlite3.Error as e:
        flash(f'Ошибка получения данных: {e}', 'error')
        return render_template('index.html', students=[])

@app.route('/search', methods=['GET', 'POST'])
def search_students():
    """Выборка данных с фильтрацией"""
    students = []
    search_performed = False
    
    if request.method == 'POST':
        search_performed = True
        name = request.form.get('name', '').strip()
        course = request.form.get('course', '').strip()
        specialty = request.form.get('specialty', '').strip()
        
        try:
            with get_db_connection() as conn:
                query = 'SELECT * FROM students WHERE 1=1'
                params = []
                
                if name:
                    query += ' AND name LIKE ?'
                    params.append(f'%{name}%')
                
                if course:
                    query += ' AND course = ?'
                    params.append(int(course))
                
                if specialty:
                    query += ' AND specialty LIKE ?'
                    params.append(f'%{specialty}%')
                
                query += ' ORDER BY id DESC'
                students = conn.execute(query, params).fetchall()
                
                if not students:
                    flash('По заданным критериям ничего не найдено', 'error')
                else:
                    flash(f'Найдено записей: {len(students)}', 'success')
                    
        except (ValueError, sqlite3.Error) as e:
            flash(f'Ошибка выборки данных: {e}', 'error')
    
    return render_template('search.html', students=students, search_performed=search_performed)

@app.route('/add', methods=['GET', 'POST'])
def add_student():
    """Добавление нового студента"""
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        age = request.form.get('age', '').strip()
        course = request.form.get('course', '').strip()
        specialty = request.form.get('specialty', '').strip()
        
        # Валидация данных
        if not name or not age or not course or not specialty:
            flash('Все поля обязательны для заполнения', 'error')
            return redirect(url_for('add_student'))
        
        try:
            age = int(age)
            course = int(course)
            
            if age < 16 or age > 100:
                flash('Возраст должен быть от 16 до 100 лет', 'error')
                return redirect(url_for('add_student'))
            
            if course < 1 or course > 6:
                flash('Курс должен быть от 1 до 6', 'error')
                return redirect(url_for('add_student'))
            
            with get_db_connection() as conn:
                conn.execute(
                    'INSERT INTO students (name, age, course, specialty) VALUES (?, ?, ?, ?)',
                    (name, age, course, specialty)
                )
            flash('Студент успешно добавлен', 'success')
            return redirect(url_for('index'))
            
        except ValueError:
            flash('Возраст и курс должны быть числами', 'error')
            return redirect(url_for('add_student'))
        except sqlite3.Error as e:
            flash(f'Ошибка добавления данных: {e}', 'error')
            return redirect(url_for('add_student'))
    
    return render_template('add.html')

@app.route('/edit/<int:id>', methods=['GET', 'POST'])
def edit_student(id):
    """Редактирование данных студента"""
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        age = request.form.get('age', '').strip()
        course = request.form.get('course', '').strip()
        specialty = request.form.get('specialty', '').strip()
        
        if not name or not age or not course or not specialty:
            flash('Все поля обязательны для заполнения', 'error')
            return redirect(url_for('edit_student', id=id))
        
        try:
            age = int(age)
            course = int(course)
            
            if age < 16 or age > 100:
                flash('Возраст должен быть от 16 до 100 лет', 'error')
                return redirect(url_for('edit_student', id=id))
            
            if course < 1 or course > 6:
                flash('Курс должен быть от 1 до 6', 'error')
                return redirect(url_for('edit_student', id=id))
            
            with get_db_connection() as conn:
                conn.execute(
                    'UPDATE students SET name=?, age=?, course=?, specialty=? WHERE id=?',
                    (name, age, course, specialty, id)
                )
            flash('Данные студента обновлены', 'success')
            return redirect(url_for('index'))
            
        except ValueError:
            flash('Возраст и курс должны быть числами', 'error')
            return redirect(url_for('edit_student', id=id))
        except sqlite3.Error as e:
            flash(f'Ошибка обновления данных: {e}', 'error')
            return redirect(url_for('edit_student', id=id))
    
    try:
        with get_db_connection() as conn:
            student = conn.execute('SELECT * FROM students WHERE id = ?', (id,)).fetchone()
        
        if student is None:
            flash('Студент не найден', 'error')
            return redirect(url_for('index'))
        
        return render_template('edit.html', student=student)
    except sqlite3.Error as e:
        flash(f'Ошибка получения данных: {e}', 'error')
        return redirect(url_for('index'))

@app.route('/delete/<int:id>')
def delete_student(id):
    """Удаление студента"""
    try:
        with get_db_connection() as conn:
            conn.execute('DELETE FROM students WHERE id = ?', (id,))
        flash('Студент удален', 'success')
    except sqlite3.Error as e:
        flash(f'Ошибка удаления данных: {e}', 'error')
    
    return redirect(url_for('index'))

@app.route('/stats')
def statistics():
    """Статистика по базе данных"""
    try:
        with get_db_connection() as conn:
            total = conn.execute('SELECT COUNT(*) as count FROM students').fetchone()['count']
            
            by_course = conn.execute('''
                SELECT course, COUNT(*) as count 
                FROM students 
                GROUP BY course 
                ORDER BY course
            ''').fetchall()
            
            by_specialty = conn.execute('''
                SELECT specialty, COUNT(*) as count 
                FROM students 
                GROUP BY specialty 
                ORDER BY count DESC
            ''').fetchall()
            
            avg_age = conn.execute('SELECT AVG(age) as avg FROM students').fetchone()['avg']
            avg_age = round(avg_age, 1) if avg_age else 0
            
        return render_template('stats.html', 
                             total=total, 
                             by_course=by_course, 
                             by_specialty=by_specialty,
                             avg_age=avg_age)
    except sqlite3.Error as e:
        flash(f'Ошибка получения статистики: {e}', 'error')
        return redirect(url_for('index'))

@app.route('/test-error')
def test_error():
    """Демонстрация обработки ошибок"""
    try:
        with get_db_connection() as conn:
            # Намеренно вызываем ошибку - несуществующая таблица
            conn.execute('SELECT * FROM nonexistent_table').fetchall()
    except sqlite3.Error as e:
        flash(f'Демонстрация обработки ошибки БД: {e}', 'error')
    
    return redirect(url_for('index'))

if __name__ == '__main__':
    init_db()
    app.run(debug=True)
