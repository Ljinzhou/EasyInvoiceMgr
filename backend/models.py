from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, timezone
from utils.db_types import UTCDateTime

db = SQLAlchemy()


def _utcnow():
    """返回带时区信息的当前 UTC 时间。"""
    return datetime.now(timezone.utc)


# SQLite 只有声明为 INTEGER 的单列主键才会成为 rowid 别名并自动赋值；
# BIGINT 主键在 SQLite 上不会自增，插入会因主键列 NOT NULL 而失败。
# 这里做方言变体：PostgreSQL 侧保持 BIGINT，SQLite 侧退化为 INTEGER。
BigIntPK = db.BigInteger().with_variant(db.Integer, 'sqlite')


class User(db.Model):
    __tablename__ = 'users'

    user_id = db.Column(BigIntPK, primary_key=True, autoincrement=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    # 可逆加密后的密码，仅用于管理员在用户管理页查看；登录校验仍只使用 password_hash
    password_encrypted = db.Column(db.Text)
    real_name = db.Column(db.String(50), nullable=False)
    email = db.Column(db.String(100), unique=True)
    phone = db.Column(db.String(20))
    user_type = db.Column(db.String(20), nullable=False, default='student')
    organization = db.Column(db.String(100))
    student_or_staff_id = db.Column(db.String(50))
    avatar_url = db.Column(db.Text)
    account_status = db.Column(db.String(20), nullable=False, default='active')
    register_time = db.Column(UTCDateTime(), default=_utcnow)
    last_login_time = db.Column(UTCDateTime())
    created_at = db.Column(UTCDateTime(), default=_utcnow)
    updated_at = db.Column(UTCDateTime(), default=_utcnow, onupdate=_utcnow)
    is_deleted = db.Column(db.Boolean, default=False)
    extra_fields = db.Column(db.JSON)


class Event(db.Model):
    __tablename__ = 'events'

    event_id = db.Column(BigIntPK, primary_key=True, autoincrement=True)
    event_name = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    status = db.Column(db.String(20), nullable=False, default='ongoing')
    event_start_time = db.Column(UTCDateTime())
    event_end_time = db.Column(UTCDateTime())
    upload_start_time = db.Column(UTCDateTime())
    upload_end_time = db.Column(UTCDateTime())
    creator_id = db.Column(db.BigInteger, db.ForeignKey('users.user_id'), nullable=False)
    leader_id = db.Column(db.BigInteger, db.ForeignKey('users.user_id'))
    # 加入审核方式：auto=申请即通过（审核人记 admin），manual=负责人/指导老师/admin 人工审核
    join_review_mode = db.Column(db.String(20), nullable=False, default='manual')
    total_budget = db.Column(db.Numeric(12, 2), nullable=False, default=0.00)
    reimbursed_amount = db.Column(db.Numeric(12, 2), default=0.00)
    remaining_budget = db.Column(db.Numeric(12, 2), default=0.00)
    invoice_count = db.Column(db.Integer, default=0)
    invoice_total_amount = db.Column(db.Numeric(12, 2), default=0.00)
    purchase_record_count = db.Column(db.Integer, default=0)
    voucher_count = db.Column(db.Integer, default=0)
    voucher_total_amount = db.Column(db.Numeric(12, 2), default=0.00)
    created_at = db.Column(UTCDateTime(), default=_utcnow)
    updated_at = db.Column(UTCDateTime(), default=_utcnow, onupdate=_utcnow)
    is_deleted = db.Column(db.Boolean, default=False)
    extra_fields = db.Column(db.JSON)

    creator = db.relationship('User', foreign_keys=[creator_id], backref='created_events')
    leader = db.relationship('User', foreign_keys=[leader_id], backref='led_events')


class EventMember(db.Model):
    __tablename__ = 'event_members'

    id = db.Column(BigIntPK, primary_key=True, autoincrement=True)
    event_id = db.Column(db.BigInteger, db.ForeignKey('events.event_id'), nullable=False)
    user_id = db.Column(db.BigInteger, db.ForeignKey('users.user_id'), nullable=False)
    role_in_event = db.Column(db.String(20), nullable=False)
    join_time = db.Column(UTCDateTime(), default=_utcnow)
    # 谁把该成员加进来的/审核通过的；join_source 说明加入途径
    joined_by = db.Column(db.BigInteger, db.ForeignKey('users.user_id'))
    join_source = db.Column(db.String(20))  # creator/leader/direct_add/auto_review/manual_review/privileged_auto/legacy
    created_at = db.Column(UTCDateTime(), default=_utcnow)
    updated_at = db.Column(UTCDateTime(), default=_utcnow, onupdate=_utcnow)
    is_deleted = db.Column(db.Boolean, default=False)

    event = db.relationship('Event', backref='members')
    user = db.relationship('User', foreign_keys=[user_id], backref='event_memberships')
    joiner = db.relationship('User', foreign_keys=[joined_by])

    __table_args__ = (db.UniqueConstraint('event_id', 'user_id'),)

    @classmethod
    def join_or_restore(cls, event_id, user_id, role_in_event, joined_by=None, join_source=None):
        """加入或复活赛事成员，规避 (event_id, user_id) 唯一约束冲突。

        由于该唯一约束不含 is_deleted，被移除的成员（软删除）记录仍占用索引槽位。
        若只查 is_deleted=False 后再 INSERT，用户「加入→被移除→再次加入」时必然
        触发 UNIQUE constraint failed。此方法先按 (event_id, user_id) 查任意状态的
        记录：命中软删除行则原地复活并刷新加入信息；命中有效行则只补齐此前为空的
        审计字段、不覆盖已有角色；只有完全不存在时才 INSERT 新行。

        返回 (member, created)：created=True 表示真正新建了行（含复活软删除行）。
        """
        now = _utcnow()
        member = cls.query.filter_by(event_id=event_id, user_id=user_id).first()
        if member:
            if member.is_deleted:
                # 复活：被管理员移除后重新加入
                member.is_deleted = False
                member.join_time = now
                member.role_in_event = role_in_event
                member.joined_by = joined_by
                member.join_source = join_source
                member.updated_at = now
                return member, True
            # 有效成员：仅补齐此前为空的审计字段，不覆盖已有角色
            if joined_by is not None and not member.joined_by:
                member.joined_by = joined_by
            if join_source and not member.join_source:
                member.join_source = join_source
            return member, False
        member = cls(
            event_id=event_id,
            user_id=user_id,
            role_in_event=role_in_event,
            joined_by=joined_by,
            join_source=join_source,
            join_time=now,
        )
        db.session.add(member)
        return member, True


class Invoice(db.Model):
    __tablename__ = 'invoices'

    invoice_id = db.Column(BigIntPK, primary_key=True, autoincrement=True)
    event_id = db.Column(db.BigInteger, db.ForeignKey('events.event_id'), nullable=False)
    uploader_id = db.Column(db.BigInteger, db.ForeignKey('users.user_id'), nullable=False)
    file_name = db.Column(db.String(255), nullable=False)
    file_md5 = db.Column(db.String(64))
    image_url = db.Column(db.Text, nullable=False)
    preview_image_url = db.Column(db.Text)
    invoice_type = db.Column(db.String(50))
    invoice_number = db.Column(db.String(50))
    project_name = db.Column(db.String(200), nullable=False)
    amount = db.Column(db.Numeric(12, 2), nullable=False)
    total_amount = db.Column(db.Numeric(12, 2), nullable=False)
    invoice_date = db.Column(db.Date, nullable=False)
    status = db.Column(db.String(20), nullable=False, default='approved')
    is_reimbursed = db.Column(db.Boolean, default=False)
    reimbursed_at = db.Column(UTCDateTime())
    reviewer_id = db.Column(db.BigInteger, db.ForeignKey('users.user_id'))
    review_time = db.Column(UTCDateTime())
    rejection_reason = db.Column(db.Text)
    remarks = db.Column(db.Text)
    created_at = db.Column(UTCDateTime(), default=_utcnow)
    updated_at = db.Column(UTCDateTime(), default=_utcnow, onupdate=_utcnow)
    is_deleted = db.Column(db.Boolean, default=False)
    extra_fields = db.Column(db.JSON)

    event = db.relationship('Event', backref='invoices')
    uploader = db.relationship('User', foreign_keys=[uploader_id], backref='uploaded_invoices')
    reviewer = db.relationship('User', foreign_keys=[reviewer_id], backref='reviewed_invoices')


class Voucher(db.Model):
    __tablename__ = 'vouchers'

    voucher_id = db.Column(BigIntPK, primary_key=True, autoincrement=True)
    event_id = db.Column(db.BigInteger, db.ForeignKey('events.event_id'), nullable=False)
    uploader_id = db.Column(db.BigInteger, db.ForeignKey('users.user_id'), nullable=False)
    file_name = db.Column(db.String(255), nullable=False)
    file_md5 = db.Column(db.String(64))
    file_url = db.Column(db.Text, nullable=False)
    item_name = db.Column(db.String(200), nullable=False)
    voucher_type = db.Column(db.String(50))
    purchase_channel = db.Column(db.String(100))
    purchase_date = db.Column(db.Date)
    amount = db.Column(db.Numeric(12, 2), nullable=False)
    is_reimbursed = db.Column(db.Boolean, default=False)
    reimbursed_at = db.Column(UTCDateTime())
    remarks = db.Column(db.Text)
    created_at = db.Column(UTCDateTime(), default=_utcnow)
    updated_at = db.Column(UTCDateTime(), default=_utcnow, onupdate=_utcnow)
    is_deleted = db.Column(db.Boolean, default=False)

    event = db.relationship('Event', backref='vouchers')
    uploader = db.relationship('User', foreign_keys=[uploader_id], backref='uploaded_vouchers')


class InvitationCode(db.Model):
    __tablename__ = 'invitation_codes'

    id = db.Column(BigIntPK, primary_key=True, autoincrement=True)
    code = db.Column(db.String(64), unique=True, nullable=False, index=True)
    target_user_type = db.Column(db.String(20), nullable=False)
    expires_at = db.Column(UTCDateTime(), nullable=False)
    max_uses = db.Column(db.Integer, default=-1)
    used_count = db.Column(db.Integer, default=0)
    created_by = db.Column(db.BigInteger, db.ForeignKey('users.user_id'), nullable=False)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(UTCDateTime(), default=_utcnow)

    creator = db.relationship('User', foreign_keys=[created_by], backref='created_invitation_codes')


class PurchaseRecord(db.Model):
    __tablename__ = 'purchase_records'

    record_id = db.Column(BigIntPK, primary_key=True, autoincrement=True)
    event_id = db.Column(db.BigInteger, db.ForeignKey('events.event_id'), nullable=False)
    uploader_id = db.Column(db.BigInteger, db.ForeignKey('users.user_id'), nullable=False)

    item_name = db.Column(db.String(200), nullable=False)
    purchase_platform = db.Column(db.String(100), nullable=False)
    purchase_date = db.Column(db.Date, nullable=False)
    amount = db.Column(db.Numeric(12, 2), nullable=False, default=0.00)

    receipt_image_url = db.Column(db.Text, nullable=False)
    receipt_image_name = db.Column(db.String(255))
    receipt_file_md5 = db.Column(db.String(64))

    cannot_invoice = db.Column(db.Boolean, default=False)
    has_invoice = db.Column(db.Boolean, default=False)
    invoice_file_key = db.Column(db.Text)
    invoice_preview_key = db.Column(db.Text)
    invoice_original_filename = db.Column(db.String(255))
    invoice_md5 = db.Column(db.String(64))
    invoice_type = db.Column(db.String(50))
    invoice_number = db.Column(db.String(50))
    invoice_tax_number = db.Column(db.String(50))
    total_amount = db.Column(db.Numeric(12, 2), default=0.00)
    invoice_date = db.Column(db.Date)

    is_reimbursed = db.Column(db.Boolean, default=False)
    reimbursed_at = db.Column(UTCDateTime())

    remarks = db.Column(db.Text)
    created_at = db.Column(UTCDateTime(), default=_utcnow)
    updated_at = db.Column(UTCDateTime(), default=_utcnow, onupdate=_utcnow)
    is_deleted = db.Column(db.Boolean, default=False)
    extra_fields = db.Column(db.JSON)

    event = db.relationship('Event', backref='purchase_records')
    uploader = db.relationship('User', foreign_keys=[uploader_id], backref='uploaded_purchase_records')
    files = db.relationship(
        'PurchaseRecordFile',
        back_populates='record',
        cascade='all, delete-orphan',
        order_by='PurchaseRecordFile.sort_order, PurchaseRecordFile.file_id',
        lazy='select',
    )

    # 附件类型常量：购物凭证 / 发票
    FILE_TYPE_RECEIPT = 'receipt'
    FILE_TYPE_INVOICE = 'invoice'


class PurchaseRecordFile(db.Model):
    """购买记录附件（购物凭证、发票均支持多文件）。

    旧版单文件列（receipt_image_url / invoice_file_key / invoice_preview_key /
    invoice_original_filename / invoice_md5）继续保留，并同步为「第一个文件」的
    兼容镜像，导出、旧备份等只认单文件列的逻辑仍可工作。
    """

    __tablename__ = 'purchase_record_files'
    __table_args__ = (
        db.Index('ix_purchase_record_files_record_type', 'record_id', 'file_type'),
    )

    file_id = db.Column(BigIntPK, primary_key=True, autoincrement=True)
    record_id = db.Column(
        db.BigInteger,
        db.ForeignKey('purchase_records.record_id'),
        nullable=False,
        index=True,
    )
    file_type = db.Column(db.String(20), nullable=False)
    file_key = db.Column(db.Text, nullable=False)
    preview_key = db.Column(db.Text)
    original_filename = db.Column(db.String(255))
    file_md5 = db.Column(db.String(64))
    file_size = db.Column(db.BigInteger)
    sort_order = db.Column(db.Integer, default=0)
    created_at = db.Column(UTCDateTime(), default=_utcnow)

    # 发票逐张解析结果（file_type='invoice' 时有效）：
    # 一张记录可以挂多张发票，每张的号码/金额/日期等各自独立保存，
    # 记录级 invoice_number / total_amount 等字段仅作为汇总镜像（兼容导出与旧逻辑）。
    invoice_number = db.Column(db.String(50))
    invoice_date = db.Column(db.Date)
    invoice_tax_number = db.Column(db.String(50))
    invoice_type = db.Column(db.String(50))
    invoice_item_name = db.Column(db.String(200))
    invoice_amount = db.Column(db.Numeric(12, 2))
    parse_status = db.Column(db.String(20))  # parsed / failed / pending
    parse_error = db.Column(db.Text)
    parsed_at = db.Column(UTCDateTime())

    record = db.relationship('PurchaseRecord', back_populates='files')


class SystemConfig(db.Model):
    """系统配置键值存储，敏感值加密保存"""
    __tablename__ = 'system_configs'

    id = db.Column(BigIntPK, primary_key=True, autoincrement=True)
    config_key = db.Column(db.String(128), unique=True, nullable=False, index=True)
    config_value = db.Column(db.Text, nullable=False, default='')
    is_encrypted = db.Column(db.Boolean, default=False)
    description = db.Column(db.String(255))
    updated_by = db.Column(db.BigInteger, db.ForeignKey('users.user_id'))
    created_at = db.Column(UTCDateTime(), default=_utcnow)
    updated_at = db.Column(UTCDateTime(), default=_utcnow, onupdate=_utcnow)

    updater = db.relationship('User', foreign_keys=[updated_by])


class ExportTask(db.Model):
    __tablename__ = 'export_tasks'

    task_id = db.Column(BigIntPK, primary_key=True, autoincrement=True)
    event_id = db.Column(db.BigInteger, db.ForeignKey('events.event_id'), nullable=False)
    requester_id = db.Column(db.BigInteger, db.ForeignKey('users.user_id'), nullable=False)
    status = db.Column(db.String(20), nullable=False, default='pending')
    columns_config = db.Column(db.JSON)
    file_path = db.Column(db.Text)
    file_size = db.Column(db.BigInteger)
    data_snapshot_time = db.Column(UTCDateTime())
    record_count = db.Column(db.Integer)
    error_message = db.Column(db.Text)
    progress_percent = db.Column(db.Integer, default=0)
    progress_message = db.Column(db.String(200))
    created_at = db.Column(UTCDateTime(), default=_utcnow)
    updated_at = db.Column(UTCDateTime(), default=_utcnow)
    completed_at = db.Column(UTCDateTime())
    expires_at = db.Column(UTCDateTime())

    event = db.relationship('Event', backref='export_tasks')
    requester = db.relationship('User', foreign_keys=[requester_id], backref='export_tasks')


class BackupRecord(db.Model):
    """备份记录 - 跟踪手动/定时/恢复备份任务状态"""
    __tablename__ = 'backup_records'

    id = db.Column(BigIntPK, primary_key=True, autoincrement=True)
    backup_type = db.Column(db.String(20), nullable=False, default='manual')  # 手动 / 定时 / 恢复
    backup_scope = db.Column(db.String(20), nullable=False, default='full')  # 数据库 / 全量
    status = db.Column(db.String(20), nullable=False, default='pending')  # 待处理 / 运行中 / 已完成 / 失败
    progress = db.Column(db.Integer, default=0)  # 0-100
    progress_message = db.Column(db.String(200))
    file_path = db.Column(db.Text)
    file_size = db.Column(db.BigInteger)
    file_count = db.Column(db.Integer)
    error_message = db.Column(db.Text)
    created_by = db.Column(db.BigInteger, db.ForeignKey('users.user_id'))  # 定时备份时为 NULL
    created_at = db.Column(UTCDateTime(), default=_utcnow)
    completed_at = db.Column(UTCDateTime())
    updated_at = db.Column(UTCDateTime(), default=_utcnow, onupdate=_utcnow)

    creator = db.relationship('User', foreign_keys=[created_by], backref='backup_records')


class EventJoinRequest(db.Model):
    """比赛加入申请。

    单独建表而不是往 EventMember 里塞状态：全项目有大量
    `EventMember.query.filter(is_deleted=False)` 的权限/统计查询，
    pending 记录混进成员表会静默污染它们。
    """
    __tablename__ = 'event_join_requests'

    request_id = db.Column(BigIntPK, primary_key=True, autoincrement=True)
    event_id = db.Column(db.BigInteger, db.ForeignKey('events.event_id'), nullable=False)
    user_id = db.Column(db.BigInteger, db.ForeignKey('users.user_id'), nullable=False)
    status = db.Column(db.String(20), nullable=False, default='pending')  # pending / approved / rejected
    # 申请发起时的审核模式快照：比赛中途改模式不影响历史记录的解读
    review_mode = db.Column(db.String(20), nullable=False, default='manual')  # auto / manual
    reviewer_id = db.Column(db.BigInteger, db.ForeignKey('users.user_id'))
    review_time = db.Column(UTCDateTime())
    reject_reason = db.Column(db.Text)
    created_at = db.Column(UTCDateTime(), default=_utcnow)
    updated_at = db.Column(UTCDateTime(), default=_utcnow, onupdate=_utcnow)
    is_deleted = db.Column(db.Boolean, default=False)

    event = db.relationship('Event', backref='join_requests')
    user = db.relationship('User', foreign_keys=[user_id], backref='join_requests')
    reviewer = db.relationship('User', foreign_keys=[reviewer_id])

