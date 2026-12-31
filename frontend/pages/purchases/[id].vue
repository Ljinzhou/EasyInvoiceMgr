<template>
  <div class="purchases-page">
    <div class="page-header">
      <button @click="goBack" class="back-button">← 返回</button>
      <h1 class="page-title">{{ event?.event_name || '购买记录' }}</h1>
      <div class="header-actions" v-if="isEventMember">
        <button @click="showAddModal = true" class="action-button primary" :disabled="event?.status === 'finished'">+ 添加记录</button>
        <span v-if="event?.status === 'finished'" class="status-warning">⚠️ 项目已结束，无法添加记录</span>
        <button @click="viewMembers" class="action-button members">👥 人员管理</button>
        <button @click="exportData" class="action-button export">📤 导出数据</button>
        <button @click="batchReimburse" class="action-button reimburse" :disabled="selectedRecords.length === 0" v-if="canReimburse">
          批量报销 ({{ selectedRecords.length }})
        </button>
        <button @click="openBatchTransfer" class="action-button transfer" :disabled="selectedRecords.length === 0">
          批量转移 ({{ selectedRecords.length }})
        </button>
        <button @click="deleteSelected" class="action-button danger" :disabled="selectedRecords.length === 0">
          删除 ({{ selectedRecords.length }})
        </button>
      </div>
      <div class="header-actions" v-else>
        <button @click="viewMembers" class="action-button members">👥 人员管理</button>
      </div>
    </div>

    <!-- 非成员提示 -->
    <div v-if="currentUser && !isEventMember && event" class="not-member-notice">
      <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/></svg>
      <span>您未加入该比赛，仅可查看数据，无法执行上传或修改操作</span>
    </div>

    <div v-if="loadError" role="alert" class="not-member-notice">
      <span>{{ loadError }}</span>
      <button class="page-btn" @click="loadRecords()">重试</button>
    </div>
    <p v-else-if="loadingRecords" role="status">正在加载账目…</p>

    <!-- 统计面板 -->
    <PurchaseStats v-if="stats && !loadError && !loadingRecords"
      :stats="stats" :filtered="isFiltered || showPersonalOnly" />

    <!-- 过滤面板 -->
    <div class="filter-panel">
      <div class="filter-header">
        <div class="filter-header-left">
          <button @click="filterCollapsed = !filterCollapsed" class="collapse-btn" :title="filterCollapsed ? '展开筛选' : '收起筛选'">
            <span class="collapse-icon">{{ filterCollapsed ? '▶' : '▼' }}</span>
          </button>
          <h3>筛选条件</h3>
        </div>
        <button @click="resetFilters" class="reset-btn">重置</button>
      </div>
      <div v-show="!filterCollapsed" class="filter-grid">
        <div class="filter-group filter-group-span-2">
          <label>日期范围</label>
          <div class="date-range">
            <input v-model="filters.startDate" type="date" placeholder="开始日期" />
            <span class="range-separator">至</span>
            <input v-model="filters.endDate" type="date" placeholder="结束日期" />
          </div>
        </div>
        <div class="filter-group filter-group-span-2">
          <label>金额范围</label>
          <div class="amount-range">
            <input v-model.number="filters.minAmount" type="number" step="0.01" min="0" placeholder="最小金额" />
            <span class="range-separator">至</span>
            <input v-model.number="filters.maxAmount" type="number" step="0.01" min="0" placeholder="最大金额" />
          </div>
        </div>
        <div class="filter-group">
          <label>上传人</label>
          <input v-model="filters.uploader" type="text" placeholder="搜索上传人" />
        </div>
        <div class="filter-group">
          <label>发票状态</label>
          <select v-model="filters.invoiceStatus">
            <option value="">全部</option>
            <option value="has_invoice">有发票</option>
            <option value="no_invoice">无发票</option>
          </select>
        </div>
        <div class="filter-group">
          <label>报销状态</label>
          <select v-model="filters.reimburseStatus">
            <option value="">全部</option>
            <option value="reimbursed">已报销</option>
            <option value="not_reimbursed">未报销</option>
          </select>
        </div>
      </div>
      <div v-show="!filterCollapsed" class="filter-actions">
        <button @click="applyFilters" class="apply-btn">应用筛选</button>
      </div>
    </div>

    <!-- 排序与操作栏 -->
    <div class="records-toolbar">
      <div class="sort-control">
        <label>排序方式：</label>
        <select v-model="sortBy" class="sort-select">
          <option value="default">上传顺序</option>
          <option value="purchase_date">购物时间</option>
          <option value="item_name">名称（字典序）</option>
          <option value="purchase_platform">平台</option>
          <option value="amount">金额</option>
        </select>
        <button @click="sortAsc = !sortAsc" class="sort-order-btn" :title="sortAsc ? '升序' : '降序'">
          {{ sortAsc ? '↑ 升序' : '↓ 降序' }}
        </button>
      </div>
      <div class="toolbar-center">
        <input v-model="searchQuery" type="text" class="search-input" placeholder="搜索物品名称..." />
      </div>
      <div class="toolbar-right">
        <label class="personal-toggle">
          <input type="checkbox" v-model="showPersonalOnly" />
          <span class="toggle-track"><span class="toggle-thumb"></span></span>
          <span class="toggle-label">仅看个人记录</span>
        </label>
        <span v-if="!loadError && !loadingRecords" class="record-count">共 {{ pagination.total }} 条记录</span>
      </div>
    </div>

    <!-- 购买记录列表 -->
    <div v-if="!loadError && !loadingRecords" class="records-table-container">
      <table class="records-table">
        <thead>
          <tr>
            <th class="checkbox-col"><input type="checkbox" v-model="selectAll" /></th>
            <th>物品名称</th>
            <th>平台</th>
            <th class="amount-header">金额 <span v-if="stats" class="amount-total">(合计 ¥{{ formatMoney(stats.total_amount) }})</span></th>
            <th>购物日期</th>
            <th>上传人</th>
            <th>发票状态</th>
            <th>报销状态</th>
            <th>操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="record in records" :key="record.display_id" :class="{ 'has-invoice': record.has_invoice, 'is-invoice-record': record.record_type === 'invoice', 'highlight-record': record.display_id === highlightRecordId }">
            <td class="checkbox-col">
              <input type="checkbox" :value="record.display_id" v-model="selectedRecords" :disabled="record.is_reimbursed" />
            </td>
            <td>
              {{ record.item_name }}
            </td>
            <td><span class="platform-badge">{{ record.purchase_platform || '-' }}</span></td>
            <td class="amount">¥{{ parseFloat(record.amount).toFixed(2) }}</td>
            <td>{{ formatDate(record.purchase_date) }}</td>
            <td>{{ record.uploader_name || '未知' }}</td>
            <td>
              <span v-if="record.cannot_invoice" class="invoice-badge cannot-invoice">无法开票</span>
              <span v-else class="invoice-badge" :class="record.has_invoice ? 'yes' : 'no'">
                {{ record.has_invoice ? '有发票' : '无发票' }}
              </span>
            </td>
            <td>
              <span v-if="record.cannot_invoice" class="reimburse-badge cannot-invoice">无法开票</span>
              <span v-else class="reimburse-badge" :class="{ 'is-reimbursed': record.is_reimbursed }">
                {{ record.is_reimbursed ? '已报销' : '未报销' }}
              </span>
            </td>
            <td>
              <div class="action-buttons">
                <button @click="viewRecord(record)" class="btn-view-sm" title="查看详情">👁</button>
                <button v-if="record.record_type === 'purchase' && canModifyRecord(record)" @click="editRecord(record)" class="btn-edit-sm" title="编辑">✏</button>
                <button v-if="record.is_reimbursed && canEditRecord(record)" @click="editRemarks(record)" class="btn-edit-sm" title="修改备注" aria-label="修改备注">📝</button>
                <button v-if="record.has_invoice && !record.is_reimbursed && canReimburse" @click="reimburseRecord(record)" class="btn-reimburse-sm" title="报销">💰</button>
                <button v-if="canModifyRecord(record)" @click="deleteSingle(record)" class="btn-delete-sm" title="删除">X</button>
              </div>
            </td>
          </tr>
          <tr v-if="records.length === 0">
            <td :colspan="9" class="empty-row">没有符合条件的购买记录</td>
          </tr>
        </tbody>
      </table>
    </div>

    <!-- 分页控件 -->
    <div class="pagination-container" v-if="pagination.total > 0 && !loadingRecords && !loadError">
      <div class="pagination-info">
        <span>显示</span>
        <select v-model="pagination.page_size" @change="changePageSize" class="page-size-select">
          <option :value="10">10</option>
          <option :value="20">20</option>
          <option :value="30">30</option>
          <option :value="50">50</option>
          <option :value="100">100</option>
        </select>
        <span>条/页，共 {{ pagination.total }} 条</span>
      </div>
      <div class="pagination-controls">
        <button @click="goToPage(1)" :disabled="pagination.page <= 1" class="page-btn">首页</button>
        <button @click="prevPage" :disabled="pagination.page <= 1" class="page-btn">上一页</button>
        <span class="page-indicator">{{ pagination.page }} / {{ pagination.total_pages }}</span>
        <button @click="nextPage" :disabled="pagination.page >= pagination.total_pages" class="page-btn">下一页</button>
        <button @click="goToPage(pagination.total_pages)" :disabled="pagination.page >= pagination.total_pages" class="page-btn">末页</button>
      </div>
    </div>

    <!-- 添加/编辑记录弹窗 -->
    <div v-if="showAddModal" class="modal-overlay" @click.self="closeAddModal">
        <div class="modal-content large">
          <!-- 顶部装饰条 -->
          <div class="modal-accent"></div>

          <div class="modal-header">
            <div class="modal-title-group">
              <h2>{{ editingRecord ? '编辑购买记录' : '添加购买记录' }}</h2>
              <span class="modal-subtitle">{{ editingRecord ? '修改购买信息和发票详情' : '填写购买信息并上传凭证' }}</span>
            </div>
            <button @click="closeAddModal" class="close-btn">&times;</button>
          </div>

          <div class="modal-body">
            <form @submit.prevent="saveRecord" class="purchase-form" :inert="saving">
              <!-- 基本信息 -->
              <div class="form-section">
                <div class="section-header-row">
                  <div class="section-icon-box blue">
                    <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2"><path d="M6 2L3 6v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2V6l-3-4z"/><line x1="3" y1="6" x2="21" y2="6"/><path d="M16 10a4 4 0 0 1-8 0"/></svg>
                  </div>
                  <h3 class="section-title">基本信息</h3>
                  <span class="required-tag">必填</span>
                </div>
                <div class="form-row">
                  <div class="form-group">
                    <label>物品/项目名称</label>
                    <div class="input-shell">
                      <input v-model="form.item_name" type="text" required placeholder="如：键盘、鼠标、交通费等" />
                    </div>
                  </div>
                  <div class="form-group">
                    <label>购买平台</label>
                    <div class="input-shell">
                      <select v-model="form.purchase_platform" required>
                        <option value="">请选择平台</option>
                        <option value="淘宝">淘宝</option>
                        <option value="拼多多">拼多多</option>
                        <option value="京东">京东</option>
                        <option value="闲鱼">闲鱼</option>
                        <option value="铨洲智造">铨洲智造</option>
                        <option value="嘉立创">嘉立创</option>
                        <option value="微信">微信</option>
                        <option value="滴滴">滴滴</option>
                        <option value="12306">12306</option>
                        <option value="线下实体店">线下实体店</option>
                        <option value="其他">其他</option>
                      </select>
                    </div>
                  </div>
                </div>
                <div class="form-row">
                  <div class="form-group">
                    <label>
                      实际开销（元）
                      <span v-if="isAmountLocked" class="amount-lock-badge" title="金额已由发票解析结果锁定，不可手动修改">
                        <svg viewBox="0 0 24 24" width="12" height="12" fill="none" stroke="currentColor" stroke-width="2.5"><rect x="3" y="11" width="18" height="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/></svg>
                        发票锁定
                      </span>
                    </label>
                    <div class="input-shell" :class="{ 'input-locked': isAmountLocked }">
                      <span class="input-prefix">&yen;</span>
                      <input v-model.number="form.amount" type="number" step="0.01" min="0" required placeholder="0.00" class="has-prefix" :disabled="isAmountLocked" :readonly="isAmountLocked" />
                      <span v-if="isAmountLocked" class="input-lock-icon" title="金额已由发票解析结果自动填充">
                        <svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2.5"><rect x="3" y="11" width="18" height="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/></svg>
                      </span>
                    </div>
                  </div>
                  <div class="form-group">
                    <label>购物时间</label>
                    <div class="input-shell">
                      <input v-model="form.purchase_date" type="date" required />
                    </div>
                  </div>
                </div>
                <div class="form-group">
                  <label>备注</label>
                  <div class="input-shell">
                    <textarea v-model="form.remarks" rows="2" placeholder="可选，填写其他说明"></textarea>
                  </div>
                </div>
                <!-- 修改上传人（仅管理员可见） -->
                <div v-if="editingRecord && currentUser?.user_type === 'admin'" class="form-group">
                  <label>上传人</label>
                  <div class="uploader-search-wrapper">
                    <div class="input-shell">
                      <input
                        v-model="uploaderSearchText"
                        type="text"
                        :placeholder="selectedUploaderName ? '点击输入搜索其他用户...' : '搜索用户...'"
                        @input="onUploaderSearchInput"
                        @focus="onUploaderFocus"
                        @blur="onUploaderSearchBlur"
                        autocomplete="off"
                        class="uploader-search-input"
                      />
                    </div>
                    <div v-if="showUploaderDropdown && uploaderSearchResults.length > 0" class="uploader-dropdown">
                      <div
                        v-for="u in uploaderSearchResults"
                        :key="u.user_id"
                        class="uploader-dropdown-item"
                        @mousedown.prevent="selectUploader(u)"
                      >
                        <span class="uploader-name">{{ u.real_name || u.username }}</span>
                        <span class="uploader-type">{{ u.user_type }}</span>
                      </div>
                    </div>
                    <div v-if="showUploaderDropdown && uploaderSearchText && uploaderSearchResults.length === 0" class="uploader-dropdown empty">
                      <span>未找到匹配用户</span>
                    </div>
                  </div>
                </div>
              </div>

              <!-- 购物凭证（支持多张） -->
              <div class="form-section">
                <div class="section-header-row">
                  <div class="section-icon-box green">
                    <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="8.5" cy="8.5" r="1.5"/><path d="M21 15l-5-5L5 21"/></svg>
                  </div>
                  <h3 class="section-title">购物凭证</h3>
                  <span v-if="receiptDrafts.length > 0" class="file-count-badge">{{ receiptDrafts.length }} 张</span>
                  <span class="required-tag">必填</span>
                </div>
                <div
                  class="upload-area multi-file-area"
                  :class="{ 'drag-over': receiptDragOver }"
                  @dragover="onReceiptDragOver"
                  @dragleave="onReceiptDragLeave"
                  @drop="onReceiptDrop"
                >
                  <input ref="receiptInput" type="file" accept="image/*" multiple @change="handleReceiptUpload" hidden />
                  <div v-if="receiptDrafts.length === 0" class="upload-placeholder" @click="$refs.receiptInput.click()">
                    <div class="upload-icon-circle">
                      <svg viewBox="0 0 24 24" width="28" height="28" fill="none" stroke="currentColor" stroke-width="1.5"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/></svg>
                    </div>
                    <p class="upload-main-text">点击或拖拽上传购物凭证图片</p>
                    <p class="upload-hint">支持 JPG、PNG 格式，可一次选择多张</p>
                    <div v-if="receiptUploadProgress > 0" class="upload-progress-bar">
                      <div class="upload-progress-fill" :style="{ width: receiptUploadProgress + '%' }"></div>
                    </div>
                  </div>
                  <div v-else class="file-grid">
                    <div v-for="(item, index) in receiptDrafts" :key="item.uid" class="file-grid-item">
                      <img
                        v-if="!item.is_pdf"
                        :src="getFullImageUrl(item.preview_url || item.file_url)"
                        class="file-grid-thumb"
                        loading="lazy"
                        decoding="async"
                        @click.stop="showImageModal(item.preview_url || item.file_url)"
                      />
                      <div v-else class="file-grid-thumb file-grid-doc" @click.stop="downloadDraftFile(item)">
                        <svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/></svg>
                        <span>PDF</span>
                      </div>
                      <span class="file-grid-name" :title="item.original_filename">{{ item.original_filename || '凭证' }}</span>
                      <button type="button" class="file-grid-remove" @click.stop="removeReceiptAt(index)" title="移除">
                        <svg viewBox="0 0 24 24" width="10" height="10" fill="none" stroke="currentColor" stroke-width="2.5"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
                      </button>
                    </div>
                    <div class="file-grid-add" @click.stop="$refs.receiptInput.click()">
                      <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg>
                      <span>添加</span>
                    </div>
                  </div>
                </div>
              </div>

              <!-- 发票信息 -->
              <div class="form-section invoice-section" :class="{ 'section-active': form.has_invoice }">
                <div class="section-header-row">
                  <div class="section-icon-box amber">
                    <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2"><path d="M4 2v20l2-1 2 1 2-1 2 1 2-1 2 1 2-1 2 1V2l-2 1-2-1-2 1-2-1-2 1-2-1-2 1-2-1Z"/></svg>
                  </div>
                  <h3 class="section-title">发票信息</h3>
                  <span v-if="invoiceDrafts.length > 0" class="file-count-badge amber">{{ invoiceDrafts.length }} 份</span>
                  <label class="invoice-status-checkbox" :class="{ 'is-checked': form.cannot_invoice }">
                    <input type="checkbox" v-model="form.cannot_invoice" :disabled="invoiceBusy" @change="onCannotInvoiceChange" />
                    <span class="status-box">
                      <svg v-if="form.cannot_invoice" viewBox="0 0 24 24" width="12" height="12" fill="none" stroke="currentColor" stroke-width="3"><polyline points="20 6 9 17 4 12"/></svg>
                    </span>
                    <span class="status-text">无法开票</span>
                  </label>
                </div>

                  <div v-if="!form.cannot_invoice" class="invoice-form">
                    <!-- AI解析状态提示 -->
                    <div v-if="aiParseError" class="ai-error-banner">
                      <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2"><path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg>
                      <span>{{ aiParseError }}</span>
                      <button type="button" @click="aiParseError = ''" class="ai-error-close">&times;</button>
                    </div>

                    <!-- 上传发票（支持多份） -->
                    <div
                      class="invoice-upload-zone multi-file-area"
                      :class="{ 'drag-over': invoiceDragOver }"
                      @dragover="onInvoiceDragOver"
                      @dragleave="onInvoiceDragLeave"
                      @drop="onInvoiceDrop"
                    >
                      <input ref="invoiceInput" :disabled="invoiceBusy" type="file" accept=".pdf,image/*,.jpg,.jpeg,.png" multiple @change="handleInvoiceUpload" hidden />
                      <div v-if="invoiceDrafts.length === 0" class="upload-placeholder" @click="$refs.invoiceInput.click()">
                        <div class="upload-icon-circle amber">
                          <svg viewBox="0 0 24 24" width="28" height="28" fill="none" stroke="currentColor" stroke-width="1.5"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="12" y1="18" x2="12" y2="12"/><line x1="9" y1="15" x2="15" y2="15"/></svg>
                        </div>
                        <p class="upload-main-text">点击或拖拽上传发票文件</p>
                        <p class="upload-hint">支持 PDF、JPG、PNG 格式，可一次选择多份</p>
                        <div v-if="invoiceUploadProgress > 0" class="upload-progress-bar">
                          <div class="upload-progress-fill" :style="{ width: invoiceUploadProgress + '%' }"></div>
                        </div>
                      </div>
                      <div v-else class="file-grid">
                        <div v-for="(item, index) in invoiceDrafts" :key="item.uid" class="file-grid-item" :class="{ selected: index === previewIndex }">
                          <img
                            v-if="!item.is_pdf"
                            :src="getFullImageUrl(item.preview_url || item.file_url)"
                            class="file-grid-thumb"
                            loading="lazy"
                            decoding="async"
                            @click.stop="selectInvoiceDraft(index)"
                          />
                          <div v-else class="file-grid-thumb file-grid-doc" @click.stop="selectInvoiceDraft(index)">
                            <svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/></svg>
                            <span>PDF</span>
                          </div>
                          <span
                            v-if="item.parse_status"
                            class="file-grid-status"
                            :class="'is-' + item.parse_status"
                          >{{ invoiceParseStatusText(item) }}</span>
                          <span class="file-grid-name" :title="item.original_filename">{{ item.original_filename || '发票文件' }}</span>
                          <button type="button" class="file-grid-remove" @click.stop="removeInvoiceAt(index)" :disabled="invoiceBusy" title="移除">
                            <svg viewBox="0 0 24 24" width="10" height="10" fill="none" stroke="currentColor" stroke-width="2.5"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
                          </button>
                        </div>
                        <div class="file-grid-add" @click.stop="$refs.invoiceInput.click()">
                          <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg>
                          <span>添加</span>
                        </div>
                      </div>
                    </div>
                    <p class="invoice-upload-tip">可多选 PDF 或图片。逐张核对金额，移除和编辑将在保存后生效。</p>

                    <InvoiceEditor v-if="invoiceDrafts.length" :items="invoiceDrafts" :selected="previewIndex"
                      :busy="invoiceBusy" @select="setPreviewIndex" @remove="removeInvoiceAt"
                      @change="editInvoice" @parse="parseInvoiceFromUrl" />

                    <!-- 发票预览区域（多张可在面板内切换） -->
                    <div v-if="invoiceDrafts.length > 0" class="invoice-details">
                      <div v-if="invoiceFilePreviewSrc || form._is_pdf || previewDraft?.is_pdf" class="invoice-preview-panel">
                        <div class="preview-panel-header">
                          <div class="preview-panel-title">
                            <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="3" width="18" height="18" rx="2" ry="2"/><circle cx="8.5" cy="8.5" r="1.5"/><polyline points="21 15 16 10 5 21"/></svg>
                            <span>发票预览<template v-if="multiInvoice">（第 {{ previewIndex + 1 }} 张 / 共 {{ invoiceDrafts.length }} 张）</template></span>
                          </div>
                          <div v-if="multiInvoice" class="preview-switch">
                            <button
                              type="button"
                              class="preview-switch-btn"
                              :disabled="previewIndex <= 0"
                              @click.stop="setPreviewIndex(previewIndex - 1)"
                              title="上一张"
                            >&lsaquo;</button>
                            <button
                              type="button"
                              class="preview-switch-btn"
                              :disabled="previewIndex >= invoiceDrafts.length - 1"
                              @click.stop="setPreviewIndex(previewIndex + 1)"
                              title="下一张"
                            >&rsaquo;</button>
                          </div>
                          <span v-if="parsingInvoice" class="ai-parsing-badge">
                            <span class="btn-spinner-sm"></span>
                            解析中...
                          </span>
                        </div>

                        <div class="image-container" @click.stop="invoiceFilePreviewSrc && !imageLoadingError ? showImageModal(invoiceFilePreviewSrc) : undefined">
                          <div v-if="invoiceImageLoading || previewDraft?.preview_pending" class="image-loading">
                            <div class="loading-spinner"></div>
                            <p>{{ previewDraft?.preview_pending ? '正在生成发票预览...' : '图片加载中...' }}</p>
                          </div>

                          <img
                            v-else-if="!imageLoadingError && invoiceFilePreviewSrc"
                            :src="invoiceFilePreviewSrc"
                            class="invoice-thumbnail"
                            loading="lazy"
                            decoding="async"
                            @load="onInvoiceImageLoad"
                            @error="onInvoiceImageError"
                            title="点击查看大图"
                            :alt="previewDraft?.original_filename || '发票图片'"
                          />

                          <div v-else-if="previewDraft?.is_pdf" class="pdf-preview-card">
                            <div class="pdf-icon-wrap">
                              <svg viewBox="0 0 48 48" width="44" height="44" fill="none"><rect x="6" y="2" width="36" height="44" rx="4" fill="#f59e0b" opacity="0.1"/><rect x="6" y="2" width="36" height="44" rx="4" stroke="#f59e0b" stroke-width="1.5"/><path d="M14 16h20M14 22h20M14 28h14" stroke="#f59e0b" stroke-width="1.5" stroke-linecap="round"/><text x="24" y="42" text-anchor="middle" font-size="8" font-weight="700" fill="#f59e0b">PDF</text></svg>
                            </div>
                            <div class="pdf-info">
                              <span class="pdf-filename">{{ previewDraft?.original_filename || '发票文件.pdf' }}</span>
                              <span class="pdf-hint">{{ previewDraft?.preview_error || 'PDF 预览暂不可用，可 AI 解析或手动填写' }}</span>
                            </div>
                          </div>

                          <div v-else class="image-error">
                            <svg viewBox="0 0 24 24" width="32" height="32" fill="none" stroke="#ef4444" stroke-width="1.5"><circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/></svg>
                            <p>图片加载失败</p>
                            <button type="button" @click="retryLoadImage" class="retry-btn">重试</button>
                          </div>
                        </div>
                      </div>

                    </div>
                  </div>
                  <div v-if="removedInvoices.length" class="removed-invoices" role="status">
                    <span>已移除 {{ removedInvoices.length }} 张，保存后生效</span>
                    <button type="button" :disabled="invoiceBusy" @click="undoInvoiceRemoval">撤销移除</button>
                  </div>
              </div>

              <!-- 转移记录（仅编辑模式） -->
              <div v-if="editingRecord" class="form-section transfer-section">
                <div class="section-header-row">
                  <div class="section-icon-box purple">
                    <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2"><polyline points="17 1 21 5 17 9"/><path d="M3 11V9a4 4 0 0 1 4-4h14"/><polyline points="7 23 3 19 7 15"/><path d="M21 13v2a4 4 0 0 1-4 4H3"/></svg>
                  </div>
                  <h3 class="section-title">转移记录</h3>
                  <span class="transfer-badge">可选</span>
                </div>
                <p class="transfer-hint">将此购买记录转移到其他比赛项目，已报销记录不可转移</p>
                <div class="transfer-controls">
                  <div class="form-group transfer-select-group">
                    <label>目标比赛项目</label>
                    <div class="input-shell">
                      <select v-model="transferTargetEventId" :disabled="transferLoading">
                        <option value="">-- 请选择目标比赛 --</option>
                        <option v-for="ev in transferEvents" :key="ev.event_id" :value="ev.event_id">
                          {{ ev.event_name }}{{ ev.status === 'finished' ? ' (已结束)' : '' }}
                        </option>
                      </select>
                    </div>
                  </div>
                  <button
                    type="button"
                    @click="transferRecord"
                    class="transfer-btn"
                    :disabled="!transferTargetEventId || transferLoading"
                  >
                    <span v-if="transferLoading" class="btn-spinner-sm"></span>
                    <svg v-else viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2.5"><polyline points="17 1 21 5 17 9"/><path d="M3 11V9a4 4 0 0 1 4-4h14"/></svg>
                    {{ transferLoading ? '转移中...' : '转移到此项目' }}
                  </button>
                </div>
                <div v-if="transferError" class="transfer-error">{{ transferError }}</div>
                <div v-if="transferSuccess" class="transfer-success">{{ transferSuccess }}</div>
              </div>

              <!-- 操作按钮 -->
              <div class="form-actions">
                <button type="button" @click="closeAddModal" class="cancel-btn">取消</button>
                <button type="submit" class="submit-btn" :disabled="invoiceBusy || receiptUploading">
                  <span v-if="saving" class="btn-spinner-sm"></span>
                  {{ saving ? '保存中...' : invoiceBusy || receiptUploading ? '正在处理附件…' : (editingRecord ? '保存修改' : '提交记录') }}
                </button>
              </div>
            </form>
          </div>
        </div>
      </div>

    <!-- 批量转移弹窗 -->
    <div v-if="showBatchTransferModal" class="modal-overlay" @mousedown.self="showBatchTransferModal = false">
      <div class="modal-content batch-transfer-modal">
        <div class="modal-header">
          <h2>批量转移记录</h2>
          <button @click="showBatchTransferModal = false" class="close-btn">&times;</button>
        </div>
        <div class="modal-body">
          <p class="transfer-info">
            即将转移 <strong>{{ selectedRecords.length }}</strong> 条记录到其他比赛项目
          </p>
          <div class="transfer-selected-list">
            <div v-for="id in selectedRecords.slice(0, 5)" :key="id" class="transfer-selected-item">
              {{ getRecordNameById(id) }}
            </div>
            <div v-if="selectedRecords.length > 5" class="transfer-more">
              还有 {{ selectedRecords.length - 5 }} 条...
            </div>
          </div>
          <div class="form-group">
            <label>选择目标比赛项目</label>
            <select v-model="batchTransferTargetId" class="form-select">
              <option value="">-- 请选择 --</option>
              <option v-for="ev in transferEvents" :key="ev.event_id" :value="ev.event_id">
                {{ ev.event_name }}{{ ev.status === 'finished' ? ' (已结束)' : '' }}
              </option>
            </select>
          </div>
          <div v-if="batchTransferError" class="transfer-error-msg">{{ batchTransferError }}</div>
          <div v-if="batchTransferSuccess" class="transfer-success-msg">{{ batchTransferSuccess }}</div>
        </div>
        <div class="modal-footer">
          <button @click="showBatchTransferModal = false" class="cancel-btn">取消</button>
          <button @click="confirmBatchTransfer" class="transfer-confirm-btn" :disabled="!batchTransferTargetId || batchTransferLoading">
            <span v-if="batchTransferLoading">转移中...</span>
            <span v-else>确认转移</span>
          </button>
        </div>
      </div>
    </div>

    <!-- 详情弹窗 -->
    <div v-if="showDetailModal" class="modal-overlay" @mousedown.self="showDetailModal = false">
      <div class="modal-content large detail-modal">
        <div class="modal-header">
          <h2>购买记录详情</h2>
          <button @click="showDetailModal = false" class="close-btn">&times;</button>
        </div>
        <div class="modal-body" v-if="currentRecord">
          <!-- 基本信息 -->
          <div class="detail-section">
            <div class="detail-section-label">
              <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2"><path d="M6 2L3 6v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2V6l-3-4z"/><line x1="3" y1="6" x2="21" y2="6"/><path d="M16 10a4 4 0 0 1-8 0"/></svg>
              <span>基本信息</span>
            </div>
            <div class="detail-grid">
              <div class="detail-item">
                <span class="detail-label">物品名称</span>
                <span class="detail-value">{{ currentRecord.item_name }}</span>
              </div>
              <div class="detail-item">
                <span class="detail-label">购买平台</span>
                <span class="detail-value">{{ currentRecord.purchase_platform }}</span>
              </div>
              <div class="detail-item accent">
                <span class="detail-label">实际开销</span>
                <span class="detail-value amount">&yen;{{ parseFloat(currentRecord.amount).toFixed(2) }}</span>
              </div>
              <div class="detail-item">
                <span class="detail-label">购物日期</span>
                <span class="detail-value">{{ formatDate(currentRecord.purchase_date) }}</span>
              </div>
              <div v-if="currentRecord.remarks" class="detail-item full-width">
                <span class="detail-label">备注</span>
                <span class="detail-value">{{ currentRecord.remarks }}</span>
              </div>
            </div>
          </div>

          <!-- 发票信息 -->
          <div v-if="currentRecord.has_invoice" class="detail-section">
            <div class="detail-section-label amber">
              <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2"><path d="M4 2v20l2-1 2 1 2-1 2 1 2-1 2 1 2-1 2 1V2l-2 1-2-1-2 1-2-1-2 1-2-1-2 1-2-1Z"/></svg>
              <span>发票信息</span>
            </div>
            <div class="detail-grid">
              <div class="detail-item">
                <span class="detail-label">发票号码</span>
                <span class="detail-value mono">{{ currentRecord.invoice_number || '-' }}</span>
              </div>
              <div class="detail-item accent">
                <span class="detail-label">价税合计</span>
                <span class="detail-value amount">&yen;{{ parseFloat(currentRecord.total_amount || 0).toFixed(2) }}</span>
              </div>
              <div class="detail-item">
                <span class="detail-label">开票时间</span>
                <span class="detail-value">{{ formatDate(currentRecord.invoice_date) }}</span>
              </div>
              <div v-if="currentRecord.item_name_from_invoice" class="detail-item">
                <span class="detail-label">商品名称</span>
                <span class="detail-value">{{ currentRecord.item_name_from_invoice }}</span>
              </div>
            </div>
          </div>

          <!-- 附件预览（支持多文件） -->
          <div class="detail-section">
            <div class="detail-section-label">
              <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="3" width="18" height="18" rx="2" ry="2"/><circle cx="8.5" cy="8.5" r="1.5"/><polyline points="21 15 16 10 5 21"/></svg>
              <span>附件预览</span>
            </div>

            <div class="detail-file-group">
              <div class="detail-file-group-title">
                <span>购物凭证</span>
                <span class="detail-file-count">{{ detailReceiptFiles.length }}</span>
              </div>
              <div v-if="detailReceiptFiles.length" class="detail-file-grid">
                <div
                  v-for="(file, index) in detailReceiptFiles"
                  :key="file.file_id || file.file_key || index"
                  class="detail-file-tile"
                  @click="openDetailFile(file)"
                >
                  <img
                    v-if="!file.is_pdf || file.preview_is_image"
                    :src="file.preview_url || file.file_url"
                    class="detail-preview-img"
                    loading="lazy"
                    decoding="async"
                    @error="(e) => e.target.style.display='none'"
                  />
                  <div v-else class="detail-file-pdf">
                    <svg viewBox="0 0 24 24" width="26" height="26" fill="none" stroke="currentColor" stroke-width="1.6"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/></svg>
                    <span>PDF</span>
                  </div>
                  <span class="detail-file-name" :title="file.original_filename">{{ file.original_filename || `凭证${index + 1}` }}</span>
                </div>
              </div>
              <div v-else class="detail-image-empty">
                <span>暂无购物凭证</span>
              </div>
            </div>

            <div v-if="currentRecord.has_invoice" class="detail-file-group">
              <div class="detail-file-group-title amber">
                <span>发票预览</span>
                <span class="detail-file-count">{{ detailInvoiceFiles.length }}</span>
                <span v-if="detailInvoiceTotal > 0" class="detail-invoice-total">合计 &yen;{{ formatAmount(detailInvoiceTotal) }}</span>
              </div>
              <div v-if="detailInvoiceFiles.length" class="detail-file-grid">
                <div
                  v-for="(file, index) in detailInvoiceFiles"
                  :key="file.file_id || file.file_key || index"
                  class="detail-file-tile"
                  @click="openDetailFile(file)"
                >
                  <img
                    v-if="!file.is_pdf || file.preview_is_image"
                    :src="file.preview_url || file.file_url"
                    class="detail-preview-img"
                    loading="lazy"
                    decoding="async"
                    @error="(e) => e.target.style.display='none'"
                  />
                  <div v-else class="detail-file-pdf amber">
                    <svg viewBox="0 0 24 24" width="26" height="26" fill="none" stroke="currentColor" stroke-width="1.6"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/></svg>
                    <span>PDF</span>
                  </div>
                  <span class="detail-file-name" :title="file.original_filename">{{ file.original_filename || `发票${index + 1}` }}</span>
                  <span v-if="file.invoice_amount || file.invoice_number" class="detail-file-meta">
                    <template v-if="file.invoice_amount">&yen;{{ formatAmount(file.invoice_amount) }}</template>
                    <template v-if="file.invoice_number">{{ file.invoice_amount ? ' · ' : '' }}{{ file.invoice_number }}</template>
                  </span>
                </div>
              </div>
              <div v-else class="detail-image-empty">
                <span>暂无发票预览</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- 图片放大弹窗 (支持缩放/拖拽/手势) -->
    <div
      v-if="showImageZoomModal"
      ref="zoomOverlayRef"
      class="image-zoom-overlay"
      @wheel.prevent="onZoomWheel"
      @mousedown="onZoomMouseDown"
      @mousemove="onZoomMouseMove"
      @mouseup="onZoomMouseUp"
      @mouseleave="onZoomMouseUp"
      @touchstart="onZoomTouchStart"
      @touchmove.prevent="onZoomTouchMove"
      @touchend="onZoomTouchEnd"
    >
      <button @click="showImageZoomModal = false" class="zoom-close-btn">&times;</button>
      <div class="zoom-controls">
        <button @click="zoomScale = Math.min(5, zoomScale + 0.5)" title="放大">+</button>
        <span>{{ Math.round(zoomScale * 100) }}%</span>
        <button @click="zoomScale = Math.max(0.5, zoomScale - 0.5)" title="缩小">-</button>
        <button @click="resetZoom" title="重置">1:1</button>
      </div>
      <img
        ref="zoomImageRef"
        :src="zoomImageUrl"
        class="zoomed-image"
        :style="zoomImageStyle"
        draggable="false"
      />
    </div>

    <!-- Toast通知 -->
      <div v-if="toastVisible" class="toast-notification" :class="toastType">
        <span class="toast-icon" v-if="toastType === 'success'">&#10003;</span>
        <span class="toast-icon" v-else-if="toastType === 'error'">&#10007;</span>
        <span class="toast-icon" v-else>&#9432;</span>
        <span class="toast-text">{{ toastMessage }}</span>
      </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onBeforeUnmount, watch, nextTick } from 'vue'
