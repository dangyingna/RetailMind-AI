-- ================================================================
-- RetailMind AI 演示数据（模拟零售企业基础数据）
-- 账号密码：admin/admin123456、manager01/manager123、staff01/staff123、sale01/sale123
-- 执行顺序：先 01_schema.sql，再本文件
-- ================================================================
SET NAMES utf8mb4;

-- ---------- 1. 角色 ----------
INSERT INTO sys_role (id, role_code, role_name, description, sort) VALUES
(1, 'admin', '超级管理员', '拥有系统全部权限', 1),
(2, 'manager', '门店店长', '管理本门店的商品、库存、工单', 2),
(3, 'staff', '门店店员', '日常查询与提单', 3),
(4, 'aftersale', '售后专员', '处理退换货与投诉工单', 4);

-- ---------- 2. 权限（菜单 / 按钮两级） ----------
INSERT INTO sys_permission (id, parent_id, perm_code, perm_name, perm_type, path, sort) VALUES
(1,  NULL, 'dashboard:view',     '工作台',        'menu',   '/dashboard', 1),
(2,  NULL, 'knowledge:view',     '知识库',        'menu',   '/knowledge', 2),
(3,  2,    'knowledge:create',   '新增知识库/文档', 'button', NULL,        1),
(4,  2,    'knowledge:ingest',   '文档入库向量化',  'button', NULL,        2),
(5,  NULL, 'rag:view',           'AI 问答',       'menu',   '/rag',       3),
(6,  5,    'rag:chat',           '发起问答',      'button', NULL,         1),
(7,  NULL, 'workorder:view',     '售后工单',      'menu',   '/workorder', 4),
(8,  7,    'workorder:create',   '创建工单',      'button', NULL,         1),
(9,  7,    'workorder:assign',   '指派工单',      'button', NULL,         2),
(10, 7,    'workorder:close',    '关闭工单',      'button', NULL,         3),
(11, NULL, 'goods:view',         '商品管理',      'menu',   '/goods',     5),
(12, 11,   'goods:create',       '新增商品',      'button', NULL,         1),
(13, NULL, 'inventory:view',     '库存管理',      'menu',   '/inventory', 6),
(14, 13,   'inventory:adjust',   '库存调整',      'button', NULL,         1),
(15, NULL, 'analysis:view',      '经营分析',      'menu',   '/analysis',  7),
(16, 15,   'analysis:nl2sql',    '自然语言查数',   'button', NULL,         1),
(17, NULL, 'system:view',        '系统管理',      'menu',   '/system',    8),
(18, 17,   'system:user',        '用户管理',      'button', NULL,         1),
(19, 17,   'system:role',        '角色管理',      'button', NULL,         2),
(20, 17,   'system:permission',  '权限管理',      'button', NULL,         3),
(21, NULL, 'ailog:view',         'AI 调用日志',   'menu',   '/ailog',     9),
(22, 21,   'ailog:stats',        '用量统计',      'button', NULL,         1);

-- ---------- 3. 角色-权限 ----------
-- 超管：全部权限
INSERT INTO role_permission (role_id, permission_id)
SELECT 1, id FROM sys_permission;
-- 店长：除系统管理和AI日志外的全部
INSERT INTO role_permission (role_id, permission_id) VALUES
(2, 1), (2, 2), (2, 3), (2, 4), (2, 5), (2, 6), (2, 7), (2, 8),
(2, 9), (2, 10), (2, 11), (2, 12), (2, 13), (2, 14), (2, 15), (2, 16);
-- 店员：查询为主 + 提单
INSERT INTO role_permission (role_id, permission_id) VALUES
(3, 1), (3, 2), (3, 5), (3, 6), (3, 7), (3, 8), (3, 11), (3, 13), (3, 15);
-- 售后：工单全流程 + 问答
INSERT INTO role_permission (role_id, permission_id) VALUES
(4, 1), (4, 2), (4, 5), (4, 6), (4, 7), (4, 8), (4, 9), (4, 10), (4, 15);

