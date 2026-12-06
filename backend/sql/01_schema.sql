-- ================================================================
-- RetailMind AI 数据库建表脚本（由 SQLAlchemy 模型自动导出，请勿手改）
-- 重新生成：python scripts/export_sql.py
-- 数据库：retailmind_ai    共 20 张表
-- ================================================================
SET NAMES utf8mb4;
SET FOREIGN_KEY_CHECKS = 0;

-- ---------- 清理旧表 ----------
DROP TABLE IF EXISTS `users`;
DROP TABLE IF EXISTS `knowledge_docs`;
DROP TABLE IF EXISTS `knowledge_chunks`;
DROP TABLE IF EXISTS `work_orders`;
DROP TABLE IF EXISTS `work_order_flow`;
DROP TABLE IF EXISTS `work_order_comment`;
DROP TABLE IF EXISTS `knowledge_chunk`;
DROP TABLE IF EXISTS `work_order`;
DROP TABLE IF EXISTS `order_item`;
DROP TABLE IF EXISTS `knowledge_document`;
DROP TABLE IF EXISTS `chat_history`;
DROP TABLE IF EXISTS `user_role`;
DROP TABLE IF EXISTS `orders`;
DROP TABLE IF EXISTS `knowledge_base`;
DROP TABLE IF EXISTS `inventory_flow`;
DROP TABLE IF EXISTS `ai_call_log`;
DROP TABLE IF EXISTS `sys_user`;
DROP TABLE IF EXISTS `role_permission`;
DROP TABLE IF EXISTS `inventory`;
DROP TABLE IF EXISTS `customer`;
DROP TABLE IF EXISTS `sys_role`;
DROP TABLE IF EXISTS `sys_permission`;
DROP TABLE IF EXISTS `store`;
DROP TABLE IF EXISTS `goods`;

SET FOREIGN_KEY_CHECKS = 1;

-- ---------- 建表 ----------

-- goods：商品表
CREATE TABLE goods (
	id BIGINT NOT NULL COMMENT '主键' AUTO_INCREMENT, 
	goods_code VARCHAR(64) NOT NULL COMMENT '商品编码（SKU）', 
	name VARCHAR(200) NOT NULL COMMENT '商品名称', 
	category VARCHAR(64) COMMENT '商品分类', 
	brand VARCHAR(64) COMMENT '品牌', 
	spec VARCHAR(64) COMMENT '规格，如 250ml*12', 
	unit VARCHAR(16) NOT NULL COMMENT '单位' DEFAULT '件', 
	purchase_price NUMERIC(12, 2) NOT NULL COMMENT '进货价' DEFAULT 0.00, 
	sale_price NUMERIC(12, 2) NOT NULL COMMENT '销售价' DEFAULT 0.00, 
	status SMALLINT NOT NULL COMMENT '1 在售 / 0 下架' DEFAULT 1, 
	image_url VARCHAR(500) COMMENT '商品预览图地址', 
	remark VARCHAR(255) COMMENT '备注', 
	created_at DATETIME NOT NULL DEFAULT now(), 
	updated_at DATETIME NOT NULL DEFAULT now(), 
	deleted SMALLINT NOT NULL COMMENT '软删除标记' DEFAULT 0, 
	CONSTRAINT pk_goods PRIMARY KEY (id), 
	CONSTRAINT uk_goods_goods_code UNIQUE (goods_code)
)COMMENT='商品表';
CREATE INDEX idx_goods_category ON goods (category);
CREATE INDEX idx_goods_status ON goods (status);

-- store：门店表
CREATE TABLE store (
	id BIGINT NOT NULL COMMENT '主键' AUTO_INCREMENT, 
	store_code VARCHAR(32) NOT NULL COMMENT '门店编码', 
	store_name VARCHAR(100) NOT NULL COMMENT '门店名称', 
	province VARCHAR(32) COMMENT '省', 
	city VARCHAR(32) COMMENT '市', 
	address VARCHAR(255) COMMENT '详细地址', 
	manager_id BIGINT COMMENT '店长用户ID（逻辑关联 sys_user.id）', 
	manager_name VARCHAR(64) COMMENT '店长姓名', 
	phone VARCHAR(20) COMMENT '门店电话', 
	status SMALLINT NOT NULL COMMENT '1 营业 / 0 停业' DEFAULT 1, 
	opened_at DATE COMMENT '开业日期', 
	created_at DATETIME NOT NULL DEFAULT now(), 
	updated_at DATETIME NOT NULL DEFAULT now(), 
	deleted SMALLINT NOT NULL COMMENT '软删除标记' DEFAULT 0, 
	CONSTRAINT pk_store PRIMARY KEY (id), 
	CONSTRAINT uk_store_store_code UNIQUE (store_code)
)COMMENT='门店表';
CREATE INDEX idx_store_city ON store (city);

