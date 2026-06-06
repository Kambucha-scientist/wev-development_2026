import random
from flask import Flask, render_template, request
from faker import Faker

fake = Faker()

app = Flask(__name__)
application = app



@app.route('/')
def index():
    return render_template('index.html')

@app.route('/about')
def about():
    return render_template('about.html', title='Об авторе')

@app.route('/request-info', methods=['GET', 'POST'])
def request_info():
    return render_template('request_info.html',url_params=request.args,headers=dict(request.headers),cookies=request.cookies,form_params=request.form,method=request.method)

@app.route('/check-phone', methods=['GET', 'POST'])
def check_phone():
    result = None
    error = None
    phone_raw = ''
    if request.method == 'POST':
        phone_raw = request.form.get('phone', '')
        allowed_chars = set('0123456789 ()-.+')
        if not all(c in allowed_chars for c in phone_raw):
            error = 'Недопустимый ввод. В номере телефона встречаются недопустимые символы.'
        else:
            digits = ''.join(filter(str.isdigit, phone_raw))
            stripped = phone_raw.strip()
            starts_with_8 = stripped.startswith('8')
            starts_with_plus7 = stripped.startswith('+7')

            if starts_with_8 or starts_with_plus7:
                if len(digits) != 11:
                    error = 'Недопустимый ввод. Неверное количество цифр.'
            else:
                if len(digits) != 10:
                    error = 'Недопустимый ввод. Неверное количество цифр.'

            if not error:
                if len(digits) == 10:
                    digits = '8' + digits
                else:  
                    if digits[0] != '8':
                        digits = '8' + digits[1:]
                formatted = f"{digits[0]}-{digits[1:4]}-{digits[4:7]}-{digits[7:9]}-{digits[9:11]}"
                result = formatted
    return render_template('check_phone.html',
                           phone_raw=phone_raw,
                           result=result,
                           error=error)


if __name__ == '__main__':
    application.run(debug=True)