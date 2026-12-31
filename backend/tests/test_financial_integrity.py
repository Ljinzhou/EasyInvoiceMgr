"""临时 SQLite 上的账务接口回归测试。"""
from datetime import date

import pytest
from flask_jwt_extended import JWTManager, create_access_token

from models import db, Event, Invoice, PurchaseRecord, User


@pytest.fixture
def ledger(app):
    from routes.events import events_bp
    from routes.invoices import invoices_bp
    from routes.purchase_records import purchase_records_bp

    JWTManager(app)
    for bp in (events_bp, invoices_bp, purchase_records_bp):
        app.register_blueprint(bp, url_prefix='/api')
    user = User(username='finance', password_hash='x', real_name='Finance', user_type='admin')
    db.session.add(user)
    db.session.flush()
    for name in ('source', 'target'):
        db.session.add(Event(event_name=name, creator_id=user.user_id, total_budget=1000))
    db.session.commit()
    client = app.test_client()
    client.environ_base['HTTP_AUTHORIZATION'] = 'Bearer ' + create_access_token(identity=str(user.user_id))
    response = client.post('/api/events/1/records', json=payload())
    assert response.status_code == 201, response.json
    db.session.remove()
    return client


def payload():
    return dict(item_name='sensor', purchase_platform='shop', purchase_date='2026-01-01',
                amount=100, receipt_image_url='receipt.png',
                invoice_files=[dict(file_key='a.png', amount=100)])


def record():
    db.session.remove()
    return db.session.get(PurchaseRecord, 1)


def add_invoice(paid=False):
    db.session.add(Invoice(event_id=1, uploader_id=1, file_name='one.pdf', image_url='one.pdf',
                           project_name='invoice', amount=20, total_amount=20,
                           invoice_date=date.today(), is_reimbursed=paid))
    db.session.commit()


def transfer(client, ids):
    return client.post('/api/records/batch-transfer', json=dict(record_ids=ids, target_event_id=2))


def test_transfer_rejects_mixed_identity_before_writes(ledger):
    add_invoice()
    for bad in ('I1', '1x', 'P1P', 1.0, True, None):
        assert transfer(ledger, ['P1', bad]).status_code == 400
        assert record().event_id == 1
    assert transfer(ledger, ['P1']).status_code == 200
    assert record().event_id == 2
    assert db.session.get(Invoice, 1).event_id == 1


def test_transfer_rolls_back_on_stats_failure(ledger, monkeypatch):
    from utils.operation_log import OperationLog

    def fail(event_id):
        raise RuntimeError('stats unavailable')

    monkeypatch.setattr('routes.purchase_records.recalc_event_stats', fail)
    failure = transfer(ledger, [1])
    assert failure.status_code == 500 and failure.json['message'] == 'stats unavailable'
    assert record().event_id == 1
    assert OperationLog.query.filter_by(action_type='transfer_record').count() == 0


def test_reimbursed_records_are_locked(ledger):
    add_invoice(paid=True)
    url = '/api/records/1'
    assert ledger.post(url + '/reimburse').status_code == 200
    for path in (url, '/api/invoices/1'):
        assert ledger.put(path, json={'remarks': 'note'}).status_code == 200
        assert ledger.put(path, json={'amount': 500}).status_code == 409
        assert ledger.delete(path).status_code == 409
    assert ledger.post(url + '/re-parse-invoice', json={}).status_code == 409
    assert ledger.post(url + '/transfer', json={'target_event_id': 2}).status_code == 409
    assert ledger.post('/api/events/1/records', json=payload()).status_code == 201
    assert transfer(ledger, [2, 1]).status_code == 409
    row = record()
    assert row.is_reimbursed and row.amount == 100 and row.remarks == 'note'
    assert db.session.get(PurchaseRecord, 2).event_id == 1


def test_invoice_details_override_stale_total_and_delete_refreshes_event(ledger):
    files = [{'file_key': 'a.png', 'amount': 100}, {'file_key': 'b.png', 'amount': 50}]
    url = '/api/records/1'
    assert ledger.put(url, json={'invoice_files': files, 'total_amount': 100}).status_code == 200
    row = record()
    assert row.total_amount == row.amount == 150
    assert db.session.get(Event, 1).invoice_total_amount == 150
    assert ledger.delete(url).status_code == 200
    assert record().is_deleted
    event = db.session.get(Event, 1)
    assert event.purchase_record_count == event.invoice_total_amount == 0


def test_reparse_updates_amount_and_stats(ledger, monkeypatch):
    from routes import purchase_records as route
    monkeypatch.setattr(route, '_read_file_bytes', lambda key: b'image')
    monkeypatch.setattr(route.invoice_parser, 'is_available', lambda: True)
    monkeypatch.setattr(route.invoice_parser, 'parse_file', lambda *args: {
        'success': True, 'data': {'total_amount': '88.25'}
    })
    res = ledger.post('/api/records/1/re-parse-invoice', json={})
    assert res.status_code == 200, res.json
    row = record()
    assert row.amount == row.total_amount == 88.25
    assert db.session.get(Event, 1).invoice_total_amount == 88.25


def test_protect_project_lifecycle(ledger):
    assert ledger.delete('/api/events/1').status_code == 400
    assert ledger.delete('/api/events/2').status_code == 200
    assert ledger.post('/api/events/2/records', json=payload()).status_code == 404
    assert ledger.get('/api/events/2/records').status_code == 404


def test_combined_pages_have_stable_totals_and_distinct_ids(ledger):
    add_invoice()
    base = '/api/events/1/records'
    assert ledger.get(base).json['data']['total_count'] == 1
    seen = set()
    for page in (1, 2):
        data = ledger.get(base, query_string=dict(include_invoices=1, page_size=1, page=page)).json['data']
        assert data['pagination']['total'] == data['total_count'] == 2
        assert float(data['total_amount']) == float(data['pending_reimburse']) == 120
        assert len(data['records']) == 1
        seen.add(data['records'][0]['display_id'])
    assert seen == {'P1', 'I1'}
    empty = ledger.get(base + '?include_invoices=1&uploader_id=999').json['data']
    assert empty['records'] == [] and float(empty['total_amount']) == 0


def test_unrelated_user_cannot_change_invoice_note(ledger):
    add_invoice(paid=True)
    user = User(username='reader', password_hash='x', real_name='Reader')
    db.session.add(user)
    db.session.commit()
    token = create_access_token(identity=str(user.user_id))
    result = ledger.put('/api/invoices/1', json={'remarks': 'changed'},
                        headers={'Authorization': 'Bearer ' + token})
    assert result.status_code == 403


def test_manual_total_survives_without_parsed_amounts(ledger):
    url = '/api/records/1'
    result = ledger.put(url, json={'invoice_files': [{'file_key': 'manual.png'}], 'total_amount': 75})
    assert result.status_code == 200
    row = record()
    assert row.amount == row.total_amount == 75
    assert ledger.put(url, json={'invoice_files': [], 'amount': 80, 'total_amount': 75}).status_code == 200
    row = record()
    assert row.amount == 80 and not row.has_invoice and row.total_amount == 0