-- sys_permission：权限表（菜单/按钮/接口）
CREATE TABLE sys_permission (
	id BIGINT NOT NULL COMMENT '主键' AUTO_INCREMENT, 
	parent_id BIGINT COMMENT '上级权限，顶级为 NULL', 
	perm_code VARCHAR(100) NOT NULL COMMENT '权限编码，如 knowledge:create', 
	perm_name VARCHAR(64) NOT NULL COMMENT '权限名称', 
	perm_type VARCHAR(16) NOT NULL COMMENT 'menu 菜单 / button 按钮 / api 接口' DEFAULT 'menu', 
	path VARCHAR(200) COMMENT '前端路由或接口路径', 
	http_method VARCHAR(10) COMMENT '接口方法 GET/POST…', 
	icon VARCHAR(64) COMMENT '菜单图标', 
	sort SMALLINT NOT NULL COMMENT '排序' DEFAULT 0, 
	status SMALLINT NOT NULL COMMENT '1 启用 / 0 禁用' DEFAULT 1, 
	created_at DATETIME NOT NULL DEFAULT now(), 
	updated_at DATETIME NOT NULL DEFAULT now(), 
	deleted SMALLINT NOT NULL COMMENT '软删除标记' DEFAULT 0, 
	CONSTRAINT pk_sys_permission PRIMARY KEY (id), 
	CONSTRAINT uk_sys_permission_perm_code UNIQUE (perm_code), 
	CONSTRAINT fk_sys_permission_parent_id FOREIGN KEY(parent_id) REFERENCES sys_permission (id)
)COMMENT='权限表（菜单/按钮/接口）';
CREATE INDEX idx_sys_permission_parent_id ON sys_permission (parent_id);

-- sys_role：角色表
CREATE TABLE sys_role (
	id BIGINT NOT NULL COMMENT '主键' AUTO_INCREMENT, 
	role_code VARCHAR(64) NOT NULL COMMENT '角色编码，如 admin', 
	role_name VARCHAR(64) NOT NULL COMMENT '角色名称', 
	description VARCHAR(255) COMMENT '角色说明', 
	sort SMALLINT NOT NULL COMMENT '排序' DEFAULT 0, 
	status SMALLINT NOT NULL COMMENT '1 启用 / 0 禁用' DEFAULT 1, 
	created_at DATETIME NOT NULL DEFAULT now(), 
	updated_at DATETIME NOT NULL DEFAULT now(), 
	deleted SMALLINT NOT NULL COMMENT '软删除标记' DEFAULT 0, 
	CONSTRAINT pk_sys_role PRIMARY KEY (id), 
	CONSTRAINT uk_sys_role_role_code UNIQUE (role_code)
)COMMENT='角色表';

-- customer：客户表
CREATE TABLE customer (
	id BIGINT NOT NULL COMMENT '主键' AUTO_INCREMENT, 
	customer_no VARCHAR(32) NOT NULL COMMENT '客户编号', 
	name VARCHAR(64) NOT NULL COMMENT '客户姓名', 
	gender VARCHAR(8) COMMENT 'male / female / unknown', 
	phone VARCHAR(20) COMMENT '手机号', 
	email VARCHAR(128) COMMENT '邮箱', 
	member_level VARCHAR(16) NOT NULL COMMENT '会员等级 normal/silver/gold/platinum' DEFAULT 'normal', 
	points INTEGER NOT NULL COMMENT '积分' DEFAULT 0, 
	store_id BIGINT COMMENT '归属门店', 
	register_at DATETIME COMMENT '注册时间', 
	status SMALLINT NOT NULL COMMENT '1 正常 / 0 停用' DEFAULT 1, 
	remark VARCHAR(255) COMMENT '备注', 
	created_at DATETIME NOT NULL DEFAULT now(), 
	updated_at DATETIME NOT NULL DEFAULT now(), 
	deleted SMALLINT NOT NULL COMMENT '软删除标记' DEFAULT 0, 
	CONSTRAINT pk_customer PRIMARY KEY (id), 
	CONSTRAINT uk_customer_customer_no UNIQUE (customer_no), 
	CONSTRAINT fk_customer_store_id FOREIGN KEY(store_id) REFERENCES store (id)
)COMMENT='客户表';
CREATE INDEX idx_customer_phone ON customer (phone);
CREATE INDEX idx_customer_store_id ON customer (store_id);

