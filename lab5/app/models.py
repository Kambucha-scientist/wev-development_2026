from datetime import datetime, timezone,timedelta
from flask_login import UserMixin
from db import db

def now_utc3():
    return (datetime.now())

class UserModel(db.Model, UserMixin):
    __tablename__ = 'users'
    id = db.Column(db.Integer(), primary_key=True)
    username = db.Column(db.String(255), nullable=False, unique=True)
    name = db.Column(db.String(255), nullable=False)
    last_name = db.Column(db.String(255), nullable=False)
    patronym = db.Column(db.String(255), nullable=True)
    password = db.Column(db.String(255), nullable=False)
    created_on = db.Column(db.DateTime(), default=datetime.now(timezone.utc), nullable=True)

    role_id = db.Column(db.Integer(), db.ForeignKey('roles.id'), nullable=True)
    role = db.relationship('RoleModel', backref='users', lazy=True)

class RoleModel(db.Model):
    __tablename__ = 'roles'
    id = db.Column(db.Integer(), primary_key=True)
    name = db.Column(db.String(255), nullable=False)
    description = db.Column(db.String(255), nullable=False)

class VisitLog(db.Model):
    __tablename__ = 'visit_logs'
    id = db.Column(db.Integer, primary_key=True)
    path = db.Column(db.String(100), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    created_at = db.Column(db.DateTime, default=now_utc3)

    user = db.relationship('UserModel', backref='visits')

def get_role_by_id(_id: int):
    role = RoleModel.query.filter_by(id=_id).one_or_none()
    return role

def get_role_id_by_name(name: str) -> int | None:
    role = RoleModel.query.filter_by(name=name).one_or_none()
    if role is None: return role
    return role.id

def get_user_by_id(_id: int):
    user = UserModel.query.filter_by(id=_id).one_or_none()
    return user