import InvoiceEditor from '~/components/purchase/InvoiceEditor.vue'
import { calculateFileMD5, collectUploads, invoiceSummary, removeDraft, toInvoiceEntry } from '~/utils/invoiceDrafts'
import PurchaseStats from '~/components/purchase/PurchaseStats.vue'
import { usePurchaseFilters } from '~/composables/usePurchaseFilters'
import { useEventStore } from '~/stores/eventStore'

definePageMeta({ layout: 'default' })

const { $api } = useNuxtApp()
const apiBase = useRuntimeConfig().public.apiBase
const route = useRoute()
const router = useRouter()
const eventStore = useEventStore()

const eventId = computed(() => route.params.id)
const highlightRecordId = ref(null)
const event = ref(null)
const records = ref([])
const stats = ref(null)
const selectedRecords = ref([])

// 分页状态
const pagination = ref({
  page: 1,
  page_size: 30,
  total: 0,
  total_pages: 1
})
const loadingRecords = ref(false)
const showAddModal = ref(false)
const showDetailModal = ref(false)
const editingRecord = ref(null)
const currentRecord = ref(null)
const invoiceDetailPreviewError = ref(false)
const saving = ref(false)
const parsingInvoice = ref(false)
const showImageZoomModal = ref(false)
const zoomImageUrl = ref('')
const imageLoadingError = ref(false)
const invoiceImageLoading = ref(false)
const aiParseError = ref('')

