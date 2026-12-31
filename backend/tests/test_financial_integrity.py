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


def test_budget_consistent_across_list_detail_page_and_ranking(ledger):
    add_invoice(paid=True)
    invoice = db.session.get(Invoice, 1)
    invoice.total_amount = 23
    db.session.get(Event, 1).total_budget = 110
    db.session.commit()
    # 购买支出 100，独立发票含税 23 且已报销，预算 110，超支 13。
    assert ledger.put('/api/records/1', json={'remarks': 'check'}).status_code == 200
    db.session.remove()
    listed = ledger.get('/api/events').json['data']['data']
    detail = ledger.get('/api/events/1').json['data']
    for event in (next(row for row in listed if row['event_id'] == 1), detail):
        assert event['spent_amount'] == event['invoice_total_amount'] == 123
        assert event['reimbursed_amount'] == 23
        assert event['remaining_budget'] == -13
    assert db.session.get(Event, 1).remaining_budget == -13
    page = ledger.get('/api/events/1/records?include_invoices=1').json['data']
    assert float(page['total_amount']) == sum(row['amount'] for row in page['records']) == 123
    assert float(page['pending_reimburse']) == 100
    assert ledger.get('/api/events/stats/user-summary').json['data']['rankings'][0]['total_amount'] == 123


def test_event_list_query_count_is_bounded(ledger):
    from sqlalchemy import event

    for index in range(8):
        leader = User(username=f'lead{index}', real_name='Lead', password_hash='x')
        db.session.add(Event(event_name=f'event{index}', creator_id=1, leader=leader, total_budget=100))
    db.session.commit()
    engine = db.engine
    queries = []

    def count_sql(conn, cursor, statement, *args):
        if statement.lstrip().upper().startswith('SELECT'):
            queries.append(statement)

    event.listen(engine, 'before_cursor_execute', count_sql)
    try:
        counts = []
        for size in (1, 10):
            db.session.remove()
            queries.clear()
            response = ledger.get(f'/api/events?page_size={size}')
            assert len(response.json['data']['data']) == size
            counts.append(len(queries))
        print('SELECT counts for 1 and 10 events:', counts)
        assert counts[1] <= counts[0] + 1 and counts[1] <= 12
    finally:
        event.remove(engine, 'before_cursor_execute', count_sql)


def test_invoice_edits_keep_tax_inclusive_totals(ledger):
    add_invoice()
    url = '/api/invoices/1'
    assert ledger.put(url, json={'amount': 21}).status_code == 200
    assert ledger.get('/api/events/1').json['data']['spent_amount'] == 121
    assert ledger.put(url, json={'total_amount': '23.105'}).status_code == 200
    assert ledger.put(url, json={'amount': 22}).status_code == 200
    assert ledger.get('/api/events/1').json['data']['spent_amount'] == 123.11
    assert ledger.put(url, json={'total_amount': 'NaN'}).status_code == 400
    assert ledger.get('/api/events/1').json['data']['remaining_budget'] == 876.89


def test_filter_and_sort_before_pagination(ledger):
    add_invoice()
    base = '/api/events/1/records'
    assert ledger.post(base, json=dict(payload(), item_name='USB_100%', invoice_files=[],
                                       amount=10, purchase_date='2025-01-01')).status_code == 201

    def fetch(**kwargs):
        response = ledger.get(base, query_string=dict(include_invoices=1, page_size=1, **kwargs))
        assert response.status_code == 200, response.json
        return response.json['data']

    assert fetch(sort='amount', order='asc')['records'][0]['display_id'] == 'P2'
    assert fetch(sort='amount', order='asc', page=2)['records'][0]['display_id'] == 'I1'
    assert fetch(q='sensor')['records'][0]['display_id'] == 'P1'
    assert fetch(q='%')['total_count'] == 1
    assert fetch(invoice_status='no_invoice')['records'][0]['display_id'] == 'P2'
    assert fetch(reimburse_status='reimbursed')['total_count'] == 0
    filtered = fetch(start_date='2026-01-01', end_date='2026-01-01', min_amount=50,
                     max_amount=100, uploader='finance')
    assert filtered['total_count'] == 1 and float(filtered['total_amount']) == 100
    assert fetch(highlight='P1')['records'][0]['display_id'] == 'P1'
    assert fetch(highlight='I1')['records'][0]['display_id'] == 'I1'
    assert ledger.get(base + '?include_invoices=1&min_amount=NaN').status_code == 400


