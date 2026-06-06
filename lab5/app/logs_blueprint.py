from flask import Blueprint, render_template, request, redirect, url_for, flash, Response
from flask_login import current_user, login_required
from models import UserModel, VisitLog
from db import db
from sqlalchemy import func, desc
import csv
import io

logs_bp = Blueprint('logs', __name__, url_prefix='/logs')

def get_visits_query():
    if current_user.role.name == 'Админ':
        return VisitLog.query
    else:
        return VisitLog.query.filter_by(user_id=current_user.id)

@logs_bp.route('/')
@login_required
def visit_logs():
    page = request.args.get('page', 1, type=int)
    query = get_visits_query().order_by(desc(VisitLog.created_at))
    pagination = query.paginate(page=page, per_page=20, error_out=False)
    logs = pagination.items
    return render_template('logs/index.html', logs=logs, pagination=pagination, current_user=current_user)

@logs_bp.route('/stats/pages')
@login_required
def stats_pages():
    if not (current_user.role.name == 'Админ'):
        flash('У вас недостаточно прав для просмотра этой страницы.', 'danger')
        return redirect(url_for('logs.visit_logs'))
    stats = db.session.query(VisitLog.path, func.count(VisitLog.id).label('count')) \
                      .group_by(VisitLog.path) \
                      .order_by(desc('count')).all()
    return render_template('logs/stats_pages.html', stats=stats, current_user=current_user)

@logs_bp.route('/stats/pages/export')
@login_required
def export_pages_csv():
    if not (current_user.role.name == 'Админ'):
        flash('У вас недостаточно прав для доступа к этой странице.', 'danger')
        return redirect(url_for('logs.visit_logs'))
    stats = db.session.query(VisitLog.path, func.count(VisitLog.id).label('count')) \
                      .group_by(VisitLog.path) \
                      .order_by(desc('count')).all()
    output = io.BytesIO()
    # TextIOWrapper с utf-8-sig сам добавит BOM
    wrapper = io.TextIOWrapper(output, encoding='utf-8-sig', newline='')
    writer = csv.writer(wrapper)
    writer.writerow(['Страница', 'Количество посещений'])
    for path, count in stats:
        writer.writerow([path, count])
    wrapper.flush()  # обязательно сбрасываем буфер

    response = Response(output.getvalue(), mimetype='text/csv')
    response.headers['Content-Disposition'] = 'attachment; filename=pages_stats.csv'
    return response

@logs_bp.route('/stats/users')
@login_required
def stats_users():
    if not (current_user.role.name == 'Админ'):
        flash('У вас недостаточно прав для просмотра этой страницы.', 'danger')
        return redirect(url_for('logs.visit_logs'))
    stats = db.session.query(VisitLog.user_id, func.count(VisitLog.id).label('count')) \
                      .group_by(VisitLog.user_id) \
                      .order_by(desc('count')).all()
    data = []
    for user_id, count in stats:
        if user_id:
            user = UserModel.query.get(user_id)
            name = f"{user.last_name or ''} {user.name or ''} {user.patronym or ''}".strip() or user.username
        else:
            name = "Неаутентифицированный пользователь"
        data.append({'user': name, 'count': count})
    return render_template('logs/stats_users.html', stats=data)

@logs_bp.route('/stats/users/export')
@login_required
def export_users_csv():
    if not (current_user.role.name == 'Админ'):
        flash('У вас недостаточно прав для доступа к этой странице.', 'danger')
        return redirect(url_for('logs.visit_logs'))
    stats = db.session.query(VisitLog.user_id, func.count(VisitLog.id).label('count')) \
                      .group_by(VisitLog.user_id) \
                      .order_by(desc('count')).all()
    output = io.BytesIO()
    wrapper = io.TextIOWrapper(output, encoding='utf-8-sig', newline='')
    writer = csv.writer(wrapper)
    writer.writerow(['Пользователь', 'Количество посещений'])
    for user_id, count in stats:
        if user_id:
            user = UserModel.query.get(user_id)
            name = f"{user.last_name or ''} {user.name or ''} {user.patronym or ''}".strip() or user.username
        else:
            name = "Неаутентифицированный пользователь"
        writer.writerow([name, count])
    wrapper.flush()

    response = Response(output.getvalue(), mimetype='text/csv')
    response.headers['Content-Disposition'] = 'attachment; filename=users_stats.csv'
    return response