-- inventory：门店库存表
CREATE TABLE inventory (
	id BIGINT NOT NULL COMMENT '主键' AUTO_INCREMENT, 
	goods_id BIGINT NOT NULL COMMENT '商品', 
	store_id BIGINT NOT NULL COMMENT '门店', 
	quantity INTEGER NOT NULL COMMENT '当前库存' DEFAULT 0, 
	safety_stock INTEGER NOT NULL COMMENT '安全库存' DEFAULT 0, 
	created_at DATETIME NOT NULL DEFAULT now(), 
	updated_at DATETIME NOT NULL DEFAULT now(), 
	deleted SMALLINT NOT NULL COMMENT '软删除标记' DEFAULT 0, 
	CONSTRAINT pk_inventory PRIMARY KEY (id), 
	CONSTRAINT uk_inventory_goods_store UNIQUE (goods_id, store_id), 
	CONSTRAINT fk_inventory_goods_id FOREIGN KEY(goods_id) REFERENCES goods (id), 
	CONSTRAINT fk_inventory_store_id FOREIGN KEY(store_id) REFERENCES store (id)
)COMMENT='门店库存表';
CREATE INDEX idx_inventory_store_id ON inventory (store_id);

-- role_permission：角色权限关联表
CREATE TABLE role_permission (
	id BIGINT NOT NULL COMMENT '主键' AUTO_INCREMENT, 
	role_id BIGINT NOT NULL, 
	permission_id BIGINT NOT NULL, 
	created_at DATETIME NOT NULL DEFAULT now(), 
	CONSTRAINT pk_role_permission PRIMARY KEY (id), 
	CONSTRAINT uk_role_permission_role_perm UNIQUE (role_id, permission_id), 
	CONSTRAINT fk_role_permission_role_id FOREIGN KEY(role_id) REFERENCES sys_role (id) ON DELETE CASCADE, 
	CONSTRAINT fk_role_permission_permission_id FOREIGN KEY(permission_id) REFERENCES sys_permission (id) ON DELETE CASCADE
)COMMENT='角色权限关联表';
CREATE INDEX idx_role_permission_permission_id ON role_permission (permission_id);

-- sys_user：员工账号表
CREATE TABLE sys_user (
	id BIGINT NOT NULL COMMENT '主键' AUTO_INCREMENT, 
	username VARCHAR(64) NOT NULL COMMENT '登录账号', 
	password_hash VARCHAR(255) NOT NULL COMMENT 'bcrypt 加密后的密码', 
	real_name VARCHAR(64) NOT NULL COMMENT '员工姓名' DEFAULT '', 
	employee_no VARCHAR(32) COMMENT '工号', 
	phone VARCHAR(20) COMMENT '手机号', 
	email VARCHAR(128) COMMENT '邮箱', 
	department VARCHAR(64) COMMENT '所属部门', 
	store_id BIGINT COMMENT '所属门店', 
	status SMALLINT NOT NULL COMMENT '1 启用 / 0 禁用' DEFAULT 1, 
	last_login_at DATETIME COMMENT '最后登录时间', 
	remark VARCHAR(255) COMMENT '备注', 
	created_at DATETIME NOT NULL DEFAULT now(), 
	updated_at DATETIME NOT NULL DEFAULT now(), 
	deleted SMALLINT NOT NULL COMMENT '软删除：0 正常 / 1 已删除' DEFAULT 0, 
	CONSTRAINT pk_sys_user PRIMARY KEY (id), 
	CONSTRAINT uk_sys_user_username UNIQUE (username), 
	CONSTRAINT uk_sys_user_employee_no UNIQUE (employee_no), 
	CONSTRAINT fk_sys_user_store_id FOREIGN KEY(store_id) REFERENCES store (id)
)COMMENT='员工账号表';
CREATE INDEX idx_sys_user_status ON sys_user (status);
CREATE INDEX idx_sys_user_store_id ON sys_user (store_id);

