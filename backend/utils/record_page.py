"""购买页统一分页。先按类型和主键取一页，再加载这一页的附件。"""
from sqlalchemy import case, func, literal, select, union_all
from sqlalchemy.orm import joinedload, selectinload

from models import db, Invoice, PurchaseRecord


def _entries(model, event_id, uploader_id):
    purchase = model is PurchaseRecord
    billed = case((model.has_invoice, model.total_amount), else_=0) if purchase else model.total_amount
    stmt = select(
        literal('P' if purchase else 'I').label('kind'),
        (model.record_id if purchase else model.invoice_id).label('id'),
        model.created_at, (model.amount if purchase else model.total_amount).label('amount'),
        billed.label('billed'),
        case((model.is_reimbursed, 0), else_=billed).label('pending'),
    ).where(model.event_id == event_id, model.is_deleted.is_(False))
    if uploader_id is not None:
        stmt = stmt.where(model.uploader_id == uploader_id)
    return stmt


def record_page(event_id, uploader_id, page, page_size, include_invoices):
    entries = _entries(PurchaseRecord, event_id, uploader_id)
    if include_invoices:
        entries = union_all(entries, _entries(Invoice, event_id, uploader_id))
    rows = entries.subquery().c
    total, spent, billed, pending = db.session.execute(select(
        func.count(rows.id), func.sum(rows.amount), func.sum(rows.billed), func.sum(rows.pending)
    )).one()
    pages = max(1, (total + page_size - 1) // page_size)
    if include_invoices:
        page = min(page, pages)
    keys = db.session.execute(
        select(rows.kind, rows.id).order_by(rows.created_at.desc(), rows.kind, rows.id.desc())
        .offset((page - 1) * page_size).limit(page_size)
    ).all()
    pids = [key for kind, key in keys if kind == 'P']
    iids = [key for kind, key in keys if kind == 'I']
    purchases = PurchaseRecord.query.options(
        joinedload(PurchaseRecord.uploader), selectinload(PurchaseRecord.files)
    ).filter(PurchaseRecord.record_id.in_(pids)).all() if pids else []
    invoices = Invoice.query.options(joinedload(Invoice.uploader)).filter(
        Invoice.invoice_id.in_(iids)
    ).all() if iids else []
    summary = {
        'total_count': total, 'total_amount': str(spent or 0),
        'invoice_total': str(billed or 0), 'pending_reimburse': str(pending or 0),
        'pagination': dict(page=page, page_size=page_size, total=total, total_pages=pages),
    }
    return keys, purchases, invoices, summary
