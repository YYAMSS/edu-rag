// MongoDB 初始化 — 教育知识库 RAG 系统
// 创建 edu_rag_chat 数据库和 chat_histories collection，设置 TTL 索引

db = db.getSiblingDB('edu_rag_chat');

db.createCollection('chat_histories');

// TTL 索引: 24小时自动清理对话历史
db.chat_histories.createIndex(
    { "ttl": 1 },
    { expireAfterSeconds: 0 }
);

// 常用查询索引
db.chat_histories.createIndex(
    { "user_id": 1, "session_id": 1 }
);

db.chat_histories.createIndex(
    { "updated_at": -1 }
);

print('MongoDB: edu_rag_chat.chat_histories initialized successfully');