-- ai_call_log：AI 调用日志表
CREATE TABLE ai_call_log (
	id BIGINT NOT NULL COMMENT '主键' AUTO_INCREMENT, 
	request_id VARCHAR(64) COMMENT '请求追踪ID', 
	user_id BIGINT COMMENT '调用人', 
	scene VARCHAR(32) NOT NULL COMMENT 'chat / rag / nl2sql / agent' DEFAULT 'chat', 
	provider VARCHAR(32) NOT NULL COMMENT '模型提供方' DEFAULT 'deepseek', 
	model_name VARCHAR(64) NOT NULL COMMENT '模型名称' DEFAULT '', 
	prompt_tokens INTEGER NOT NULL COMMENT '输入 token' DEFAULT 0, 
	completion_tokens INTEGER NOT NULL COMMENT '输出 token' DEFAULT 0, 
	total_tokens INTEGER NOT NULL COMMENT '总 token' DEFAULT 0, 
	cost_amount NUMERIC(12, 6) NOT NULL COMMENT '预估费用（元）' DEFAULT 0.000000, 
	latency_ms INTEGER NOT NULL COMMENT '耗时（毫秒）' DEFAULT 0, 
	success SMALLINT NOT NULL COMMENT '1 成功 / 0 失败' DEFAULT 1, 
	error_msg VARCHAR(500) COMMENT '失败原因', 
	created_at DATETIME NOT NULL DEFAULT now(), 
	deleted SMALLINT NOT NULL COMMENT '软删除标记' DEFAULT 0, 
	CONSTRAINT pk_ai_call_log PRIMARY KEY (id), 
	CONSTRAINT fk_ai_call_log_user_id FOREIGN KEY(user_id) REFERENCES sys_user (id)
)COMMENT='AI 调用日志表';
CREATE INDEX idx_ai_call_log_created_at ON ai_call_log (created_at);
CREATE INDEX idx_ai_call_log_model_name ON ai_call_log (model_name);
CREATE INDEX idx_ai_call_log_scene ON ai_call_log (scene);
CREATE INDEX idx_ai_call_log_user_id ON ai_call_log (user_id);

-- inventory_flow：库存变动流水表
CREATE TABLE inventory_flow (
	id BIGINT NOT NULL COMMENT '主键' AUTO_INCREMENT, 
	goods_id BIGINT NOT NULL COMMENT '商品', 
	store_id BIGINT NOT NULL COMMENT '门店', 
	`change` INTEGER NOT NULL COMMENT '变动数量：正数入库，负数出库', 
	before_quantity INTEGER NOT NULL COMMENT '变动前库存' DEFAULT 0, 
	after_quantity INTEGER NOT NULL COMMENT '变动后库存' DEFAULT 0, 
	reason VARCHAR(255) COMMENT '变动原因', 
	operator_id BIGINT COMMENT '操作人', 
	created_at DATETIME NOT NULL DEFAULT now(), 
	CONSTRAINT pk_inventory_flow PRIMARY KEY (id), 
	CONSTRAINT fk_inventory_flow_goods_id FOREIGN KEY(goods_id) REFERENCES goods (id), 
	CONSTRAINT fk_inventory_flow_store_id FOREIGN KEY(store_id) REFERENCES store (id), 
	CONSTRAINT fk_inventory_flow_operator_id FOREIGN KEY(operator_id) REFERENCES sys_user (id)
)COMMENT='库存变动流水表';
CREATE INDEX idx_inventory_flow_created_at ON inventory_flow (created_at);
CREATE INDEX idx_inventory_flow_goods_id ON inventory_flow (goods_id);
CREATE INDEX idx_inventory_flow_operator_id ON inventory_flow (operator_id);
CREATE INDEX idx_inventory_flow_store_id ON inventory_flow (store_id);

