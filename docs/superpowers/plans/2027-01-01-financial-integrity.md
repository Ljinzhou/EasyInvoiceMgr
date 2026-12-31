# EasyInvoiceMgr 账务修复计划

**目标** 列表操作命中正确对象，报销与附件金额可核对，失败写入可回滚。
**技术栈** Flask、SQLAlchemy、SQLite、Nuxt 3、Vue 3。
**范围** 依据本次审查与 docs/PROJECT_GUIDE.md，保留数字购买 ID 和 P 前缀兼容。暂不迁移历史数据。

## 第一批 · 防止误改账目

在临时 SQLite 中先复现再修复。后端目录运行 python -m pytest tests/test_financial_integrity.py -q 和 python -m pytest -q，前端运行 pnpm run build。

- [x] 1. backend/routes/purchase_records.py 和 frontend/pages/purchases/[id].vue 按类型删除，同号 P1 / I1 不得串号。编辑和转移只对购买记录开放。混合转移返回 400，原项目不变。
- [x] 2. backend/utils/operation_log.py 让批量转移日志随业务提交。模拟统计异常后记录和日志一起回滚。
- [x] 3. 购买与独立发票路由锁定已报销记录，仅允许修改备注。删除、重解析和转移返回 409，混合批次整体拒绝。
- [x] 4. 逐张金额 100 + 50 和旧合计 100 冲突时按 150 入账。检查修改和重新解析，删除后重算统计。无明细金额时保留手工合计。
- [x] 5. backend/routes/events.py 删除前检查购买、发票、凭证。各创建入口拒绝已删除项目，空项目仍可删除。

## 第二批 · 展示与账号一致性

- [x] 6. 购买页按项目或上传人汇总。翻页金额不变，网络失败显示重试，验证两页以上及独立发票混排。
- [x] 7. backend/routes/auth.py 和 backend/app.py 统一账号状态，删除后登录及旧会话失效。管理员初始化和主动改密分离，
- [x] 8. backend/utils/backup_service.py 管理调度器生命周期。多次创建应用后退出无重复关闭异常。

## 后续独立迭代

- [ ] 9. backend/utils/event_stats.py 统一预算与含税金额口径。确认预算按开销还是已支付扣减，分组聚合消除逐项目查询，复测 10 个项目的 SQL 数量。
- [ ] 10. frontend/package.json 统一 pnpm 和类型工具版本。建立类型、组件和构建检查，再拆分购买页表单、列表、附件组件和 API 层。
- [ ] 11. backend/services 分离报销与附件事务。另行迁移可逆密码存储，设计报销快照和冲销，备份演练后迁移旧附件，核对逐项目金额并更新项目导航文档。之后再评估 Rust 切换。

## 本轮验证

- 临时 SQLite 运行完整后端测试，88 项通过（含新增 12 项），231 条警告。未读写业务数据库，未追溯更正历史账目。
- pnpm run build 通过。Node 加载购买页脚本，模拟 API 验证同号分流、锁定选择、汇总、失败及重试。未做浏览器端到端验证。
- 上线先更新后端，再更新前端并刷新旧页面。客户端依赖 include_invoices=1 返回的类型字段。旧页面可能仍会把独立发票的数字 ID 发给购买记录接口。
- 已报销账目暂时只接受单独的备注更新。没有自动撤销、批量修正或冲销功能。购买页预算显示明确按总预算减项目支出，其他报表口径待第 9 项统一。
