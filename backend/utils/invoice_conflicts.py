from models import db, PurchaseRecord, PurchaseRecordFile


def find_invoice_conflict(hashes, record_id=None):
    """按附件和历史主文件查重，先排除已删除记录和本次编辑的记录。"""
    if not hashes:
        return None
    conflict = PurchaseRecord.query.filter(
        PurchaseRecord.is_deleted.is_(False),
        db.or_(
            PurchaseRecord.invoice_md5.in_(hashes),
            PurchaseRecord.files.any(db.and_(
                PurchaseRecordFile.file_type == PurchaseRecord.FILE_TYPE_INVOICE,
                PurchaseRecordFile.file_md5.in_(hashes),
            )),
        ),
    )
    if record_id is not None:
        conflict = conflict.filter(PurchaseRecord.record_id != record_id)
    return conflict.order_by(PurchaseRecord.record_id.desc()).first()