-- ---------- 4. 门店 ----------
INSERT INTO store (id, store_code, store_name, province, city, address, manager_id, manager_name, phone, opened_at) VALUES
(1, 'SH001', '上海南京东路店', '上海', '上海市', '黄浦区南京东路 328 号', 2, '张伟', '021-63501234', '2023-03-15'),
(2, 'HZ002', '杭州西湖店',     '浙江', '杭州市', '西湖区文三路 88 号',    2, '张伟', '0571-88881234', '2024-06-01'),
(3, 'GZ003', '广州天河店',     '广东', '广州市', '天河区体育西路 66 号',  NULL, '陈慧', '020-38001234', '2025-01-08');

-- ---------- 5. 员工账号 ----------
INSERT INTO sys_user (id, username, password_hash, real_name, employee_no, phone, email, department, store_id, last_login_at) VALUES
(1, 'admin',     '$2b$10$9OMRHj78ZgCVKzq9xMnyXOQvkLarfkug2f.qLA03y5brfWNFW0toa', '系统管理员', 'E0001', '13800000001', 'admin@retailmind.com',   '信息技术部', NULL, '2026-11-30 09:12:00'),
(2, 'manager01', '$2b$10$8OttwUuPp8PY8jKmX9B4duKmAOTwywKucym7xKOBKecHjrKpPvOhG', '张伟',      'E0002', '13800000002', 'zhangwei@retailmind.com', '门店运营部', 1,    '2026-11-30 08:40:00'),
(3, 'staff01',   '$2b$10$FL3gBoqT3E.dBa9XMR7e0OPclvucPYAyE2oJ0t.oL8hqaTC8LUZMO', '李娜',      'E0003', '13800000003', 'lina@retailmind.com',     '门店运营部', 1,    '2026-11-29 18:05:00'),
(4, 'sale01',    '$2b$10$3DEWDpsEMFr0rraFmF4hi.fAkMnGfLCRpbWJuJ6vOFZhSwNqW0QCq', '王强',      'E0004', '13800000004', 'wangqiang@retailmind.com','客服中心',   1,    '2026-11-30 10:20:00');

-- ---------- 6. 用户-角色 ----------
INSERT INTO user_role (user_id, role_id) VALUES
(1, 1), (2, 2), (3, 3), (4, 4);

-- ---------- 7. 客户 ----------
INSERT INTO customer (id, customer_no, name, gender, phone, email, member_level, points, store_id, register_at) VALUES
(1, 'C0001', '王小明', 'male',   '13910000001', 'wxm@example.com',  'gold',     1280, 1, '2025-04-12 10:20:00'),
(2, 'C0002', '李思思', 'female', '13910000002', 'lss@example.com',  'silver',    560, 1, '2025-08-03 15:40:00'),
(3, 'C0003', '赵强',   'male',   '13910000003', 'zq@example.com',   'normal',    120, 2, '2026-01-19 09:05:00'),
(4, 'C0004', '孙悦',   'female', '13910000004', 'sy@example.com',   'platinum', 3600, 3, '2024-11-25 19:30:00'),
(5, 'C0005', '周敏',   'female', '13910000005', NULL,               'normal',     60, 2, '2026-09-08 11:15:00');

-- ---------- 8. 商品 ----------
INSERT INTO goods (id, goods_code, name, category, brand, spec, unit, purchase_price, sale_price) VALUES
(1, 'G0001', '鲜牛奶',     '乳制品', '光明',     '250ml*12',        '箱', 42.00, 59.90),
(2, 'G0002', '全麦吐司',   '烘焙',   '桃李',     '400g',            '袋',  8.50, 12.90),
(3, 'G0003', '洗发水',     '日化',   '潘婷',     '500ml',           '瓶', 32.00, 49.90),
(4, 'G0004', '抽纸',       '日化',   '维达',     '3层*100抽*24包',  '提', 41.00, 59.90),
(5, 'G0005', '矿泉水',     '饮品',   '农夫山泉', '550ml*24',        '箱', 24.00, 35.00),
(6, 'G0006', '红富士苹果', '生鲜',   '无',       '5kg',             '箱', 33.00, 49.90),
(7, 'G0007', '挂耳咖啡',   '冲调',   '三顿半',   '10g*10',          '盒', 52.00, 79.00),
(8, 'G0008', '洗衣液',     '日化',   '蓝月亮',   '3kg',             '瓶', 30.00, 45.90);