-- knowledge_base：知识库表
CREATE TABLE knowledge_base (
	id BIGINT NOT NULL COMMENT '主键' AUTO_INCREMENT, 
	kb_code VARCHAR(64) NOT NULL COMMENT '知识库编码', 
	name VARCHAR(100) NOT NULL COMMENT '知识库名称', 
	kb_type VARCHAR(32) NOT NULL COMMENT 'after_sale 售后 / store_sop 门店SOP / goods 商品 / general' DEFAULT 'general', 
	description TEXT COMMENT '知识库说明', 
	owner_id BIGINT COMMENT '负责人', 
	status SMALLINT NOT NULL COMMENT '1 启用 / 0 停用' DEFAULT 1, 
	created_at DATETIME NOT NULL DEFAULT now(), 
	updated_at DATETIME NOT NULL DEFAULT now(), 
	deleted SMALLINT NOT NULL COMMENT '软删除标记' DEFAULT 0, 
	CONSTRAINT pk_knowledge_base PRIMARY KEY (id), 
	CONSTRAINT uk_knowledge_base_kb_code UNIQUE (kb_code), 
	CONSTRAINT fk_knowledge_base_owner_id FOREIGN KEY(owner_id) REFERENCES sys_user (id)
)COMMENT='知识库表';
CREATE INDEX idx_knowledge_base_kb_type ON knowledge_base (kb_type);
CREATE INDEX idx_knowledge_base_owner_id ON knowledge_base (owner_id);

-- orders：订单表
CREATE TABLE orders (
	id BIGINT NOT NULL COMMENT '主键' AUTO_INCREMENT, 
	order_no VARCHAR(32) NOT NULL COMMENT '订单号', 
	customer_id BIGINT COMMENT '客户', 
	store_id BIGINT COMMENT '下单门店', 
	total_amount NUMERIC(12, 2) NOT NULL COMMENT '商品总额' DEFAULT 0.00, 
	discount_amount NUMERIC(12, 2) NOT NULL COMMENT '优惠金额' DEFAULT 0.00, 
	pay_amount NUMERIC(12, 2) NOT NULL COMMENT '实付金额' DEFAULT 0.00, 
	pay_type VARCHAR(16) NOT NULL COMMENT 'wechat / alipay / cash / card' DEFAULT 'wechat', 
	status VARCHAR(16) NOT NULL COMMENT 'pending / paid / shipped / completed / refunded / cancelled' DEFAULT 'pending', 
	pay_at DATETIME COMMENT '支付时间', 
	remark VARCHAR(255) COMMENT '备注', 
	created_at DATETIME NOT NULL DEFAULT now(), 
	updated_at DATETIME NOT NULL DEFAULT now(), 
	deleted SMALLINT NOT NULL COMMENT '软删除标记' DEFAULT 0, 
	CONSTRAINT pk_orders PRIMARY KEY (id), 
	CONSTRAINT uk_orders_order_no UNIQUE (order_no), 
	CONSTRAINT fk_orders_customer_id FOREIGN KEY(customer_id) REFERENCES customer (id), 
	CONSTRAINT fk_orders_store_id FOREIGN KEY(store_id) REFERENCES store (id)
)COMMENT='订单表';
CREATE INDEX idx_orders_created_at ON orders (created_at);
CREATE INDEX idx_orders_customer_id ON orders (customer_id);
CREATE INDEX idx_orders_status ON orders (status);
CREATE INDEX idx_orders_store_id ON orders (store_id);

-- user_role：用户角色关联表
CREATE TABLE user_role (
	id BIGINT NOT NULL COMMENT '主键' AUTO_INCREMENT, 
	user_id BIGINT NOT NULL, 
	role_id BIGINT NOT NULL, 
	created_at DATETIME NOT NULL DEFAULT now(), 
	CONSTRAINT pk_user_role PRIMARY KEY (id), 
	CONSTRAINT uk_user_role_user_role UNIQUE (user_id, role_id), 
	CONSTRAINT fk_user_role_user_id FOREIGN KEY(user_id) REFERENCES sys_user (id) ON DELETE CASCADE, 
	CONSTRAINT fk_user_role_role_id FOREIGN KEY(role_id) REFERENCES sys_role (id) ON DELETE CASCADE
)COMMENT='用户角色关联表';
CREATE INDEX idx_user_role_role_id ON user_role (role_id);