// 转移记录相关
const transferTargetEventId = ref('')
const transferLoading = ref(false)
const transferError = ref('')
const transferSuccess = ref('')
const transferEvents = ref([])

// 批量转移相关
const showBatchTransferModal = ref(false)
const batchTransferTargetId = ref('')
const batchTransferLoading = ref(false)
const batchTransferError = ref('')
const batchTransferSuccess = ref('')

// 上传人搜索
const uploaderSearchText = ref('')
const uploaderSearchResults = ref([])
const selectedUploaderId = ref(null)
const selectedUploaderName = ref('')
const showUploaderDropdown = ref(false)
let uploaderSearchTimer = null

function onUploaderSearchInput() {
  if (uploaderSearchTimer) clearTimeout(uploaderSearchTimer)
  const q = uploaderSearchText.value.trim()
  if (!q) {
    uploaderSearchResults.value = []
    return
  }
  uploaderSearchTimer = setTimeout(async () => {
    try {
      const token = localStorage.getItem('token')
      const response = await $api.get('/auth/users', {
        params: { search: q },
        headers: { Authorization: `Bearer ${token}` }
      })
      if (response.data.code === 200) {
        const users = response.data.data.data || response.data.data || []
        uploaderSearchResults.value = Array.isArray(users) ? users.slice(0, 10) : []
      }
    } catch (e) {
      uploaderSearchResults.value = []
    }
  }, 300)
}

function onUploaderSearchBlur() {
  setTimeout(() => {
    showUploaderDropdown.value = false
    // 如果输入为空且有已选用户，恢复显示其名称
    if (!uploaderSearchText.value.trim() && selectedUploaderName.value) {
      uploaderSearchText.value = selectedUploaderName.value
    }
  }, 200)
}

function selectUploader(user) {
  selectedUploaderId.value = user.user_id
  selectedUploaderName.value = user.real_name || user.username
  uploaderSearchText.value = user.real_name || user.username
  uploaderSearchResults.value = []
  showUploaderDropdown.value = false
}

function onUploaderFocus() {
  // 聚焦时清空搜索文本以便重新搜索
  if (selectedUploaderName.value && uploaderSearchText.value === selectedUploaderName.value) {
    uploaderSearchText.value = ''
  }
  showUploaderDropdown.value = true
}

// 拖拽/缩放状态
const zoomScale = ref(1)
const zoomPanX = ref(0)
const zoomPanY = ref(0)
const isDragging = ref(false)
const dragStartX = ref(0)
const dragStartY = ref(0)
const dragStartPanX = ref(0)
const dragStartPanY = ref(0)
const lastTouchDist = ref(0)
const zoomOverlayRef = ref(null)
const zoomImageRef = ref(null)

// 多文件附件草稿（延迟上传）：购物凭证 / 发票都支持多个文件
const receiptDrafts = ref([])
const invoiceDrafts = ref([])
const removedInvoices = ref([])
const invoiceBusy = computed(() => saving.value || invoiceUploading.value || parsingInvoice.value)
let draftSession = 0
let _draftSeq = 0

const createFileDraft = (overrides = {}) => {
  _draftSeq += 1
  return {
    uid: `draft-${Date.now()}-${_draftSeq}`,
    file: null,
    file_key: '',
    preview_key: '',
    file_id: null,
    original_filename: '',
    file_md5: '',
    file_url: '',
    preview_url: '',
    download_url: '',
    is_pdf: false,
    blob_url: '',
    // PDF 预览由服务端渲染，等待期间置 true
    preview_pending: false,
    preview_error: '',
    // 每张发票各自的解析结果（多张发票时逐张保存）
    invoice_number: '',
    invoice_date: '',
    invoice_tax_number: '',
    invoice_type: '',
    item_name: '',
    amount: null,
    parse_status: '',
    parse_error: '',
    ...overrides
  }
}

const revokeDraftBlobs = (drafts) => {
  drafts.forEach((draft) => {
    if (draft.blob_url) URL.revokeObjectURL(draft.blob_url)
  })
}

const clearDrafts = () => {
  draftSession++
  revokeDraftBlobs(removedInvoices.value.map(entry => entry.item))
  removedInvoices.value = []
  parsingInvoice.value = invoiceUploading.value = receiptUploading.value = false
  invoiceImageLoading.value = false
  revokeDraftBlobs(receiptDrafts.value)
  revokeDraftBlobs(invoiceDrafts.value)
  receiptDrafts.value = []
  invoiceDrafts.value = []
  previewIndex.value = 0
}

// 把「第一份文件」同步到 form 的旧单文件字段，复用原有 AI 解析/预览逻辑
onBeforeUnmount(clearDrafts)

const syncPrimaryFormFiles = () => {
  const firstReceipt = receiptDrafts.value[0]
  form.value.receipt_image_url = firstReceipt ? (firstReceipt.file_key || '') : ''
  form.value.receipt_image_name = firstReceipt ? (firstReceipt.original_filename || '') : ''
  form.value.receipt_file_md5 = firstReceipt ? (firstReceipt.file_md5 || '') : ''

  const firstInvoice = invoiceDrafts.value[0]
  const hasInvoiceFile = Boolean(firstInvoice) && !form.value.cannot_invoice
  form.value.has_invoice = hasInvoiceFile
  form.value.invoice_file_key = hasInvoiceFile ? (firstInvoice.file_key || '') : ''
  form.value.invoice_preview_key = hasInvoiceFile ? (firstInvoice.preview_key || '') : ''
  form.value.invoice_original_filename = hasInvoiceFile ? (firstInvoice.original_filename || '') : ''
  form.value.invoice_md5 = hasInvoiceFile ? (firstInvoice.file_md5 || '') : ''
  form.value._preview_display_url = hasInvoiceFile
    ? (firstInvoice.preview_url || firstInvoice.file_url || '')
    : ''
  form.value._is_pdf = hasInvoiceFile ? Boolean(firstInvoice.is_pdf) : false
}

const multiInvoice = computed(() => invoiceDrafts.value.length > 1)

const applyInvoiceSummaryToForm = () => {
  const summary = invoiceSummary(invoiceDrafts.value)
  Object.assign(form.value, {
    total_amount: summary.total,
    invoice_number: summary.invoice_number,
    invoice_date: summary.invoice_date,
    invoice_tax_number: summary.invoice_tax_number,
    invoice_type: summary.invoice_type,
    item_name_from_invoice: summary.item_name
  })
  if (summary.total !== null) form.value.amount = summary.total
}

const editInvoice = (index, patch) => {
  Object.assign(invoiceDrafts.value[index], patch)
  applyInvoiceSummaryToForm()
}

const invoiceParseStatusText = (item) => {
  if (item.parse_status === 'manual') return '手动填写'
  if (item.parse_status === 'parsing') return '解析中'
  if (item.parse_status === 'parsed') return '已解析'
  if (item.parse_status === 'failed') return '解析失败'
  return '待解析'
}

const formatAmount = (value) => {
  const num = Number(value)
  if (!Number.isFinite(num)) return '0.00'
  return num.toFixed(2)
}

function normalizeDetailFile(file) {
  const rawPreview = file.preview_url || file.file_url || ''
  const rawFile = file.file_url || file.preview_url || ''
  const isPdf = Boolean(file.is_pdf) || /\.pdf(\?|$)/i.test(String(rawFile))
  // 后端会把 PDF 渲染成 PNG 作为预览图：有真实图片预览时优先显示图片
  const previewIsImage = Boolean(rawPreview) && !/\.pdf(\?|$)/i.test(String(rawPreview))
  return {
    file_id: file.file_id || null,
    file_key: file.file_key || '',
    preview_url: rawPreview ? getFullImageUrl(rawPreview) : '',
    file_url: rawFile ? getFullImageUrl(rawFile) : '',
    download_url: file.download_url || '',
    original_filename: file.original_filename || '',
    is_pdf: isPdf,
    preview_is_image: previewIsImage,
    // 逐张发票的解析结果（多张发票时详情里逐条展示）
    invoice_number: file.invoice_number || '',
    invoice_date: file.invoice_date || '',
    invoice_tax_number: file.invoice_tax_number || '',
    invoice_type: file.invoice_type || '',
    invoice_item_name: file.invoice_item_name || file.item_name || '',
    invoice_amount: file.invoice_amount ?? file.amount ?? null,
    parse_status: file.parse_status || '',
    parse_error: file.parse_error || ''
  }
}

// 拖拽上传状态
const receiptDragOver = ref(false)
const invoiceDragOver = ref(false)
const receiptUploadProgress = ref(0)
const invoiceUploadProgress = ref(0)
const receiptUploading = ref(false)
const invoiceUploading = ref(false)

// 图片懒加载
const imageLoadedMap = ref({})
const imageErrorMap = ref({})

// 预览面板当前查看第几张发票（多张发票时可在面板内切换）
const previewIndex = ref(0)

const previewDraft = computed(() => {
  const drafts = invoiceDrafts.value
  if (!drafts.length) return null
  return drafts[Math.min(previewIndex.value, drafts.length - 1)] || drafts[0]
})

const setPreviewIndex = (index) => {
  if (index < 0 || index >= invoiceDrafts.value.length) return
  previewIndex.value = index
  imageLoadingError.value = false
  invoiceImageLoading.value = Boolean(previewDraft.value?.preview_pending)
}

// 当前预览的发票图（本地 blob 优先）
const invoiceFilePreviewSrc = computed(() => {
  const item = previewDraft.value
  if (!item) return ''
  if (item.blob_url) return item.blob_url
  const url = item.preview_url || item.file_url || ''
  return url ? getFullImageUrl(url) : ''
})

const detailReceiptFiles = computed(() => {
  const record = currentRecord.value
  if (!record) return []
  if (Array.isArray(record.receipt_files) && record.receipt_files.length) {
    return record.receipt_files.map((file) => normalizeDetailFile(file))
  }
  if (record.receipt_image_url) {
    return [normalizeDetailFile({
      file_key: record.receipt_image_url,
      preview_url: record.receipt_image_url,
      file_url: record.receipt_image_url,
      original_filename: record.receipt_image_name || '',
      is_pdf: false
    })]
  }
  return []
})

const detailInvoiceFiles = computed(() => {
  const record = currentRecord.value
  if (!record || !record.has_invoice) return []
  if (Array.isArray(record.invoice_files) && record.invoice_files.length) {
    return record.invoice_files.map((file) => normalizeDetailFile(file))
  }
  const fallbackUrl = record.invoice_preview_url || record.invoice_url || ''
  if (fallbackUrl) {
    return [normalizeDetailFile({
      file_key: record.invoice_file_key || fallbackUrl,
      preview_url: fallbackUrl,
      file_url: record.invoice_url || fallbackUrl,
      original_filename: record.invoice_original_filename || '',
      is_pdf: /\.pdf(\?|$)/i.test(String(fallbackUrl))
    })]
  }
  return []
})

// 详情弹窗里多张发票的金额合计
const detailInvoiceTotal = computed(() => {
  const total = detailInvoiceFiles.value
    .map(file => Number(file.invoice_amount))
    .filter(value => Number.isFinite(value) && value > 0)
    .reduce((sum, value) => sum + value, 0)
  return Math.round(total * 100) / 100
})

const zoomImageStyle = computed(() => ({
  transform: `translate(${zoomPanX.value}px, ${zoomPanY.value}px) scale(${zoomScale.value})`,
  cursor: isDragging.value ? 'grabbing' : 'grab'
}))

// Toast 通知
const toastMessage = ref('')
const toastType = ref('info')
const toastVisible = ref(false)
let toastTimer = null

function showToast(msg, type = 'info', duration = 3000) {
  toastMessage.value = msg
  toastType.value = type
  toastVisible.value = true
  if (toastTimer) clearTimeout(toastTimer)
  toastTimer = setTimeout(() => { toastVisible.value = false }, duration)
}

function formatFileSize(bytes) {
  if (!bytes) return ''
  if (bytes < 1024) return bytes + ' B'
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB'
  return (bytes / (1024 * 1024)).toFixed(1) + ' MB'
}

// ========== 图片缩放/拖拽 ==========
function resetZoom() {
  zoomScale.value = 1
  zoomPanX.value = 0
  zoomPanY.value = 0
}

function onZoomWheel(e) {
  const delta = e.deltaY > 0 ? -0.15 : 0.15
  zoomScale.value = Math.max(0.5, Math.min(5, zoomScale.value + delta))
}

function onZoomMouseDown(e) {
  if (e.target.closest('.zoom-close-btn') || e.target.closest('.zoom-controls')) return
  isDragging.value = true
  dragStartX.value = e.clientX
  dragStartY.value = e.clientY
  dragStartPanX.value = zoomPanX.value
  dragStartPanY.value = zoomPanY.value
}

function onZoomMouseMove(e) {
  if (!isDragging.value) return
  zoomPanX.value = dragStartPanX.value + (e.clientX - dragStartX.value)
  zoomPanY.value = dragStartPanY.value + (e.clientY - dragStartY.value)
}

function onZoomMouseUp() {
  isDragging.value = false
}

function onZoomTouchStart(e) {
  if (e.touches.length === 2) {
    const dx = e.touches[0].clientX - e.touches[1].clientX
    const dy = e.touches[0].clientY - e.touches[1].clientY
    lastTouchDist.value = Math.sqrt(dx * dx + dy * dy)
  } else if (e.touches.length === 1) {
    isDragging.value = true
    dragStartX.value = e.touches[0].clientX
    dragStartY.value = e.touches[0].clientY
    dragStartPanX.value = zoomPanX.value
    dragStartPanY.value = zoomPanY.value
  }
}

function onZoomTouchMove(e) {
  if (e.touches.length === 2) {
    const dx = e.touches[0].clientX - e.touches[1].clientX
    const dy = e.touches[0].clientY - e.touches[1].clientY
    const dist = Math.sqrt(dx * dx + dy * dy)
    if (lastTouchDist.value > 0) {
      const scaleDiff = (dist - lastTouchDist.value) * 0.008
      zoomScale.value = Math.max(0.5, Math.min(5, zoomScale.value + scaleDiff))
    }
    lastTouchDist.value = dist
  } else if (e.touches.length === 1 && isDragging.value) {
    zoomPanX.value = dragStartPanX.value + (e.touches[0].clientX - dragStartX.value)
    zoomPanY.value = dragStartPanY.value + (e.touches[0].clientY - dragStartY.value)
  }
}

function onZoomTouchEnd(e) {
  if (e.touches.length < 2) lastTouchDist.value = 0
  if (e.touches.length === 0) isDragging.value = false
}

const form = ref({
  item_name: '',
  purchase_platform: '',
  purchase_date: '',
  amount: null,
  remarks: '',
  receipt_image_url: '',
  receipt_image_name: '',
  receipt_file_md5: '',
  cannot_invoice: false,
  has_invoice: false,
  invoice_file_key: '',
  invoice_preview_key: '',
  invoice_original_filename: '',
  invoice_md5: '',
  _preview_display_url: '',
  _is_pdf: false,
  item_name_from_invoice: '',
  invoice_number: '',
  total_amount: null,
  invoice_date: '',
  invoice_tax_number: '',
  uploader_id: null
})

const currentUser = ref(null)

// 缩放弹窗 ESC 关闭
watch(showImageZoomModal, (val) => {
  if (val) {
    resetZoom()
    const handler = (e) => { if (e.key === 'Escape') showImageZoomModal.value = false }
    document.addEventListener('keydown', handler)
    showImageZoomModal._handler = handler
  } else {
    if (showImageZoomModal._handler) {
      document.removeEventListener('keydown', showImageZoomModal._handler)
      delete showImageZoomModal._handler
    }
  }
})

const {
  filters, filterCollapsed, sortBy, sortAsc, showPersonalOnly, searchQuery,
  filterParams, isFiltered, applyFilters, resetFilters
} = usePurchaseFilters()

const canReimburse = computed(() => {
  return ['admin', 'teacher', 'student_admin'].includes(currentUser.value?.user_type)
})

const isEventMember = computed(() => {
  if (!currentUser.value) return false
  const userType = currentUser.value.user_type
  if (['admin', 'teacher', 'student_admin'].includes(userType)) return true
  // 使用事件数据中的 is_member，兜底检查创建者
  if (event.value) {
    if (event.value.is_member !== undefined) return event.value.is_member
    if (event.value.creator_id === currentUser.value.user_id) return true
  }
  return false
})

const canModifyRecord = record => !record.is_reimbursed && canEditRecord(record)
const canEditRecord = (record) => {
  if (!currentUser.value || !isEventMember.value) return false
  if (record.record_type === 'invoice') {
    return ['admin', 'teacher'].includes(currentUser.value.user_type) || record.uploader_id === currentUser.value.user_id
  }
  if (['admin', 'teacher', 'student_admin'].includes(currentUser.value.user_type)) return true
  return record.uploader_id === currentUser.value.user_id
}

// 是否金额被发票锁定：有发票且有解析金额时，实际开销以发票为准
const isAmountLocked = computed(() => {
  return form.value.has_invoice && form.value.total_amount && parseFloat(form.value.total_amount) > 0
})

const selectableIds = computed(() => records.value.filter(r => !r.is_reimbursed).map(r => r.display_id))
watch(selectableIds, ids => {
  selectedRecords.value = selectedRecords.value.filter(id => ids.includes(id))
})
const selectAll = computed({
  get: () => selectableIds.value.length > 0 && selectableIds.value.every(id => selectedRecords.value.includes(id)),
  set: (val) => {
    selectedRecords.value = val ? [...selectableIds.value] : []
  }
})

onMounted(async () => {
  const userStr = localStorage.getItem('user')
  currentUser.value = userStr ? JSON.parse(userStr) : null

  // 获取高亮记录ID（从URL参数）
  const target = String(route.query.highlight || '')
  if (/^[IP][1-9]\d*$/.test(target)) {
    highlightRecordId.value = target
  } else if (/^[1-9]\d*$/.test(target) && route.query.tab !== 'vouchers') {
    highlightRecordId.value = (route.query.tab === 'invoices' ? 'I' : 'P') + target
  }
  await loadRecords(highlightRecordId.value)
})