-- ---------- 9. 库存 ----------
INSERT INTO inventory (goods_id, store_id, quantity, safety_stock) VALUES
(1, 1, 120, 30), (2, 1,  60, 20), (3, 1,  45, 15), (4, 1,  80, 20),
(5, 1, 200, 50), (6, 1,  30, 10), (7, 1,  25, 10), (8, 1,  55, 15),
(1, 2,  40, 15), (2, 2,   8, 20);

-- ---------- 10. 知识库 ----------
INSERT INTO knowledge_base (id, kb_code, name, kb_type, description, owner_id) VALUES
(1, 'KB-AFTERSALE', '售后政策库',     'after_sale', '退换货政策、赔付标准、售后话术', 1),
(2, 'KB-STORE-SOP', '门店 SOP 库',    'store_sop',  '开店闭店、收银、盘点、盘点异常处理流程', 1),
(3, 'KB-GOODS',     '商品知识库',     'goods',      '商品参数、保质期、常见问题解答', 2);

-- ---------- 11. 知识库文档 ----------
INSERT INTO knowledge_document (id, kb_id, doc_name, file_type, file_path, file_size, status, chunk_count, uploader_id) VALUES
(1, 1, '退换货政策 V2.pdf',       'pdf',  'data/kb/1/after_sale_policy_v2.pdf', 245760, 'indexed', 3, 1),
(2, 1, '售后话术手册.docx',       'docx', 'data/kb/1/after_sale_scripts.docx',  102400, 'pending', 0, 4),
(3, 2, '门店日常运营 SOP.txt',    'txt',  'data/kb/2/store_daily_sop.txt',       32768, 'indexed', 2, 2),
(4, 3, '商品常见问题.md',         'md',   'data/kb/3/goods_faq.md',               8192, 'indexed', 1, 2);

-- ---------- 12. 文档分片 ----------
INSERT INTO knowledge_chunk (doc_id, kb_id, chunk_index, content, vector_id, token_count) VALUES
(1, 1, 0, '七天无理由退货：商品签收后 7 天内，未拆封且不影响二次销售的商品可申请退货。生鲜、内衣、定制类商品不支持无理由退货。', 1, 55),
(1, 1, 1, '质量问题退换：签收后 15 天内出现质量问题，凭购物小票或电子订单，门店直接办理换货；无同款时可全额退款。', 2, 48),
(1, 1, 2, '退款时效：原路退回，微信/支付宝 1-3 个工作日到账，银行卡 3-7 个工作日到账。', 3, 36),
(3, 2, 0, '开店流程：09:00 前到店，检查设备与监控，核对昨日交接班记录，清点备用金，开启收银系统并做日结确认。', 4, 46),
(3, 2, 1, '补货流程：库存低于安全库存时，店长在系统提交补货申请，总部仓储 2 个工作日内审核，审核通过后由物流配送。', 5, 48),
(4, 3, 0, '鲜牛奶保质期 21 天，需 2-6℃ 冷藏；临期 3 天做折价处理，具体规则见门店 SOP。', 6, 35);

-- ---------- 13. 订单 ----------
INSERT INTO orders (id, order_no, customer_id, store_id, total_amount, discount_amount, pay_amount, pay_type, status, pay_at) VALUES
(1, 'SO20261120001', 1, 1, 120.70, 10.00, 110.70, 'wechat',  'paid',      '2026-11-20 10:32:00'),
(2, 'SO20261121002', 2, 1, 109.80,  0.00, 109.80, 'alipay',  'completed', '2026-11-21 15:08:00'),
(3, 'SO20261122003', 3, 2, 128.90,  8.90, 120.00, 'wechat',  'completed', '2026-11-22 19:45:00'),
(4, 'SO20261123004', 4, 3,  91.80,  0.00,  91.80, 'card',    'completed', '2026-11-23 13:12:00');

