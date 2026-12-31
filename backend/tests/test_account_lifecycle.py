"""账号生命周期必须在应用工厂注册 JWT 回调后验证。"""
import pytest
from flask_jwt_extended import create_access_token
from werkzeug.security import generate_password_hash

from models import db, User


@pytest.fixture
def accounts(tmp_path, monkeypatch):
    import app
    monkeypatch.setattr(app.Config, 'SQLALCHEMY_DATABASE_URI',
                        'sqlite:///' + (tmp_path / 'accounts.sqlite').as_posix())
    monkeypatch.setenv('ADMIN_PASSWORD', 'initial')
    application = app.create_app()
    with application.app_context():
        person = User(username='member', real_name='Member',
                      password_hash=generate_password_hash('sample'))
        db.session.add(person)
        db.session.commit()
        uid = person.user_id
        admin_id = User.query.filter_by(username='admin').one().user_id

        def auth(identity):
            return {'Authorization': 'Bearer ' + create_access_token(identity=str(identity))}

        return application, application.test_client(), uid, auth(uid), auth(admin_id)


def test_deletion_blocks_login_and_previous_session(accounts):
    _, client, uid, member, admin = accounts
    credentials = dict(username='member', password='sample')
    assert client.post('/api/auth/login', json=credentials).status_code == 200
    assert client.get('/api/events', headers=member).status_code == 200
    assert client.delete(f'/api/auth/users/{uid}', headers=admin).status_code == 200
    assert client.post('/api/auth/login', json=credentials).status_code == 401
    assert client.get('/api/events', headers=member).status_code == 401


def test_startup_keeps_existing_password(accounts, monkeypatch):
    import app
    application, client, *_ = accounts
    monkeypatch.setenv('ADMIN_PASSWORD', 'different')
    app._seed_admin_user(application)
    assert client.post('/api/auth/login', json=dict(username='admin', password='initial')).status_code == 200


def test_reinitialization_stops_previous_scheduler(accounts):
    from utils import backup_service
    application, *_ = accounts
    previous = backup_service._scheduler
    backup_service.init_backup_service(application)
    assert not previous.running
    assert backup_service._scheduler.running