def test_edit_and_remove_individual_invoices(ledger):
    url = '/api/records/1'
    files = [dict(file_key='a.png', amount=25, invoice_number='A', invoice_date='2026-01-01'),
             dict(file_key='b.png', amount=35, invoice_number='B', invoice_date='2026-01-02')]

    def save(entries):
        response = ledger.put(url, json=dict(invoice_files=entries, invoice_number='stale',
                                             invoice_date='2020-01-01', total_amount=999, amount=70))
        assert response.status_code == 200, response.json
        return ledger.get('/api/events/1/records').json['data']['records'][0]

    first = save(files)
    assert first['invoice_number'] == 'A' and first['total_amount'] == 60
    second_id = first['invoice_files'][1]['file_id']
    files[1].update(amount=45, invoice_number='B2', item_name='sensor')
    updated = save(files)
    assert updated['amount'] == 70 and updated['invoice_files'][1]['item_name'] == 'sensor'
    remaining = save(files[1:])
    assert remaining['invoice_files'][0]['file_id'] == second_id
    assert remaining['amount'] == 45 and remaining['invoice_number'] == 'B2'
    assert remaining['invoice_date'] == '2026-01-02'
    files[1].update(invoice_number='', invoice_date='')
    cleared = save(files[1:])
    assert not cleared['invoice_number'] and not cleared['invoice_date']
    empty = save([])
    assert not empty['invoice_files'] and not empty['has_invoice']
    assert empty['total_amount'] == 0 and empty['amount'] == 70


def test_invalid_invoice_batch_keeps_original(ledger):
    item = dict(file_key='one.png', file_md5='same', amount=10)
    for bad in (None, {}, [item, {}], [item, item], [item, dict(item, file_key='two.png')],
                [item, dict(file_key='two.png')], [dict(item, amount='NaN')]):
        res = ledger.put('/api/records/1', json=dict(invoice_files=bad))
        assert res.status_code == 400, bad
        row = record()
        assert row.invoice_file_key == 'a.png' and row.amount == 100
    res = ledger.post('/api/events/1/records', json=dict(payload(), invoice_files=[item, item]))
    assert res.status_code == 400


def test_preview_only_reparse_does_not_commit_edits(ledger, monkeypatch):
    from routes import purchase_records as route
    monkeypatch.setattr(route, '_read_file_bytes', lambda key: b'image')
    monkeypatch.setattr(route.invoice_parser, 'is_available', lambda: True)
    monkeypatch.setattr(route.invoice_parser, 'parse_file', lambda *args: {
        'success': True, 'data': {'total_amount': '66.00', 'invoice_number': 'new'}
    })
    res = ledger.post('/api/records/1/re-parse-invoice', json={'preview_only': True})
    assert res.status_code == 200 and float(res.json['data']['parsed_info']['amount']) == 66
    row = record()
    assert row.total_amount == row.amount == 100 and not row.invoice_number


def test_duplicate_checks_cover_secondary_attachments_and_release_removed_files(ledger):
    first = dict(file_key='a.png', file_md5='first', amount=20)
    second = dict(file_key='b.png', file_md5='second', amount=30)
    url = '/api/records/1'
    assert ledger.put(url, json=dict(invoice_files=[first, second])).status_code == 200
    duplicate = dict(payload(), invoice_files=[dict(second, file_key='copy.png')])
    assert ledger.post('/api/events/1/records', json=duplicate).status_code == 400
    assert ledger.put(url, json=dict(invoice_files=[first])).status_code == 200
    assert ledger.post('/api/events/1/records', json=duplicate).status_code == 201
