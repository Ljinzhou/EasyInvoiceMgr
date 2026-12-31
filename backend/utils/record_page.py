"""购买页统一分页。先按类型和主键取一页，再加载这一页的附件。"""
from datetime import date
from decimal import Decimal, InvalidOperation

from sqlalchemy import case, func, literal, select, union_all
from sqlalchemy.orm import joinedload, selectinload

from models import db, Invoice, PurchaseRecord, User


class InvalidFilter(ValueError):
    pass


def _filters(args):
    values = {}
    for key in ('start_date', 'end_date', 'min_amount', 'max_amount'):
        if not args.get(key):
            continue
        try:
            if key.endswith('_date'):
                values[key] = date.fromisoformat(args[key])
            else:
                amount = Decimal(args[key])
                if not amount.is_finite() or not 0 <= amount < 10**10:
                    raise ValueError
                values[key] = amount
        except (InvalidOperation, ValueError):
            raise InvalidFilter('请输入有效的日期和非负金额') from None
    for low, high in [('start_date', 'end_date'), ('min_amount', 'max_amount')]:
        if low in values and high in values and values[low] > values[high]:
            raise InvalidFilter('筛选范围的起始值不能大于结束值')
    return values


def _entries(model, event_id, uploader_id, args, bounds):
    purchase = model is PurchaseRecord
    billed = case((model.has_invoice, model.total_amount), else_=0) if purchase else model.total_amount
    amount = model.amount if purchase else model.total_amount
    purchased = model.purchase_date if purchase else model.invoice_date
    name = model.item_name if purchase else func.coalesce(func.nullif(model.project_name, ''), model.file_name)
    platform = model.purchase_platform if purchase else literal('发票上传')
    has_invoice = model.has_invoice if purchase else literal(True)
    stmt = select(
        literal('P' if purchase else 'I').label('kind'),
        (model.record_id if purchase else model.invoice_id).label('id'),
        model.created_at, amount.label('amount'), purchased.label('purchase_date'),
        name.label('item_name'), platform.label('purchase_platform'),
        billed.label('billed'),
        case((model.is_reimbursed, 0), else_=billed).label('pending'),
    ).where(model.event_id == event_id, model.is_deleted.is_(False))
    if uploader_id is not None:
        stmt = stmt.where(model.uploader_id == uploader_id)
    if args.get('q'):
        stmt = stmt.where(name.icontains(args['q'], autoescape=True))
    if args.get('uploader'):
        stmt = stmt.join(User, User.user_id == model.uploader_id).where(
            User.real_name.icontains(args['uploader'], autoescape=True)
        )
    if args.get('invoice_status') in ('has_invoice', 'no_invoice'):
        stmt = stmt.where(has_invoice.is_(args['invoice_status'] == 'has_invoice'))
    if args.get('reimburse_status') in ('reimbursed', 'not_reimbursed'):
        stmt = stmt.where(model.is_reimbursed.is_(args['reimburse_status'] == 'reimbursed'))
    if 'start_date' in bounds:
        stmt = stmt.where(purchased >= bounds['start_date'])
    if 'end_date' in bounds:
        stmt = stmt.where(purchased <= bounds['end_date'])
    if 'min_amount' in bounds:
        stmt = stmt.where(amount >= bounds['min_amount'])
    if 'max_amount' in bounds:
        stmt = stmt.where(amount <= bounds['max_amount'])
    return stmt


def record_page(event_id, uploader_id, page, page_size, include_invoices, args):
    bounds = _filters(args)
    entries = _entries(PurchaseRecord, event_id, uploader_id, args, bounds)
    if include_invoices:
        entries = union_all(entries, _entries(Invoice, event_id, uploader_id, args, bounds))
    rows = entries.subquery().c
    total, spent, billed, pending = db.session.execute(select(
        func.count(rows.id), func.sum(rows.amount), func.sum(rows.billed), func.sum(rows.pending)
    )).one()
    pages = max(1, (total + page_size - 1) // page_size)
    if include_invoices:
        page = min(page, pages)
    sort = args.get('sort')
    column = rows[sort] if sort in ('purchase_date', 'item_name', 'purchase_platform', 'amount') else rows.created_at
    order = (column.asc() if args.get('order') == 'asc' else column.desc(), rows.kind, rows.id.desc())

    # 日志深链接按同一排序规则定位，避免同号发票与购买记录同时高亮。
    target = args.get('highlight', '')
    if target and target[0] in 'PI' and target[1:].isdecimal() and len(target) <= 20 and int(target[1:]) < 2**63:
        ranked = select(rows.kind, rows.id, func.row_number().over(order_by=order).label('pos')).subquery()
        pos = db.session.scalar(select(ranked.c.pos).where(
            ranked.c.kind == target[0], ranked.c.id == int(target[1:])
        ))
        if pos:
            page = (pos - 1) // page_size + 1

    keys = db.session.execute(
        select(rows.kind, rows.id).order_by(*order)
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