-- chat_history：RAG 对话记录表
CREATE TABLE chat_history (
	id BIGINT NOT NULL COMMENT '主键' AUTO_INCREMENT, 
	session_id VARCHAR(64) NOT NULL COMMENT '会话ID，同一次对话相同', 
	session_title VARCHAR(200) COMMENT '会话标题，默认取首个问题', 
	user_id BIGINT COMMENT '提问用户', 
	kb_id BIGINT COMMENT '使用哪个知识库', 
	question TEXT NOT NULL COMMENT '用户问题', 
	answer TEXT COMMENT '模型回答', 
	reference_json JSON COMMENT '召回的知识片段（JSON）', 
	model_name VARCHAR(64) COMMENT '使用的模型', 
	prompt_tokens INTEGER NOT NULL DEFAULT 0, 
	completion_tokens INTEGER NOT NULL DEFAULT 0, 
	total_tokens INTEGER NOT NULL DEFAULT 0, 
	latency_ms INTEGER NOT NULL COMMENT '响应耗时（毫秒）' DEFAULT 0, 
	feedback SMALLINT NOT NULL COMMENT '用户反馈：0 未评价 / 1 有用 / -1 无用' DEFAULT 0, 
	created_at DATETIME NOT NULL DEFAULT now(), 
	deleted SMALLINT NOT NULL COMMENT '软删除标记' DEFAULT 0, 
	CONSTRAINT pk_chat_history PRIMARY KEY (id), 
	CONSTRAINT fk_chat_history_user_id FOREIGN KEY(user_id) REFERENCES sys_user (id), 
	CONSTRAINT fk_chat_history_kb_id FOREIGN KEY(kb_id) REFERENCES knowledge_base (id)
)COMMENT='RAG 对话记录表';
CREATE INDEX idx_chat_history_created_at ON chat_history (created_at);
CREATE INDEX idx_chat_history_kb_id ON chat_history (kb_id);
CREATE INDEX idx_chat_history_session_id ON chat_history (session_id);
CREATE INDEX idx_chat_history_user_id ON chat_history (user_id);

-- knowledge_document：知识库文档表
CREATE TABLE knowledge_document (
	id BIGINT NOT NULL COMMENT '主键' AUTO_INCREMENT, 
	kb_id BIGINT NOT NULL COMMENT '所属知识库', 
	doc_name VARCHAR(255) NOT NULL COMMENT '文档名称', 
	file_type VARCHAR(16) NOT NULL COMMENT 'pdf / docx / txt / md' DEFAULT 'txt', 
	file_path VARCHAR(500) COMMENT '文件存储路径', 
	file_size BIGINT NOT NULL COMMENT '文件大小（字节）' DEFAULT 0, 
	status VARCHAR(32) NOT NULL COMMENT 'pending / parsing / indexed / failed' DEFAULT 'pending', 
	chunk_count INTEGER NOT NULL COMMENT '分片数量' DEFAULT 0, 
	uploader_id BIGINT COMMENT '上传人', 
	error_msg VARCHAR(500) COMMENT '解析失败原因', 
	created_at DATETIME NOT NULL DEFAULT now(), 
	updated_at DATETIME NOT NULL DEFAULT now(), 
	deleted SMALLINT NOT NULL COMMENT '软删除标记' DEFAULT 0, 
	CONSTRAINT pk_knowledge_document PRIMARY KEY (id), 
	CONSTRAINT fk_knowledge_document_kb_id FOREIGN KEY(kb_id) REFERENCES knowledge_base (id) ON DELETE CASCADE, 
	CONSTRAINT fk_knowledge_document_uploader_id FOREIGN KEY(uploader_id) REFERENCES sys_user (id)
)COMMENT='知识库文档表';
CREATE INDEX idx_knowledge_document_kb_id ON knowledge_document (kb_id);
CREATE INDEX idx_knowledge_document_status ON knowledge_document (status);
CREATE INDEX idx_knowledge_document_uploader_id ON knowledge_document (uploader_id);

