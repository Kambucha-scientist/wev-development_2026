import os
import re
from functools import wraps
from flask import Flask, render_template, session, request, redirect, flash, url_for
from logs_blueprint import logs_bp
from faker import Faker
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from hashlib import sha256

from db import db
from models import UserModel, RoleModel, VisitLog, get_role_by_id, get_role_id_by_name, get_user_by_id

#---------------- Сетап приложения -------------------------
fake = Faker()

app = Flask(__name__)
app.secret_key = os.urandom(24)



login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login' 
login_manager.login_message = 'Пожалуйста, войдите, чтобы получить доступ к этой странице.'
login_manager.login_message_category = 'danger' 

app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///C:/Users/Admin/Desktop/Мосполитех/Вебv2/lab5/app/mysql.db'

db.init_app(app)

app.register_blueprint(logs_bp)
#----------------- Вспомогательные функции ---------------------------

def login_check(login: str) -> bool:
    return len(login)>=5 and bool(re.match(r'^[a-zA-Z]+$', login))

def password_check(password: str) -> bool:
    if not isinstance(password, str):
        return False

    if len(password) < 8 or len(password) > 128:
        return False

    if any(c.isspace() for c in password):
        return False

    allowed_pattern = re.compile(
        r'^[A-Za-zА-Яа-яЁё0-9~!?@#$%^&*_\-+\(\)\[\]\{\}><\/\\\|"\'.:,;]+$'
    )
    if not allowed_pattern.match(password):
        return False

    if not re.search(r'[a-zа-яё]', password):
        return False

    if not re.search(r'[A-ZА-ЯЁ]', password):
        return False

    if not re.search(r'[0-9]', password):
        return False

    return True

def check_password_hash(password: str, hashed: str):
    return sha256(password.encode()).hexdigest() == hashed

def check_rights(required_role):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            if not current_user.is_authenticated:
                flash('Пожалуйста, войдите в систему.', 'danger')
                return redirect(url_for('login'))
            if current_user.role and current_user.role.name == required_role:
                return func(*args, **kwargs)
            flash('У вас недостаточно прав для доступа к данной странице.', 'danger')
            return redirect(url_for('index'))
        return wrapper
    return decorator

#--------------------- Routes, Views и User_loader ----------------------------------
@login_manager.user_loader
def load_user(user_id):
    user = UserModel.query.get(user_id)
    return user

@app.context_processor
def inject_current_user():
    return dict(current_user=current_user)

@app.before_request
def log_visit():
    if request.endpoint and (request.endpoint in ['static', 'logout', 'create_user', 'delete_user', 'update_user', 'favicon.ico'] or request.endpoint.startswith('logs.')):
        return
    
    user_id = current_user.id if current_user.is_authenticated else None
    log = VisitLog(path=request.path, user_id=user_id)
    db.session.add(log)
    db.session.commit()

@app.route('/')
def index():
    users = UserModel.query.all()
    users_data = []
    for user in users:
        if user.role_id is None:
            role = None
        else:
            role = get_role_by_id(user.role_id).name
        users_data.append({'id':user.id,'name':user.name,'last name':user.last_name,'patronym':user.patronym,'role':role})
            
    return render_template('index.html',users=users_data)

@app.route('/about')
def about():
    return render_template('about.html', title='Об авторе')

@app.route('/visits')
def visits():
    counter = session.get('visits', 0)
    counter += 1
    session['visits'] = counter
    return render_template('visits.html', visits=counter)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        hashed_password = sha256(password.encode()).hexdigest()
        print(username)
        print(hashed_password)
        remember = True if request.form.get('remember') else False
        user = UserModel.query.filter_by(username=username, password=hashed_password).one_or_none()
        print(user)
        if user is not None:
            login_user(user, remember=remember)
            flash('Вы успешно вошли!', 'success')
            next_page = request.args.get('next')
            if next_page and next_page.startswith('/'):
                return redirect(next_page)
            return redirect(url_for('index'))
        else:
            flash('Неверный логин или пароль', 'danger')
            return redirect(url_for('login'))

    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Вы вышли из системы', 'info')
    return redirect(url_for('index'))

