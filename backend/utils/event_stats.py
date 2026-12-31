"""按项目聚合账目。余额按实际支出扣减，独立发票按价税合计入账。"""
from decimal import Decimal
import logging

from sqlalchemy import case, func, select

from models import db, Invoice, PurchaseRecord, Voucher

logger = logging.getLogger(__name__)


def _grouped(model, event_ids, *columns):
    stmt = select(model.event_id, *columns).where(
        model.is_deleted.is_(False), model.event_id.in_(event_ids)
    ).group_by(model.event_id)
    return {row[0]: row[1:] for row in db.session.execute(stmt)}


def compute_event_stats_batch(event_ids, *, include_vouchers=False):
    """分表聚合，避免同项目的多张发票与多笔购买记录相乘。"""
    ids = tuple(event_ids)
    if not ids:
        return {}
    invoices = _grouped(
        Invoice, ids, func.count(), func.sum(Invoice.total_amount),
        func.sum(case((Invoice.is_reimbursed, Invoice.total_amount), else_=0)),
    )
    billed = case((PurchaseRecord.has_invoice, PurchaseRecord.total_amount), else_=0)
    purchases = _grouped(
        PurchaseRecord, ids, func.count(), func.sum(PurchaseRecord.amount),
        func.sum(billed), func.sum(case((PurchaseRecord.is_reimbursed, billed), else_=0)),
    )
    vouchers = _grouped(Voucher, ids, func.count(), func.sum(Voucher.amount)) if include_vouchers else {}

    results = {}
    for key in ids:
        count, total, paid = invoices.get(key, (0, 0, 0))
        n, spent, invoiced, reimbursed = purchases.get(key, (0, 0, 0, 0))
        results[key] = {
            'invoice_count': count,
            'purchase_record_count': n,
            'purchase_total_amount': float(spent or 0),
            'spent_amount': float((spent or 0) + (total or 0)),
            'invoice_total_amount': float((invoiced or 0) + (total or 0)),
            'reimbursed_amount': float((reimbursed or 0) + (paid or 0)),
        }
        if include_vouchers:
            qty, amount = vouchers.get(key, (0, 0))
            results[key].update(voucher_count=qty, voucher_total_amount=float(amount or 0))
    return results


def compute_event_stats(event_id: int) -> dict:
    return compute_event_stats_batch([event_id], include_vouchers=True)[event_id]


def remaining_budget(budget, spent):
    return float(Decimal(str(budget or 0)) - Decimal(str(spent)))


def event_summary(event, stats):
    """保留列表和详情中 voucher_count 表示账目总数的历史接口约定。"""
    return {
        **stats,
        'remaining_budget': remaining_budget(event.total_budget, stats['spent_amount']),
        'voucher_count': stats['invoice_count'] + stats['purchase_record_count'],
    }


def recalc_event_stats(event_id: int, commit: bool = False) -> dict:
    """重算并写回赛事的全部统计字段。

    应在**任何**影响明细的操作（发票/凭证/购买记录的增删改、审核、报销、
    项目间转移）之后调用，替换原先的增量式维护。

    Args:
        event_id: 赛事 ID
        commit: 是否在此处提交。默认 False，由调用方在同一个事务里一起提交。
    Returns:
        写入的统计值字典
    """
    from models import Event

    event = db.session.get(Event, event_id)
    if not event:
        logger.warning(f'recalc_event_stats: 赛事不存在 event_id={event_id}')
        return {}

    stats = compute_event_stats(event_id)
    stats['remaining_budget'] = remaining_budget(event.total_budget, stats['spent_amount'])

    event.invoice_count = stats['invoice_count']
    event.invoice_total_amount = stats['invoice_total_amount']
    event.voucher_count = stats['voucher_count']
    event.voucher_total_amount = stats['voucher_total_amount']
    event.purchase_record_count = stats['purchase_record_count']
    event.reimbursed_amount = stats['reimbursed_amount']
    event.remaining_budget = stats['remaining_budget']

    if commit:
        db.session.commit()

    return stats