// 当高亮记录加载后，自动滚动到该记录
watch([records, highlightRecordId], () => {
  if (highlightRecordId.value && records.value.length > 0) {
    nextTick(() => {
      const el = document.querySelector('.highlight-record')
      if (el) {
        el.scrollIntoView({ behavior: 'smooth', block: 'center' })
      }
    })
  }
})

watch([showPersonalOnly, filterParams], () => {
  pagination.value.page = 1
  loadRecords()
})

const goBack = () => {
  router.push('/projects')
}

const viewMembers = () => {
  router.push(`/events/${eventId.value}/members`)
}

const loadError = ref('')
let latestRequest = 0
const loadRecords = async (highlight = undefined) => {
  const requestId = ++latestRequest
  selectedRecords.value = []
  loadingRecords.value = true
  loadError.value = ''
  try {
    const params = {
      page: pagination.value.page,
      page_size: pagination.value.page_size,
      include_invoices: 1,
      ...filterParams.value,
      highlight: highlight || undefined,
      uploader_id: showPersonalOnly.value ? currentUser.value?.user_id : undefined
    }
    const base = `/events/${eventId.value}`
    const [project, page] = await Promise.all([
      $api.get(base),
      $api.get(`${base}/records`, { params })
    ])
    if (requestId !== latestRequest) return
    const data = page.data.data
    if (project.data.code !== 200 || page.data.code !== 200 || !data?.pagination ||
        !Array.isArray(data.records) || data.records.some(row => !row.display_id)) {
      throw new Error('项目或账目响应格式异常')
    }
    event.value = project.data.data
    records.value = data.records
    if (highlight && !data.records.some(row => row.display_id === highlight)) {
      showToast('原记录已移除或已转移到其他项目', 'info')
    }
    pagination.value = data.pagination
    stats.value = {
      total_amount: Number(data.total_amount),
      invoice_total: Number(data.invoice_total),
      pending_reimburse: Number(data.pending_reimburse),
      remaining_budget: Number(event.value.total_budget) - Number(event.value.spent_amount),
      total_count: data.total_count
    }
  } catch (error) {
    if (requestId !== latestRequest) return
    loadError.value = error.response?.data?.message || '加载项目账目失败，请检查网络后重试'
  } finally {
    if (requestId === latestRequest) loadingRecords.value = false
  }
}

// 分页操作
const goToPage = (page) => {
  if (page < 1 || page > pagination.value.total_pages) return
  pagination.value.page = page
  loadRecords()
}

const nextPage = () => goToPage(pagination.value.page + 1)
const prevPage = () => goToPage(pagination.value.page - 1)
const changePageSize = () => {
  pagination.value.page = 1
  loadRecords()
}



// 历史 PDF 发票预览缺失/是浏览器渲染的 JPEG 时，请后端用 PyMuPDF 重渲染 PNG
const previewBackfillTried = new Set()

// 浏览器端（pdf.js）渲染的预览图缺中文字体兜底，遇到未嵌入字体的票据会整页丢字
const isLegacyPreviewKey = (key) => /\.jpe?g(\?|$)/i.test(String(key || ''))

const ensureInvoicePreview = async (record, force = false) => {
  if (!record?.record_id || record.record_type === 'invoice' || !record.has_invoice) return
  if (!force && previewBackfillTried.has(record.record_id)) return
  previewBackfillTried.add(record.record_id)

  const files = (Array.isArray(record.invoice_files) && record.invoice_files.length)
    ? record.invoice_files
    : [{
        file_id: null,
        file_key: record.invoice_file_key,
        preview_key: record.invoice_preview_key
      }]

  for (const invoiceFile of files) {
    const fileKey = String(invoiceFile?.file_key || '')
    if (!/\.pdf$/i.test(fileKey)) continue

    const previewKey = String(invoiceFile?.preview_key || '')
    const needRebuild = !previewKey || /\.pdf(\?|$)/i.test(previewKey) || isLegacyPreviewKey(previewKey)
    if (!needRebuild) continue

    try {
      const params = new URLSearchParams({ force: '1' })
      if (invoiceFile?.file_id) params.set('file_id', invoiceFile.file_id)
      const { data } = await $api.get(`/records/${record.record_id}/preview-invoice?${params.toString()}`)
      if (data?.code !== 200) continue
      const url = data.data?.preview_url
      const key = data.data?.preview_key || ''
      // 后端渲染失败时会回退成 PDF 地址，此时保留 PDF 占位卡
      if (!url || /\.pdf(\?|$)/i.test(String(url))) continue

      if (invoiceFile) {
        invoiceFile.preview_url = url
        if (key) invoiceFile.preview_key = key
      }
      const isFirstFile = String(record.invoice_file_key || '') === fileKey
        || (Array.isArray(record.invoice_files) && record.invoice_files[0] === invoiceFile)
      if (isFirstFile) {
        record.invoice_preview_url = url
        if (key) record.invoice_preview_key = key
      }

      if (currentRecord.value?.record_id === record.record_id) {
        const detailFile = (Array.isArray(currentRecord.value.invoice_files) ? currentRecord.value.invoice_files : [])
          .find(item => String(item.file_id || '') === String(invoiceFile?.file_id || '')
            || (item.file_key && item.file_key === fileKey))
        if (detailFile) {
          detailFile.preview_url = url
          if (key) detailFile.preview_key = key
        }
        if (isFirstFile) {
          currentRecord.value.invoice_preview_url = url
          if (key) currentRecord.value.invoice_preview_key = key
        }
      }

      if (editingRecord.value?.record_id === record.record_id) {
        const draft = invoiceDrafts.value.find(item => (invoiceFile?.file_id
          ? String(item.file_id || '') === String(invoiceFile.file_id)
          : item.file_key === fileKey))
        if (draft) {
          draft.preview_url = url
          if (key) draft.preview_key = key
        }
        if (isFirstFile) {
          form.value._preview_display_url = url
        }
        imageLoadingError.value = false
      }
    } catch (e) {
      // 单张补生成失败不阻断详情/编辑，继续处理下一张
    }
  }
}

const viewRecord = (record) => {
  currentRecord.value = record
  invoiceDetailPreviewError.value = false
  showDetailModal.value = true
  ensureInvoicePreview(record)
}

const editRecord = (record) => {
  editingRecord.value = record
  aiParseError.value = ''
  clearDrafts()

  // 从多文件附件初始化草稿（旧数据回退到单文件字段）
  const receiptSource = (Array.isArray(record.receipt_files) && record.receipt_files.length)
    ? record.receipt_files
    : (record.receipt_image_url
      ? [{
          file_key: record.receipt_image_url,
          preview_url: record.receipt_image_url,
          file_url: record.receipt_image_url,
          original_filename: record.receipt_image_name || '',
          file_md5: record.receipt_file_md5 || '',
          is_pdf: false
        }]
      : [])
  receiptDrafts.value = receiptSource.map((file) => createFileDraft({
    file_id: file.file_id || null,
    file_key: file.file_key || '',
    preview_key: file.preview_key || '',
    original_filename: file.original_filename || '',
    file_md5: file.file_md5 || '',
    file_url: file.file_url || '',
    preview_url: file.preview_url || '',
    download_url: file.download_url || '',
    is_pdf: Boolean(file.is_pdf)
  }))

  const invoiceSource = (Array.isArray(record.invoice_files) && record.invoice_files.length)
    ? record.invoice_files
    : (record.has_invoice && (record.invoice_preview_url || record.invoice_url || record.invoice_file_key)
      ? [{
          file_key: record.invoice_file_key || '',
          preview_key: record.invoice_preview_key || '',
          preview_url: record.invoice_preview_url || record.invoice_url || '',
          file_url: record.invoice_url || record.invoice_preview_url || '',
          original_filename: record.invoice_original_filename || '',
          file_md5: record.invoice_md5 || '',
          is_pdf: /\.pdf(\?|$)/i.test(String(record.invoice_file_key || record.invoice_url || ''))
        }]
      : [])
  invoiceDrafts.value = invoiceSource.map((file, index) => createFileDraft({
    file_id: file.file_id || null,
    file_key: file.file_key || '',
    preview_key: file.preview_key || '',
    original_filename: file.original_filename || '',
    file_md5: file.file_md5 || '',
    file_url: file.file_url || '',
    preview_url: file.preview_url || '',
    download_url: file.download_url || '',
    is_pdf: Boolean(file.is_pdf),
    // 逐张发票的解析结果（老数据没有时回退到记录级字段）
    invoice_number: file.invoice_number || (invoiceSource.length === 1 ? record.invoice_number || '' : ''),
    invoice_date: file.invoice_date || (invoiceSource.length === 1 ? record.invoice_date || '' : ''),
    invoice_tax_number: file.invoice_tax_number || (invoiceSource.length === 1 ? record.invoice_tax_number || '' : ''),
    invoice_type: file.invoice_type || (invoiceSource.length === 1 ? record.invoice_type || '' : ''),
    item_name: file.invoice_item_name || file.item_name || '',
    amount: file.invoice_amount ?? file.amount ?? (invoiceSource.length === 1 ? record.total_amount || null : null),
    parse_status: file.parse_status || '',
    parse_error: file.parse_error || ''
  }))

  form.value = {
    item_name: record.item_name,
    purchase_platform: record.purchase_platform,
    purchase_date: record.purchase_date,
    amount: record.amount,
    remarks: record.remarks || '',
    receipt_image_url: record.receipt_image_url,
    receipt_image_name: record.receipt_image_name,
    receipt_file_md5: record.receipt_file_md5 || '',
    cannot_invoice: record.cannot_invoice || false,
    has_invoice: record.has_invoice,
    invoice_file_key: record.invoice_file_key || '',
    invoice_preview_key: record.invoice_preview_key || '',
    invoice_original_filename: record.invoice_original_filename || '',
    invoice_md5: record.invoice_md5 || '',
    _preview_display_url: record.invoice_preview_url || record.invoice_url || '',
    _is_pdf: record.invoice_file_key?.endsWith('.pdf') || false,
    item_name_from_invoice: record.item_name_from_invoice || record.invoice_type || '',
    invoice_number: record.invoice_number || '',
    total_amount: record.total_amount || null,
    invoice_date: record.invoice_date || '',
    invoice_tax_number: record.invoice_tax_number || '',
    uploader_id: record.uploader_id || null
  }

  applyInvoiceSummaryToForm()

  // 初始化上传人搜索状态
  selectedUploaderId.value = record.uploader_id || null
  selectedUploaderName.value = record.uploader_name || ''
  uploaderSearchText.value = ''
  uploaderSearchResults.value = []

  showAddModal.value = true

  // 加载可用于转移的目标比赛列表
  loadTransferEvents()

  // 历史 PDF 发票：异步补一张 PNG 预览，避免只看到 PDF 占位卡
  ensureInvoicePreview(record)
}

const loadTransferEvents = async () => {
  try {
    await eventStore.ensureLoaded({ forceRefresh: false })
    const allEvents = eventStore.events
    // 过滤：排除当前比赛，只显示用户是成员的比赛
    transferEvents.value = allEvents.filter(ev => {
      if (ev.event_id === Number(eventId.value)) return false
      // 对于管理员/教师/学生管理员，所有比赛都可选
      if (['admin', 'teacher', 'student_admin'].includes(currentUser.value?.user_type)) return true
      // 对于学生，只能选自己是成员的比赛
      return ev.is_member === true
    })
  } catch (e) {
    console.error('加载可用比赛列表失败:', e)
    transferEvents.value = []
  }
}

const transferRecord = async () => {
  if (!transferTargetEventId.value) {
    transferError.value = '请选择目标比赛项目'
    return
  }

  const targetEvent = transferEvents.value.find(ev => ev.event_id === Number(transferTargetEventId.value))
  if (!targetEvent) {
    transferError.value = '所选比赛项目无效'
    return
  }

  if (!confirm(`确定要将"${editingRecord.value.item_name}"转移到比赛"${targetEvent.event_name}"吗？`)) {
    return
  }

  transferLoading.value = true
  transferError.value = ''
  transferSuccess.value = ''

  try {
    const token = localStorage.getItem('token')
    const response = await $api.post(`/records/${editingRecord.value.record_id}/transfer`, {
      target_event_id: Number(transferTargetEventId.value)
    }, {
      headers: { Authorization: `Bearer ${token}` }
    })

    if (response.data.code === 200) {
      const data = response.data.data
      transferSuccess.value = `已成功转移到"${data.target_event_name}"`
      showToast(`记录已转移到"${data.target_event_name}"`, 'success')
      // 延迟关闭modal，让用户看到成功提示
      setTimeout(() => {
        closeAddModal()
        loadRecords()
        eventStore.refreshAfterMutation(Number(eventId.value))
        eventStore.refreshAfterMutation(Number(transferTargetEventId.value))
      }, 1200)
    } else {
      transferError.value = response.data.message || '转移失败'
    }
  } catch (error) {
    console.error('转移记录失败:', error.message)
    transferError.value = error.response?.data?.message || error.message || '转移失败，请重试'
  } finally {
    transferLoading.value = false
  }
}

const closeAddModal = (saved = false) => {
  if (saving.value && saved !== true) return
  showAddModal.value = false
  editingRecord.value = null
  resetForm()
  // 重置转移状态
  transferTargetEventId.value = ''
  transferError.value = ''
  transferSuccess.value = ''
}

// 根据ID获取记录名称
const getRecordNameById = (id) => {
  const record = records.value.find(r => r.display_id === id)
  return record ? record.item_name : id
}

const openBatchTransfer = () => {
  if (selectedRecords.value.some(id => !String(id).startsWith('P'))) {
    showToast('独立发票不支持转移，请只勾选购买记录', 'error')
    return
  }
  showBatchTransferModal.value = true
}

// 批量转移记录
const confirmBatchTransfer = async () => {
  if (!batchTransferTargetId.value) {
    batchTransferError.value = '请选择目标比赛项目'
    return
  }

  const targetEvent = transferEvents.value.find(ev => ev.event_id === Number(batchTransferTargetId.value))
  if (!targetEvent) {
    batchTransferError.value = '所选比赛项目无效'
    return
  }

  if (!confirm(`确定要将 ${selectedRecords.value.length} 条记录转移到比赛"${targetEvent.event_name}"吗？`)) {
    return
  }

  batchTransferLoading.value = true
  batchTransferError.value = ''
  batchTransferSuccess.value = ''

  try {
    const token = localStorage.getItem('token')
    const response = await $api.post('/records/batch-transfer', {
      record_ids: selectedRecords.value,
      target_event_id: Number(batchTransferTargetId.value)
    }, {
      headers: { Authorization: `Bearer ${token}` }
    })

    if (response.data.code === 200) {
      const data = response.data.data
      batchTransferSuccess.value = response.data.message
      showToast(`成功转移 ${data.success_count} 条记录`, 'success')
      
      // 延迟关闭并刷新
      setTimeout(() => {
        showBatchTransferModal.value = false
        selectedRecords.value = []
        loadRecords()
        eventStore.refreshAfterMutation(Number(eventId.value))
        eventStore.refreshAfterMutation(Number(batchTransferTargetId.value))
        batchTransferTargetId.value = ''
      }, 1500)
    } else {
      batchTransferError.value = response.data.message || '转移失败'
    }
  } catch (error) {
    console.error('批量转移失败:', error)
    batchTransferError.value = error.response?.data?.message || error.message || '转移失败，请重试'
  } finally {
    batchTransferLoading.value = false
  }
}

// 加载批量转移可选的比赛列表
const loadTransferEventsForBatch = async () => {
  try {
    await eventStore.ensureLoaded({ forceRefresh: false })
    const allEvents = eventStore.events
    transferEvents.value = allEvents.filter(ev => {
      if (ev.event_id === Number(eventId.value)) return false
      if (['admin', 'teacher', 'student_admin'].includes(currentUser.value?.user_type)) return true
      return ev.is_member || ev.creator_id === currentUser.value?.user_id
    })
  } catch (e) {
    console.error('加载可用比赛列表失败:', e)
    transferEvents.value = []
  }
}

// 监听批量转移弹窗打开
watch(showBatchTransferModal, (val) => {
  if (val) {
    loadTransferEventsForBatch()
    batchTransferError.value = ''
    batchTransferSuccess.value = ''
  }
})

const resetForm = () => {
  form.value = {
    item_name: '',
    purchase_platform: '',
    purchase_date: '',
    amount: null,
    remarks: '',
    receipt_image_url: '',
    receipt_image_name: '',
    receipt_file_md5: '',
    cannot_invoice: false,
    has_invoice: false,
    invoice_file_key: '',
    invoice_preview_key: '',
    invoice_original_filename: '',
    invoice_md5: '',
    _preview_display_url: '',
    _is_pdf: false,
    item_name_from_invoice: '',
    invoice_number: '',
    total_amount: null,
    invoice_date: '',
    invoice_tax_number: '',
    uploader_id: null
  }
  clearDrafts()
  // 重置上传人搜索状态
  selectedUploaderId.value = null
  selectedUploaderName.value = ''
  uploaderSearchText.value = ''
  uploaderSearchResults.value = []
  aiParseError.value = ''
}

// ============ 拖拽上传处理 ============
function onReceiptDragOver(e) {
  e.preventDefault()
  receiptDragOver.value = true
}
function onReceiptDragLeave() {
  receiptDragOver.value = false
}
function onReceiptDrop(e) {
  e.preventDefault()
  receiptDragOver.value = false
  const files = e.dataTransfer?.files
  if (files && files.length > 0) {
    processReceiptFiles(files)
  }
}
function onInvoiceDragOver(e) {
  e.preventDefault()
  invoiceDragOver.value = true
}
function onInvoiceDragLeave() {
  invoiceDragOver.value = false
}
function onInvoiceDrop(e) {
  e.preventDefault()
  invoiceDragOver.value = false
  const files = e.dataTransfer?.files
  if (files && files.length > 0) {
    processInvoiceFiles(files)
  }
}

// 图片压缩（用于预览优化）
function compressImageForPreview(file, maxWidth = 800, quality = 0.85) {
  return new Promise((resolve, reject) => {
    const img = new Image()
    const url = URL.createObjectURL(file)
    img.onload = () => {
      URL.revokeObjectURL(url)
      if (img.width <= maxWidth) {
        resolve(file)
        return
      }
      const ratio = maxWidth / img.width
      const canvas = document.createElement('canvas')
      canvas.width = maxWidth
      canvas.height = Math.round(img.height * ratio)
      const ctx = canvas.getContext('2d')
      if (!ctx) { resolve(file); return }
      ctx.drawImage(img, 0, 0, canvas.width, canvas.height)
      canvas.toBlob((blob) => {
        if (blob) resolve(blob)
        else resolve(file)
      }, 'image/jpeg', quality)
    }
    img.onerror = () => {
      URL.revokeObjectURL(url)
      resolve(file)
    }
    img.src = url
  })
}