-- order_item：订单明细表
CREATE TABLE order_item (
	id BIGINT NOT NULL COMMENT '主键' AUTO_INCREMENT, 
	order_id BIGINT NOT NULL COMMENT '订单', 
	goods_id BIGINT COMMENT '商品', 
	goods_code VARCHAR(64) NOT NULL COMMENT '商品编码（快照）', 
	goods_name VARCHAR(200) NOT NULL COMMENT '商品名称（快照）', 
	quantity INTEGER NOT NULL COMMENT '数量' DEFAULT 1, 
	unit_price NUMERIC(12, 2) NOT NULL COMMENT '成交单价' DEFAULT 0.00, 
	amount NUMERIC(12, 2) NOT NULL COMMENT '小计金额' DEFAULT 0.00, 
	discount_amount NUMERIC(12, 2) NOT NULL COMMENT '分摊优惠' DEFAULT 0.00, 
	created_at DATETIME NOT NULL DEFAULT now(), 
	updated_at DATETIME NOT NULL DEFAULT now(), 
	deleted SMALLINT NOT NULL COMMENT '软删除标记' DEFAULT 0, 
	CONSTRAINT pk_order_item PRIMARY KEY (id), 
	CONSTRAINT fk_order_item_order_id FOREIGN KEY(order_id) REFERENCES orders (id) ON DELETE CASCADE, 
	CONSTRAINT fk_order_item_goods_id FOREIGN KEY(goods_id) REFERENCES goods (id)
)COMMENT='订单明细表';
CREATE INDEX idx_order_item_goods_id ON order_item (goods_id);
CREATE INDEX idx_order_item_order_id ON order_item (order_id);

-- work_order：售后工单表
CREATE TABLE work_order (
	id BIGINT NOT NULL COMMENT '主键' AUTO_INCREMENT, 
	work_no VARCHAR(32) NOT NULL COMMENT '工单编号', 
	order_id BIGINT COMMENT '关联订单', 
	store_id BIGINT COMMENT '门店', 
	customer_id BIGINT COMMENT '客户', 
	goods_id BIGINT COMMENT '关联商品', 
	work_type VARCHAR(32) NOT NULL COMMENT 'return 退货 / exchange 换货 / repair 维修 / complaint 投诉 / other' DEFAULT 'other', 
	title VARCHAR(200) NOT NULL COMMENT '工单标题', 
	content TEXT COMMENT '问题描述', 
	priority VARCHAR(16) NOT NULL COMMENT 'low / normal / high / urgent' DEFAULT 'normal', 
	status VARCHAR(32) NOT NULL COMMENT 'pending / processing / resolved / closed / cancelled' DEFAULT 'pending', 
	creator_id BIGINT COMMENT '创建人', 
	assignee_id BIGINT COMMENT '处理人', 
	expect_at DATETIME COMMENT '期望完成时间', 
	finished_at DATETIME COMMENT '实际完成时间', 
	created_at DATETIME NOT NULL DEFAULT now(), 
	updated_at DATETIME NOT NULL DEFAULT now(), 
	deleted SMALLINT NOT NULL COMMENT '软删除标记' DEFAULT 0, 
	CONSTRAINT pk_work_order PRIMARY KEY (id), 
	CONSTRAINT uk_work_order_work_no UNIQUE (work_no), 
	CONSTRAINT fk_work_order_order_id FOREIGN KEY(order_id) REFERENCES orders (id), 
	CONSTRAINT fk_work_order_store_id FOREIGN KEY(store_id) REFERENCES store (id), 
	CONSTRAINT fk_work_order_customer_id FOREIGN KEY(customer_id) REFERENCES customer (id), 
	CONSTRAINT fk_work_order_goods_id FOREIGN KEY(goods_id) REFERENCES goods (id), 
	CONSTRAINT fk_work_order_creator_id FOREIGN KEY(creator_id) REFERENCES sys_user (id), 
	CONSTRAINT fk_work_order_assignee_id FOREIGN KEY(assignee_id) REFERENCES sys_user (id)
)COMMENT='售后工单表';
CREATE INDEX idx_work_order_assignee_id ON work_order (assignee_id);
CREATE INDEX idx_work_order_customer_id ON work_order (customer_id);
CREATE INDEX idx_work_order_goods_id ON work_order (goods_id);
CREATE INDEX idx_work_order_order_id ON work_order (order_id);
CREATE INDEX idx_work_order_status ON work_order (status);
CREATE INDEX idx_work_order_store_id ON work_order (store_id);