@app.route('/secret')
@login_required
def secret():
    return render_template('secret.html')

@app.route('/view')
def view():
    _id = request.args.get('id')
    if _id is None:
        status = 400
        return render_template('view.html',status=status)
    user = get_user_by_id(_id)
    if user is None:
        status = 404
        return render_template('view.html',status=status)
    
    if current_user.is_authenticated:
        if current_user.role.name != 'admin' and current_user.id != user.id:
            flash('У вас недостаточно прав для просмотра этого профиля.', 'danger')
            return redirect(url_for('index'))

    if user.role_id is None:
        role = None
    else:
        role = get_role_by_id(user.role_id).name
    data = {'id':user.id,'login':user.username,'name':user.name,'last name':user.last_name,'patronym':user.patronym,'role':role}
    return render_template('view.html',status=200,data=data)

@app.route('/user_creation')
@login_required
def user_creation():
    form = {}
    errors = {}
    roles = RoleModel.query.all()
    return render_template('user_creation.html', form=form, errors=errors, roles=roles, current_user=current_user)

@app.route('/create_user', methods=['POST'])
@check_rights('Админ')
def create_user():
    login = request.form.get('login')
    password = request.form.get('password')
    

    name = request.form.get('name')
    last_name = request.form.get('lastname')

    patronym = request.form.get('patronym')
    role = request.form.get('role')

    form = {
        'login':login,
        'password':password,
        'name':name,
        'lastname':last_name,
        'patronym':patronym,
    }

    errors = {}

    if not login:
        errors['login'] = 'Логин обязателен для заполнения'
    elif len(login) < 5:
        errors['login'] = 'Логин должен содержать не менее 5 символов'
    elif not re.match(r'^[a-zA-Z0-9]+$', login):
        errors['login'] = 'Логин может содержать только латинские буквы и цифры'
    else:
        existing_user = UserModel.query.filter_by(username=login).first()
        if existing_user:
            errors['login'] = 'Пользователь с таким логином уже существует'

    
    if not (password_check(password)):
        errors['password'] =  (
            'Пароль должен быть длиной 8–128 символов, содержать хотя бы одну заглавную и одну строчную букву, '
            'хотя бы одну цифру, не содержать пробелов и использовать только разрешённые символы '
            '(латиница, кириллица, цифры, ~!?@#$%^&*_-+()[]{}><\\|"\'.,:;)'
        )
    
    if errors:
        roles = RoleModel.query.all()
        return render_template('user_creation.html',
                               form=form,
                               errors=errors,
                               roles=roles,
                               is_edit=False,
                               current_user=current_user)

    role = get_role_id_by_name(role)
    hashed_password = sha256(password.encode()).hexdigest()

    if patronym=='': patronym=None

    new_user = UserModel(
        username=login,
        password=hashed_password,
        name=name,
        last_name=last_name,
        patronym=patronym,
        role_id=role
    )

    try:
        db.session.add(new_user)
        db.session.commit()
        return redirect(url_for('index'))
    except Exception as e:
        flash(f'Ошибка при сохранении: {str(e)}', 'danger')
        roles = RoleModel.query.all()
        return render_template('user_creation.html',
                               form=form,
                               errors={},   
                               roles=roles,
                               is_edit=False,
                               current_user=current_user)
    
@app.route('/edit_user')
@login_required
def edit_user():
    _id = request.args.get('id')
    user = UserModel.query.get_or_404(_id)
    if current_user.role.name != 'admin' and current_user.id != user.id:
        flash('У вас недостаточно прав для редактирования этого пользователя.', 'danger')
        return redirect(url_for('index'))
    form_data = {
        'id': user.id,
        'name': user.name,
        'lastname': user.last_name or '',
        'patronym': user.patronym or '',
        'role': user.role.name if user.role else ''
    }
    roles = RoleModel.query.all()
    errors = {}
    return render_template('edit_user.html', 
                           user=user,
                           form=form_data,
                           errors=errors,
                           roles=roles,
                           is_edit=True)