async function processReceiptFiles(fileList) {
  if (saving.value || receiptUploading.value) return
  const session = draftSession
  const files = Array.from(fileList || [])
  if (!files.length) return
  receiptUploading.value = true
  receiptUploadProgress.value = 10
  try {
    for (const file of files) {
      if (!file.type || !file.type.startsWith('image/')) {
        showToast(`「${file.name}」不是图片格式，已跳过`, 'error')
        continue
      }
      // 压缩预览图
      const compressed = await compressImageForPreview(file)
      const blobUrl = URL.createObjectURL(compressed)
      let fileMd5 = ''
      try {
        fileMd5 = await calculateFileMD5(file)
      } catch (_) {}
      if (session !== draftSession) {
        URL.revokeObjectURL(blobUrl)
        return
      }
      receiptDrafts.value.push(createFileDraft({
        file,
        original_filename: file.name,
        file_md5: fileMd5,
        is_pdf: false,
        file_url: blobUrl,
        preview_url: blobUrl,
        blob_url: blobUrl
      }))
      receiptUploadProgress.value = Math.min(95, receiptUploadProgress.value + Math.round(80 / files.length))
    }
    syncPrimaryFormFiles()
    receiptUploadProgress.value = 100
    if (receiptDrafts.value.length) {
      showToast(`已添加 ${receiptDrafts.value.length} 张购物凭证，提交后上传`, 'success')
    }
  } catch (err) {
    showToast('文件处理失败，请重试', 'error')
  } finally {
    if (session === draftSession) {
      receiptUploadProgress.value = 0
      receiptUploading.value = false
    }
  }
}

async function processInvoiceFiles(fileList) {
  if (invoiceBusy.value || form.value.cannot_invoice) return
  const session = draftSession
  const files = Array.from(fileList || [])
  if (!files.length) return
  invoiceUploading.value = true
  invoiceUploadProgress.value = 0
  const added = []
  try {
    for (const file of files) {
      const ext = file.name.split('.').pop()?.toLowerCase()
      if (!['pdf', 'png', 'jpg', 'jpeg'].includes(ext || '')) {
        showToast(`「${file.name}」不是 PDF/JPG/PNG 格式，已跳过`, 'error')
        continue
      }
      const isPdf = file.name.toLowerCase().endsWith('.pdf')
      let blobUrl = ''
      if (!isPdf) {
        // 图片：压缩后作为预览
        const compressed = await compressImageForPreview(file)
        blobUrl = URL.createObjectURL(compressed)
      }

      let fileMd5 = ''
      try {
        fileMd5 = await calculateFileMD5(file)
      } catch (_) {}

      if (session !== draftSession || (fileMd5 && invoiceDrafts.value.some(item => item.file_md5 === fileMd5))) {
        if (blobUrl) URL.revokeObjectURL(blobUrl)
        if (session !== draftSession) return
        showToast(`「${file.name}」已在列表中，已跳过`, 'info')
        continue
      }
      const draft = createFileDraft({
        file,
        original_filename: file.name,
        file_md5: fileMd5,
        is_pdf: isPdf,
        file_url: blobUrl,
        preview_url: blobUrl,
        blob_url: blobUrl,
        // PDF 的预览统一等服务端渲染（浏览器端 pdf.js 缺中文字体兜底）
        preview_pending: isPdf
      })
      invoiceDrafts.value.push(draft)
      // 取回数组里的响应式代理：直接改原始对象不会触发 computed 重算
      added.push(invoiceDrafts.value[invoiceDrafts.value.length - 1])
      invoiceUploadProgress.value = Math.min(95, invoiceUploadProgress.value + Math.round(80 / files.length))
    }

    // PDF 先上传换服务端 PNG 预览：pdf.js 遇到未嵌入中文字体的票据（如 12306 电子客票）
    // 会把文字整段丢掉，只剩底纹和二维码。
    const pdfDrafts = added.filter(item => item.is_pdf)
    if (pdfDrafts.length) {
      invoiceImageLoading.value = true
      const results = []
      for (const item of pdfDrafts) {
        results.push(await preparePdfPreview(item))
        if (session !== draftSession) return
      }
      invoiceImageLoading.value = false

      // 与其他记录重复的发票直接移出草稿，不入库
      pdfDrafts.forEach((item, index) => {
        if (results[index] !== false) return
        const pos = invoiceDrafts.value.indexOf(item)
        if (pos >= 0) invoiceDrafts.value.splice(pos, 1)
        item.removed = true
        const info = item.duplicate_info || {}
        showToast(
          `「${item.original_filename || '发票'}」已由 ${info.uploader || '其他用户'}上传过，已跳过`,
          'error', 5000
        )
      })
      if (previewIndex.value >= invoiceDrafts.value.length) {
        previewIndex.value = Math.max(0, invoiceDrafts.value.length - 1)
      }
    }

    const firstNew = added.find(item => !item.removed)
    if (firstNew) setPreviewIndex(invoiceDrafts.value.indexOf(firstNew))
    syncPrimaryFormFiles()
    invoiceUploadProgress.value = 100

    imageLoadingError.value = false
    aiParseError.value = ''

    // 逐张自动解析本次新增的发票（已有发票不重复解析）
    const pending = added.filter(item => !item.removed && item.parse_status !== 'parsed')
    if (pending.length) {
      await autoParseLocalInvoice(pending)
    }
  } catch (err) {
    showToast('文件处理失败，请重试', 'error')
  } finally {
    if (session === draftSession) {
      invoiceUploadProgress.value = 0
      invoiceUploading.value = false
      invoiceImageLoading.value = false
    }
  }
}

// 图片懒加载回调
function onImageLazyLoad(url) {
  imageLoadedMap.value[url] = true
}
function onImageLazyError(url) {
  imageErrorMap.value[url] = true
}

const handleReceiptUpload = async (e) => {
  const files = Array.from(e.target.files || [])
  if (!files.length) return
  e.target.value = ''
  await processReceiptFiles(files)
}

/**
 * 上传 PDF 到服务端换取 PNG 预览，并把 file_key/preview_key 回填到草稿。
 *
 * 不能用浏览器端 pdf.js 渲染：它只带标准西文字体兜底，遇到未嵌入中文字体的
 * PDF（12306 铁路电子客票就是这种）会把所有文字丢掉，只剩底纹和二维码。
 * 上传后保存阶段也能直接复用 file_key，不会重复上传。
 */
async function preparePdfPreview(item) {
  if (!item?.file) return false
  const token = localStorage.getItem('token')

  // 保存阶段复用了这里的上传结果，不再走 /parse-invoice，所以查重要提前做
  if (item.file_md5) {
    try {
      const params = new URLSearchParams({ md5: item.file_md5 })
      if (editingRecord.value?.record_id) {
        params.set('exclude_record_id', editingRecord.value.record_id)
      }
      const { data } = await $api.get(`/invoices/check-duplicate?${params.toString()}`, {
        headers: { Authorization: `Bearer ${token}` }
      })
      if (data?.data?.duplicate) {
        item.duplicate_info = data.data
        item.preview_pending = false
        return false
      }
    } catch (err) {
      // 查重失败不阻断上传，交给后续人工核对
      console.warn('发票查重失败，继续上传:', err?.message || err)
    }
  }

  try {
    const formData = new FormData()
    formData.append('file', item.file, item.original_filename || item.file.name)
    const res = await $api.post('/upload-file', formData, {
      headers: { Authorization: `Bearer ${token}` },
      timeout: 120000
    })
    if (res.data.code !== 200) {
      throw new Error(res.data.message || '预览生成失败')
    }
    const data = res.data.data || {}
    item.file_key = data.file_key || ''
    item.preview_key = data.preview_key || ''
    item.file_md5 = data.file_md5 || item.file_md5 || ''
    if (data.preview_url) item.preview_url = getFullImageUrl(data.preview_url)
    item.preview_error = ''
    return true
  } catch (err) {
    console.error('PDF 预览生成失败:', err?.message || err)
    item.preview_error = err?.response?.data?.message || '预览生成失败，保存后会重新生成'
    return true
  } finally {
    item.preview_pending = false
  }
}

const handleInvoiceUpload = async (e) => {
  const files = Array.from(e.target.files || [])
  if (!files.length) return
  e.target.value = ''
  await processInvoiceFiles(files)
}

const removeReceiptAt = (index) => {
  const [removed] = receiptDrafts.value.splice(index, 1)
  if (removed?.blob_url) URL.revokeObjectURL(removed.blob_url)
  syncPrimaryFormFiles()
}

const removeInvoiceAt = (index) => {
  if (invoiceBusy.value || !invoiceDrafts.value[index]) return
  const { removed, selected } = removeDraft(invoiceDrafts.value, index, previewIndex.value)
  removedInvoices.value.push({ item: removed, index })
  previewIndex.value = selected
  imageLoadingError.value = false
  aiParseError.value = ''
  applyInvoiceSummaryToForm()
  syncPrimaryFormFiles()
}

const undoInvoiceRemoval = () => {
  const last = removedInvoices.value.at(-1)
  if (!last || invoiceBusy.value) return
  if (invoiceDrafts.value.some(row => (row.file_md5 && row.file_md5 === last.item.file_md5) ||
      (row.file_key && row.file_key === last.item.file_key))) {
    showToast('该文件已重新添加', 'info')
    removedInvoices.value.pop()
    revokeDraftBlobs([last.item])
    return
  }
  removedInvoices.value.pop()
  form.value.cannot_invoice = false
  const index = Math.min(last.index, invoiceDrafts.value.length)
  invoiceDrafts.value.splice(index, 0, last.item)
  setPreviewIndex(index)
  applyInvoiceSummaryToForm()
  syncPrimaryFormFiles()
}

const openInvoiceDraft = (index) => {
  const item = invoiceDrafts.value[index]
  if (!item) return
  const previewUrl = item.blob_url || item.preview_url
  if (previewUrl) {
    showImageModal(previewUrl)
    return
  }
  if (item.is_pdf) {
    downloadDraftFile(item)
    return
  }
  const url = item.file_url
  if (url) showImageModal(url)
}

// 点击磁贴：先切换右侧预览；再点同一张才放大/下载
const selectInvoiceDraft = (index) => {
  if (previewIndex.value !== index) {
    setPreviewIndex(index)
    return
  }
  openInvoiceDraft(index)
}