-- knowledge_chunk：文档分片向量表
CREATE TABLE knowledge_chunk (
	id BIGINT NOT NULL COMMENT '主键' AUTO_INCREMENT, 
	doc_id BIGINT NOT NULL COMMENT '来源文档', 
	kb_id BIGINT NOT NULL COMMENT '所属知识库（冗余字段，方便按库过滤）', 
	chunk_index INTEGER NOT NULL COMMENT '分片序号' DEFAULT 0, 
	content TEXT NOT NULL COMMENT '分片文本内容', 
	vector_id BIGINT COMMENT 'FAISS 向量编号', 
	token_count INTEGER NOT NULL COMMENT '分片 token 数' DEFAULT 0, 
	created_at DATETIME NOT NULL DEFAULT now(), 
	updated_at DATETIME NOT NULL DEFAULT now(), 
	deleted SMALLINT NOT NULL COMMENT '软删除标记' DEFAULT 0, 
	CONSTRAINT pk_knowledge_chunk PRIMARY KEY (id), 
	CONSTRAINT uk_knowledge_chunk_doc_index UNIQUE (doc_id, chunk_index), 
	CONSTRAINT fk_knowledge_chunk_doc_id FOREIGN KEY(doc_id) REFERENCES knowledge_document (id) ON DELETE CASCADE, 
	CONSTRAINT fk_knowledge_chunk_kb_id FOREIGN KEY(kb_id) REFERENCES knowledge_base (id) ON DELETE CASCADE
)COMMENT='文档分片向量表';
CREATE INDEX idx_knowledge_chunk_doc_id ON knowledge_chunk (doc_id);
CREATE INDEX idx_knowledge_chunk_kb_id ON knowledge_chunk (kb_id);
CREATE INDEX idx_knowledge_chunk_vector_id ON knowledge_chunk (vector_id);

-- work_order_comment：工单内部留言表
CREATE TABLE work_order_comment (
	id BIGINT NOT NULL COMMENT '主键' AUTO_INCREMENT, 
	work_order_id BIGINT NOT NULL COMMENT '工单', 
	user_id BIGINT COMMENT '留言人', 
	content TEXT NOT NULL COMMENT '留言内容', 
	attachment_name VARCHAR(255) COMMENT '附件原始文件名', 
	attachment_path VARCHAR(500) COMMENT '附件存储路径', 
	created_at DATETIME NOT NULL DEFAULT now(), 
	deleted SMALLINT NOT NULL COMMENT '软删除标记' DEFAULT 0, 
	CONSTRAINT pk_work_order_comment PRIMARY KEY (id), 
	CONSTRAINT fk_work_order_comment_work_order_id FOREIGN KEY(work_order_id) REFERENCES work_order (id) ON DELETE CASCADE, 
	CONSTRAINT fk_work_order_comment_user_id FOREIGN KEY(user_id) REFERENCES sys_user (id)
)COMMENT='工单内部留言表';
CREATE INDEX idx_work_order_comment_user_id ON work_order_comment (user_id);
CREATE INDEX idx_work_order_comment_work_order_id ON work_order_comment (work_order_id);

-- work_order_flow：工单流转记录表
CREATE TABLE work_order_flow (
	id BIGINT NOT NULL COMMENT '主键' AUTO_INCREMENT, 
	work_order_id BIGINT NOT NULL COMMENT '工单', 
	action VARCHAR(32) NOT NULL COMMENT 'create 创建 / assign 派单 / process 处理 / resolve 解决 / close 关闭', 
	from_status VARCHAR(32) COMMENT '变更前状态', 
	to_status VARCHAR(32) COMMENT '变更后状态', 
	operator_id BIGINT COMMENT '操作人', 
	remark VARCHAR(500) COMMENT '处理说明', 
	created_at DATETIME NOT NULL DEFAULT now(), 
	CONSTRAINT pk_work_order_flow PRIMARY KEY (id), 
	CONSTRAINT fk_work_order_flow_work_order_id FOREIGN KEY(work_order_id) REFERENCES work_order (id) ON DELETE CASCADE, 
	CONSTRAINT fk_work_order_flow_operator_id FOREIGN KEY(operator_id) REFERENCES sys_user (id)
)COMMENT='工单流转记录表';
CREATE INDEX idx_work_order_flow_operator_id ON work_order_flow (operator_id);
CREATE INDEX idx_work_order_flow_work_order_id ON work_order_flow (work_order_id);

-- 共 20 张表：goods, store, sys_permission, sys_role, customer, inventory, role_permission, sys_user, ai_call_log, inventory_flow, knowledge_base, orders, user_role, chat_history, knowledge_document, order_item, work_order, knowledge_chunk, work_order_comment, work_order_flow