@app.route('/update_user', methods=['POST'])
@login_required
def update_user():

    _id = request.args.get('id')
    user = UserModel.query.get_or_404(_id)
    
    name = request.form.get('name', '').strip()
    last_name = request.form.get('lastname', '').strip() or None
    patronym = request.form.get('patronym', '').strip() or None
    role_name = request.form.get('role', '').strip()
    
    errors = {}
    
    if not name:
        errors['name'] = 'Имя обязательно для заполнения'
    
    role_id = user.role_id  
    if role_name:
        role = RoleModel.query.filter_by(name=role_name).first()
        if role is None:
            errors['role'] = 'Выбранная роль не существует'
        else:
            role_id = role.id
    else:
        role_id = None
    
    if errors:
    
        form_data = {
            'id': user.id,
            'name': name,
            'lastname': last_name or '',
            'patronym': patronym or '',
            'role': role_name
        }
        roles = RoleModel.query.all()
        return render_template('edit_user.html',
                               user=user,
                               form=form_data,
                               errors=errors,
                               roles=roles,
                               is_edit=True)
    

    user.name = name
    user.last_name = last_name
    user.patronym = patronym
    user.role_id = role_id
    
    try:
        db.session.commit()
        flash('Данные пользователя успешно обновлены', 'success')
        return redirect(url_for('index'))
    except Exception as e:
        db.session.rollback()
        flash(f'Ошибка при сохранении: {str(e)}', 'danger')
        form_data = {
            'id': user.id,
            'name': name,
            'lastname': last_name or '',
            'patronym': patronym or '',
            'role': role_name
        }
        roles = RoleModel.query.all()
        return render_template('edit_user.html',
                               user=user,
                               form=form_data,
                               errors=errors,
                               roles=roles,
                               is_edit=True)
    
@app.route('/delete_user/<int:id>', methods=['POST'])
@check_rights('Админ')
def delete_user(id):
    user = UserModel.query.get_or_404(id)
    

    if user.id == current_user.id:
        flash('Вы не можете удалить свою собственную учётную запись', 'danger')
        return redirect(url_for('index'))
    
    try:
        db.session.delete(user)
        db.session.commit()
        flash(f'Пользователь {user.last_name} {user.name} успешно удалён', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Ошибка при удалении: {str(e)}', 'danger')
    
    return redirect(url_for('index'))

@app.route('/change_password', methods=['GET'])
@login_required
def change_password():
    return render_template('change_password.html')

@app.route('/change_password', methods=['POST'])
@login_required
def change_password_post():
    old_password = request.form.get('old_password', '')
    new_password = request.form.get('new_password', '')
    confirm_password = request.form.get('confirm_password', '')

    errors = {}

    if not check_password_hash(old_password, current_user.password):
        errors['old_password'] = 'Неверный старый пароль'

    if not new_password:
        errors['new_password'] = 'Новый пароль не может быть пустым'
    elif not password_check(new_password):
        errors['new_password'] = (
            'Пароль должен быть длиной 8–128 символов, содержать хотя бы одну заглавную и одну строчную букву, '
            'хотя бы одну цифру, не содержать пробелов и использовать только разрешённые символы'
        )

    if new_password != confirm_password:
        errors['confirm_password'] = 'Пароли не совпадают'

    if errors:
        return render_template('change_password.html', errors=errors)

    hashed = sha256(new_password.encode()).hexdigest()
    current_user.password = hashed
    try:
        db.session.commit()
        flash('Пароль успешно изменён', 'success')
        return redirect(url_for('index'))
    except Exception as e:
        db.session.rollback()
        flash(f'Ошибка при сохранении: {str(e)}', 'danger')
        return render_template('change_password.html', errors=errors)

#----------- Запуск -------------
if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)
    
