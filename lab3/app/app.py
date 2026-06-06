import os
from flask import Flask, render_template, session, request, redirect, flash, url_for
from faker import Faker
from flask_login import LoginManager, login_user, logout_user, login_required, current_user, UserMixin


fake = Faker()

app = Flask(__name__)
application = app
app.secret_key = os.urandom(24)


login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login' 
login_manager.login_message = 'Пожалуйста, войдите, чтобы получить доступ к этой странице.'
login_manager.login_message_category = 'danger'

class User(UserMixin):
    def __init__(self, id, username, password):
        self.id = id
        self.username = username
        self.password = password

Users = [User(1,"user","qwerty")]

@login_manager.user_loader
def load_user(user_id):
    if user_id == '1':
        return User(user_id, "user","qwerty")
    return None


@app.route('/')
def index():
    return render_template('index.html')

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
        remember = True if request.form.get('remember') else False
        if [username, password] == [Users[0].username, Users[0].password]:
            user = Users[0]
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


if __name__ == '__main__':
    application.run(debug=True)