-- ---------- 14. 订单明细 ----------
INSERT INTO order_item (order_id, goods_id, goods_code, goods_name, quantity, unit_price, amount, discount_amount) VALUES
(1, 1, 'G0001', '鲜牛奶',     1, 59.90, 59.90, 5.00),
(1, 2, 'G0002', '全麦吐司',   2, 12.90, 25.80, 3.00),
(1, 5, 'G0005', '矿泉水',     1, 35.00, 35.00, 2.00),
(2, 3, 'G0003', '洗发水',     1, 49.90, 49.90, 0.00),
(2, 4, 'G0004', '抽纸',       1, 59.90, 59.90, 0.00),
(3, 6, 'G0006', '红富士苹果', 1, 49.90, 49.90, 4.00),
(3, 7, 'G0007', '挂耳咖啡',   1, 79.00, 79.00, 4.90),
(4, 8, 'G0008', '洗衣液',     2, 45.90, 91.80, 0.00);

-- ---------- 15. 售后工单 ----------
INSERT INTO work_order (id, work_no, order_id, store_id, customer_id, work_type, title, content, priority, status, creator_id, assignee_id, expect_at, finished_at) VALUES
(1, 'WO20261121001', 1, 1, 1, 'return',    '牛奶临期申请退货',   '客户购买的鲜牛奶距离保质期只剩 2 天，要求退货。', 'high',   'processing', 3, 4,    '2026-11-24 18:00:00', NULL),
(2, 'WO20261122001', 2, 1, 2, 'exchange',  '洗发水漏液申请换货', '包装破损导致漏液约三分之一。',                     'normal', 'pending',    3, NULL, '2026-11-26 18:00:00', NULL),
(3, 'WO20261123001', NULL, 3, 4, 'complaint', '门店服务态度投诉', '客户反馈收银员未主动提供购物袋且态度生硬。',       'urgent', 'resolved',   1, 4,    '2026-11-25 12:00:00', '2026-11-24 16:30:00');

-- ---------- 16. 工单流转记录 ----------
INSERT INTO work_order_flow (work_order_id, action, from_status, to_status, operator_id, remark) VALUES
(1, 'create',  NULL,       'pending',    3, '店员代客提交退货申请'),
(1, 'assign',  'pending',  'processing', 4, '售后接单，联系客户确认'),
(2, 'create',  NULL,       'pending',    3, '客户到店反馈漏液'),
(3, 'create',  NULL,       'pending',    1, '客服中心受理投诉'),
(3, 'process', 'pending',  'processing', 4, '调取监控核实'),
(3, 'resolve', 'processing','resolved',  4, '已向客户致歉并补偿 50 元券');

-- ---------- 17. RAG 对话记录 ----------
INSERT INTO chat_history (session_id, user_id, kb_id, question, answer, reference_json, model_name, prompt_tokens, completion_tokens, total_tokens, latency_ms, feedback) VALUES
('sess-demo-0001', 3, 2, '库存低于安全库存该怎么补货？', '店长在系统提交补货申请，总部仓储 2 个工作日内审核，审核通过后由物流配送。', '[{"chunk_id": 5, "score": 0.83}]', 'DeepSeek-V4.1-Flash', 320, 86, 406, 1450, 1),
('sess-demo-0002', 4, 1, '客户买的水果可以七天无理由退货吗？', '生鲜类商品不支持七天无理由退货；若有质量问题，签收后 15 天内可凭订单办理退换。', '[{"chunk_id": 1, "score": 0.79}]', 'DeepSeek-V4.1-Flash', 298, 74, 372, 1320, 0);

-- ---------- 18. AI 调用日志 ----------
INSERT INTO ai_call_log (request_id, user_id, scene, provider, model_name, prompt_tokens, completion_tokens, total_tokens, cost_amount, latency_ms, success) VALUES
('req-20261130-0001', 3, 'rag',    'deepseek', 'DeepSeek-V4.1-Flash', 320,  86,  406, 0.000812, 1450, 1),
('req-20261130-0002', 4, 'rag',    'deepseek', 'DeepSeek-V4.1-Flash', 298,  74,  372, 0.000744, 1320, 1),
('req-20261130-0003', 2, 'chat',   'deepseek', 'DeepSeek-V4.1-Flash',  96, 210,  306, 0.000612,  980, 1),
('req-20261130-0004', 1, 'nl2sql', 'deepseek', 'DeepSeek-V4.1-Flash', 180,   0,  180, 0.000360,  640, 0);