async function downloadDraftFile(item) {
  if (!item) return
  try {
    let blob = item.file
    if (!blob && item.download_url) {
      // 附件接口需要登录态，使用统一的 Axios 拦截器携带令牌。
      const path = item.download_url.replace(/^\/api\//, '/')
      if (!/^\/records\/\d+\/files\/\d+\/download$/.test(path)) throw new Error('无效的附件地址')
      const response = await $api.get(path, { responseType: 'blob' })
      blob = response.data
    }
    if (blob) {
      const { saveAs } = await import('file-saver')
      saveAs(blob, item.original_filename || '发票.pdf')
    } else if (item.file_url) {
      window.open(getFullImageUrl(item.file_url), '_blank', 'noopener')
    }
  } catch {
    showToast('附件下载失败，请重试', 'error')
  }
}

const openDetailFile = (file) => {
  if (!file) return
  if (file.is_pdf) return downloadDraftFile(file)
  const target = file.preview_url || file.file_url
  if (target) showImageModal(target)
}

const onCannotInvoiceChange = () => {
  if (invoiceBusy.value) return
  if (form.value.cannot_invoice) {
    while (invoiceDrafts.value.length) removeInvoiceAt(invoiceDrafts.value.length - 1)
  }
  syncPrimaryFormFiles()
}

const showImageModal = (imageUrl) => {
  zoomImageUrl.value = getFullImageUrl(imageUrl)
  showImageZoomModal.value = true
}

const getFullImageUrl = (url) => {
  if (!url) return ''

  // blob: 和 data: URL 直接返回
  if (url.startsWith('blob:') || url.startsWith('data:')) {
    return url
  }

  // 如果已经是完整URL（http/https），直接返回
  if (url.startsWith('http://') || url.startsWith('https://')) {
    return url
  }

  return new URL(url.startsWith('/') ? url : '/' + url, new URL(apiBase, window.location.origin)).href
}

const onInvoiceImageLoad = () => {
  invoiceImageLoading.value = false
  imageLoadingError.value = false
}

const onInvoiceImageError = (e) => {
  invoiceImageLoading.value = false
  imageLoadingError.value = true
}

const retryLoadImage = () => {
  imageLoadingError.value = false
  invoiceImageLoading.value = true

  const item = previewDraft.value
  const currentUrl = item?.preview_url || ''
  if (currentUrl && !currentUrl.startsWith('blob:')) {
    // 给同一地址加时间戳，绕开浏览器缓存的失败结果
    const timestamp = Date.now()
    const separator = currentUrl.includes('?') ? '&' : '?'
    item.preview_url = `${currentUrl}${separator}_t=${timestamp}`
    if (form.value._preview_display_url === currentUrl) {
      form.value._preview_display_url = item.preview_url
    }
    setTimeout(() => {
      invoiceImageLoading.value = false
    }, 300)
  } else {
    // 本地草稿：没有可重试的预览地址，等服务端预览结果
    invoiceImageLoading.value = Boolean(item?.preview_pending)
  }
}

/**
 * 解析单张本地发票（上传到 /parse-image），结果写到该草稿上（多张发票时逐张保存）。
 */
async function parseDraft(item) {
  item.parse_status = 'parsing'
  item.parse_error = ''
  try {
    let response
    if (item.file) {
      const body = new FormData()
      body.append('file', item.file)
      response = await $api.post('/parse-image', body, { timeout: 120000 })
    } else {
      response = await $api.post(`/records/${editingRecord.value.record_id}/re-parse-invoice`,
        { file_id: item.file_id || undefined, preview_only: true }, { timeout: 120000 })
    }
    const result = response.data
    const info = result?.data?.parsed_info
    if (result.code !== 200 || !info) {
      throw new Error(result?.data?.ai_parse_error || result.message || '未识别出发票信息')
    }
    // 未识别出的字段保留原值，避免重新解析抹掉已核对的信息。
    for (const key of ['invoice_number', 'invoice_tax_number', 'invoice_type', 'item_name']) {
      if (info[key]) item[key] = info[key]
    }
    if (info.date || info.invoice_date) item.invoice_date = info.date || info.invoice_date
    if (Number(info.amount) > 0) item.amount = Number(info.amount)
    item.parse_status = 'parsed'
  } catch (error) {
    item.parse_status = 'failed'
    item.parse_error = error.response?.data?.message || error.message || '解析失败'
  }
}

async function autoParseLocalInvoice(items) {
  const session = draftSession
  parsingInvoice.value = true
  try {
    for (const item of items) {
      await parseDraft(item)
      if (session !== draftSession) return
    }
    applyInvoiceSummaryToForm()
    syncPrimaryFormFiles()
    const failed = items.filter(item => item.parse_status === 'failed')
    if (failed.length) {
      setPreviewIndex(invoiceDrafts.value.indexOf(failed[0]))
      showToast(`${failed.length} 张未能解析，请手动填写或重试`, 'error')
    } else {
      showToast('解析完成，请核对每张发票后保存', 'success')
    }
  } finally {
    if (session === draftSession) parsingInvoice.value = false
  }
}

async function parseInvoiceFromUrl(index) {
  const item = invoiceDrafts.value[index]
  if (!item || invoiceBusy.value) return
  if (item.parse_status === 'manual' && !confirm('重新解析可能覆盖手动填写的内容，是否继续？')) return
  await autoParseLocalInvoice([item])
}

async function uploadAttachment(file) {
  const body = new FormData()
  body.append('file', file)
  const { data } = await $api.post('/upload-file', body, { timeout: 120000 })
  if (data.code !== 200 || !data.data?.file_key) {
    throw new Error(`「${file.name}」上传失败，请重试`)
  }
  const { file_key, preview_key, file_md5 } = data.data
  return { file_key, preview_key, file_md5 }
}

const saveRecord = async () => {
  if (invoiceBusy.value || receiptUploading.value) return
  if (!receiptDrafts.value.length) {
    alert('请至少上传一张购物凭证图片')
    return
  }
  const invalid = invoiceSummary(invoiceDrafts.value).invalid
  if (invalid !== -1) {
    setPreviewIndex(invalid)
    showToast(`请核对第 ${invalid + 1} 张发票金额，应大于零且最多两位小数`, 'error')
    return
  }
  saving.value = true
  aiParseError.value = ''
  try {
    const token = localStorage.getItem('token')
    applyInvoiceSummaryToForm()
    const payload = { ...form.value }

    // 编辑模式下，管理员选择新上传人时包含uploader_id
    if (editingRecord.value && currentUser.value?.user_type === 'admin' && selectedUploaderId.value) {
      payload.uploader_id = selectedUploaderId.value
    }

    payload.receipt_files = await collectUploads(receiptDrafts.value, uploadAttachment)
    payload.invoice_files = await collectUploads(invoiceDrafts.value, uploadAttachment, toInvoiceEntry)
    payload.has_invoice = payload.invoice_files.length > 0
    // 写接口从附件数组同步旧字段，避免把上一张已删除的发票带回去。
    for (const key of ['invoice_file_key', 'invoice_preview_key', 'invoice_original_filename',
      'invoice_md5', 'receipt_image_url', 'receipt_image_name', 'receipt_file_md5']) delete payload[key]

    delete payload._preview_display_url
    delete payload._is_pdf

    if (!payload.item_name && payload.item_name_from_invoice) {
      payload.item_name = payload.item_name_from_invoice
    }
    delete payload.item_name_from_invoice

    let response
    if (editingRecord.value) {
      response = await $api.put(`/records/${editingRecord.value.record_id}`, payload, {
        headers: { Authorization: `Bearer ${token}` }
      })
    } else {
      payload.event_id = eventId.value
      response = await $api.post(`/events/${eventId.value}/records`, payload, {
        headers: { Authorization: `Bearer ${token}` }
      })
    }

    if (response.data.code === 200 || response.data.code === 201) {
      closeAddModal(true)
      await loadRecords()
      eventStore.refreshAfterMutation(Number(eventId.value))
      showToast('记录保存成功', 'success')
    } else {
      alert(response.data.message || '保存失败')
    }
  } catch (error) {
    console.error('保存失败:', error.message)
    alert(error.response?.data?.message || error.message || '保存失败，请重试')
  } finally {
    saving.value = false
  }
}

const recordEndpoint = (record) => {
  if (record.record_type === 'invoice') return `/invoices/${record.record_id}`
  if (record.record_type === 'purchase') return `/records/${record.record_id}`
  throw new Error('未知的记录类型')
}

const editRemarks = async (record) => {
  const remarks = window.prompt('修改已报销记录的备注', record.remarks || '')
  if (remarks === null || remarks === record.remarks) return
  try {
    await $api.put(recordEndpoint(record), { remarks })
    await loadRecords()
  } catch (error) {
    showToast(error.response?.data?.message || '备注保存失败', 'error')
  }
}

const deleteSingle = async (record) => {
  if (!confirm(`确定要删除"${record.item_name}"这条记录吗？`)) return
  
  try {
    const token = localStorage.getItem('token')
    await $api.delete(recordEndpoint(record), {
      headers: { Authorization: `Bearer ${token}` }
    })
    await loadRecords()
    eventStore.refreshAfterMutation(Number(eventId.value))
  } catch (e) {
    alert('删除失败')
  }
}

const deleteSelected = async () => {
  if (!confirm(`确定要删除选中的 ${selectedRecords.value.length} 条记录吗？`)) return
  
  let successCount = 0
  for (const id of [...selectedRecords.value]) {
    const record = records.value.find(r => r.display_id === id)
    if (!record) continue
    try {
      await $api.delete(recordEndpoint(record))
      successCount++
    } catch (e) {
      console.error('删除失败:', e)
    }
  }
  
  if (successCount !== selectedRecords.value.length) {
    showToast(`已删除 ${successCount} 条，另有 ${selectedRecords.value.length - successCount} 条未删除`, 'error')
  }
  selectedRecords.value = []
  await loadRecords()
  eventStore.refreshAfterMutation(Number(eventId.value))
}

const reimburseRecord = async (record) => {
  if (!confirm(`确定要报销"${record.item_name}"吗？金额：¥${parseFloat(record.total_amount || record.amount).toFixed(2)}`)) return
  
  try {
    const endpoint = record.record_type === 'invoice'
      ? `/invoices/${record.record_id}/reimburse`
      : `/records/${record.record_id}/reimburse`
    await $api.post(endpoint, {})
    await loadRecords()
    eventStore.refreshAfterMutation(Number(eventId.value))
  } catch (e) {
    alert(e.response?.data?.message || '操作失败')
  }
}

const batchReimburse = async () => {
  const count = selectedRecords.value.length
  if (count === 0) {
    alert('请先选择要报销的记录')
    return
  }
  if (!confirm(`确定要批量报销选中的 ${count} 条记录吗？`)) return
  
  // 先检查是否有可以报销的记录
  const validRecords = records.value.filter(r => 
    selectedRecords.value.includes(r.display_id) &&
    r.has_invoice && 
    !r.is_reimbursed
  )
  
  if (validRecords.length === 0) {
    const hasInvoiceless = records.value.some(r => 
      selectedRecords.value.includes(r.display_id) &&
      !r.has_invoice
    )
    const allReimbursed = records.value.some(r => 
      selectedRecords.value.includes(r.display_id) &&
      r.is_reimbursed
    )
    
    if (hasInvoiceless) {
      alert('报销失败：所选记录中没有上传发票，无法报销\n\n请先为购买记录上传发票后再试')
    } else if (allReimbursed) {
      alert('报销失败：所选记录已全部报销')
    } else {
      alert('报销失败：没有可报销的记录')
    }
    return
  }
  
  let successCount = 0
  let failCount = 0
  let skipCount = 0
  
  for (const id of [...selectedRecords.value]) {
    const record = records.value.find(r => 
      r.display_id === id
    )
    if (!record) {
      skipCount++
      continue
    }
    
    if (!record.has_invoice) {
      skipCount++
      continue
    }
    if (record.is_reimbursed) {
      skipCount++
      continue
    }
    
    try {
      const endpoint = record.record_type === 'invoice'
        ? `/invoices/${record.record_id}/reimburse`
        : `/records/${record.record_id}/reimburse`
      const resp = await $api.post(endpoint, {})
      if (resp.data.code === 200) {
        successCount++
        record.is_reimbursed = true
      } else {
        failCount++
        alert(`报销失败: ${resp.data.message}`)
      }
    } catch (e) {
      failCount++
      alert(`请求失败: ${e.message || e}`)
    }
  }
  
  selectedRecords.value = []
  
  if (successCount > 0 || failCount > 0) {
    alert(`批量报销完成！成功 ${successCount} 条，失败 ${failCount} 条${skipCount > 0 ? `，跳过 ${skipCount} 条` : ''}`)
  }
  
  await loadRecords()
  eventStore.refreshAfterMutation(Number(eventId.value))
}

const exportData = () => {
  router.push(`/events/${eventId.value}/export`)
}

const formatDate = (dateStr) => {
  if (!dateStr) return '-'
  return new Date(dateStr).toLocaleDateString('zh-CN')
}

const formatMoney = (val) => {
  return parseFloat(val || 0).toFixed(2)
}
</script>

<style scoped>
.purchases-page {
  max-width: 1400px;
  margin: 0 auto;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 1.5rem;
  flex-wrap: wrap;
  gap: 1rem;
}

.back-button {
  padding: 0.6rem 1rem;
  background: #f0f0f0;
  border: none;
  border-radius: 6px;
  cursor: pointer;
  font-size: 14px;
}
.back-button:hover { background: #e0e0e0; }

.page-title {
  font-size: 1.8rem;
  font-weight: 600;
  color: #2c3e50;
  margin: 0;
}

.header-actions {
  display: flex;
  gap: 0.6rem;
  flex-wrap: wrap;
}

.action-button {
  padding: 0.7rem 1.2rem;
  border: none;
  border-radius: 6px;
  cursor: pointer;
  color: white;
  font-size: 13px;
  font-weight: 500;
}
.action-button.primary { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); }
.action-button.members { background: linear-gradient(135deg, #3498db 0%, #2980b9 100%); }
.action-button.export { background: linear-gradient(135deg, #f39c12 0%, #e67e22 100%); }
.action-button.reimburse { background: linear-gradient(135deg, #27ae60 0%, #2ecc71 100%); }
.action-button.transfer { background: linear-gradient(135deg, #8b5cf6 0%, #a78bfa 100%); }
.action-button.danger { background: linear-gradient(135deg, #e74c3c 0%, #c0392b 100%); }
.action-button:disabled { opacity: 0.5; cursor: not-allowed; }

.status-warning {
  display: flex;
  align-items: center;
  gap: 4px;
  padding: 0.5rem 0.8rem;
  background: #fef3cd;
  color: #856404;
  border-radius: 6px;
  font-size: 12px;
  font-weight: 500;
  border: 1px solid #ffc107;
}

/* 非成员提示 */
.not-member-notice {
  display: flex;
  align-items: center;
  gap: .6rem;
  padding: .75rem 1rem;
  background: #fef2f2;
  border: 1px solid #fecaca;
  border-radius: 10px;
  color: #dc2626;
  font-size: .85rem;
  font-weight: 500;
  margin-bottom: 1rem;
}
.not-member-notice svg { flex-shrink: 0; }

/* 排序与操作栏 */
.records-toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 1rem;
  padding: 0.75rem 1rem;
  background: white;
  border-radius: 10px;
  box-shadow: 0 2px 10px rgba(0,0,0,0.05);
  flex-wrap: wrap;
  gap: 0.75rem;
}
.sort-control {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  font-size: 14px;
  color: #495057;
}
.sort-select {
  padding: 0.45rem 0.75rem;
  border: 1.5px solid #dee2e6;
  border-radius: 6px;
  font-size: 13px;
  background: white;
  color: #2c3e50;
  cursor: pointer;
  outline: none;
}
.sort-select:focus { border-color: #667eea; }
.sort-order-btn {
  padding: 0.45rem 0.75rem;
  border: 1.5px solid #dee2e6;
  border-radius: 6px;
  background: #f8f9fa;
  cursor: pointer;
  font-size: 13px;
  color: #495057;
  transition: all 0.2s;
}
.sort-order-btn:hover { background: #e9ecef; border-color: #ced4da; }
.toolbar-center { flex: 1; max-width: 260px; }
.search-input {
  width: 100%;
  padding: 0.45rem 0.75rem;
  border: 1.5px solid #dee2e6;
  border-radius: 6px;
  font-size: 13px;
  background: white;
  color: #2c3e50;
  outline: none;
  transition: border-color 0.2s;
}
.search-input:focus { border-color: #667eea; }
.search-input::placeholder { color: #adb5bd; }
.toolbar-right { display: flex; align-items: center; gap: 1rem; }
.record-count { font-size: 13px; color: #7f8c8d; }
.personal-toggle {
  display: flex;
  align-items: center;
  gap: 0.4rem;
  cursor: pointer;
  font-size: 13px;
  color: #495057;
  white-space: nowrap;
  user-select: none;
}
.personal-toggle input[type="checkbox"] { display: none; }
.toggle-track {
  width: 38px;
  height: 20px;
  border-radius: 10px;
  background: #dee2e6;
  position: relative;
  transition: background 0.3s;
  flex-shrink: 0;
}
.personal-toggle input:checked + .toggle-track { background: #667eea; }
.toggle-thumb {
  position: absolute;
  top: 2px;
  left: 2px;
  width: 16px;
  height: 16px;
  border-radius: 50%;
  background: white;
  transition: transform 0.3s;
  box-shadow: 0 1px 3px rgba(0,0,0,0.2);
}
.personal-toggle input:checked + .toggle-track .toggle-thumb { transform: translateX(18px); }
.toggle-label { color: #495057; }

.records-table-container {
  background: white;
  border-radius: 10px;
  overflow-x: auto;
  box-shadow: 0 2px 10px rgba(0,0,0,0.05);
}

.records-table {
  width: 100%;
  border-collapse: collapse;
}

@media (max-width: 768px) {
  .records-table { min-width: 900px; }
}

.records-table th {
  background: #f8f9fa;
  padding: 12px 16px;
  text-align: left;
  font-size: 13px;
  font-weight: 600;
  color: #555;
  border-bottom: 2px solid #e9ecef;
  white-space: nowrap;
}

.records-table td {
  padding: 12px 16px;
  border-bottom: 1px solid #f0f0f0;
  font-size: 13px;
  color: #333;
}

.records-table tr:hover { background: #fafbfc; }
.records-table tr.has-invoice { background: #fffbf0; }
.records-table tr.is-invoice-record { background: #f0f7ff; }
.records-table tr.highlight-record {
  background: #fff3cd !important;
  box-shadow: inset 0 0 0 2px #ffc107;
  animation: highlight-fade 4s ease-out forwards;
}
@keyframes highlight-fade {
  0% {
    background: #fff3cd;
    box-shadow: inset 0 0 0 3px #ffc107;
  }
  20% {
    background: #fff3cd;
    box-shadow: inset 0 0 0 3px #ffc107;
  }
  100% {
    background: transparent;
    box-shadow: none;
  }
}

.checkbox-col { width: 40px; text-align: center; }
.platform-badge { 
  background: #e8f4fd; 
  color: #2980b9; 
  padding: 2px 8px; 
  border-radius: 10px; 
  font-size: 11px; 
}
.amount { font-weight: 600; color: #e74c3c; }
.amount-header { white-space: nowrap; }
.amount-total {
  display: inline-block;
  font-size: 12px;
  font-weight: 700;
  color: #1a1a2e;
  background: linear-gradient(135deg, #e8eaf6, #c5cae9);
  padding: 2px 8px;
  border-radius: 6px;
  margin-left: 4px;
  letter-spacing: -0.01em;
  border: 1px solid #9fa8da;
}

.invoice-badge {
  padding: 3px 10px;
  border-radius: 10px;
  font-size: 11px;
  font-weight: 500;
}
.invoice-badge.yes { background: #eaffea; color: #27ae60; }
.invoice-badge.no { background: #fff5f5; color: #e74c3c; }

.reimburse-badge {
  padding: 3px 10px;
  border-radius: 10px;
  font-size: 11px;
  font-weight: 500;
}
.reimburse-badge:not(.is-reimbursed) { background: #f5f5f5; color: #999; }
.reimburse-badge.is-reimbursed { background: #e8f8f0; color: #27ae60; }

.action-buttons { display: flex; gap: 4px; flex-wrap: wrap; }
.btn-view-sm, .btn-edit-sm, .btn-delete-sm, .btn-reimburse-sm {
  padding: 4px 8px;
  border: none;
  border-radius: 4px;
  cursor: pointer;
  font-size: 12px;
}
.btn-view-sm { background: #3498db; color: white; }
.btn-edit-sm { background: #f39c12; color: white; }
.btn-delete-sm { background: #e74c3c; color: white; }
.btn-reimburse-sm { background: #9b59b6; color: white; }

.empty-row { text-align: center; padding: 40px !important; color: #999; }

/* 分页控件样式 */
.pagination-container {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 1rem;
  background: white;
  border-radius: 8px;
  margin-top: 1rem;
  box-shadow: 0 2px 10px rgba(0,0,0,0.05);
}

.pagination-info {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  color: #666;
  font-size: 0.9rem;
}

.page-size-select {
  padding: 0.3rem 0.5rem;
  border: 1px solid #ddd;
  border-radius: 4px;
  background: white;
  font-size: 0.9rem;
  cursor: pointer;
}

.page-size-select:hover {
  border-color: #667eea;
}

.pagination-controls {
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.page-btn {
  padding: 0.4rem 0.8rem;
  border: 1px solid #ddd;
  background: white;
  border-radius: 4px;
  cursor: pointer;
  font-size: 0.85rem;
  transition: all 0.2s;
}

.page-btn:hover:not(:disabled) {
  background: #667eea;
  color: white;
  border-color: #667eea;
}

.page-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.page-indicator {
  padding: 0.4rem 1rem;
  background: #f5f5f5;
  border-radius: 4px;
  font-size: 0.9rem;
  color: #333;
}

/* 过滤面板样式 */
.filter-panel {
  background: white;
  border-radius: 10px;
  padding: 1.5rem;
  margin-bottom: 1.5rem;
  box-shadow: 0 2px 10px rgba(0,0,0,0.05);
  border: 1px solid #e9ecef;
}

.filter-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 1.2rem;
}

.filter-header-left {
  display: flex;
  align-items: center;
  gap: 0.6rem;
}

.filter-header h3 {
  margin: 0;
  font-size: 1.1rem;
  color: #2c3e50;
  font-weight: 600;
}

.collapse-btn {
  width: 30px;
  height: 30px;
  border: 1.5px solid #dee2e6;
  border-radius: 6px;
  background: #f8f9fa;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all 0.2s;
  padding: 0;
}
.collapse-btn:hover {
  background: #e9ecef;
  border-color: #ced4da;
}
.collapse-icon {
  font-size: 10px;
  color: #6c757d;
  transition: transform 0.2s;
}

.reset-btn {
  padding: 0.5rem 1rem;
  background: #f8f9fa;
  border: 1px solid #dee2e6;
  border-radius: 6px;
  cursor: pointer;
  font-size: 13px;
  color: #6c757d;
}

.reset-btn:hover {
  background: #e9ecef;
  border-color: #ced4da;
}

.filter-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 1rem;
  margin-bottom: 1.2rem;
}

.filter-group {
  display: flex;
  flex-direction: column;
  gap: 0.4rem;
}

.filter-group-span-2 {
  grid-column: span 2;
}

.filter-group label {
  font-size: 13px;
  font-weight: 500;
  color: #555;
}

.filter-group input,
.filter-group select {
  padding: 0.6rem;
  border: 1px solid #ddd;
  border-radius: 6px;
  font-size: 14px;
}

.filter-group input:focus,
.filter-group select:focus {
  outline: none;
  border-color: #667eea;
  box-shadow: 0 0 0 3px rgba(102,126,234,0.1);
}

.date-range,
.amount-range {
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.date-range input,
.amount-range input {
  flex: 1;
}

.range-separator {
  font-size: 14px;
  color: #6c757d;
  white-space: nowrap;
}

.filter-actions {
  display: flex;
  justify-content: flex-end;
  gap: 1rem;
  padding-top: 1rem;
  border-top: 1px solid #f0f0f0;
}

.apply-btn {
  padding: 0.7rem 1.5rem;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  border: none;
  border-radius: 6px;
  font-weight: 500;
  cursor: pointer;
  font-size: 14px;
}

@media (max-width: 768px) {
  .filter-grid {
    grid-template-columns: 1fr;
  }

  .filter-group-span-2 {
    grid-column: span 1;
  }

  .date-range,
  .amount-range {
    flex-direction: column;
    align-items: stretch;
  }

  .range-separator {
    text-align: center;
    padding: 0.2rem 0;
  }

  .records-toolbar {
    flex-direction: column;
    align-items: stretch;
    gap: 0.5rem;
  }
  .sort-control {
    flex-wrap: wrap;
    justify-content: space-between;
  }
  .toolbar-right {
    justify-content: center;
  }
}

/* ========== 弹窗遮罩层 ========== */
.modal-overlay {
  position: fixed;
  inset: 0;
  background: rgba(15, 23, 42, 0.45);
  display: flex;
  justify-content: center;
  align-items: center;
  z-index: 1000;
  padding: 20px;
}

.modal-content {
  background: #fff;
  border-radius: 16px;
  width: 90%;
  max-height: 90vh;
  overflow-y: auto;
  box-shadow: 0 20px 60px rgba(0,0,0,0.15), 0 4px 16px rgba(0,0,0,0.08);
  position: relative;
}
.modal-content.large { max-width: 780px; }

.modal-accent {
  height: 4px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border-radius: 16px 16px 0 0;
}

.modal-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  padding: 1.25rem 1.5rem 1rem;
  border-bottom: 1px solid #f1f5f9;
  position: sticky;
  top: 0;
  background: #fff;
  z-index: 10;
  border-radius: 16px 16px 0 0;
}
.modal-title-group { display: flex; flex-direction: column; gap: 2px; }
.modal-header h2 { margin: 0; font-size: 1.2rem; font-weight: 700; color: #0f172a; }
.modal-subtitle { font-size: 0.8rem; color: #94a3b8; }
.close-btn {
  background: #f1f5f9;
  border: none;
  font-size: 1.3rem;
  cursor: pointer;
  color: #64748b;
  width: 32px;
  height: 32px;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  line-height: 1;
}
.close-btn:hover { background: #e2e8f0; color: #0f172a; }

.modal-body { padding: 1.25rem 1.5rem 1.5rem; }

.purchase-form { display: flex; flex-direction: column; gap: 1.25rem; }

/* ========== 表单区块 ========== */
.form-section {
  background: #f8fafc;
  padding: 1.25rem;
  border-radius: 12px;
  border: 1px solid #e8ecf1;
}
.form-section:hover { border-color: #cbd5e1; }

.section-header-row {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 1rem;
}
.section-icon-box {
  width: 32px; height: 32px; border-radius: 8px;
  display: flex; align-items: center; justify-content: center;
  flex-shrink: 0;
}
.section-icon-box.blue { background: #eef2ff; color: #6366f1; }
.section-icon-box.green { background: #ecfdf5; color: #10b981; }
.section-icon-box.amber { background: #fffbeb; color: #f59e0b; }

.section-title {
  font-size: 0.9rem;
  font-weight: 600;
  color: #1e293b;
  margin: 0;
  flex: 1;
}
.required-tag {
  font-size: 0.68rem;
  background: linear-gradient(135deg, #ef4444, #f87171);
  color: white;
  padding: 2px 10px;
  border-radius: 20px;
  font-weight: 600;
  letter-spacing: 0.03em;
}

.invoice-section { border-color: #fef3c7; }
.invoice-section.section-active { border-color: #fde68a; background: #fffbeb; }

/* ========== 转移区块 ========== */
.transfer-section {
  border-color: #e8ecf1;
  background: linear-gradient(135deg, #fafbff 0%, #f6f3ff 100%);
}
.transfer-section:hover { border-color: #c4b5fd; }

.section-icon-box.purple { background: #f5f3ff; color: #8b5cf6; }

.transfer-badge {
  font-size: 0.68rem;
  background: linear-gradient(135deg, #8b5cf6, #a78bfa);
  color: white;
  padding: 2px 10px;
  border-radius: 20px;
  font-weight: 600;
  letter-spacing: 0.03em;
}

.transfer-hint {
  margin: 0 0 0.85rem 0;
  font-size: 0.78rem;
  color: #6b7280;
  line-height: 1.5;
}

.transfer-controls {
  display: flex;
  gap: 0.75rem;
  align-items: flex-end;
}

.transfer-select-group {
  flex: 1;
  min-width: 0;
}

.transfer-btn {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 0.65rem 1.2rem;
  background: linear-gradient(135deg, #8b5cf6 0%, #7c3aed 100%);
  color: white;
  border: none;
  border-radius: 10px;
  cursor: pointer;
  font-size: 0.85rem;
  font-weight: 600;
  white-space: nowrap;
  box-shadow: 0 2px 8px rgba(139,92,246,0.25);
  transition: all 0.15s ease;
  flex-shrink: 0;
}
.transfer-btn:hover:not(:disabled) {
  box-shadow: 0 4px 14px rgba(139,92,246,0.35);
  transform: translateY(-1px);
}
.transfer-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
  box-shadow: none;
}

.transfer-error {
  margin-top: 0.65rem;
  font-size: 0.78rem;
  color: #dc2626;
  background: #fef2f2;
  padding: 8px 12px;
  border-radius: 8px;
  border: 1px solid #fecaca;
}

.transfer-success {
  margin-top: 0.65rem;
  font-size: 0.78rem;
  color: #065f46;
  background: #ecfdf5;
  padding: 8px 12px;
  border-radius: 8px;
  border: 1px solid #a7f3d0;
}

/* ========== 批量转移弹窗 ========== */
.batch-transfer-modal {
  max-width: 480px;
}

.batch-transfer-modal .modal-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 1.2rem 1.5rem;
  border-bottom: 1px solid #e2e8f0;
}

.batch-transfer-modal .modal-header h2 {
  margin: 0;
  font-size: 1.2rem;
  color: #1e293b;
}

.batch-transfer-modal .modal-body {
  padding: 1.5rem;
}

.batch-transfer-modal .modal-footer {
  display: flex;
  justify-content: flex-end;
  gap: 0.75rem;
  padding: 1rem 1.5rem;
  border-top: 1px solid #e2e8f0;
  background: #f8fafc;
}

.transfer-info {
  margin: 0 0 1rem 0;
  font-size: 0.9rem;
  color: #475569;
}

.transfer-info strong {
  color: #667eea;
}

.transfer-selected-list {
  max-height: 150px;
  overflow-y: auto;
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  padding: 0.5rem;
  margin-bottom: 1rem;
}

.transfer-selected-item {
  padding: 0.4rem 0.6rem;
  font-size: 0.85rem;
  color: #475569;
  border-bottom: 1px solid #f1f5f9;
}

.transfer-selected-item:last-child {
  border-bottom: none;
}

.transfer-more {
  padding: 0.4rem 0.6rem;
  font-size: 0.8rem;
  color: #94a3b8;
  font-style: italic;
}

.form-select {
  width: 100%;
  padding: 0.65rem 0.85rem;
  border: 1.5px solid #e2e8f0;
  border-radius: 10px;
  font-size: 0.88rem;
  color: #1e293b;
  background: #fff;
  outline: none;
}

.form-select:focus {
  border-color: #667eea;
  box-shadow: 0 0 0 3px rgba(102,126,234,0.08);
}

.transfer-error-msg {
  margin-top: 0.75rem;
  font-size: 0.85rem;
  color: #dc2626;
  background: #fef2f2;
  padding: 8px 12px;
  border-radius: 8px;
  border: 1px solid #fecaca;
}

.transfer-success-msg {
  margin-top: 0.75rem;
  font-size: 0.85rem;
  color: #065f46;
  background: #ecfdf5;
  padding: 8px 12px;
  border-radius: 8px;
  border: 1px solid #a7f3d0;
}

.cancel-btn {
  padding: 0.6rem 1.2rem;
  border: 1px solid #e2e8f0;
  background: white;
  border-radius: 8px;
  cursor: pointer;
  font-size: 0.9rem;
  color: #475569;
}

.cancel-btn:hover {
  background: #f8fafc;
}

.transfer-confirm-btn {
  padding: 0.6rem 1.5rem;
  background: linear-gradient(135deg, #8b5cf6, #a78bfa);
  color: white;
  border: none;
  border-radius: 8px;
  cursor: pointer;
  font-size: 0.9rem;
  font-weight: 500;
}

.transfer-confirm-btn:hover:not(:disabled) {
  box-shadow: 0 4px 14px rgba(139,92,246,0.35);
}

.transfer-confirm-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

/* ========== 表单行与输入框 ========== */
.form-row { display: grid; grid-template-columns: 1fr 1fr; gap: 1rem; }

.form-group { display: flex; flex-direction: column; gap: 0.35rem; }
.form-group label {
  font-size: 0.8rem;
  font-weight: 500;
  color: #475569;
}

.input-shell {
  position: relative;
  display: flex;
  align-items: center;
}
.input-shell input,
.input-shell select,
.input-shell textarea {
  width: 100%;
  padding: 0.65rem 0.85rem;
  border: 1.5px solid #e2e8f0;
  border-radius: 10px;
  font-size: 0.88rem;
  color: #1e293b;
  background: #fff;
  outline: none;
}
.input-shell input:focus,
.input-shell select:focus,
.input-shell textarea:focus {
  border-color: #667eea;
  box-shadow: 0 0 0 3px rgba(102,126,234,0.08);
}
.input-shell input::placeholder,
.input-shell textarea::placeholder { color: #b0b8c8; }
.input-shell textarea { resize: vertical; min-height: 60px; }

.input-prefix {
  position: absolute;
  left: 0.85rem;
  color: #94a3b8;
  font-size: 0.88rem;
  font-weight: 600;
  pointer-events: none;
}
.input-shell input.has-prefix { padding-left: 1.6rem; }

/* 金额锁定标识 */
.amount-lock-badge {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 0.65rem;
  font-weight: 600;
  color: #92400e;
  background: linear-gradient(135deg, #fef3c7, #fde68a);
  padding: 1px 8px;
  border-radius: 10px;
  border: 1px solid #fbbf24;
  vertical-align: middle;
  margin-left: 6px;
}
.amount-lock-badge svg { flex-shrink: 0; }

.input-locked {
  opacity: 0.85;
}
.input-locked input:disabled,
.input-locked input:read-only {
  background: #fefce8;
  border-color: #fde68a;
  color: #92400e;
  font-weight: 600;
  cursor: not-allowed;
  -webkit-text-fill-color: #92400e;
  opacity: 1;
}

.input-lock-icon {
  position: absolute;
  right: 0.75rem;
  color: #f59e0b;
  pointer-events: none;
  display: flex;
  align-items: center;
}

/* ========== 上传人搜索 ========== */
.uploader-search-wrapper {
  position: relative;
}
.uploader-search-input {
  color: #1e293b !important;
}
.uploader-search-input::placeholder {
  color: #94a3b8 !important;
}
.uploader-dropdown {
  position: absolute;
  top: 100%;
  left: 0;
  right: 0;
  max-height: 200px;
  overflow-y: auto;
  background: #fff;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  box-shadow: 0 4px 12px rgba(0,0,0,.1);
  z-index: 100;
  margin-top: 2px;
}
.uploader-dropdown.empty {
  padding: .75rem;
  text-align: center;
  color: #94a3b8;
  font-size: .82rem;
}
.uploader-dropdown-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: .6rem .85rem;
  cursor: pointer;
  transition: background .15s;
}
.uploader-dropdown-item:hover {
  background: #f1f5f9;
}
.uploader-name {
  font-size: .85rem;
  color: #1e293b;
  font-weight: 500;
}
.uploader-type {
  font-size: .72rem;
  color: #94a3b8;
  background: #f1f5f9;
  padding: .1rem .4rem;
  border-radius: 4px;
}

/* ========== 上传区域 ========== */
.upload-area {
  border: 2px dashed #d1d5db;
  border-radius: 12px;
  padding: 1.5rem;
  text-align: center;
  cursor: pointer;
  min-height: 120px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #fff;
}
.upload-area:hover { border-color: #667eea; background: #f8faff; }
.upload-area.has-file { border-style: solid; border-color: #10b981; background: #f0fdf4; }
.upload-area.drag-over {
  border-color: #667eea;
  background: #eef2ff;
  border-style: solid;
  box-shadow: 0 0 0 3px rgba(102,126,234,.15);
}

/* 上传进度条 */
.upload-progress-bar {
  width: 100%;
  max-width: 200px;
  height: 4px;
  background: #e2e8f0;
  border-radius: 2px;
  overflow: hidden;
  margin-top: 4px;
}
.upload-progress-fill {
  height: 100%;
  background: linear-gradient(90deg, #667eea, #764ba2);
  border-radius: 2px;
  transition: width .3s ease;
}

.invoice-upload-zone.drag-over {
  border-color: #f59e0b;
  background: #fffbeb;
  border-style: solid;
  box-shadow: 0 0 0 3px rgba(245,158,11,.15);
}

.upload-placeholder { color: #94a3b8; display: flex; flex-direction: column; align-items: center; gap: 8px; }
.upload-icon-circle {
  width: 52px; height: 52px; border-radius: 50%;
  background: linear-gradient(135deg, #eef2ff, #e0e7ff);
  color: #6366f1;
  display: flex; align-items: center; justify-content: center;
}
.upload-icon-circle.amber {
  background: linear-gradient(135deg, #fffbeb, #fef3c7);
  color: #f59e0b;
}
.upload-main-text { font-size: 0.88rem; font-weight: 500; color: #475569; margin: 0; }
.upload-hint { font-size: 0.75rem; color: #94a3b8; margin: 0; }

.file-preview { position: relative; display: inline-block; }
.preview-img {
  max-width: 280px; max-height: 180px;
  border-radius: 10px; object-fit: contain;
  box-shadow: 0 2px 8px rgba(0,0,0,0.08);
}
.remove-btn {
  position: absolute; top: -8px; right: -8px;
  width: 24px; height: 24px;
  background: #ef4444; color: white;
  border: 2px solid #fff; border-radius: 50%;
  cursor: pointer; font-size: 12px; line-height: 1;
  display: flex; align-items: center; justify-content: center;
}

.file-preview.file-doc {
  display: flex; align-items: center; gap: 0.75rem;
  padding: 0.75rem 1rem; background: #fff; border-radius: 10px;
  border: 1px solid #e2e8f0; width: 100%;
}
.file-doc-icon { color: #6366f1; flex-shrink: 0; }
.file-name { font-size: 0.85rem; color: #475569; flex: 1; text-align: left; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.remove-btn-inline {
  background: none; border: none; color: #94a3b8; cursor: pointer;
  padding: 4px; border-radius: 4px;
  display: flex; align-items: center; justify-content: center;
}
.remove-btn-inline:hover { color: #ef4444; background: #fef2f2; }

/* ========== 开关 ========== */
.toggle-switch {
  display: flex; align-items: center; gap: 8px; cursor: pointer; user-select: none;
}
.toggle-switch input[type="checkbox"] { display: none; }
.toggle-track {
  width: 42px; height: 24px;
  background: #cbd5e1; border-radius: 12px;
  position: relative;
}
.toggle-thumb {
  position: absolute; width: 18px; height: 18px;
  background: #fff; border-radius: 50%;
  top: 3px; left: 3px;
  box-shadow: 0 1px 3px rgba(0,0,0,0.15);
}
.toggle-switch input:checked + .toggle-track { background: #10b981; }
.toggle-switch input:checked + .toggle-track .toggle-thumb { transform: translateX(18px); }
.toggle-label { font-size: 0.8rem; color: #64748b; font-weight: 500; }

.toggle-group {
  display: flex; align-items: center; gap: 12px; margin-left: auto;
}
.cannot-invoice-toggle .toggle-track { background: #e2e8f0; }
.cannot-invoice-toggle.active-red .toggle-track { background: #ef4444; }
.cannot-invoice-toggle.active-red .toggle-label { color: #dc2626; font-weight: 600; }

.invoice-badge.cannot-invoice,
.reimburse-badge.cannot-invoice {
  background: #fef2f2; color: #dc2626; font-weight: 600;
  border: 1px solid #fecaca;
}

/* ========== 发票表单 ========== */
.invoice-form { margin-top: 1rem; display: flex; flex-direction: column; gap: 1rem; }
.invoice-upload { border-color: #fde68a; }
.invoice-upload:hover { border-color: #f59e0b; background: #fffbeb; }

.invoice-details { display: flex; flex-direction: column; gap: 1rem; }

/* ========== 发票上传区 ========== */
.invoice-upload-zone {
  border: 2px dashed #e2e8f0;
  border-radius: 12px;
  cursor: pointer;
  transition: all 0.2s ease;
  overflow: hidden;
}
.invoice-upload-zone:hover { border-color: #f59e0b; background: #fffbeb; }
.invoice-upload-zone.has-file {
  border-style: solid;
  border-color: #fde68a;
  background: linear-gradient(135deg, #fffbeb 0%, #fef3c7 100%);
}
.invoice-file-bar {
  display: flex; align-items: center; gap: 12px;
  padding: 14px 16px;
}
.invoice-file-icon {
  flex-shrink: 0;
  width: 40px; height: 40px;
  display: flex; align-items: center; justify-content: center;
  background: #fff; border-radius: 10px;
  border: 1px solid #fde68a;
  color: #f59e0b;
}
.invoice-file-meta {
  flex: 1; min-width: 0;
  display: flex; flex-direction: column; gap: 2px;
}
.invoice-file-name {
  font-size: 0.85rem; font-weight: 600; color: #1e293b;
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}
.invoice-file-size { font-size: 0.75rem; color: #94a3b8; }
.invoice-file-actions {
  display: flex; gap: 6px; flex-shrink: 0;
}
.invoice-action-btn {
  width: 32px; height: 32px;
  display: flex; align-items: center; justify-content: center;
  background: #fff; border: 1px solid #e2e8f0; border-radius: 8px;
  cursor: pointer; color: #64748b; transition: all 0.15s ease;
}
.invoice-action-btn:hover { border-color: #f59e0b; color: #f59e0b; background: #fffbeb; }
.invoice-action-btn.danger:hover { border-color: #ef4444; color: #ef4444; background: #fef2f2; }

/* ========== 发票预览面板 ========== */
.invoice-preview-panel {
  background: #fff;
  border-radius: 12px;
  border: 1px solid #e8ecf1;
  overflow: hidden;
}
.preview-panel-header {
  display: flex; justify-content: space-between; align-items: center;
  padding: 12px 16px;
  background: linear-gradient(135deg, #fefce8 0%, #fef9c3 100%);
  border-bottom: 1px solid #fde68a;
}
.preview-panel-title {
  display: flex; align-items: center; gap: 8px;
  font-size: 0.85rem; font-weight: 600; color: #92400e;
}
.preview-panel-title svg { color: #f59e0b; }
/* 多张发票时在面板内切换上一张/下一张 */
.preview-switch { display: inline-flex; align-items: center; gap: 4px; margin-left: auto; margin-right: 8px; }
.preview-switch-btn {
  width: 24px; height: 24px; border-radius: 6px;
  border: 1px solid #fcd34d; background: #fff; color: #b45309;
  font-size: 15px; line-height: 1; font-weight: 700;
  display: inline-flex; align-items: center; justify-content: center;
  cursor: pointer; transition: all .15s ease; padding: 0;
}
.preview-switch-btn:hover:not(:disabled) { background: #fef3c7; }
.preview-switch-btn:disabled { opacity: .4; cursor: not-allowed; }
.ai-parse-trigger {
  display: inline-flex; align-items: center; gap: 5px;
  padding: 6px 14px;
  background: linear-gradient(135deg, #f59e0b, #d97706);
  color: white; border: none; border-radius: 8px;
  cursor: pointer; font-size: 0.78rem; font-weight: 600;
  white-space: nowrap; transition: all 0.15s ease;
  box-shadow: 0 2px 8px rgba(245, 158, 11, 0.25);
}
.ai-parse-trigger:hover { transform: translateY(-1px); box-shadow: 0 4px 12px rgba(245, 158, 11, 0.35); }
.ai-parsing-badge {
  display: inline-flex; align-items: center; gap: 6px;
  padding: 6px 14px;
  background: #f3f4f6; border-radius: 8px;
  font-size: 0.78rem; color: #6b7280; font-weight: 500;
}

.image-container {
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 20px;
  min-height: 200px;
  cursor: pointer;
  transition: background 0.15s ease;
}
.image-container:hover { background: #fefce8; }
.invoice-thumbnail {
  max-width: 100%; max-height: 320px;
  border-radius: 8px; object-fit: contain;
  border: 1px solid #e5e7eb;
  box-shadow: 0 4px 16px rgba(0,0,0,0.06);
  transition: transform 0.2s ease, box-shadow 0.2s ease, opacity 0.3s ease;
  opacity: 0;
}
.invoice-thumbnail[src] { opacity: 1; }
.invoice-thumbnail:hover {
  transform: scale(1.02);
  box-shadow: 0 8px 24px rgba(0,0,0,0.1);
}

/* ========== PDF 预览卡片 ========== */
.pdf-preview-card {
  display: flex; align-items: center; gap: 14px;
  padding: 1.25rem; background: #fffbeb; border-radius: 10px;
  border: 1px solid #fde68a; width: 100%;
}
.pdf-icon-wrap { flex-shrink: 0; }
.pdf-info { display: flex; flex-direction: column; gap: 3px; }
.pdf-filename { font-size: 0.85rem; font-weight: 600; color: #1e293b; }
.pdf-hint { font-size: 0.75rem; color: #92400e; opacity: 0.7; }

/* ========== 图片加载 / 错误 ========== */
.image-loading {
  display: flex; flex-direction: column; align-items: center; justify-content: center;
  min-width: 180px; min-height: 160px;
  background: #fefce8; border-radius: 10px;
  border: 2px dashed #fde68a;
}
.loading-spinner {
  width: 32px; height: 32px;
  border: 3px solid #fde68a; border-top-color: #f59e0b;
  border-radius: 50%; animation: spin 0.7s linear infinite;
  margin-bottom: 10px;
}
@keyframes spin { to { transform: rotate(360deg); } }
.image-loading p { margin: 0; color: #92400e; font-size: 0.8rem; }

.image-error {
  display: flex; flex-direction: column; align-items: center; justify-content: center;
  min-width: 180px; min-height: 160px;
  background: #fef2f2; border-radius: 10px;
  border: 2px solid #fecaca; gap: 8px;
}
.image-error p { margin: 0; color: #ef4444; font-size: 0.8rem; font-weight: 500; }
.retry-btn {
  padding: 6px 16px;
  background: linear-gradient(135deg, #ef4444, #f87171);
  color: white; border: none; border-radius: 8px;
  cursor: pointer; font-size: 0.8rem; font-weight: 600;
}

.parse-btn {
  display: inline-flex; align-items: center; gap: 5px;
  padding: 6px 14px;
  background: linear-gradient(135deg, #6366f1, #8b5cf6);
  color: white; border: none; border-radius: 8px;
  cursor: pointer; font-size: 0.78rem; font-weight: 600;
  white-space: nowrap;
}
.parse-btn.parsing { background: #94a3b8; cursor: not-allowed; }
.btn-spinner-sm {
  width: 14px; height: 14px;
  border: 2px solid #d97706; border-top-color: transparent;
  border-radius: 50%; animation: spin 0.7s linear infinite;
  display: inline-block;
}

/* ========== AI 错误提示条 ========== */
.ai-error-banner {
  display: flex; align-items: center; gap: 10px;
  padding: 12px 16px;
  background: linear-gradient(135deg, #fffbeb, #fef3c7);
  border: 1px solid #fbbf24;
  border-radius: 10px;
  color: #92400e;
  font-size: 0.85rem;
  font-weight: 500;
}
.ai-error-banner svg { flex-shrink: 0; color: #f59e0b; }
.ai-error-close {
  margin-left: auto;
  background: none; border: none;
  color: #92400e; font-size: 1.2rem;
  cursor: pointer; padding: 0 4px;
  line-height: 1;
}
.ai-error-close:hover { color: #78350f; }

/* ========== 购物凭证预览 ========== */
.receipt-preview-container { display: flex; flex-direction: column; align-items: center; gap: 8px; }
.fixed-preview-box {
  position: relative;
  width: 280px; height: 200px;
  border-radius: 10px; overflow: hidden;
  background: #f8fafc;
  border: 2px solid #e8ecf0;
  display: flex; align-items: center; justify-content: center;
}
.fixed-preview-box .preview-img {
  max-width: 100%; max-height: 100%;
  width: auto; height: auto;
  object-fit: contain;
  cursor: pointer;
}
.reupload-overlay-btn {
  position: absolute; top: 8px; right: 8px;
  width: 28px; height: 28px;
  background: rgba(255,255,255,0.9);
  border: 1px solid #e2e8f0;
  border-radius: 6px;
  cursor: pointer;
  display: flex; align-items: center; justify-content: center;
  color: #64748b;
  box-shadow: 0 1px 3px rgba(0,0,0,0.1);
}
.reupload-overlay-btn:hover { background: #fff; color: #667eea; border-color: #667eea; }
.reupload-overlay-btn.amber:hover { color: #f59e0b; border-color: #f59e0b; }

.file-info-bar {
  display: flex; align-items: center; gap: 8px;
  font-size: 0.75rem; color: #94a3b8;
  max-width: 280px; width: 100%;
}
.file-info-name {
  flex: 1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
  color: #64748b; font-weight: 500;
}
.file-info-size { flex-shrink: 0; color: #94a3b8; }

/* ========== 发票文件缩略图（保留供其他用途） ========== */
.invoice-file-thumb-wrap {
  position: relative; flex-shrink: 0;
  width: 80px; height: 80px;
  border-radius: 8px; overflow: hidden;
  border: 1px solid #e2e8f0;
  background: #f8fafc;
}
.invoice-file-thumb {
  width: 100%; height: 100%;
  object-fit: cover;
}
.file-doc-info {
  display: flex; flex-direction: column; gap: 2px;
  flex: 1; min-width: 0;
}

/* ========== 图片缩放遮罩层 ========== */
.image-zoom-overlay {
  position: fixed; inset: 0;
  z-index: 2000;
  background: rgba(0, 0, 0, 0.92);
  display: flex; align-items: center; justify-content: center;
  overflow: hidden;
}
.zoom-close-btn {
  position: fixed; top: 20px; right: 20px;
  background: rgba(255,255,255,0.15);
  color: white; border: none;
  font-size: 1.8rem; cursor: pointer;
  width: 44px; height: 44px;
  border-radius: 50%;
  display: flex; align-items: center; justify-content: center;
  z-index: 2010;
  line-height: 1;
}
.zoom-close-btn:hover { background: rgba(255,255,255,0.3); }
.zoom-controls {
  position: fixed; bottom: 24px; left: 50%; transform: translateX(-50%);
  display: flex; align-items: center; gap: 4px;
  background: rgba(0,0,0,0.7);
  border-radius: 10px; padding: 6px 10px;
  z-index: 2010;
}
.zoom-controls button {
  background: rgba(255,255,255,0.15); color: white;
  border: none; border-radius: 6px;
  width: 36px; height: 32px;
  cursor: pointer; font-size: 1rem; font-weight: 600;
  display: flex; align-items: center; justify-content: center;
}
.zoom-controls button:hover { background: rgba(255,255,255,0.3); }
.zoom-controls span {
  color: rgba(255,255,255,0.8);
  font-size: 0.78rem; font-weight: 500;
  min-width: 44px; text-align: center;
}
.zoomed-image {
  max-width: 90vw; max-height: 85vh;
  object-fit: contain;
  user-select: none;
  -webkit-user-drag: none;
  will-change: transform;
}

/* ========== 表单操作按钮 ========== */
.form-actions {
  display: flex; justify-content: flex-end; gap: 0.75rem;
  padding-top: 1rem; border-top: 1px solid #f1f5f9;
}
.cancel-btn {
  padding: 0.65rem 1.25rem;
  background: #f1f5f9; color: #475569;
  border: 1px solid #e2e8f0; border-radius: 10px;
  cursor: pointer; font-size: 0.88rem; font-weight: 500;
}
.cancel-btn:hover { background: #e2e8f0; }
.submit-btn {
  display: inline-flex; align-items: center; gap: 6px;
  padding: 0.65rem 1.5rem;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white; border: none; border-radius: 10px;
  cursor: pointer; font-size: 0.88rem; font-weight: 600;
  box-shadow: 0 2px 8px rgba(102,126,234,0.25);
}
.submit-btn:disabled { opacity: 0.55; cursor: not-allowed; box-shadow: none; }

/* ========== TOAST 通知 ========== */
.toast-notification {
  position: fixed; top: 24px; right: 24px; z-index: 3000;
  display: flex; align-items: center; gap: 10px;
  padding: 12px 20px; border-radius: 12px;
  font-size: 0.85rem; font-weight: 500;
  box-shadow: 0 8px 24px rgba(0,0,0,0.12);
  max-width: 380px;
}
.toast-notification.success { background: #ecfdf5; color: #065f46; border: 1px solid #a7f3d0; }
.toast-notification.error { background: #fef2f2; color: #991b1b; border: 1px solid #fecaca; }
.toast-notification.info { background: #eff6ff; color: #1e40af; border: 1px solid #bfdbfe; }
.toast-icon { font-size: 1rem; flex-shrink: 0; }
.toast-text { line-height: 1.4; }

/* ========== 详情弹窗 ========== */
.detail-modal .modal-body { padding: 0; }
.detail-section {
  padding: 1.25rem 1.5rem;
  border-bottom: 1px solid #f1f5f9;
}
.detail-section:last-child { border-bottom: none; }
.detail-section-label {
  display: flex; align-items: center; gap: 8px;
  font-size: 0.85rem; font-weight: 700; color: #1e293b;
  margin-bottom: 1rem;
  letter-spacing: 0.02em;
}
.detail-section-label svg { color: #f59e0b; }
.detail-section-label.amber svg { color: #f59e0b; }

.detail-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 0.75rem;
}
.detail-item {
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding: 0.75rem 1rem;
  background: #f8fafc;
  border-radius: 10px;
  border: 1px solid #f1f5f9;
}
.detail-item.full-width { grid-column: span 2; }
.detail-item.accent {
  background: linear-gradient(135deg, #fffbeb, #fef3c7);
  border-color: #fde68a;
}
.detail-label {
  font-size: 0.72rem; color: #94a3b8; font-weight: 600;
  text-transform: uppercase; letter-spacing: 0.05em;
}
.detail-value { font-size: 0.9rem; color: #1e293b; font-weight: 600; }
.detail-value.amount { font-size: 1.1rem; color: #dc2626; font-weight: 800; font-variant-numeric: tabular-nums; }
.detail-value.mono { font-family: 'SF Mono', 'Cascadia Code', 'Consolas', monospace; letter-spacing: 0.03em; }

/* ========== 详情图片预览 ========== */
.detail-images {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 1rem;
}
.detail-image-card {
  border-radius: 12px;
  overflow: hidden;
  border: 1px solid #e5e7eb;
  background: #fff;
}
.detail-image-header {
  padding: 8px 14px;
  font-size: 0.78rem; font-weight: 700; color: #475569;
  background: #f8fafc;
  border-bottom: 1px solid #e5e7eb;
}
.detail-image-header.amber {
  background: linear-gradient(135deg, #fefce8, #fef9c3);
  border-bottom-color: #fde68a;
  color: #92400e;
}
.detail-image-body {
  position: relative;
  display: flex; align-items: center; justify-content: center;
  min-height: 200px; max-height: 360px;
  padding: 12px;
  cursor: pointer;
  transition: background 0.15s ease;
  overflow: hidden;
}
.detail-image-body:hover { background: #fefce8; }
.detail-preview-img {
  max-width: 100%; max-height: 340px;
  object-fit: contain;
  border-radius: 6px;
  transition: transform 0.2s ease;
}
.detail-image-body:hover .detail-preview-img { transform: scale(1.02); }
.detail-image-hint {
  position: absolute; bottom: 8px; left: 50%; transform: translateX(-50%);
  padding: 3px 10px;
  background: rgba(0,0,0,0.5); color: #fff;
  font-size: 0.7rem; border-radius: 10px;
  opacity: 0; transition: opacity 0.15s ease;
  pointer-events: none;
}
.detail-image-body:hover .detail-image-hint { opacity: 1; }
.detail-image-empty {
  display: flex; flex-direction: column; align-items: center; gap: 8px;
  padding: 2rem; color: #9ca3af; font-size: 0.8rem;
}

/* ============ 多文件上传网格 ============ */
.multi-file-area { align-items: stretch; justify-content: flex-start; padding: .75rem; min-height: 130px; }
.file-grid { display: flex; flex-wrap: wrap; gap: .6rem; width: 100%; align-content: flex-start; }
.file-grid-item { position: relative; width: 96px; display: flex; flex-direction: column; gap: 4px; }
.file-grid-thumb {
  width: 96px; height: 96px; object-fit: cover;
  border-radius: 10px; border: 1px solid #e2e8f0; background: #f8fafc; cursor: pointer;
}
.file-grid-doc {
  display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 4px;
  color: #b45309; background: #fffbeb; border: 1px dashed #fcd34d; font-size: 11px; font-weight: 600;
}
.file-grid-name { font-size: 11px; color: #64748b; text-align: center; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.file-grid-remove {
  position: absolute; top: -6px; right: -6px; width: 18px; height: 18px; border-radius: 50%;
  background: #ef4444; color: #fff; border: none; display: flex; align-items: center; justify-content: center;
  cursor: pointer; box-shadow: 0 1px 4px rgba(0,0,0,.25); padding: 0;
}
.file-grid-add {
  width: 96px; height: 96px; border-radius: 10px; border: 1.5px dashed #cbd5e1; color: #94a3b8;
  display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 4px;
  font-size: 11px; cursor: pointer; transition: all .15s ease; background: #fff;
}
.file-grid-add:hover { border-color: #10b981; color: #10b981; background: #f0fdf4; }
.file-count-badge { padding: 2px 8px; border-radius: 10px; font-size: 11px; font-weight: 600; color: #047857; background: #d1fae5; }
.file-count-badge.amber { color: #92400e; background: #fef3c7; }
.invoice-upload-tip { margin: 8px 0 0; font-size: 11px; color: #94a3b8; line-height: 1.5; }

/* 磁贴上的逐张解析状态 */
.file-grid-status {
  position: absolute; left: 4px; top: 4px; z-index: 2;
  padding: 1px 6px; border-radius: 8px;
  font-size: 10px; font-weight: 600; line-height: 1.5;
  color: #fff; background: rgba(100, 116, 139, .92);
  pointer-events: none; white-space: nowrap;
}
.file-grid-status.is-parsed { background: rgba(16, 185, 129, .95); }
.file-grid-status.is-failed { background: rgba(239, 68, 68, .95); }
.file-grid-status.is-parsing { background: rgba(245, 158, 11, .95); }
.file-grid-status.is-pending { background: rgba(148, 163, 184, .95); }

.removed-invoices { display: flex; gap: 10px; align-items: center; margin-top: 12px; color: #475569; font-size: 13px; }
.removed-invoices button { color: #4338ca; background: white; border: 1px solid #c7d2fe; border-radius: 7px; padding: 7px 10px; cursor: pointer; }
.file-grid-item.selected { outline: 2px solid #d97706; outline-offset: 2px; }
.file-grid-status.is-manual { background: #4f46e5; }

/* ============ 「无法开票」单选框 ============ */
.invoice-status-checkbox { display: inline-flex; align-items: center; gap: 6px; cursor: pointer; margin-left: auto; user-select: none; }
.invoice-status-checkbox input[type="checkbox"] { display: none; }
.invoice-status-checkbox .status-box {
  width: 16px; height: 16px; border-radius: 4px; border: 1.5px solid #d1d5db; background: #fff;
  display: inline-flex; align-items: center; justify-content: center; color: #fff; transition: all .15s ease;
}
.invoice-status-checkbox.is-checked .status-box { background: #ef4444; border-color: #ef4444; }
.invoice-status-checkbox .status-text { font-size: 12px; font-weight: 600; color: #64748b; }
.invoice-status-checkbox.is-checked .status-text { color: #b91c1c; }

/* ============ 详情附件网格 ============ */
.detail-file-group { display: flex; flex-direction: column; gap: 8px; }
.detail-file-group-title { display: flex; align-items: center; gap: 8px; font-size: .82rem; font-weight: 700; color: #475569; }
.detail-file-group-title.amber { color: #92400e; }
.detail-file-count { padding: 1px 7px; border-radius: 8px; background: #f1f5f9; font-size: 11px; }
.detail-file-grid { display: flex; flex-wrap: wrap; gap: 10px; }
.detail-file-tile { position: relative; width: 108px; display: flex; flex-direction: column; gap: 4px; cursor: pointer; }
.detail-file-meta { font-size: 10px; color: #b45309; text-align: center; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.detail-invoice-total { font-size: 11px; font-weight: 700; color: #b45309; background: #fef3c7; padding: 1px 7px; border-radius: 8px; }
.detail-file-tile .detail-preview-img { width: 108px; height: 108px; object-fit: cover; border-radius: 8px; border: 1px solid #e5e7eb; }
.detail-file-pdf {
  width: 108px; height: 108px; border-radius: 8px; display: flex; flex-direction: column; align-items: center;
  justify-content: center; gap: 4px; background: #f1f5f9; color: #64748b; font-size: 11px; font-weight: 600;
}
.detail-file-pdf.amber { background: #fffbeb; color: #b45309; border: 1px dashed #fcd34d; }
.detail-file-name { font-size: 11px; color: #64748b; text-align: center; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }

@media (max-width: 768px) {
  .form-row, .detail-grid, .detail-images { grid-template-columns: 1fr; }
  .page-header { flex-direction: column; align-items: flex-start; }
  .toggle-group { flex-direction: column; gap: 8px; align-items: flex-start; }
  .amount-total { font-size: 10px; padding: 1px 5px; }
  .action-buttons { flex-wrap: wrap; }
  .modal-content { width: 96%; max-height: 88vh; border-radius: 14px; }
  .modal-overlay { padding: 12px; }
  .modal-header { padding: 1rem 1.25rem; }
  .modal-body { padding: 1rem 1.25rem; }
  .form-actions { flex-direction: column; }
  .cancel-btn, .submit-btn { width: 100%; min-height: 44px; justify-content: center; }
  .transfer-controls { flex-direction: column; }
  .transfer-btn { width: 100%; min-height: 44px; justify-content: center; }
  .zoom-close-btn { top: 10px; right: 10px; }
  .toast-notification { left: 16px; right: 16px; max-width: none; top: 16px; }
  /* 固定尺寸元素在窄屏收缩，避免溢出弹窗/容器 */
  .image-loading, .image-error { min-width: 0; width: 100%; }
  .fixed-preview-box { width: min(280px, 100%); height: auto; aspect-ratio: 280 / 200; }
  .detail-file-name { white-space: normal; overflow-wrap: anywhere; text-overflow: clip; }
}

@media (max-width: 480px) {
  .page-title { font-size: 1.5rem; }
  .filter-grid { gap: 0.5rem; }
  .filter-group input, .filter-group select { min-height: 44px; font-size: 16px; }
  .filter-actions .apply-btn, .filter-actions .reset-btn { min-height: 44px; flex: 1; }
  .action-buttons { gap: 0.4rem; }
  .action-buttons .action-btn { min-height: 40px; font-size: 12px; flex: 1; min-width: calc(50% - 0.4rem); }
  .detail-item.full-width { grid-column: span 1; }
  .modal-body { padding: 0.85rem 1rem; }
  .modal-header { padding: 0.85rem 1rem; }
  .modal-subtitle { display: none; }
  .detail-section { padding: 1rem; }
  .detail-images { grid-template-columns: 1fr; }
  .image-thumb { width: 70px; height: 70px; }
  .zoomed-image { max-width: 98vw; max-height: 90vh; }
  .section-header-row { flex-wrap: wrap; }
  .upload-area { min-height: 100px; padding: 1rem; }
  .upload-icon-circle { width: 44px; height: 44px; }
  .upload-icon-circle svg { width: 22px; height: 22px; }
  .invoice-thumbnail { max-width: 100%; max-height: 150px; }
  .fixed-preview-box { width: 100%; max-width: 280px; height: 180px; }
  .zoom-controls { bottom: 12px; }
  .zoom-controls button { width: 40px; height: 36px; }
  .ai-error-banner { font-size: 0.8rem; padding: 10px 12px; }
  .form-section { padding: 1rem; }
  .input-shell input, .input-shell select, .input-shell textarea { font-size: 16px; min-height: 44px; }
  .records-toolbar { padding: 0.6rem 0.75rem; }
  .sort-control { width: 100%; }
  .sort-select { min-height: 44px; flex: 1; }
  .sort-order-btn { min-height: 44px; }
  .record-count { font-size: 12px; }
  .toolbar-center { max-width: none; width: 100%; order: 1; }
  .toolbar-right { width: 100%; justify-content: space-between; }
  .personal-toggle { font-size: 12px; }
  .search-input { min-height: 44px; }
  .btn-view-sm, .btn-edit-sm, .btn-reimburse-sm, .btn-delete-sm { min-width: 44px; min-height: 44px; font-size: 13px; }
  .header-actions { flex-wrap: wrap; gap: 0.4rem; }
  .header-actions .action-button { min-height: 44px; font-size: 13px; flex: 1; min-width: calc(50% - 0.4rem); }
  .not-member-notice { font-size: .78rem; padding: .6rem .8rem; }
  .uploader-dropdown { max-height: 160px; }
  .uploader-dropdown-item { padding: .7rem; }
  .uploader-name { font-size: .82rem; }
}
</style>
